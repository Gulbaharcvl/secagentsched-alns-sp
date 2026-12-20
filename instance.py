"""Sentetik IHA/MEC ornek uretici ve problem sabitleri (Rapor Bolum 3.1 ve 4.1)."""
from __future__ import annotations
import math
from dataclasses import dataclass, field
import numpy as np

# ---- Sabitler (rapordaki parametreler) ----
AREA = 2000.0                    # m, kare alan kenari
DEPOT = (200.0, 200.0)           # m
NFZ_C = (1000.0, 1000.0)         # ucus yasagi bolgesi merkezi
NFZ_R = 220.0                    # m
STATIONS = [(1000.0, 0.0), (2000.0, 1000.0), (1000.0, 2000.0), (0.0, 1000.0)]  # 4 uc istasyon
EDGE_COVERAGE = 700.0            # m, uc istasyon kapsama yaricapi
E_MAX = 500_000.0                # J (500 kJ)
HORIZON = 7200.0                 # s
SPEED = 12.0                     # m/s
E_FLY = 40.0                     # J/m
P_HOVER = 200.0                  # W
UPLINK = 10.0                    # Mb/s
BACKHAUL = 0.3                   # s
CPU = {"onboard": 1.0, "edge": 5.0, "cloud": 20.0}   # GHz
CAPACITY = 15.0                  # Gcycle: bir IHA'nin ucta (onboard) toplam hesap yuku siniri
ALPHA = 0.015                    # m/J
OMEGA = 1e5                      # servis edilmeyen gorev cezasi


@dataclass
class Instance:
    K: int
    U: int
    xy: np.ndarray               # (K+1, 2), 0 = depo
    a: np.ndarray                # (K+1,) zaman penceresi baslangici
    b: np.ndarray                # (K+1,) zaman penceresi sonu
    s_base: np.ndarray           # hizmet suresi (s)
    load: np.ndarray             # hesap yuku (Gcycle)
    data: np.ndarray             # veri boyutu (Mb)
    deadline: np.ndarray         # gecikme sinirlari (s)
    restricted: np.ndarray       # bool, "kisitli" gorev (buluta cikarilamaz)
    mode: list = field(default_factory=list)       # secilen hesaplama modu
    s_eff: np.ndarray = None     # etkin hizmet suresi (onboard ise yurutme eklenir)
    onboard_load: np.ndarray = None
    D: np.ndarray = None         # (K+1, K+1) yasak bolge etrafindan en kisa yol

    def latency(self, k: int, m: str) -> float:
        """T_exec + T_tx + T_bh (Bolum 3.1)."""
        ex = self.load[k] / CPU[m]
        if m == "onboard":
            return ex
        tx = self.data[k] / UPLINK
        return ex + tx + (BACKHAUL if m == "cloud" else 0.0)


def _arc_len(p, q, c=NFZ_C, r=NFZ_R):
    """p->q dogru parcasi daireyi kesiyorsa teget+yay yolu, yoksa Oklid."""
    p = np.asarray(p, float); q = np.asarray(q, float); c = np.asarray(c, float)
    d = q - p
    L2 = float(d @ d)
    if L2 < 1e-12:
        return 0.0
    t = max(0.0, min(1.0, float((c - p) @ d) / L2))
    closest = p + t * d
    if np.linalg.norm(closest - c) >= r:
        return math.sqrt(L2)
    dp, dq = np.linalg.norm(p - c), np.linalg.norm(q - c)
    tp, tq = math.sqrt(max(dp * dp - r * r, 0)), math.sqrt(max(dq * dq - r * r, 0))
    cosang = float((p - c) @ (q - c)) / (dp * dq)
    ang = math.acos(max(-1.0, min(1.0, cosang)))
    arc = ang - math.acos(r / dp) - math.acos(r / dq)
    return tp + tq + r * max(arc, 0.0)


def distance_matrix(xy: np.ndarray) -> np.ndarray:
    n = len(xy)
    D = np.zeros((n, n))
    for i in range(n):
        for j in range(i + 1, n):
            D[i, j] = D[j, i] = _arc_len(xy[i], xy[j])
    return D


def choose_mode(inst: Instance, k: int):
    """Rota-bagimsiz mod secimi: gecikme sinirini saglayan modlar arasinda
    IHA ustu yuku olmayan (uc/bulut) once, en dusuk gecikmeli olan; yoksa onboard."""
    near_edge = min(math.hypot(inst.xy[k, 0] - sx, inst.xy[k, 1] - sy) for sx, sy in STATIONS) <= EDGE_COVERAGE
    cands = []
    if near_edge:
        cands.append("edge")
    if not inst.restricted[k]:
        cands.append("cloud")
    ok = [(inst.latency(k, m), m) for m in cands if inst.latency(k, m) <= inst.deadline[k]]
    if ok:
        return min(ok)[1]
    if inst.latency(k, "onboard") <= inst.deadline[k]:
        return "onboard"
    return None


def generate(K: int, U: int, seed: int) -> Instance:
    rng = np.random.default_rng(seed)
    xy = np.zeros((K + 1, 2)); xy[0] = DEPOT
    for k in range(1, K + 1):
        while True:
            p = rng.uniform(50, AREA - 50, 2)
            if math.hypot(p[0] - NFZ_C[0], p[1] - NFZ_C[1]) >= NFZ_R + 25:
                xy[k] = p
                break
    a = np.zeros(K + 1); b = np.full(K + 1, HORIZON)
    s_base = np.zeros(K + 1); load = np.zeros(K + 1); data = np.zeros(K + 1)
    deadline = np.zeros(K + 1); restricted = np.zeros(K + 1, bool)
    inst = Instance(K, U, xy, a, b, s_base, load, data, deadline, restricted)
    for k in range(1, K + 1):
        a[k] = rng.uniform(0, 5000)
        b[k] = min(HORIZON - 600, a[k] + rng.uniform(600, 1800))
        s_base[k] = rng.uniform(30, 90)
        load[k] = rng.uniform(1.0, 6.0)
        data[k] = rng.uniform(2.0, 10.0)
        restricted[k] = rng.random() < 0.30
        for _ in range(50):                      # en az bir modun saglanabilmesi icin
            deadline[k] = rng.uniform(1.0, 4.0)
            if choose_mode(inst, k) is not None:
                break
        else:
            deadline[k] = 7.0
    inst.mode = [None] + [choose_mode(inst, k) for k in range(1, K + 1)]
    inst.onboard_load = np.array([0.0] + [load[k] if inst.mode[k] == "onboard" else 0.0 for k in range(1, K + 1)])
    inst.s_eff = np.array([0.0] + [s_base[k] + (load[k] / CPU["onboard"] if inst.mode[k] == "onboard" else 0.0)
                                   for k in range(1, K + 1)])
    inst.D = distance_matrix(xy)
    return inst
