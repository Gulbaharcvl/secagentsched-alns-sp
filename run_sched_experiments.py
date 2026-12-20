"""Cizelgeleme deneyleri. Kullanim: python run_sched_experiments.py [--quick]
Cikti: results/sched_*.csv ve results/sched_summary.md"""
import sys, time, csv, math, json
from multiprocessing import Pool
import numpy as np
from scipy.stats import wilcoxon
from secsched import instance as I, solvers as S
from secsched.alns import alns_sp
from secsched.exact import exact_solve
from secsched.routes import Evaluator
from secsched.verifier import verify, objective as vobj

QUICK = "--quick" in sys.argv
ITERS = 1500


def run_method(inst, name, seed):
    ev = Evaluator(inst)
    t = time.perf_counter()
    extra = {}
    if name == "EDF": sol = S.edf_insertion(inst, ev)
    elif name == "CW": sol = S.clarke_wright(inst, ev)
    elif name == "Sablon-MILP": sol = S.template_milp(inst, ev)
    elif name == "Regret-3": sol = S.regret_constructive(inst, ev, 3)
    elif name.startswith("ALNS"):
        kw = {"iters": ITERS, "seed": seed, "use_sp": True}
        if name == "ALNS-SP": pass
        elif name == "ALNS (SP yok)": kw["use_sp"] = False
        elif name.startswith("ALNS-it"): kw["iters"] = int(name[7:]); kw["use_sp"] = False
        elif name.startswith("ALNS-yıkımsız-"):
            drop = name.split("-")[-1]; kw["ops_destroy"] = [o for o in ["random", "worst", "related", "route"] if o != drop]
        elif name.startswith("ALNS-onarımsız-"):
            drop = name.split("-")[-1]; kw["ops_repair"] = [o for o in ["greedy", "regret2", "regret3"] if o != drop]
        out = alns_sp(inst, ev, **kw); sol = out["sol"]; extra = {"sp_improved": int(out["sp_improved"])}
    dt = time.perf_counter() - t
    ok, errs = verify(inst, sol.routes, sol.unserved)
    J, dist, en = vobj(inst, sol.routes, sol.unserved)
    return dict(method=name, J=J, dist=dist, energy=en, unserved=len(sol.unserved), routes=len(sol.routes),
                time=dt, violation=int(not ok), **extra)


def job(args):
    tag, K, U, seed, methods = args
    inst = I.generate(K, U, seed)
    rows = []
    for m in methods:
        r = run_method(inst, m, seed); r.update(exp=tag, K=K, U=U, seed=seed); rows.append(r)
    return rows


def exact_job(args):
    K, U, seed = args
    inst = I.generate(K, U, seed)
    t = time.perf_counter(); sol, Jx = exact_solve(inst); tx = time.perf_counter() - t
    ok, _ = verify(inst, sol.routes, sol.unserved)
    rows = [dict(exp="exact", K=K, U=U, seed=seed, method="Kesin", J=Jx, time=tx, violation=int(not ok), unserved=len(sol.unserved))]
    for m in ["CW", "Regret-3", "ALNS-SP"]:
        r = run_method(inst, m, seed); r.update(exp="exact", K=K, U=U, seed=seed); rows.append(r)
    return rows


def main():
    N = 6 if QUICK else 40
    M5 = ["EDF", "CW", "Sablon-MILP", "Regret-3", "ALNS-SP"]
    jobs = [("S1", 30, 8, s, M5) for s in range(N)] + [("S2", 20, 8, 1000 + s, M5) for s in range(N)]
    Nf = 4 if QUICK else 30
    for U in (1, 2, 3, 8):
        jobs += [(f"filo{U}", 30, U, 2000 + s, ["EDF", "CW", "Regret-3", "ALNS-SP"]) for s in range(Nf)]
    for K in (15, 30, 45, 60, 75):
        jobs += [(f"olcek{K}", K, 8, 3000 + s, ["CW", "ALNS-SP"]) for s in range(3 if QUICK else 8)]
    abl = ["ALNS-it0", "ALNS-it250", "ALNS-it500", "ALNS-it1500", "ALNS-it3000", "ALNS (SP yok)", "ALNS-SP"]
    abl += [f"ALNS-yıkımsız-{o}" for o in ["random", "worst", "related", "route"]]
    abl += [f"ALNS-onarımsız-{o}" for o in ["greedy", "regret2", "regret3"]]
    jobs += [("abl", 30, 8, 4000 + s, ["CW"] + abl) for s in range(4 if QUICK else 30)]
    ex = [(K, 3, 5000 + s) for K in (8, 10) for s in range(4 if QUICK else 25)]
    t0 = time.time()
    with Pool(2) as p:
        rows = [r for rs in p.imap_unordered(job, jobs) for r in rs]
        rows += [r for rs in p.imap_unordered(exact_job, ex) for r in rs]
    print(f"toplam {len(rows)} calistirma, {time.time()-t0:.0f} s")
    keys = sorted({k for r in rows for k in r})
    with open("results/sched_runs.csv", "w", newline="") as f:
        w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(rows)
    summarize(rows)


