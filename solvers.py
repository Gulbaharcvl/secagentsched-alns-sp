"""Karsilastirma yontemleri: EDF-ekleme, Clarke-Wright, Regret-3, Sablon-MILP."""
from __future__ import annotations
import math, random
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import lil_matrix, csc_matrix
from . import instance as I
from .routes import Evaluator, INF


class Solution:
    __slots__ = ("routes", "unserved")

    def __init__(self, routes, unserved):
        self.routes = [list(r) for r in routes if r]
        self.unserved = sorted(unserved)

    def copy(self):
        return Solution([list(r) for r in self.routes], list(self.unserved))


def objective(ev: Evaluator, sol: Solution) -> float:
    return ev.total(sol.routes) + I.OMEGA * len(sol.unserved)


def _best_insert(ev, route, k, noise=0.0, rng=None):
    """k gorevini route'a en ucuz olurlu konuma ekleme: (delta, konum) veya (INF, -1)."""
    base = ev.cost(route)
    best, bp = INF, -1
    for p in range(len(route) + 1):
        c = ev.cost(route[:p] + [k] + route[p:])
        if c < INF:
            d = c - base
            if noise:
                d *= 1.0 + rng.uniform(-noise, noise)
            if d < best:
                best, bp = d, p
    return best, bp


def insert_tasks(ev: Evaluator, routes, tasks, U, m=1, noise=0.0, rng=None):
    """Regret-m (m=1: acgozlu) ekleme. Rotalar (liste) yerinde degistirilir;
    eklenemeyen gorevleri dondurur."""
    tasks = list(tasks)

    def column(k, ri):
        if ri == len(routes):
            c = ev.cost([k])
            return (c, 0) if c < INF else (INF, -1)
        return _best_insert(ev, routes[ri], k, noise, rng)

    table = {k: [column(k, ri) for ri in range(len(routes))] for k in tasks}
    new_opt = {k: column(k, len(routes)) for k in tasks}
    unserved = []
    while tasks:
        best_k, best_key, best_ri = None, None, -1
        for k in tasks:
            opts = [(d, ri) for ri, (d, _) in enumerate(table[k]) if d < INF]
            if len(routes) < U and new_opt[k][0] < INF:
                opts.append((new_opt[k][0], len(routes)))
            if not opts:
                continue
            opts.sort()
            d1 = opts[0][0]
            reg = 0.0
            for j in range(1, m):
                reg += (opts[j][0] if j < len(opts) else 1e6) - d1
            key = (-reg, d1) if m > 1 else (d1,)
            if best_key is None or key < best_key:
                best_key, best_k, best_ri = key, k, opts[0][1]
        if best_k is None:
            unserved.extend(tasks)
            break
        k = best_k
        if best_ri == len(routes):
            routes.append([k])
            for t in tasks:
                if t != k:
                    table[t].append(new_opt[t])
        else:
            routes[best_ri].insert(table[k][best_ri][1], k)
        tasks.remove(k); del table[k]; del new_opt[k]
        for t in tasks:
            table[t][best_ri] = column(t, best_ri)
            new_opt[t] = column(t, len(routes))
    return unserved


# ---------------------------------------------------------------- yontemler
def edf_insertion(inst, ev):
    order = sorted(range(1, inst.K + 1), key=lambda k: (inst.b[k], inst.a[k]))
    routes, unserved = [], []
    for k in order:
        best, bri = INF, -1
        for ri, r in enumerate(routes):
            base = ev.cost(r); c = ev.cost(r + [k])      # EDF: gorev rotanin sonuna eklenir
            if c < INF and c - base < best:
                best, bri = c - base, ri
        if len(routes) < inst.U and ev.cost([k]) < best:
            routes.append([k])
        elif bri >= 0:
            routes[bri].append(k)
        elif ev.cost([k]) < INF and len(routes) < inst.U:
            routes.append([k])
        else:
            unserved.append(k)
    return Solution(routes, unserved)


