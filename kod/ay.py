"""Ay verisi: Kaguya Arazi Kamerası stereo yükseklik modelleri (USGS, v2) ve Robbins (2018) krater kataloğu.
Mars ve Dünya ile aynı yerel ızgara (30 m, 18 km) üretilir; ölçüm kodu değişmez."""
import csv
import json
import math
import os
import threading
import time
import urllib.request

os.environ["CPL_VSIL_CURL_ALLOWED_EXTENSIONS"] = ".tif,.TIF"

import numpy as np
from rasterio.crs import CRS
from rasterio.errors import RasterioIOError, WindowError
from rasterio.warp import Resampling
from rasterio.warp import transform as warp_transform

import veri as V

R_AY = 1737400.0
COORD = CRS.from_proj4(f"+proj=longlat +R={R_AY} +no_defs")
KLASOR = V.VERI / "ay"
STAC = "https://stac.astrogeology.usgs.gov/api/search"
KAPSAMA = 0.97          # 18 km'lik pencerenin tek modelle dolması gereken payı
KRATER_CSV = KLASOR / "krater" / "lunar_crater_database_robbins_2018.csv"


def yerel_crs(lat, lon):
    return CRS.from_proj4(f"+proj=laea +lat_0={lat} +lon_0={lon} +R={R_AY} +units=m +no_defs")


def urunler(lat, lon):
    """Noktayı içeren stereo modeller: (kimlik, adres, ızgara aralığı m)."""
    lon = (lon + 180) % 360 - 180
    yol = KLASOR / "stac" / f"{lat:.4f}_{lon:.4f}.json"
    if yol.exists():
        return json.loads(yol.read_text(encoding="utf8"))
    g = json.dumps(dict(collections=["kaguya_terrain_camera_usgs_dtms_v2_equi"], bbox=[lon - .002, lat - .002, lon + .002, lat + .002], limit=40,
                        fields=dict(include=["id", "properties.gsd", "assets.dtm.href"], exclude=["geometry", "links"]))).encode()
    for deneme in range(5):
        try:
            f = json.load(urllib.request.urlopen(urllib.request.Request(STAC, g, {"Content-Type": "application/json"}), timeout=40))["features"]
            break
        except Exception:
            if deneme == 4:
                raise
            time.sleep(2 + 3 * deneme)
    r = sorted((x["id"], x["assets"]["dtm"]["href"], round(x["properties"]["gsd"], 2)) for x in f)
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(json.dumps(r), encoding="utf8")
    return [list(x) for x in r]


def _oku(url, lat, lon, kenar, px, seviye):
    src, cy = V._ac(url, seviye), yerel_crs(lat, lon)
    n, tr = V.yerel_izgara(kenar, px)
    try:
        a, t = V._pencere_oku(src, src.crs, cy, kenar)
    except WindowError:
        return np.full((n, n), np.nan, np.float32)
    a = a.astype(np.float32)
    a[(a < -20000) | (a > 20000)] = np.nan
    y = Resampling.average if px > 1.5 * abs(src.transform.a) else Resampling.bilinear
    return V._yerele(a, t, src.crs, cy, n, tr, y, np.nan, np.float32)


def pencereler(lat, lon, en_cok=2, kenar=18000, px=30.0):
    """Pencereyi tek başına dolduran modeller, ızgarası ince olandan başlayarak en çok en_cok tane: [(kimlik, gsd, z)]."""
    ad = "ay_" + V._anahtar(lat=round(lat, 5), lon=round((lon + 180) % 360 - 180, 5), kenar=kenar, px=px, n=en_cok, k=KAPSAMA)

    def uret():
        c = []
        for kim, url, gsd in sorted(urunler(lat, lon), key=lambda x: (x[2], x[0])):
            try:
                if np.isfinite(_oku(url, lat, lon, kenar, 240.0, 1)).mean() < KAPSAMA - .02:
                    continue
                z = _oku(url, lat, lon, kenar, px, None)
            except RasterioIOError:
                continue
            if np.isfinite(z).mean() >= KAPSAMA:
                c.append((kim, gsd, z))
            if len(c) == en_cok:
                break
        return dict(kim=np.array([x[0] for x in c], dtype="U80"), gsd=np.array([x[1] for x in c], dtype=float), z=np.array([x[2] for x in c], dtype=np.float32))

    d = V._onbellek(ad, uret)
    return list(zip(d["kim"].tolist(), d["gsd"].tolist(), d["z"]))


_K, _kilit = None, threading.Lock()


def kraterler():
    """(enlem, boylam, çap km); Mars'taki gibi 1 km ve üstü."""
    global _K
    with _kilit:
        if _K is None:
            yol = KLASOR / "krater" / "kraterler.npz"
            if not yol.exists():
                with open(KRATER_CSV, encoding="utf8") as f:
                    a = np.array([[float(s["LAT_CIRC_IMG"]), float(s["LON_CIRC_IMG"]), float(s["DIAM_CIRC_IMG"])] for s in csv.DictReader(f)], np.float32)
                np.savez_compressed(yol, k=a[a[:, 2] >= 1])
            _K = np.load(yol)["k"].astype(float)
    return _K


def krater_yakin(lat, lon, kenar_m):
    k = kraterler()
    f1, f2, dl = math.radians(lat), np.radians(k[:, 0]), np.radians(k[:, 1] - lon)
    uz = R_AY * np.arccos(np.clip(np.sin(f1) * np.sin(f2) + np.cos(f1) * np.cos(f2) * np.cos(dl), -1, 1))
    s = uz < 1.3 * k[:, 2] * 500 + kenar_m * .75
    if not s.any():
        return np.zeros((0, 3))
    x, y = warp_transform(COORD, yerel_crs(lat, lon), k[s, 1].tolist(), k[s, 0].tolist())
    return np.column_stack([x, y, k[s, 2] * 1000])