def summarize(rows):
    import collections
    out = []
    viol = sum(r["violation"] for r in rows)
    out.append(f"Toplam çalıştırma: {len(rows)}; doğrulayıcı ihlali: {viol}\n")
    def sel(exp, m): return sorted([r for r in rows if r["exp"] == exp and r["method"] == m], key=lambda r: r["seed"])
    for exp in ("S1", "S2"):
        out.append(f"## {exp}\n| yöntem | J ort | ±std | mesafe | enerji | servis dışı | rota | süre (s) |\n|---|---|---|---|---|---|---|---|")
        for m in ["EDF", "CW", "Sablon-MILP", "Regret-3", "ALNS-SP"]:
            R = sel(exp, m)
            out.append(f"| {m} | {np.mean([r['J'] for r in R]):.0f} | {np.std([r['J'] for r in R], ddof=1):.0f} | {np.mean([r['dist'] for r in R]):.0f} | "
                       f"{np.mean([r['energy'] for r in R]):.0f} | {np.mean([r['unserved'] for r in R]):.2f} | {np.mean([r['routes'] for r in R]):.2f} | {np.mean([r['time'] for r in R]):.3f} |")
        A = np.array([r["J"] for r in sel(exp, "ALNS-SP")]); C = np.array([r["J"] for r in sel(exp, "CW")])
        imp = 100 * (C - A) / C
        w = wilcoxon(C, A)
        out.append(f"\nALNS-SP vs CW: ort. iyileşme %{imp.mean():.1f} (±{imp.std(ddof=1):.1f}); "
                   f"daha iyi {int((A < C - 1e-6).sum())}/{len(A)}, eşit {int((abs(A - C) <= 1e-6).sum())}, kötü {int((A > C + 1e-6).sum())}; Wilcoxon p={w.pvalue:.2e}\n")
    out.append("## Filo büyüklüğü (K=30): tüm görevleri servis eden örnek oranı (%) ve ort. servis dışı görev\n| U | yöntem | tam kapsam % | ort. servis dışı | ort. J |\n|---|---|---|---|---|")
    for U in (1, 2, 3, 8):
        for m in ["EDF", "CW", "Regret-3", "ALNS-SP"]:
            R = sel(f"filo{U}", m)
            out.append(f"| {U} | {m} | {100*np.mean([r['unserved']==0 for r in R]):.1f} | {np.mean([r['unserved'] for r in R]):.2f} | {np.mean([r['J'] for r in R]):.0f} |")
    out.append("\n## Ölçeklenebilirlik (ALNS-SP, 1500 yineleme, U=8)\n| K | ALNS-SP süre (s) | CW'ye göre iyileşme % |\n|---|---|---|")
    xs, ys = [], []
    for K in (15, 30, 45, 60, 75):
        A = sel(f"olcek{K}", "ALNS-SP"); C = sel(f"olcek{K}", "CW")
        t = np.mean([r["time"] for r in A]); xs.append(K); ys.append(t)
        out.append(f"| {K} | {t:.2f} | {100*np.mean([(c['J']-a['J'])/c['J'] for a,c in zip(A,C)]):.1f} |")
    slope = np.polyfit(np.log(xs), np.log(ys), 1)[0]
    out.append(f"\nlog–log eğim ≈ {slope:.2f}\n")
    out.append("## Kesin çözüme sapma (U=3)\n| K | yöntem | ort. sapma % | maks. sapma % | optimal bulunan |\n|---|---|---|---|---|")
    for K in (8, 10):
        X = {r["seed"]: r["J"] for r in rows if r["exp"] == "exact" and r["method"] == "Kesin" and r["K"] == K}
        for m in ["CW", "Regret-3", "ALNS-SP"]:
            R = [r for r in rows if r["exp"] == "exact" and r["method"] == m and r["K"] == K]
            dev = np.array([100 * (r["J"] - X[r["seed"]]) / X[r["seed"]] for r in R])
            out.append(f"| {K} | {m} | {dev.mean():.2f} | {dev.max():.2f} | {int((dev < 1e-6).sum())}/{len(dev)} |")
        tx = np.mean([r["time"] for r in rows if r["exp"] == "exact" and r["method"] == "Kesin" and r["K"] == K])
        out.append(f"| {K} | (Kesin DP süresi, s) | {tx:.2f} | | |")
    out.append("\n## Ablasyon (K=30, U=8)\n| yapılandırma | ort. J | CW'ye göre iyileşme % | süre (s) |\n|---|---|---|---|")
    base = {r["seed"]: r["J"] for r in rows if r["exp"] == "abl" and r["method"] == "CW"}
    names = sorted({r["method"] for r in rows if r["exp"] == "abl" and r["method"] != "CW"})
    for m in names:
        R = [r for r in rows if r["exp"] == "abl" and r["method"] == m]
        imp = np.mean([100 * (base[r["seed"]] - r["J"]) / base[r["seed"]] for r in R])
        out.append(f"| {m} | {np.mean([r['J'] for r in R]):.0f} | {imp:.2f} | {np.mean([r['time'] for r in R]):.2f} |")
    R = [r for r in rows if r["exp"] == "abl" and r["method"] == "ALNS-SP"]
    out.append(f"\nSP adımı kaç çalıştırmada çözümü iyileştirdi: {sum(r.get('sp_improved',0) for r in R)}/{len(R)}")
    a = {r['seed']: r['J'] for r in rows if r['exp']=='abl' and r['method']=='ALNS-SP'}
    b = {r['seed']: r['J'] for r in rows if r['exp']=='abl' and r['method']=='ALNS-it1500'}
    out.append(f"ALNS-SP ile SP'siz ALNS (aynı tohum, 1500 yineleme) ort. J farkı: {np.mean([b[s]-a[s] for s in a]):.2f}")
    open("results/sched_summary.md", "w").write("\n".join(out))
    print("\n".join(out))


if __name__ == "__main__":
    main()
