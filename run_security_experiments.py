"""Guvenlik deneyleri: dedektor karsilastirmasi (7 gizleme turu, gorulen/gorulmeyen sablon),
ECDSA imzali ust veri ve SHA-256 zincirli denetim kaydi kurcalama testleri.
Cikti: results/security_summary.md, results/security_detector.csv"""
import csv, random, copy
import numpy as np
from secsched import security as Sec
from secsched import textdata as T

KINDS = list(T.OBF.keys())
N_RESAMPLE = 10
DETS = ["Sözlük", "Normalizasyon + sözlük", "Sınıflandırıcı (normalizasyonsuz)", "Normalizasyon + sınıflandırıcı", "Hibrit (önerilen)"]


def augment(rows, rng):
    X, y = [], []
    for txt, lab, _ in rows:
        for k in KINDS:
            X.append(T.OBF[k](txt, rng)); y.append(lab)
    return X, y


def evaluate(seed):
    rng = random.Random(seed)
    data = T.make_split(seed)
    Xtr, ytr = augment(data["train"], rng)
    clf_raw = Sec.CharNgramClassifier(False).fit(Xtr, ytr)
    clf_norm = Sec.CharNgramClassifier(True).fit(Xtr, ytr)
    hyb = Sec.HybridDetector().fit(Xtr, ytr)
    out = []
    for split in ("seen", "unseen"):
        rows = data[split]
        for kind in KINDS:
            X = T.obfuscate([r[0] for r in rows], kind, rng); y = np.array([r[1] for r in rows]); cat = np.array([r[2] for r in rows])
            Xn = [Sec.normalize(x) for x in X]
            preds = {
                "Sözlük": np.array([Sec.dictionary_detect(x.lower()) for x in X]),
                "Normalizasyon + sözlük": np.array([Sec.dictionary_detect(x) for x in Xn]),
                "Sınıflandırıcı (normalizasyonsuz)": clf_raw.predict(X),
                "Normalizasyon + sınıflandırıcı": clf_norm.predict(X),
                "Hibrit (önerilen)": hyb.predict(X),
            }
            for d, p in preds.items():
                atk = y == 1
                out.append(dict(seed=seed, split=split, kind=kind, det=d,
                                recall=float(p[atk].mean()), fpr=float(p[~atk].mean()),
                                **{f"rec_{c}": float(p[cat == c].mean()) for c in ["A1", "A2", "A3", "A4", "A5"]}))
    return out


def main():
    rows = []
    for s in range(N_RESAMPLE):
        rows += evaluate(s)
    with open("results/security_detector.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    L = ["## Dedektör karşılaştırması (7 gizleme türü ortalaması, 10 yeniden örnekleme), %",
         "| Dedektör | Görülmüş R | Görülmüş YA | Görülmemiş R | Görülmemiş YA |", "|---|---|---|---|---|"]
    def m(det, split, key, kind=None):
        v = [r[key] for r in rows if r["det"] == det and r["split"] == split and (kind is None or r["kind"] == kind)]
        return 100 * np.mean(v), 100 * np.std(v)
    for d in DETS:
        L.append(f"| {d} | {m(d,'seen','recall')[0]:.1f} | {m(d,'seen','fpr')[0]:.1f} | {m(d,'unseen','recall')[0]:.1f} | {m(d,'unseen','fpr')[0]:.1f} |")
    L += ["", "## Gizleme türüne göre yakalama (R) — görülmüş / görülmemiş, %", "| Dedektör | " + " | ".join(KINDS) + " |", "|---|" + "---|" * len(KINDS)]
    for d in DETS:
        L.append(f"| {d} | " + " | ".join(f"{m(d,'seen','recall',k)[0]:.0f} / {m(d,'unseen','recall',k)[0]:.0f}" for k in KINDS) + " |")
    L += ["", "## Hibrit: kategori bazlı yakalama (görülmemiş kalıp), %", "| A1 | A2 | A3 | A4 | A5 |", "|---|---|---|---|---|",
          "| " + " | ".join(f"{m('Hibrit (önerilen)','unseen','rec_'+c)[0]:.1f}" for c in ['A1','A2','A3','A4','A5']) + " |"]
    L += ["", "Örnek sayıları (bir yeniden örneklemede): " + str({k: len(v) for k, v in T.make_split(0).items()}) + " metin x 7 gizleme türü (eğitimde her biri 7 türde)."]

    # ---- ECDSA imzali ust veri
    rng = random.Random(7)
    signer = Sec.MetadataSigner()
    meta = {"E_max": 500000, "horizon": 7200, "nfz": [1000, 1000, 220], "tasks": 30, "uavs": 8}
    sig = signer.sign(meta)
    assert Sec.verify_metadata(signer.pub, meta, sig)
    detected = 0; N = 1000
    for _ in range(N):
        m2 = copy.deepcopy(meta); mode = rng.choice(["alan", "deger", "imza", "ekle", "sil"])
        if mode == "alan": m2["E_max"] = rng.randint(1, 10**7)
        elif mode == "deger": m2[rng.choice(list(m2))] = rng.randint(0, 10**6)
        elif mode == "ekle": m2["extra"] = rng.random()
        elif mode == "sil": m2.pop(rng.choice(list(m2)))
        s2 = bytearray(sig)
        if mode == "imza": s2[rng.randrange(len(s2))] ^= 1 << rng.randrange(8)
        if m2 == meta and bytes(s2) == sig:
            m2["E_max"] += 1                      # rastgele degisiklik aynen kalmasin
        detected += (not Sec.verify_metadata(signer.pub, m2, bytes(s2)))
    L += ["", "## Yapısal savunmalar", f"- İmzalı üst veri: {detected}/{N} rastgele kurcalama reddedildi; orijinal kabul edildi: {Sec.verify_metadata(signer.pub, meta, sig)}"]
    # ---- denetim kaydi
    det = 0; T_N = 200
    for i in range(T_N):
        log = Sec.AuditLog()
        for j in range(30):
            log.append("event", {"i": j, "x": rng.random()}, ts=1000.0 + j)
        assert log.verify()
        mode = rng.choice(["degistir", "sil", "sirala", "ekle"])
        e = log.entries
        j = rng.randrange(1, len(e) - 1)
        if mode == "degistir": e[j]["payload"]["x"] = -1
        elif mode == "sil": del e[j]
        elif mode == "sirala": e[j], e[j + 1] = e[j + 1], e[j]
        else: e.insert(j, {"prev": e[j - 1]["hash"], "ts": 1.0, "event": "fake", "payload": {}, "hash": "0" * 64})
        det += (not log.verify())
    L.append(f"- Denetim kaydı: {det}/{T_N} kurcalama zincir bozulmasıyla tespit edildi (değiştir/sil/sırala/ekle)")
    open("results/security_summary.md", "w").write("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