def clarke_wright(inst, ev):
    K = inst.K
    D = inst.D
    routes = {k: [k] for k in range(1, K + 1) if ev.cost([k]) < INF}
    owner = {k: k for k in routes}
    sav = sorted(((D[0, i] + D[0, j] - D[i, j], i, j) for i in routes for j in routes if i != j), reverse=True)
    for s, i, j in sav:
        if s <= 0:
            break
        ri, rj = owner[i], owner[j]
        if ri == rj:
            continue
        A, B = routes[ri], routes[rj]
        if A[-1] == i and B[0] == j:
            new = A + B
            if ev.cost(new) < INF:
                routes[ri] = new
                for k in B:
                    owner[k] = ri
                del routes[rj]
    rl = list(routes.values())
    unserved = [k for k in range(1, K + 1) if k not in owner]
    if len(rl) > inst.U:                       # fazla rotalari at, gorevleri yeniden eklemeyi dene
        rl.sort(key=lambda r: -len(r))
        extra = [k for r in rl[inst.U:] for k in r]
        rl = rl[:inst.U]
        unserved += insert_tasks(ev, rl, extra, inst.U, m=1)
    return Solution(rl, unserved)


def regret_constructive(inst, ev, m=3):
    rl = []
    uns = insert_tasks(ev, rl, list(range(1, inst.K + 1)), inst.U, m=m)
    return Solution(rl, uns)


# ------------------------------------------------------- kume bolme (SP) MILP
def set_partition(inst, pool: dict, time_limit=5.0):
    """pool: {rota(tuple): maliyet}. min sum c_r x_r + omega sum y_k."""
    routes = list(pool.keys()); costs = np.array([pool[r] for r in routes])
    R, K = len(routes), inst.K
    n = R + K
    A = lil_matrix((K + 1, n))
    for j, r in enumerate(routes):
        for k in r:
            A[k - 1, j] = 1
    for k in range(K):
        A[k, R + k] = 1
    A[K, :R] = 1
    lo = np.concatenate([np.ones(K), [0]]); hi = np.concatenate([np.ones(K), [inst.U]])
    c = np.concatenate([costs, np.full(K, I.OMEGA)])
    res = milp(c, constraints=LinearConstraint(csc_matrix(A), lo, hi), integrality=np.ones(n),
               bounds=Bounds(0, 1), options={"time_limit": time_limit, "disp": False})
    if res.x is None:
        return None, res.status
    x = np.round(res.x)
    sel = [list(routes[j]) for j in range(R) if x[j] > 0.5]
    uns = [k + 1 for k in range(K) if x[R + k] > 0.5]
    return Solution(sel, uns), res.status


def template_milp(inst, ev, time_limit=5.0):
    """[1]'deki yedek cozucunun bu calismadaki yeniden uygulamasi (yazarlarin kodu YOK):
    tek gorevlik rotalar ve gorevleri (pencere baslangici / aci) siralamasina gore
    ardisik bloklara bolen sabit 'sweep' sablonlarindan olusan havuz uzerinde kume bolme MILP'i."""
    pool = {}
    for k in range(1, inst.K + 1):
        c = ev.cost([k])
        if c < INF:
            pool[(k,)] = c
    by_a = sorted(range(1, inst.K + 1), key=lambda k: inst.a[k])
    ang = sorted(range(1, inst.K + 1), key=lambda k: math.atan2(inst.xy[k, 1] - I.DEPOT[1], inst.xy[k, 0] - I.DEPOT[0]))
    for order in (by_a, ang):
        for size in range(2, 7):
            for st in range(len(order)):
                blk = order[st:st + size]
                if len(blk) < 2:
                    continue
                seq = tuple(sorted(blk, key=lambda k: inst.a[k]))
                c = ev.cost(list(seq))
                if c < INF:
                    pool[seq] = c
    sol, _ = set_partition(inst, pool, time_limit)
    return sol if sol is not None else Solution([], list(range(1, inst.K + 1)))
