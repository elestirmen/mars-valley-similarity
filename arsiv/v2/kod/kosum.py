"""Pencereleri ölçen ortak işleyici. Sonuçlar ölçüm kodunun özetiyle birlikte önbelleğe yazılır."""
from __future__ import annotations

import hashlib
import json
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np

import kraterler
import olcum as o
import veri as v

OZET = hashlib.sha1(Path(o.__file__).read_bytes().replace(b"\r\n", b"\n") + Path(kraterler.__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:10]
_K = int(round((18000 - o.CEKIRDEK) / 2 / 30))
CEKIRDEK_PX = slice(_K, 600 - _K)    # 30 m ızgarada çekirdek


def _onbellekli(ad, f):
    yol = v.VERI / "olcum" / OZET / f"{ad}.json"
    if yol.exists():
        return json.loads(yol.read_text(encoding="utf8"))
    s = {k: (float(x) if isinstance(x, (float, np.floating)) else x) for k, x in f().items()}
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(json.dumps(s, ensure_ascii=False), encoding="utf8")
    return s


def dunya(lat, lon, bulanik=True) -> dict:
    def f():
        z = v.dunya_penceresi(lat, lon)["z"]
        c = z[CEKIRDEK_PX, CEKIRDEK_PX]
        # GLO-30'da su yüzeyleri tam düz
        su = (np.abs(np.diff(c, axis=0))[:, :-1] == 0) & (np.abs(np.diff(c, axis=1))[:-1] == 0)
        s = {"su_orani": float(su.mean()), "bos_orani": float(np.isnan(c).mean())}
        if s["bos_orani"] > 0.02:
            return {**s, **{k: float("nan") for k in o.OLCUTLER}}
        return {**s, **o.olc(o.hazirla(o.mesa_gibi(z) if bulanik else z))}
    return _onbellekli(f"d_{lat:.5f}_{lon:.5f}_{int(bulanik)}", f)


def _indir60(m30, kural):
    return m30[:600, :600].reshape(300, 2, 300, 2).max(axis=(1, 3)) if kural == "biri" else m30[::2, ::2]


def mars_maskeleri(lat, lon, w):
    """60 m ızgarada: dolgu/bozuk pikseller, krater pikselleri."""
    kotu = (w["maske"] != 0) | ((w["bayrak"] & 6) != 0) | ~np.isfinite(w["z"])
    n = 300
    return kotu, _indir60(kotu, "biri"), o.krater_maskesi(kraterler.yakin(lat, lon, n * o.PX), n, o.PX)


def mars(lat, lon) -> dict:
    def f():
        w = v.mars_penceresi(lat, lon)
        kotu30, kotu, kr = mars_maskeleri(lat, lon, w)
        ic = slice(_K // 2, 300 - _K // 2)
        s = {"dolgu_orani": float(kotu30[CEKIRDEK_PX, CEKIRDEK_PX].mean()), "krater_orani": float(kr[ic, ic].mean()),
             "belirsiz_orani": float(np.isin(w["bsinif"][CEKIRDEK_PX, CEKIRDEK_PX], [2, 3, 4, 5, 6]).mean())}
        if s["dolgu_orani"] > 0.10:
            return {**s, **{k: float("nan") for k in o.OLCUTLER}}
        return {**s, **o.olc(o.hazirla(w["z"]), haric=kotu | kr)}
    return _onbellekli(f"m_{lat:.5f}_{lon:.5f}", f)


def _is(a):
    g, la, lo, *k = a
    return dunya(la, lo, *k) if g == "dunya" else mars(la, lo)


def indir(isler, iplik=10):
    """Önce yalnız ağ işi: pencereler önbelleğe alınır."""
    def f(a):
        try:
            (v.dunya_penceresi if a[0] == "dunya" else v.mars_penceresi)(a[1], a[2])
            return None
        except Exception as e:
            return f"{a}: {e!r}"[:200]
    with ThreadPoolExecutor(iplik) as h:
        h_ = [e for e in h.map(f, isler) if e]
    if h_:
        print(len(h_), "pencere okunamadı:", h_[:3], file=sys.stderr)


def olc_hepsi(isler, surec=3):
    with ProcessPoolExecutor(surec) as h:
        return list(h.map(_is, isler, chunksize=4))
