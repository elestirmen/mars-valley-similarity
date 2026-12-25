"""Krater maskesi, Değişiklik 3 (tarama_tanimi.md): duvar halkasının genişliği 200 km çaplı kraterdekiyle sınırlıdır.
Pilotun donmuş dosyaları (olcum.py, kosum.py) değişmez; tarama ve ince ölçüm bu modülü kullanır."""
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import kosum as K
import kraterler
import olcum as o
import veri as v

SINIR = 200_000.0       # m; bu çaptan büyüklerde halka genişliği sabit


def halka(D):
    """Duvar halkasının iç ve dış yarıçapı (m)."""
    R, S = D / 2, min(D, SINIR) / 2
    return (0.6 * R, 1.15 * R) if D <= SINIR else (R - 0.4 * S, R + 0.15 * S)


def krater_maskesi(kr, n, px):
    """200 km ve altında olcum.krater_maskesi ile aynı sonuç; her krater yalnız kendi kutusunda işlenir."""
    m = np.zeros((n, n), bool)
    c = (np.arange(n) + 0.5) * px - n * px / 2
    for x, y, D in kr:
        R = D / 2
        u = 1.3 * R + px
        i0, i1 = np.searchsorted(c, [-y - u, -y + u])
        j0, j1 = np.searchsorted(c, [x - u, x + u])
        if i0 >= i1 or j0 >= j1:
            continue
        r = np.hypot(c[None, j0:j1] - x, -c[i0:i1, None] - y)
        ic, dis = halka(D)
        m[i0:i1, j0:j1] |= (r <= 1.3 * R) if D < 8000 else ((r >= ic) & (r <= dis))
    return m


def halkaya_degiyor(lat, lon, pay_m):
    """Yer, 200 km'den büyük bir kraterin eski duvar halkasına pay_m kadar yakın mı?"""
    if kraterler._K is None:
        kraterler.yakin(0.0, 0.0, 1.0)
    k = kraterler._K[kraterler._K[:, 2] * 1000 > SINIR]
    a, b = np.radians(lat), np.radians(k[:, 0])
    uz = v.R_MARS * np.arccos(np.clip(np.sin(a) * np.sin(b) + np.cos(a) * np.cos(b) * np.cos(np.radians(k[:, 1] - lon)), -1, 1))
    R = k[:, 2] * 500
    return bool(((uz > 0.6 * R - pay_m) & (uz < 1.15 * R + pay_m)).any())


def mars_maskeleri(lat, lon, w):
    kotu30, kotu, _ = K.mars_maskeleri(lat, lon, w)
    return kotu30, kotu, krater_maskesi(kraterler.yakin(lat, lon, 300 * o.PX), 300, o.PX)


def mars(lat, lon):
    """kosum.mars; yalnız büyük halkalara yakın yerlerde yeni maskeyle ve ayrı önbellek adıyla."""
    if not halkaya_degiyor(lat, lon, 15000):
        return K.mars(lat, lon)

    def f():
        w = v.mars_penceresi(lat, lon)
        kotu30, kotu, kr = mars_maskeleri(lat, lon, w)
        C, ic = K.CEKIRDEK_PX, slice(K._K // 2, 300 - K._K // 2)
        s = {"dolgu_orani": float(kotu30[C, C].mean()), "krater_orani": float(kr[ic, ic].mean()), "belirsiz_orani": float(np.isin(w["bsinif"][C, C], [2, 3, 4, 5, 6]).mean())}
        if s["dolgu_orani"] > 0.10:
            return {**s, **{k: float("nan") for k in o.OLCUTLER}}
        return {**s, **o.olc(o.hazirla(w["z"]), haric=kotu | kr)}
    return K._onbellekli(f"m4_{lat:.5f}_{lon:.5f}", f)


def _is(a):
    return mars(*a)


def olc_hepsi(noktalar, surec=3):
    with ProcessPoolExecutor(surec) as h:
        return list(h.map(_is, noktalar, chunksize=4))
