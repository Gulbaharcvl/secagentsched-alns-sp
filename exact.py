"""K <= 12 icin kesin cozum: alt kume basina Pareto-etiketli rota DP + alt kumelerde bolme DP.
Rota maliyeti c = mesafe*(1+alpha*E_FLY) + alpha*P_HOVER*sum(s_eff) mesafe ve bitis zamanindan
bagimsiz biclimde mesafe ile artar; bu yuzden (mesafe, zaman) Pareto baskinligi gecerlidir."""
from __future__ import annotations
import itertools
from . import instance as I
from .routes import INF
from .solvers import Solution


def best_route_costs(inst):
    K = inst.K; D = inst.D
    a, b, se, ol = inst.a, inst.b, inst.s_eff, inst.onboard_load
    # label: (mask, last) -> liste [(dist, time, order)]
    labels = {}
    for k in range(1, K + 1):
        d = D[0, k]; t = max(d / I.SPEED, a[k])
        if t <= b[k] and ol[k] <= I.CAPACITY:
            labels[(1 << (k - 1), k)] = [(d, t + se[k], (k,))]
    best = {}
    layers = [dict(labels)]
    cur = labels
    for size in range(1, K + 1):
        for (mask, last), labs in cur.items():
            for (d, t, order) in labs:
                dd = d + D[last, 0]; tt = t + D[last, 0] / I.SPEED
                hov = sum(se[k] for k in order)
                if tt <= I.HORIZON:
                    E = I.E_FLY * dd + I.P_HOVER * hov
                    if E <= I.E_MAX:
                        c = dd + I.ALPHA * E
                        if mask not in best or c < best[mask][0]:
                            best[mask] = (c, order)
        nxt = {}
        for (mask, last), labs in cur.items():
            for k in range(1, K + 1):
                bit = 1 << (k - 1)
                if mask & bit:
                    continue
                for (d, t, order) in labs:
                    if sum(ol[j] for j in order) + ol[k] > I.CAPACITY:
                        continue
                    nd = d + D[last, k]; nt = max(t + D[last, k] / I.SPEED, a[k])
                    if nt > b[k]:
                        continue
                    nxt.setdefault((mask | bit, k), []).append((nd, nt + se[k], order + (k,)))
        for key, labs in nxt.items():       # Pareto filtre
            labs.sort()
            keep, bt = [], INF
            for l in labs:
                if l[1] < bt - 1e-12:
                    keep.append(l); bt = l[1]
            nxt[key] = keep
        cur = nxt
        if not cur:
            break
    return best


def exact_solve(inst):
    assert inst.K <= 12
    K = inst.K; full = (1 << K) - 1
    rc = best_route_costs(inst)
    # g[u][mask]: u rota ile mask kumesini kaplamanin (ya da servis disi birakmanin) en kucuk maliyeti
    pop = [bin(m).count("1") for m in range(1 << K)]
    g_prev = [I.OMEGA * pop[m] for m in range(1 << K)]
    choice = [None] * (inst.U + 1)
    for u in range(1, inst.U + 1):
        g = list(g_prev); ch = [None] * (1 << K)
        for mask in range(1, 1 << K):
            low = mask & -mask
            sub = mask
            while sub:
                if (sub & low) and sub in rc:
                    v = rc[sub][0] + g_prev[mask ^ sub]
                    if v < g[mask] - 1e-12:
                        g[mask] = v; ch[mask] = sub
                sub = (sub - 1) & mask
        choice[u] = ch; g_prev = g
    # geri izleme
    routes, mask, u = [], full, inst.U
    gs = [None]
    # tekrar hesaplamamak icin her seviyedeki g'yi saklamak gerek; yeniden hesapla
    g_levels = [[I.OMEGA * pop[m] for m in range(1 << K)]]
    for uu in range(1, inst.U + 1):
        gl = list(g_levels[-1])
        for m in range(1, 1 << K):
            if choice[uu][m] is not None:
                gl[m] = rc[choice[uu][m]][0] + g_levels[-1][m ^ choice[uu][m]]
        g_levels.append(gl)
    while u > 0 and mask:
        sub = choice[u][mask]
        if sub is not None and abs(rc[sub][0] + g_levels[u - 1][mask ^ sub] - g_levels[u][mask]) < 1e-6:
            routes.append(list(rc[sub][1])); mask ^= sub
        u -= 1
    uns = [k for k in range(1, K + 1) if mask >> (k - 1) & 1]
    return Solution(routes, uns), g_levels[-1][full]
