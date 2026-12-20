"""Cizelgeleyiciden BAGIMSIZ deterministik dogrulayici (Rapor Bolum 4.1).

Cozucu modullerini (solvers/alns) icermez; yalnizca ornek verisinden ve ham
geometriden her kisiti yeniden hesaplar (mesafe matrisi bile kullanilmaz).
"""
from __future__ import annotations
import math
import numpy as np
from . import instance as I


def _leg(p, q):
    return I._arc_len(p, q)


def verify(inst: I.Instance, routes: list[list[int]], unserved: list[int]):
    """(ok, ihlal_listesi). Tum ihlalleri toplar."""
    errs = []
    if len(routes) > inst.U:
        errs.append(f"rota sayisi {len(routes)} > IHA sayisi {inst.U}")
    seen = {}
    for ri, r in enumerate(routes):
        for k in r:
            if not (1 <= k <= inst.K):
                errs.append(f"gecersiz gorev {k}")
            if k in seen:
                errs.append(f"cift atama: gorev {k} rota {seen[k]} ve {ri}")
            seen[k] = ri
    for k in unserved:
        if k in seen:
            errs.append(f"gorev {k} hem servis edilmis hem edilmemis")
    covered = set(seen) | set(unserved)
    if covered != set(range(1, inst.K + 1)):
        errs.append(f"kapsanmayan gorev: {sorted(set(range(1, inst.K + 1)) - covered)}")
    for ri, r in enumerate(routes):
        t, pos, dist, load_on, hov = 0.0, tuple(inst.xy[0]), 0.0, 0.0, 0.0
        for k in r:
            # kisitli gorev politikasi + MEC gecikmesi (mod yeniden hesaplanir)
            m = inst.mode[k]
            if m is None:
                errs.append(f"gorev {k}: gecikme sinirini saglayan mod yok")
                continue
            if inst.restricted[k] and m == "cloud":
                errs.append(f"gorev {k}: kisitli gorev buluta atanmis")
            lat = inst.load[k] / I.CPU[m] + (0 if m == "onboard" else inst.data[k] / I.UPLINK +
                                              (I.BACKHAUL if m == "cloud" else 0))
            if lat > inst.deadline[k] + 1e-9:
                errs.append(f"gorev {k}: MEC gecikmesi {lat:.2f} > {inst.deadline[k]:.2f}")
            if m == "edge":
                dmin = min(math.hypot(inst.xy[k, 0] - sx, inst.xy[k, 1] - sy) for sx, sy in I.STATIONS)
                if dmin > I.EDGE_COVERAGE + 1e-9:
                    errs.append(f"gorev {k}: uc istasyon kapsami disinda")
            if m == "onboard":
                load_on += inst.load[k]
            d = _leg(pos, inst.xy[k]); dist += d; t += d / I.SPEED
            if t < inst.a[k]:
                t = inst.a[k]
            if t > inst.b[k] + 1e-9:
                errs.append(f"rota {ri} gorev {k}: zaman penceresi ihlali ({t:.0f}>{inst.b[k]:.0f})")
            serv = inst.s_base[k] + (inst.load[k] / I.CPU["onboard"] if m == "onboard" else 0.0)
            t += serv; hov += serv
            pos = tuple(inst.xy[k])
        if r:
            d = _leg(pos, inst.xy[0]); dist += d; t += d / I.SPEED
            energy = I.E_FLY * dist + I.P_HOVER * hov      # bekleme yerde (konmus) gecer: enerji tuketmez
            if t > I.HORIZON + 1e-9:
                errs.append(f"rota {ri}: ufuk ihlali {t:.0f}>{I.HORIZON:.0f}")
            if energy > I.E_MAX + 1e-6:
                errs.append(f"rota {ri}: enerji ihlali {energy:.0f}>{I.E_MAX:.0f}")
            if load_on > I.CAPACITY + 1e-9:
                errs.append(f"rota {ri}: kapasite ihlali {load_on:.1f}>{I.CAPACITY}")
    return (not errs), errs


def objective(inst: I.Instance, routes, unserved):
    tot_d = tot_e = 0.0
    for r in routes:
        if not r:
            continue
        pts = [0] + list(r) + [0]
        dist = sum(_leg(inst.xy[i], inst.xy[j]) for i, j in zip(pts[:-1], pts[1:]))
        hov = sum(inst.s_base[k] + (inst.load[k] / I.CPU["onboard"] if inst.mode[k] == "onboard" else 0.0) for k in r)
        tot_d += dist
        tot_e += I.E_FLY * dist + I.P_HOVER * hov
    return tot_d + I.ALPHA * tot_e + I.OMEGA * len(unserved), tot_d, tot_e