# SLDEM2015 (LOLA lazer altimetresi + JAXA'nın Kaguya modeli, 59 m). Dosya sıkıştırmasız ve satır satır; yalnız gereken baytlar istenir.
SLDEM_YOL = "/mosaic/LolaKaguya_Topo/Lunar_LRO_LOLAKaguya_DEMmerge_60N60S_512ppd.tif"
SLDEM_SUNUCU = "asc-pds-services.s3.us-west-2.amazonaws.com"
_S_EN, _S_BOY, _S_BAS, _S_PX, _S_X0, _S_Y0 = 184320, 61440, 984003, 59.2252938, -5458203.076347, 1819401.025449
_yerel = threading.local()


def _baytlar(a, b):
    import http.client
    for deneme in range(6):
        try:
            if getattr(_yerel, "h", None) is None:
                _yerel.h = http.client.HTTPSConnection(SLDEM_SUNUCU, timeout=30)
            _yerel.h.request("GET", SLDEM_YOL, headers={"Range": f"bytes={a}-{b}"})
            r = _yerel.h.getresponse()
            d = r.read()
            if r.status == 206 and len(d) == b - a + 1:
                return d
        except Exception:
            pass
        _yerel.h = None
        time.sleep(1 + deneme)
    raise OSError("SLDEM okunamadı")


def sldem(lat, lon, kenar=18000, px=30.0, iplik=12):
    """SLDEM2015 penceresi, yerel ızgarada (m)."""
    from concurrent.futures import ThreadPoolExecutor
    from rasterio.transform import Affine
    lon = (lon + 180) % 360 - 180
    crs = CRS.from_proj4(f"+proj=eqc +lat_ts=0 +lat_0=0 +lon_0=0 +R={R_AY} +units=m +no_defs")

    def uret():
        x, y = math.radians(lon) * R_AY, math.radians(lat) * R_AY
        yy, yx = kenar * .5 + 400, (kenar * .5 + 400) / math.cos(math.radians(lat) * 1.01)
        s0, s1 = max(0, int((_S_Y0 - y - yy) / _S_PX)), min(_S_BOY, int((_S_Y0 - y + yy) / _S_PX) + 1)
        k0, k1 = max(0, int((x - yx - _S_X0) / _S_PX)), min(_S_EN, int((x + yx - _S_X0) / _S_PX) + 1)
        with ThreadPoolExecutor(iplik) as h:
            b = list(h.map(lambda r: _baytlar(_S_BAS + 2 * (r * _S_EN + k0), _S_BAS + 2 * (r * _S_EN + k1) - 1), range(s0, s1)))
        a = np.stack([np.frombuffer(q, "<i2") for q in b]).astype(np.float32)
        a = np.where(a == -32768, np.nan, a * 0.5)
        t = Affine(_S_PX, 0, _S_X0 + k0 * _S_PX, 0, -_S_PX, _S_Y0 - s0 * _S_PX)
        n, tr = V.yerel_izgara(kenar, px)
        return dict(z=V._yerele(a, t, crs, yerel_crs(lat, lon), n, tr, Resampling.bilinear, np.nan, np.float32))

    return V._onbellek("sldem_" + V._anahtar(lat=round(lat, 5), lon=round(lon, 5), kenar=kenar, px=px), uret)["z"]


_AKT = None


def mesa_gibi(z30, tur):
    """Ay modelini MESA kadar bulanıklaştırır. Süzgeç = MESA eğrisi / bu verinin kendi eğrisi (cikti/ay/aktarim.json), en çok 1. tur: sldem ya da kaguya."""
    global _AKT
    import olcum as o
    if _AKT is None:
        _AKT = json.loads((V.CIKTI / "ay" / "aktarim.json").read_text(encoding="utf8"))
    a, n = _AKT[tur], z30.shape[0]
    p, g = n // 4, np.isfinite(z30)
    q = np.pad(np.where(g, z30, np.nanmean(z30)).astype(np.float64), p, mode="reflect", reflect_type="odd")
    f = np.fft.fftfreq(q.shape[0], o.PX_HAM)
    k = np.hypot(*np.meshgrid(f, f))
    G = np.minimum((1 + (a["L0"] * k) ** a["p"]) / (1 + (o.AKTARIM[0] * k) ** o.AKTARIM[1]), 1.0)
    ort = q.mean()
    r = np.fft.ifft2(np.fft.fft2(q - ort) * G).real + ort
    return np.where(g, r[p:p + n, p:p + n], np.nan)


def olc(lat, lon, z, tur):
    """Bir kareyi Mars'taki kurallarla ölçer: 1 km ve üstü kraterler maskelenir, dolgu en çok %10."""
    import kosum as K
    import maske4
    import olcum as o
    kotu30 = ~np.isfinite(z)
    kr = maske4.krater_maskesi(krater_yakin(lat, lon, 300 * o.PX), 300, o.PX)
    ic = slice(K._K // 2, 300 - K._K // 2)
    s = {"dolgu_orani": float(kotu30[K.CEKIRDEK_PX, K.CEKIRDEK_PX].mean()), "krater_orani": float(kr[ic, ic].mean())}
    if s["dolgu_orani"] > 0.10:
        return {**s, **{k: float("nan") for k in o.OLCUTLER}}
    return {**s, **o.olc(o.hazirla(mesa_gibi(z, tur)), haric=K._indir60(kotu30, "biri") | kr)}
