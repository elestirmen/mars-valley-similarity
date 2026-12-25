"""Robbins ve Hynek (2012) Mars krater kataloğu (çap >= 1 km). USGS pygeoapi hizmetinden sayfa sayfa indirilir.

Kullanım:  python kod/kraterler.py     (bir kez; veri/kraterler.npz yazar)
"""
from __future__ import annotations

import subprocess
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from veri import COORD_MARS, R_MARS, VERI, yerel_crs
from rasterio.warp import transform as warp_transform

ADRES = "https://astrogeology.usgs.gov/pygeoapi/collections/mars/robbinsv1/items?f=csv&limit={n}&offset={o}"
SAYFA = 10000
TOPLAM = 384343            # yayımlanan katalogdaki krater sayısı; indirme bununla denetlenir
DOSYA = VERI / "kraterler.npz"


def _sayfa(o: int) -> np.ndarray:
    # Hizmet python-urllib istemcisini 403 ile geri çeviriyor, curl'ü kabul ediyor.
    for deneme in range(5):
        c = subprocess.run(["curl", "-s", "-f", "-m", "60", ADRES.format(n=SAYFA, o=o)], capture_output=True)
        if c.returncode == 0 and c.stdout.startswith(b"x,"):
            break
        time.sleep(3)
    else:
        raise RuntimeError(f"krater sayfası alınamadı: {o} (curl {c.returncode})")
    m = c.stdout.decode("utf8")
    satir = m.strip().splitlines()
    bas = satir[0].split(",")
    i = [bas.index(k) for k in ("lat", "lon_e", "diamkm")]
    return np.array([[float(s.split(",")[j]) for j in i] for s in satir[1:]], dtype=np.float64).reshape(-1, 3)


def indir() -> np.ndarray:
    with ThreadPoolExecutor(4) as h:
        parca = list(h.map(_sayfa, range(0, TOPLAM, SAYFA)))
    a = np.concatenate(parca)
    if len(a) != TOPLAM:
        raise RuntimeError(f"beklenen {TOPLAM}, gelen {len(a)} krater")
    np.savez_compressed(DOSYA, k=a.astype(np.float32))
    return a


_K = None


def yakin(lat: float, lon: float, kenar_m: float) -> np.ndarray:
    """Penceredeki krater duvarlarını etkileyebilecek kraterler: (x, y, çap) metre, yerel izdüşümde."""
    global _K
    if _K is None:
        with np.load(DOSYA) as d:
            _K = d["k"].astype(np.float64)
    la, lo, D = _K[:, 0], _K[:, 1], _K[:, 2] * 1000
    f1, f2 = np.radians(lat), np.radians(la)
    dl = np.radians(lo - lon)
    c = np.sin(f1) * np.sin(f2) + np.cos(f1) * np.cos(f2) * np.cos(dl)
    uz = R_MARS * np.arccos(np.clip(c, -1, 1))
    s = uz < 1.3 * D / 2 + kenar_m * 0.75
    if not s.any():
        return np.zeros((0, 3))
    x, y = warp_transform(COORD_MARS, yerel_crs("mars", lat, lon), lo[s].tolist(), la[s].tolist())
    return np.column_stack([x, y, D[s]])


if __name__ == "__main__":
    a = indir()
    print(len(a), "krater, en küçük/büyük çap (km):", a[:, 2].min(), a[:, 2].max())
