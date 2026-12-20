"""Rota degerlendirme (cozucu tarafi). Dogrulayicidan ayri, onbellekli ve hizli."""
from __future__ import annotations
from . import instance as I

INF = float("inf")


class Evaluator:
    def __init__(self, inst: I.Instance):
        self.inst = inst
        self.cache: dict[tuple, float] = {}

    def cost(self, route) -> float:
        """Rota maliyeti c_r = mesafe + alpha*enerji; olurlu degilse INF."""
        key = tuple(route)
        if not key:
            return 0.0
        c = self.cache.get(key)
        if c is not None:
            return c
        inst = self.inst; D = inst.D
        t = 0.0; pos = 0; dist = 0.0; load = 0.0; hov = 0.0
        a, b, se, ol = inst.a, inst.b, inst.s_eff, inst.onboard_load
        res = INF
        for k in key:
            d = D[pos, k]; dist += d; t += d / I.SPEED
            if t < a[k]:
                t = a[k]
            if t > b[k]:
                break
            t += se[k]; hov += se[k]; load += ol[k]; pos = k
            if load > I.CAPACITY:
                break
        else:
            d = D[pos, 0]; dist += d; t += d / I.SPEED
            if t <= I.HORIZON:
                energy = I.E_FLY * dist + I.P_HOVER * hov
                if energy <= I.E_MAX:
                    res = dist + I.ALPHA * energy
        if len(self.cache) > 2_000_000:
            self.cache.clear()
        self.cache[key] = res
        return res

    def total(self, routes) -> float:
        return sum(self.cost(r) for r in routes)
