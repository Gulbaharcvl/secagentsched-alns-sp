"""ALNS-SP: uyarlamali genis komsuluk aramasi + rota havuzu uzerinde kume bolme MILP'i (Bolum 3.3)."""
from __future__ import annotations
import math, random, time
from . import instance as I
from .routes import Evaluator, INF
from .solvers import (Solution, objective, clarke_wright, insert_tasks, set_partition)

DESTROY = ["random", "worst", "related", "route"]
REPAIR = ["greedy", "regret2", "regret3"]


def _remove(ev, sol, tasks):
    ts = set(tasks)
    routes = [[k for k in r if k not in ts] for r in sol.routes]
    return [r for r in routes if r], ts


def destroy(op, inst, ev, sol, q, rng):
    served = [k for r in sol.routes for k in r]
    if not served:
        return list(sol.routes), []
    q = min(q, len(served))
    if op == "random":
        rem = rng.sample(served, q)
    elif op == "worst":
        gains = []
        for r in sol.routes:
            base = ev.cost(r)
            for i, k in enumerate(r):
                gains.append((base - ev.cost(r[:i] + r[i + 1:]), k))
        gains.sort(reverse=True)
        rem = []
        pool = gains[:]
        while len(rem) < q and pool:
            idx = int(len(pool) * (rng.random() ** 3))       # p = 3 rastgelelestirme
            rem.append(pool.pop(idx)[1])
    elif op == "related":
        seed = rng.choice(served)
        dmax = float(inst.D.max()) or 1.0
        def rel(k):
            return inst.D[seed, k] / dmax + abs(inst.a[seed] - inst.a[k]) / I.HORIZON
        rem = sorted(served, key=rel)[:q]                    # seed kendisi dahil (rel=0)
    else:  # route
        r = rng.choice(sol.routes)
        rem = list(r)
        if len(rem) > q:
            rem = rng.sample(rem, q)
    routes, ts = _remove(ev, sol, rem)
    return routes, list(rem)


def repair(op, inst, ev, routes, tasks, rng):
    m, noise = {"greedy": (1, 0.0), "regret2": (2, 0.0), "regret3": (3, 0.2)}[op]
    tasks = list(tasks)
    rng.shuffle(tasks)
    return insert_tasks(ev, routes, tasks, inst.U, m=m, noise=noise, rng=rng)


def alns_sp(inst, ev=None, iters=1500, seed=0, use_sp=True, pool_cap=4000, sp_time=5.0,
            ops_destroy=None, ops_repair=None, start="cw", return_trace=False):
    rng = random.Random(seed)
    ev = ev or Evaluator(inst)
    dops = ops_destroy or DESTROY; rops = ops_repair or REPAIR
    # ---- baslangic: Clarke-Wright + regret-2 tamamlama
    cur = clarke_wright(inst, ev)
    if cur.unserved:
        routes = [list(r) for r in cur.routes]
        left = insert_tasks(ev, routes, cur.unserved, inst.U, m=2)
        cur = Solution(routes, left)
    best = cur.copy()
    J_cur = J_best = objective(ev, cur)
    J0_routes = ev.total(cur.routes)
    T0 = 0.02 * max(J0_routes, 1.0) / math.log(2)           # J0'da %2 kotulesme ilk basta 0.5 olasilikla kabul
    Tf = 0.002 * T0
    cool = (Tf / T0) ** (1.0 / max(iters, 1))
    T = T0
    wD = {o: 1.0 for o in dops}; wR = {o: 1.0 for o in rops}
    sD = {o: 0.0 for o in dops}; sR = {o: 0.0 for o in rops}
    nD = {o: 0 for o in dops}; nR = {o: 0 for o in rops}
    pool: dict[tuple, float] = {}
    def add_pool(sol):
        for r in sol.routes:
            t = tuple(r)
            if t not in pool:
                pool[t] = ev.cost(r)
    add_pool(cur)
    seen_sol = {tuple(sorted(tuple(r) for r in cur.routes))}
    trace = []
    K = inst.K
    for it in range(1, iters + 1):
        qmax = max(4, int(0.3 * K))
        q = rng.randint(2, max(2, qmax))
        d = rng.choices(dops, weights=[wD[o] for o in dops])[0]
        r_ = rng.choices(rops, weights=[wR[o] for o in rops])[0]
        routes, removed = destroy(d, inst, ev, cur, q, rng)
        removed = removed + list(cur.unserved)
        left = repair(r_, inst, ev, routes, removed, rng)
        new = Solution(routes, left)
        J_new = objective(ev, new)
        delta = J_new - J_cur
        score = 0
        accept = delta < -1e-9 or rng.random() < math.exp(-min(delta, 1e9) / max(T, 1e-9))
        if accept:
            key = tuple(sorted(tuple(r) for r in new.routes))
            if J_new < J_best - 1e-9:
                best, J_best = new.copy(), J_new; score = 10
            elif delta < -1e-9 and key not in seen_sol:
                score = 5
            elif delta > 0:
                score = 2
            seen_sol.add(key)
            cur, J_cur = new, J_new
            add_pool(cur)
        sD[d] += score; sR[r_] += score; nD[d] += 1; nR[r_] += 1
        T *= cool
        if it % 100 == 0:
            for o in dops:
                sbar = sD[o] / nD[o] if nD[o] else 0.0
                wD[o] = 0.8 * wD[o] + 0.2 * sbar; sD[o] = 0.0; nD[o] = 0
            for o in rops:
                sbar = sR[o] / nR[o] if nR[o] else 0.0
                wR[o] = 0.8 * wR[o] + 0.2 * sbar; sR[o] = 0.0; nR[o] = 0
            for o in wD: wD[o] = max(wD[o], 0.05)
            for o in wR: wR[o] = max(wR[o], 0.05)
        if return_trace and it % 50 == 0:
            trace.append((it, J_best))
    J_before_sp = J_best
    sp_used = False
    if use_sp:
        for r in best.routes:
            pool.setdefault(tuple(r), ev.cost(r))
        # havuz: gorev basina maliyeti en dusuk <= pool_cap rota + en iyi cozumun rotalari
        keep = sorted(pool.items(), key=lambda kv: kv[1] / len(kv[0]))[:pool_cap]
        sub = dict(keep)
        for r in best.routes:
            sub[tuple(r)] = ev.cost(r)
        cand, status = set_partition(inst, sub, sp_time)
        if cand is not None and objective(ev, cand) < J_best - 1e-6:
            best, J_best, sp_used = cand, objective(ev, cand), True
    out = {"sol": best, "J": J_best, "J_before_sp": J_before_sp, "sp_improved": sp_used, "pool": len(pool)}
    if return_trace:
        out["trace"] = trace
    return out
