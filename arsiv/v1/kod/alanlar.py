"""Alan listeleri. Koordinatlar puanlar görülmeden yazıldı."""
from __future__ import annotations

import math

import numpy as np

TOHUM = 20261223
KAYMA_KM = 3.0            # başvuru ve sınama alanlarında ek pencerelerin kayması

GOREME = ("Göreme çevresi", 38.650, 34.850)

DUNYA_SINAMA = [
    # ad, enlem, boylam, beklenti
    ("Ihlara", 38.265, 34.295, "yüksek"),
    ("Soğanlı", 38.345, 34.970, "yüksek"),
    ("Konya Ovası", 37.800, 32.900, "düşük"),
    ("Büyük Kanyon", 36.100, -112.100, "düşük"),
    ("Erciyes yamacı", 38.500, 35.400, "düşük"),
    ("Bandelier", 35.800, -106.290, "ara"),
    ("Lut yardangları", 30.650, 58.150, "ek sınama: düşük"),
]


def bes_pencere(lat: float, lon: float, r_km: float = 6371.0) -> list[tuple[float, float]]:
    """Merkez ve dört yöne KAYMA_KM kaydırılmış pencereler."""
    d = math.degrees(KAYMA_KM / r_km)
    e = d / math.cos(math.radians(lat))
    return [(lat, lon), (lat + d, lon), (lat - d, lon), (lat, lon + e), (lat, lon - e)]


def rastgele_noktalar(n: int, tohum: int, enlem: float = 60.0) -> np.ndarray:
    """±enlem kuşağında alan bakımından düzgün dağılmış noktalar (enlem, boylam)."""
    r = np.random.default_rng(tohum)
    s = math.sin(math.radians(enlem))
    la = np.degrees(np.arcsin(r.uniform(-s, s, n)))
    lo = r.uniform(-180, 180, n)
    return np.column_stack([la, lo])
