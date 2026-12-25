"""Benzerlik puanı. Tanımın açıklaması: puan_tanimi.md. Sürüm 3: sürüm 2'nin dokuz ölçüsüne vadi ağı eklendi."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

KOK = Path(__file__).resolve().parent.parent
PARAM = KOK / "cikti" / "puan_parametreleri.json"

AG_AGIRLIK = 0.40        # vadi ağının payı; sürüm 2'nin ağırlıkları kalan paya oranla küçültülür
# ölçüt: (sürüm 2 ağırlığı, dönüşüm)
_SURUM2 = {
    "egim_p50": (0.08, "log"),
    "egim_p90": (0.08, "log"),
    "yerel_fark": (0.14, "log1"),
    "vadi_derinlik": (0.14, "log2"),
    "vadi_aralik": (0.08, "log"),
    "vadi_yogunluk": (0.08, "kok"),
    "plato_orani": (0.10, "duz"),
    "duzluk_konumu": (0.15, "duz"),
    "yardang": (0.15, "duz"),
}
AGIRLIK = {**{k: (a * (1 - AG_AGIRLIK), t) for k, (a, t) in _SURUM2.items()}, "vadi_agi": (AG_AGIRLIK, "log1")}
TEK_YON = {"vadi_agi"}    # yalnız Göreme'den az olması uzaklık sayılır; daha uzun bir vadi ağı ceza almaz
KIRPMA = 3.0
EN_AZ_OLCEK = {"yardang": 0.15}     # rastgele yerlerin çoğunda sıfıra yakın; dar ölçek düz kanyonları da yardang kadar cezalandırıyordu
DONUSUM = {"log": lambda v: np.log(np.maximum(v, 1e-3)), "log1": lambda v: np.log(v + 1.0), "log2": lambda v: np.log(v + 2.0),
           "kok": np.sqrt, "duz": lambda v: v}


def donustur(olcumler: list[dict]) -> np.ndarray:
    return np.array([[float(DONUSUM[t](np.float64(m[k]))) for k, (_, t) in AGIRLIK.items()] for m in olcumler])


def kur(basvuru: list[dict], dunya_zemin: list[dict]) -> dict:
    """Başvuru: Göreme pencerelerinin medyanı. Ölçek: rastgele Dünya karalarının dağılım genişliği."""
    b = np.median(donustur(basvuru), 0)
    z = donustur(dunya_zemin)
    q = np.percentile(z, [25, 75], axis=0)
    s = np.maximum((q[1] - q[0]) / 1.349, 0.5 * z.std(0))
    s = np.maximum(s, [EN_AZ_OLCEK.get(k, 0.0) for k in AGIRLIK])
    p = {"olcut": list(AGIRLIK), "agirlik": [a for a, _ in AGIRLIK.values()], "basvuru": b.tolist(), "olcek": s.tolist()}
    PARAM.write_text(json.dumps(p, ensure_ascii=False, indent=1), encoding="utf8")
    return p


def puanla(olcumler: list[dict], p: dict | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Puan = 100 exp(-D), D = sqrt(toplam agirlik * d^2). Ayrıca ölçüt başına d (işaretli) döner."""
    p = p or json.loads(PARAM.read_text(encoding="utf8"))
    d = np.clip((donustur(olcumler) - np.array(p["basvuru"])) / np.array(p["olcek"]), -KIRPMA, KIRPMA)
    tek = [i for i, k in enumerate(AGIRLIK) if k in TEK_YON]
    d[:, tek] = np.minimum(d[:, tek], 0)
    return 100 * np.exp(-np.sqrt((np.array(p["agirlik"]) * d ** 2).sum(1))), d


def yuzdelik(puan: float, zemin: np.ndarray) -> float:
    """Zemindeki yerlerin yüzde kaçından daha benzer."""
    return float(100 * (np.asarray(zemin) < puan).mean())
