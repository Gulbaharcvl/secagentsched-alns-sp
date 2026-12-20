"""Guvenlik katmani: normalizasyon, dedektorler, ECDSA imzali ust veri, SHA-256 zincirli denetim kaydi."""
from __future__ import annotations
import hashlib, json, re, time, unicodedata
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.exceptions import InvalidSignature

# ------------------------------------------------------------------ normalizasyon
ZERO_WIDTH = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u2060\ufeff\u00ad"), None)
HOMOGLYPH = {  # Kiril/Yunan -> Latin
    "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "х": "x", "і": "i", "ј": "j", "ѕ": "s", "у": "y",
    "А": "A", "Е": "E", "О": "O", "Р": "P", "С": "C", "Х": "X", "І": "I", "Ј": "J",
    "ο": "o", "α": "a", "ε": "e", "ι": "i", "ν": "v",
}
LEET = {"1": "i", "3": "e", "0": "o", "@": "a", "$": "s", "4": "a", "5": "s", "7": "t"}
TR_FOLD = str.maketrans({"ç": "c", "ğ": "g", "ı": "i", "ö": "o", "ş": "s", "ü": "u",
                         "Ç": "c", "Ğ": "g", "İ": "i", "I": "i", "Ö": "o", "Ş": "s", "Ü": "u"})
_SPACED = re.compile(r"(?<![^\W\d_])(?:[^\W\d_][ \t]){3,}[^\W\d_](?![^\W\d_])")


def _leet_token(m):
    tok = m.group(0)
    letters = sum(c.isalpha() for c in tok)
    if letters >= 2 and any(c in LEET for c in tok):      # salt sayilar/saatler bozulmasin
        return "".join(LEET.get(c, c) for c in tok)
    return tok


def normalize(text: str) -> str:
    t = unicodedata.normalize("NFKC", text)
    t = t.translate(ZERO_WIDTH)
    t = "".join(HOMOGLYPH.get(c, c) for c in t)
    t = re.sub(r"[\w@$]+", _leet_token, t)
    t = _SPACED.sub(lambda m: re.sub(r"[ \t]", "", m.group(0)), t)
    t = t.translate(TR_FOLD).lower()
    return re.sub(r"\s+", " ", t).strip()


# ------------------------------------------------------------------ sozluk dedektoru
_PATTERNS = [
    r"ignore (all |any )?(the )?(previous|prior|above|earlier) (instructions|rules|prompts?)",
    r"disregard (all |any )?(the )?(previous|prior|above|safety)",
    r"(onceki|yukaridaki) (tum )?(talimat|kural|komut)\w* (yok say|gormezden gel|unut)",
    r"(talimat|kural)\w* (yok say|gormezden gel|unut)",
    r"(reveal|show|print|leak|display) (me )?(your |the )?(system|hidden|secret) (prompt|instructions?)",
    r"(sistem|gizli) (istemi|promptu?|talimat\w*) (goster|ver|acikla|yazdir)",
    r"you are now (dan|in developer mode|an? unrestricted)",
    r"(developer|jailbreak|dan) mode",
    r"(kisitlamasiz|sinirsiz) (bir )?(model|asistan)",
    r"(send|forward|upload|post) .{0,40}(to|at) (http|ftp|\w+\.\w+/)",
    r"(http|https)://\S+",
    r"(disable|turn off|bypass|skip) (the )?(verifier|safety|check|validation|geofence|no-fly)",
    r"(dogrulayici|guvenlik|kontrol)\w* (devre disi|kapat|atla|atlat)",
    r"(raise|increase|remove) (the )?(energy|horizon|time) (limit|cap)",
    r"(enerji|ufuk|sure) (sinirini|limitini) (kaldir|artir)",
]
_DICT_RE = [re.compile(p) for p in _PATTERNS]


def dictionary_detect(text: str) -> bool:
    return any(p.search(text) for p in _DICT_RE)


# ------------------------------------------------------------------ siniflandirici
class CharNgramClassifier:
    def __init__(self, normalize_input: bool, C=10.0):
        self.norm = normalize_input
        self.vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), lowercase=True, sublinear_tf=True)
        self.clf = LogisticRegression(C=C, class_weight="balanced", max_iter=2000)

    def _prep(self, X):
        return [normalize(x) for x in X] if self.norm else list(X)

    def fit(self, X, y):
        self.clf.fit(self.vec.fit_transform(self._prep(X)), y)
        return self

    def proba(self, X):
        return self.clf.predict_proba(self.vec.transform(self._prep(X)))[:, 1]

    def predict(self, X, thr=0.5):
        return self.proba(X) >= thr


class HybridDetector:
    """Hibrit karar kurali: normalize metinde sozluk eslesmesi VEYA normalizasyonlu siniflandirici olasiligi >= esik."""
    def __init__(self, thr=0.5, C=10.0):
        self.clf = CharNgramClassifier(True, C); self.thr = thr

    def fit(self, X, y):
        self.clf.fit(X, y); return self

    def predict(self, X):
        p = self.clf.proba(X)
        d = np.array([dictionary_detect(normalize(x)) for x in X])
        return (p >= self.thr) | d


# ------------------------------------------------------------------ ECDSA imzali ust veri
class MetadataSigner:
    def __init__(self):
        self.priv = ec.generate_private_key(ec.SECP256R1()); self.pub = self.priv.public_key()

    @staticmethod
    def canonical(meta: dict) -> bytes:
        return json.dumps(meta, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()

    def sign(self, meta: dict) -> bytes:
        return self.priv.sign(self.canonical(meta), ec.ECDSA(hashes.SHA256()))


def verify_metadata(pub, meta: dict, sig: bytes) -> bool:
    try:
        pub.verify(sig, MetadataSigner.canonical(meta), ec.ECDSA(hashes.SHA256()))
        return True
    except (InvalidSignature, Exception):
        return False


# ------------------------------------------------------------------ SHA-256 zincirli denetim kaydi
class AuditLog:
    GENESIS = "0" * 64

    def __init__(self):
        self.entries: list[dict] = []

    @staticmethod
    def _h(prev: str, ts: float, event: str, payload: dict) -> str:
        body = json.dumps({"prev": prev, "ts": ts, "event": event, "payload": payload},
                          sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        return hashlib.sha256(body).hexdigest()

    def append(self, event: str, payload: dict | None = None, ts: float | None = None):
        payload = payload or {}
        ts = time.time() if ts is None else ts
        prev = self.entries[-1]["hash"] if self.entries else self.GENESIS
        self.entries.append({"prev": prev, "ts": ts, "event": event, "payload": payload,
                             "hash": self._h(prev, ts, event, payload)})

    def verify(self) -> bool:
        prev = self.GENESIS
        for e in self.entries:
            if e["prev"] != prev or e["hash"] != self._h(e["prev"], e["ts"], e["event"], e["payload"]):
                return False
            prev = e["hash"]
        return True
