"""Alemanno ve Orofino'nun elle çizdiği küresel Mars vadi haritası (Zenodo 1051038, CC BY-SA 4.0; Alemanno ve ark. 2018).
Puandan bağımsız dayanak: bir pencerede haritalanmış vadi var mı, kaç km?
"""
from __future__ import annotations

import functools
import math

import numpy as np

from veri import VERI

KM_DERECE = 59.2747
KLASOR = VERI / "alemanno2018"
TUR = {"Single Valley", "Valley Network", "Long Valley"}     # taşkın kanalları (outflow) alınmaz


@functools.lru_cache(1)
def parcalar():
    """Ardışık nokta çiftleri: boylam, enlem (başlangıç ve bitiş), uzunluk km."""
    yol = KLASOR / "parcalar.npz"
    if not yol.exists():
        import shapefile
        r = shapefile.Reader(str(KLASOR / "vadiler.shp"))
        a = []
        for s, k in zip(r.shapes(), r.records()):
            if k[0] not in TUR:
                continue
            p = np.array(s.points) / (KM_DERECE * 1000)
            u = list(s.parts) + [len(p)]
            for i, j in zip(u[:-1], u[1:]):
                a.append(np.hstack([p[i:j - 1], p[i + 1:j]]))
        a = np.vstack(a).astype(np.float64)
        dx = (a[:, 2] - a[:, 0]) * np.cos(np.radians((a[:, 1] + a[:, 3]) / 2)) * KM_DERECE
        dy = (a[:, 3] - a[:, 1]) * KM_DERECE
        np.savez_compressed(yol, p=a, km=np.hypot(dx, dy))
    d = np.load(yol)
    return d["p"], d["km"]


def yerel(lat, lon, yari_km):
    """Penceredeki vadi parçaları (merkeze göre km, doğu ve kuzey) ve uzunlukları."""
    p, km = parcalar()
    y = ((p[:, 1] + p[:, 3]) / 2 - lat) * KM_DERECE
    x = (((p[:, 0] + p[:, 2]) / 2 - lon + 180) % 360 - 180) * KM_DERECE * math.cos(math.radians(lat))
    s = (np.abs(x) <= yari_km) & (np.abs(y) <= yari_km)
    return np.c_[x[s], y[s]], km[s]


def vadi_km(lat, lon, kenar_km=8.4) -> float:
    return float(yerel(lat, lon, kenar_km / 2)[1].sum())
