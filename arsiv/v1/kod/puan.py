"""Benzerlik puanı. Tanımın açıklaması: puan_tanimi.md. Mars sonuçları görülmeden yazıldı ve donduruldu."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

KOK = Path(__file__).resolve().parent.parent
PARAM = KOK / "cikti" / "puan_parametreleri.json"

# ölçüt: (ağırlık, dönüşüm)
AGIRLIK = {
    "egim_p50": (0.10, "log"),
    "egim_p90": (0.10, "log"),
    "yerel_fark": (0.15, "log1"),
    "vadi_derinlik": (0.15, "log2"),
    "vadi_aralik": (0.10, "log"),
    "vadi_yogunluk": (0.10, "kok"),
    "plato_orani": (0.15, "duz"),
    "yon_duzeni": (0.10, "duz"),
    "dallanma": (0.05, "duz"),
}
KIRPMA = 3.0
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
    p = {"olcut": list(AGIRLIK), "agirlik": [a for a, _ in AGIRLIK.values()], "basvuru": b.tolist(), "olcek": s.tolist()}
    PARAM.write_text(json.dumps(p, ensure_ascii=False, indent=1), encoding="utf8")
    return p


def puanla(olcumler: list[dict], p: dict | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Puan = 100 exp(-D), D = sqrt(toplam agirlik * d^2). Ayrıca ölçüt başına d (işaretli) döner."""
    p = p or json.loads(PARAM.read_text(encoding="utf8"))
    d = np.clip((donustur(olcumler) - np.array(p["basvuru"])) / np.array(p["olcek"]), -KIRPMA, KIRPMA)
    return 100 * np.exp(-np.sqrt((np.array(p["agirlik"]) * d ** 2).sum(1))), d


def yuzdelik(puan: float, zemin: np.ndarray) -> float:
    """Zemindeki yerlerin yüzde kaçından daha benzer."""
    return float(100 * (np.asarray(zemin) < puan).mean())
