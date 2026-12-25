"""Ay adımı 1: Kaguya stereo modellerinin gerçek ayrıntı düzeyi (LROC NAC stereo modellerine göre). Puan hesabı içermez.
Çıktı: cikti/ay/ayrinti.csv, cikti/ay/aktarim.json (Kaguya'yı MESA ayrıntısına indiren süzgecin girdisi)"""
import importlib
import json
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import rasterio
from rasterio.warp import Resampling
from rasterio.warp import transform as warp_transform
from scipy import ndimage as ndi

import ay
import olcum as o
import veri as V

A1 = importlib.import_module("1_ayrinti_duzeyi")
NAC = "https://pds.lroc.im-ldi.com/data/LRO-L-LROC-5-RDR-V1.0/LROLRC_2001/DATA/SDP/NAC_DTM/{0}/NAC_DTM_{0}.TIF"
YER = ["APOLLO15", "APOLLO17", "PRINZVENT", "MARIUS1", "GRUITHUISE1", "COMPTONBELK", "KINGCRATER2", "ORIENTALE1", "ORIENTALE2", "LICHTENBER1", "HORTENSIUS1",
       "INACALDERA1", "ALPHONSUS1", "ARISTPLAT1", "VIRTANEN1", "VIRTANEN2", "BHABHAPLAIN", "RIMASHARP1", "SLIPHER1", "REINER1"]
CIKTI = V.CIKTI / "ay"
KENAR, PX = A1.KENAR, A1.PX


def oku(ad):
    yol = ay.KLASOR / "nac" / f"{ad}.npz"
    if not yol.exists():
        with rasterio.open("/vsicurl/" + NAC.format(ad)) as s:
            x, y = (s.bounds.left + s.bounds.right) / 2, (s.bounds.top + s.bounds.bottom) / 2
            lo, la = (v[0] for v in warp_transform(s.crs, ay.COORD, [x], [y]))
            a, t = V._pencere_oku(s, s.crs, ay.yerel_crs(la, lo), KENAR)
            a = a.astype(np.float32)
            a[(a < -20000) | (a > 20000)] = np.nan
            n, tr = V.yerel_izgara(KENAR, PX)
            b = V._yerele(a, t, s.crs, ay.yerel_crs(la, lo), n, tr, Resampling.average, np.nan, np.float32)
        np.savez_compressed(yol, z=b, la=la, lo=lo, res=s.res[0])
    d = np.load(yol)
    la, lo, b = float(d["la"]), float(d["lo"]), d["z"]
    K = []
    if np.isfinite(b).mean() > .8:
        for kim, url, gsd in ay.urunler(la, lo):
            a = ay._oku(url, la, lo, KENAR, PX, None)
            if (np.isfinite(a) & np.isfinite(b)).mean() > .8:
                K.append((kim, gsd, a))
    return ad, la, lo, float(d["res"]), b, K


def hepsi():
    """Yer başına (ad, tür, ızgara, bant oranları). Tür: kaguya ya da sldem."""
    def dene(ad):
        try:
            ad, la, lo, res, b, K = oku(ad)
            if np.isfinite(b).mean() > .8 and abs(la) < 59.5:
                K = K + [("sldem", ay._S_PX, ay.sldem(la, lo, KENAR, PX))]
            return ad, b, K
        except Exception as e:
            print(ad, "okunamadı:", repr(e)[:90], flush=True)
    r = []
    with ThreadPoolExecutor(4) as h:
        for x in filter(None, h.map(dene, YER)):
            ad, b, K = x
            for kim, gsd, a in K:
                ortak = np.isfinite(a) & np.isfinite(b)
                w = np.maximum(ndi.gaussian_filter(ortak.astype(float), 15), 1e-3)
                f = ndi.gaussian_filter(np.where(ortak, b - a, 0.0), 15) / w
                a1 = np.where(np.isfinite(a), a, b - f)
                b1 = np.where(np.isfinite(b), b, a1 + f)
                a1, b1 = (np.where(np.isfinite(q), q, np.nanmedian(q)) for q in (a1, b1))
                r.append((ad, "sldem" if kim == "sldem" else "kaguya", gsd, A1.bantlar(a1, b1)[0]))
    return r


def uydur(d, g):
    """G(L) = 1 / (1 + (L0/L)^p), 200 m ve üstü bantlarda en küçük karelerle (altında veri gürültü)."""
    s = d > 200
    L0, q = np.meshgrid(np.arange(50, 1500, 10.0), np.arange(0.4, 6.01, 0.05), indexing="ij")
    h = sum((1 / (1 + (L0 / a) ** q) - m) ** 2 for a, m in zip(d[s], g[s]))
    i = np.unravel_index(h.argmin(), h.shape)
    return float(L0[i]), float(q[i])


def main():
    CIKTI.mkdir(exist_ok=True)
    (ay.KLASOR / "nac").mkdir(exist_ok=True)
    r = hepsi()
    d = r[0][3][:, 0]
    M = 1 / (1 + (o.AKTARIM[0] / d) ** o.AKTARIM[1])
    akt, sutun = {}, {"dalga_boyu_m": d.round(), "MESA eğrisi": M}
    for tur in ("kaguya", "sldem"):
        yer = sorted({x[0] for x in r if x[1] == tur})
        # Önce yer içinde, sonra yerler arasında ortanca: çok modelli yer ağır basmasın
        G, U = (np.median([np.median([x[3][:, j] for x in r if x[0] == y and x[1] == tur], 0) for y in yer], 0) for j in (1, 2))
        akt[tur] = dict(zip(("L0", "p"), uydur(d, G)), yer=len(yer))
        sutun.update({f"{tur} oran": G, f"{tur} uyum": U, f"{tur} eğri": 1 / (1 + (akt[tur]["L0"] / d) ** akt[tur]["p"])})
    json.dump(akt, open(CIKTI / "aktarim.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
    import csv
    with open(CIKTI / "ayrinti.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(sutun)
        w.writerows([[round(float(v), 3) for v in s] for s in zip(*sutun.values())])
    print(list(sutun))
    for s in zip(*sutun.values()):
        print(*[f"{v:6.2f}" for v in s])
    print(akt)


if __name__ == "__main__":
    main()
