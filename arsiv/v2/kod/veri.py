"""Uzaktaki DEM'lerden yalnızca gereken pencereyi okur, yerel metrik izdüşüme getirir ve önbelleğe yazar.

Bütün alanlar aynı yoldan geçer:
  kaynak pencere -> yerel eşit alanlı izdüşüm (LAEA, pencere merkezinde) -> 30 m ızgara
Ortak alçak geçiren süzgeç ve kaba ızgaraya geçiş olcum.py içindedir.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import threading
from pathlib import Path

os.environ.setdefault("AWS_NO_SIGN_REQUEST", "YES")
os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
os.environ.setdefault("CPL_VSIL_CURL_ALLOWED_EXTENSIONS", ".tif")
os.environ.setdefault("GDAL_HTTP_MULTIRANGE", "YES")
os.environ.setdefault("GDAL_HTTP_MAX_RETRY", "6")
os.environ.setdefault("GDAL_HTTP_RETRY_DELAY", "2")
os.environ.setdefault("GDAL_HTTP_TIMEOUT", "60")
os.environ.setdefault("VSI_CACHE", "TRUE")

import numpy as np
import rasterio
from rasterio.crs import CRS
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject, transform as warp_transform
from rasterio.windows import Window

KOK = Path(__file__).resolve().parent.parent
VERI = KOK / "veri"
CIKTI = KOK / "cikti"

R_MARS = 3396190.0
MESA = "https://planetarydems.s3.us-west-2.amazonaws.com/mars/mesa/v1/"
MESA_DEM = MESA + "dem/mesa_mars_dem_18m_v1.tif"
MESA_MASKE = MESA + "dem/mesa_mars_dem_18m_v1_mask.tif"
MESA_BAYRAK = MESA + "dem/mesa_mars_dem_18m_v1_flags.tif"
MESA_BSINIF = MESA + "uncertainty/mesa_mars_uncertainty_class_v1.tif"
MESA_BMEDYAN = MESA + "uncertainty/mesa_mars_uncertainty_median_m_v1.tif"
GLO30 = ("https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_{ns}{lat:02d}_00_{ew}{lon:03d}_00_DEM/"
         "Copernicus_DSM_COG_10_{ns}{lat:02d}_00_{ew}{lon:03d}_00_DEM.tif")

COORD_MARS = CRS.from_proj4(f"+proj=longlat +R={R_MARS} +no_defs")
EQC_MARS = CRS.from_proj4(f"+proj=eqc +lat_ts=0 +lat_0=0 +lon_0=0 +R={R_MARS} +units=m +no_defs")
WGS84 = CRS.from_epsg(4326)

_yerel = threading.local()


def _ac(url: str, seviye: int | None):
    """Her iş parçacığı kendi açık dosyasını yeniden kullanır (COG başlığı bir kez okunur)."""
    d = getattr(_yerel, "d", None)
    if d is None:
        d = _yerel.d = {}
    k = (url, seviye)
    if k not in d:
        d[k] = rasterio.open(url) if seviye is None else rasterio.open(url, overview_level=seviye)
    return d[k]


def yerel_crs(gezegen: str, lat: float, lon: float) -> CRS:
    if gezegen == "mars":
        return CRS.from_proj4(f"+proj=laea +lat_0={lat} +lon_0={lon} +R={R_MARS} +units=m +no_defs")
    return CRS.from_proj4(f"+proj=laea +lat_0={lat} +lon_0={lon} +datum=WGS84 +units=m +no_defs")


def yerel_izgara(kenar_m: float, px: float):
    n = int(round(kenar_m / px))
    return n, from_origin(-n * px / 2, n * px / 2, px, px)


def _pencere_oku(src, crs_kaynak, crs_yerel, kenar_m, pay_px=8):
    """Yerel karenin kaynak dosyadaki sınırlarını bulup okur."""
    h = kenar_m / 2
    k = np.linspace(-h, h, 21)
    xs = np.concatenate([k, k, np.full(21, -h), np.full(21, h)])
    ys = np.concatenate([np.full(21, -h), np.full(21, h), k, k])
    X, Y = warp_transform(crs_yerel, crs_kaynak, xs.tolist(), ys.tolist())
    X, Y = np.array(X), np.array(Y)
    inv = ~src.transform
    c, r = inv * (X, Y)
    c0, c1 = math.floor(c.min()) - pay_px, math.ceil(c.max()) + pay_px
    r0, r1 = math.floor(r.min()) - pay_px, math.ceil(r.max()) + pay_px
    w = Window(c0, r0, c1 - c0, r1 - r0)
    kesik = w.intersection(Window(0, 0, src.width, src.height))
    a = src.read(1, window=kesik)
    return a, src.window_transform(kesik)


def _yerele(a, tr, crs_kaynak, crs_yerel, n, tr_yerel, yontem, nodata, tip):
    hedef = np.full((n, n), nodata, dtype=tip)
    reproject(a, hedef, src_transform=tr, src_crs=crs_kaynak, src_nodata=nodata, dst_transform=tr_yerel,
              dst_crs=crs_yerel, dst_nodata=nodata, resampling=yontem)
    return hedef


def _anahtar(**kw) -> str:
    return hashlib.sha1(json.dumps(kw, sort_keys=True).encode()).hexdigest()[:16]


def _onbellek(ad: str, uret):
    yol = VERI / "pencere" / f"{ad}.npz"
    if yol.exists():
        with np.load(yol) as d:
            return {k: d[k] for k in d.files}
    sonuc = uret()
    yol.parent.mkdir(parents=True, exist_ok=True)
    gecici = yol.with_name(f"{yol.stem}.{threading.get_ident()}.tmp.npz")
    np.savez_compressed(gecici, **sonuc)
    os.replace(gecici, yol)
    return sonuc


# --------------------------------------------------------------------------------------------- Dünya
def dunya_penceresi(lat: float, lon: float, kenar_m: float = 18000, px: float = 30.0) -> dict:
    """GLO-30 penceresi, birden çok karoya yayılabilir. z: float32 (NaN = veri yok)."""
    ad = "dunya_" + _anahtar(lat=round(lat, 5), lon=round(lon, 5), kenar=kenar_m, px=px)

    def uret():
        crs_y = yerel_crs("dunya", lat, lon)
        n, tr_y = yerel_izgara(kenar_m, px)
        h = kenar_m / 2 + 300
        X, Y = warp_transform(crs_y, WGS84, [-h, h, h, -h, 0, 0, -h, h], [-h, -h, h, h, -h, h, 0, 0])
        z = np.full((n, n), np.nan, np.float32)
        for la in range(math.floor(min(Y)), math.floor(max(Y)) + 1):
            for lo in range(math.floor(min(X)), math.floor(max(X)) + 1):
                url = GLO30.format(ns="N" if la >= 0 else "S", lat=abs(la), ew="E" if lo >= 0 else "W", lon=abs(lo))
                try:
                    src = _ac(url, None)
                except rasterio.errors.RasterioIOError:
                    continue  # deniz karosu
                try:
                    a, tr = _pencere_oku(src, WGS84, crs_y, kenar_m)
                except rasterio.errors.WindowError:
                    continue
                if a.size == 0:
                    continue
                p = _yerele(a.astype(np.float32), tr, WGS84, crs_y, n, tr_y, Resampling.bilinear, np.nan, np.float32)
                z = np.where(np.isfinite(z), z, p)
        # Karo sınırında kalan tek piksellik çizgiyi komşudan doldur
        bos = ~np.isfinite(z)
        if 0 < bos.mean() < 0.02:
            from scipy.ndimage import distance_transform_edt
            i = distance_transform_edt(bos, return_distances=False, return_indices=True)
            z = z[tuple(i)]
        return {"z": z}

    return _onbellek(ad, uret)


# ---------------------------------------------------------------------------------------------- Mars
def mars_penceresi(lat: float, lon: float, kenar_m: float = 18000, px: float = 30.0, seviye: int | None = 0,
                   medyan_hata: bool = False) -> dict:
    """MESA penceresi. seviye=0: 36 m'lik ilk genel görünüm (ortalamayla üretilmiş), None: 18 m asıl ızgara."""
    lon = (lon + 180) % 360 - 180
    ad = "mars_" + _anahtar(lat=round(lat, 5), lon=round(lon, 5), kenar=kenar_m, px=px, sv=seviye, mh=medyan_hata)

    def uret():
        crs_y = yerel_crs("mars", lat, lon)
        n, tr_y = yerel_izgara(kenar_m, px)
        cik = {}
        katman = [("z", MESA_DEM, Resampling.bilinear, -9999.0, np.float32),
                  ("maske", MESA_MASKE, Resampling.nearest, 255, np.uint8),
                  ("bayrak", MESA_BAYRAK, Resampling.nearest, 0, np.uint8),
                  ("bsinif", MESA_BSINIF, Resampling.nearest, 255, np.uint8)]
        if medyan_hata:
            katman.append(("bmedyan", MESA_BMEDYAN, Resampling.nearest, -9999.0, np.float32))
        for k, url, yontem, nd, tip in katman:
            src = _ac(url, seviye)
            a, tr = _pencere_oku(src, EQC_MARS, crs_y, kenar_m)
            b = _yerele(a, tr, EQC_MARS, crs_y, n, tr_y, yontem, nd, tip)
            if tip == np.float32:
                b[b == nd] = np.nan
            cik[k] = b
        return cik

    return _onbellek(ad, uret)


def uzak_dem_penceresi(url: str, lat: float, lon: float, kenar_m: float = 18000, px: float = 30.0,
                       seviye: int | None = None, gezegen: str = "mars") -> np.ndarray:
    """CTX, HiRISE ya da (dunya) 3DEP DEM'inden aynı yerel ızgaraya pencere (denetim için)."""
    ad = "stereo_" + _anahtar(u=url, lat=round(lat, 5), lon=round(lon, 5), kenar=kenar_m, px=px, sv=seviye)

    def uret():
        src = _ac(url, seviye)
        crs_y = yerel_crs(gezegen, lat, lon)
        n, tr_y = yerel_izgara(kenar_m, px)
        nd = src.nodata if src.nodata is not None else -32767.0
        try:
            a, tr = _pencere_oku(src, src.crs, crs_y, kenar_m)
        except rasterio.errors.WindowError:
            return {"z": np.full((n, n), np.nan, np.float32)}
        a = a.astype(np.float32)
        a[(a == np.float32(nd)) | (a < -20000) | (a > 40000)] = np.nan
        y = Resampling.average if px > 1.5 * abs(src.transform.a) else Resampling.bilinear
        return {"z": _yerele(a, tr, src.crs, crs_y, n, tr_y, y, np.nan, np.float32)}

    return _onbellek(ad, uret)["z"]
