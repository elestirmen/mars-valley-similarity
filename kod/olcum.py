"""Vadi karakteri ölçümleri. Dünya ve Mars için birebir aynı kod çalışır.

Girdi: 30 m yerel ızgarada 18 km'lik DEM (8,4 km çekirdek + her yanda 4,8 km pay).
1. Dünya DEM'i, MESA'nın HiRISE'a göre ölçülen ayrıntı kaybı eğrisiyle bulanıklaştırılır (mesa_gibi).
2. İki gezegene aynı alçak geçiren süzgeç uygulanır ve PX metrelik ızgaraya inilir (hazirla).
3. Ölçümler yalnız çekirdekte toplanır (olc).
"""
from __future__ import annotations

import heapq
import math

import numpy as np
from numba import njit
from scipy import ndimage as ndi
from scipy.signal import find_peaks

PX_HAM = 30.0            # girdi ızgarası (m)
PX = 60.0                # çözümleme ızgarası (m)
SUZGEC_SIGMA = 75.0      # ortak Gauss süzgeci (m); 400 m dalga boyunda genliği yarıya indirir
AKTARIM = (530.0, 0.95)  # MESA ayrıntı kaybı: G(L) = 1 / (1 + (L0/L)^p), cikti/mesa_aktarim.json
CEKIRDEK = 8400.0        # ölçüm yapılan karenin kenarı (m); 12 km'lik kare Göreme'yi çevresindeki ova ve tepelerle karıştırıyordu
R_YEREL = 500.0          # yerel yükselti farkı yarıçapı (m)
R_KAPAMA = 1000.0        # vadileri dolduran kapama yarıçapı (m)
R_PLATO = 1000.0         # platonun çevresinde vadi aranacak yarıçap (m)
VADI_DERINLIK = 10.0     # vadi sayılmak için en az derinlik (m); bulanık Göreme'de ağı yakalayan değer
TABAN_FARK = 30.0        # düzlük konumu için çevrede (R_PLATO) en az yükselti farkı (m)
DAL_BASVURU = 1.0        # km başına kavşak; bu kadar dallanan vadi ağında paralellik cezası sıfırlanır
PLATO_EGIM = 5.0         # düz sayılacak en büyük eğim (derece)
PLATO_YUKSEK = 20.0      # platonun yakınındaki vadinin en az derinliği (m)
HAVZA_ESIK = 0.25e6      # akaçlama eşiği (m2)
KOL_EN_KISA = 600.0      # vadi ağında sayılan en kısa yan kol (m)
CUKUR_PAY = 0.3          # vadi derinliğinin bu kadarından fazlası kapalı çukursa piksel vadi ağına girmez
YON_ARKA = 1500.0        # yön ölçümünden önce çıkarılan bölgesel yüzeyin Gauss sigması (m)
ARALIK_TAVAN = 12000.0   # vadi yoksa aralık bu değerde kalır (m)

OLCUTLER = ["egim_p50", "egim_p90", "yerel_fark", "vadi_derinlik", "vadi_aralik", "vadi_yogunluk",
            "plato_orani", "duzluk_konumu", "yardang", "vadi_agi"]


def disk(r_m: float, px: float) -> np.ndarray:
    r = int(round(r_m / px))
    y, x = np.mgrid[-r:r + 1, -r:r + 1]
    return (x * x + y * y) <= r * r


def disk_uc(z: np.ndarray, r_m: float, px: float, enb: bool) -> np.ndarray:
    """Dairesel pencerede en büyük (enb) ya da en küçük değer. Daireyi satır parçalarına böler; ndi.maximum_filter ile aynı sonuç."""
    r = int(round(r_m / px))
    f1 = ndi.maximum_filter1d if enb else ndi.minimum_filter1d
    birlestir = np.maximum if enb else np.minimum
    q = np.pad(z, r, mode="symmetric")
    n0, n1 = z.shape
    s = None
    for dy in range(-r, r + 1):
        g = int(math.floor(math.sqrt(r * r - dy * dy)))
        a = f1(q[r + dy:r + dy + n0], 2 * g + 1, axis=1, mode="reflect")[:, r:r + n1]
        s = a if s is None else birlestir(s, a, out=s)
    return s


def mesa_gibi(z30: np.ndarray) -> np.ndarray:
    """Dünya DEM'ini MESA kadar bulanıklaştırır. Kenar etkisi için yansıtmalı pay kullanılır."""
    n = z30.shape[0]
    p = n // 4
    z = np.where(np.isfinite(z30), z30, np.nanmean(z30)).astype(np.float64)
    q = np.pad(z, p, mode="reflect", reflect_type="odd")
    f = np.fft.fftfreq(q.shape[0], PX_HAM)
    k = np.hypot(*np.meshgrid(f, f))
    G = 1 / (1 + (AKTARIM[0] * k) ** AKTARIM[1])
    ort = q.mean()
    r = np.fft.ifft2(np.fft.fft2(q - ort) * G).real + ort
    return np.where(np.isfinite(z30), r[p:p + n, p:p + n], np.nan)


def hazirla(z30: np.ndarray, px: float = PX, sigma: float = SUZGEC_SIGMA) -> np.ndarray:
    """Ortak süzgeç + kaba ızgara. NaN'lar ağırlıklı süzgeçle taşınır."""
    k = int(round(px / PX_HAM))
    g = np.isfinite(z30)
    z0 = np.where(g, z30, 0.0).astype(np.float64)
    s = sigma / PX_HAM
    if s > 0:
        w = ndi.gaussian_filter(g.astype(np.float64), s)
        z = ndi.gaussian_filter(z0, s) / np.maximum(w, 1e-6)
        z[w < 0.5] = np.nan
    else:
        z = np.where(g, z0, np.nan)
    if k == 1:
        return z
    n = (z.shape[0] // k) * k
    return z[:n, :n].reshape(n // k, k, n // k, k).mean(axis=(1, 3))


@njit(cache=True)
def _doldur_ve_yonlendir(z):
    """Öncelik kuyruğuyla çukur doldurma (Barnes 2014) ve aynı geçişte D8 akış yönü."""
    ny, nx = z.shape
    dy = np.array([-1, -1, -1, 0, 0, 1, 1, 1])
    dx = np.array([-1, 0, 1, -1, 1, -1, 0, 1])
    dolu = z.copy()
    alici = np.full(ny * nx, -1, np.int64)
    kapali = np.zeros((ny, nx), np.uint8)
    sira = np.empty(ny * nx, np.int64)
    ns = 0
    kuyruk = [(0.0, 0)]
    kuyruk.pop()
    for i in range(ny):
        for j in range(nx):
            if i == 0 or j == 0 or i == ny - 1 or j == nx - 1:
                heapq.heappush(kuyruk, (z[i, j], i * nx + j))
                kapali[i, j] = 1
    while len(kuyruk) > 0:
        h, k = heapq.heappop(kuyruk)
        sira[ns] = k
        ns += 1
        i, j = k // nx, k % nx
        for d in range(8):
            a, b = i + dy[d], j + dx[d]
            if a < 0 or b < 0 or a >= ny or b >= nx or kapali[a, b]:
                continue
            kapali[a, b] = 1
            alici[a * nx + b] = k
            v = z[a, b]
            if v < h:
                v = h
            dolu[a, b] = v
            heapq.heappush(kuyruk, (v, a * nx + b))
    # Çukur olmayan yerde en dik iniş yönünü seç
    for i in range(1, ny - 1):
        for j in range(1, nx - 1):
            en, sec = 0.0, -1
            for d in range(8):
                a, b = i + dy[d], j + dx[d]
                m = (dolu[i, j] - dolu[a, b]) / math.sqrt(dy[d] ** 2 + dx[d] ** 2)
                if m > en:
                    en, sec = m, a * nx + b
            if sec >= 0:
                alici[i * nx + j] = sec
    return dolu, alici, sira


@njit(cache=True)
def _birikim(dolu, alici, sira):
    """Alçaktan yükseğe sıralı listeyi tersten gezerek hücre sayısını biriktirir. Akışa uygun sırayı da döndürür (alçaktan yükseğe)."""
    n = alici.size
    bir = np.ones(n, np.int64)
    f = dolu.ravel()
    # En dik iniş seçimi sırayı bozabilir; yükseklik + kuyruk sırasına göre yeniden sırala
    konum = np.empty(n, np.int64)
    for t in range(n):
        konum[sira[t]] = t
    anahtar = np.argsort(f[sira], kind="mergesort")
    for t in range(n - 1, -1, -1):
        k = sira[anahtar[t]]
        r = alici[k]
        if r >= 0:
            bir[r] += bir[k]
    return bir, sira[anahtar]


@njit(cache=True)
def _en_buyuk_ag(vadi, alici, duzen, nx, en_kisa):
    """Kesintisiz birbirine bağlanan vadi hatlarının en büyüğünün, kollarıyla birlikte toplam uzunluğu (piksel).
    en_kisa pikselden kısa yan kollar (yamaçlardaki paralel akışlar) sayılmaz."""
    n = vadi.size
    yukari = np.zeros(n)                    # hücrenin yukarısındaki en uzun hat
    ana = np.full(n, -1, np.int64)          # o hattın hücreye girdiği komşu
    for t in range(n - 1, -1, -1):          # yukarıdan aşağıya
        k = duzen[t]
        r = alici[k]
        if not vadi[k] or r < 0 or not vadi[r]:
            continue
        d = abs(k // nx - r // nx) + abs(k % nx - r % nx)
        u = yukari[k] + (1.4142135623730951 if d == 2 else 1.0)
        if u > yukari[r]:
            yukari[r], ana[r] = u, k
    kok = np.full(n, -1, np.int64)
    boy = np.zeros(n)
    for t in range(n):                      # aşağıdan yukarıya: her hücre, aktığı ağın çıkışını devralır
        k = duzen[t]
        if not vadi[k]:
            continue
        r = alici[k]
        if r < 0 or not vadi[r]:
            kok[k] = k
            continue
        if kok[r] < 0:
            continue
        d = abs(k // nx - r // nx) + abs(k % nx - r % nx)
        u = 1.4142135623730951 if d == 2 else 1.0
        if ana[r] != k and yukari[k] + u < en_kisa:
            continue
        kok[k] = kok[r]
        boy[kok[k]] += u
    return boy.max()


@njit(cache=True)
def _kanal_olc(kanal, alici, icinde, ny, nx):
    """Kanal uzunluğu (piksel) ve kavşak sayısı, yalnız 'icinde' piksellerinde."""
    n = kanal.size
    gelen = np.zeros(n, np.int64)
    uz = 0.0
    for k in range(n):
        if not kanal[k]:
            continue
        r = alici[k]
        if r < 0 or not kanal[r]:
            continue
        gelen[r] += 1
        if icinde[k]:
            d = abs(k // nx - r // nx) + abs(k % nx - r % nx)
            uz += 1.4142135623730951 if d == 2 else 1.0
    kavsak = 0
    for k in range(n):
        if gelen[k] >= 2 and icinde[k]:
            kavsak += gelen[k] - 1
    return uz, kavsak


def _kesit_aralik(z, icinde, px):
    """Dört yönde kesitler: kesit boyu / kesitteki vadi sayısı (belirginliği >= VADI_DERINLIK olan çukurlar)."""
    ny, nx = z.shape
    boy, sayi = 0.0, 0
    adim = max(1, int(round(240 / px)))
    z_bos = np.where(np.isfinite(z), z, np.nanmedian(z))

    def isle(p, ic, ds):
        nonlocal boy, sayi
        if ic.sum() * ds < 2000:
            return
        t, _ = find_peaks(-p, prominence=VADI_DERINLIK)
        boy += ic.sum() * ds
        sayi += int(ic[t].sum())

    for i in range(0, ny, adim):
        isle(z_bos[i], icinde[i], px)
        isle(z_bos[:, i], icinde[:, i], px)
    for o in range(-ny + 1, ny, int(round(adim * 1.5))):
        for q, w in ((z_bos, icinde), (z_bos[:, ::-1], icinde[:, ::-1])):
            isle(np.diagonal(q, o), np.diagonal(w, o), px * math.sqrt(2))
    if sayi == 0:
        return ARALIK_TAVAN
    return float(min(boy / sayi, ARALIK_TAVAN))


def haritalar(z: np.ndarray, px: float = PX) -> dict:
    """Ölçümlerin dayandığı ara haritalar (denetim görselleri de bunları kullanır)."""
    gec = np.isfinite(z)
    zz = z if gec.all() else np.where(gec, z, np.nanmedian(z))
    gy, gx = np.gradient(ndi.uniform_filter(zz, 1), px)
    egim = np.degrees(np.arctan(np.hypot(gx, gy)))
    fark = disk_uc(zz, R_YEREL, px, True) - disk_uc(zz, R_YEREL, px, False)
    derin = disk_uc(disk_uc(zz, R_KAPAMA, px, True), R_KAPAMA, px, False) - zz      # kapama - yüzey
    # Plato: düz, vadi dışında ve yakınında en az PLATO_YUKSEK derinlikte bir vadi var (eğik düzlük ya da ova sayılmaz)
    yakin_vadi = disk_uc(derin, R_PLATO, px, True)
    plato = (egim < PLATO_EGIM) & (derin < VADI_DERINLIK) & (yakin_vadi >= PLATO_YUKSEK)
    # Düzlükler nerede: çevresindeki 1 km'nin üst kesiminde mi (plato, +1), alt kesiminde mi (vadi tabanı ya da ova, -1)
    enb, enk = disk_uc(zz, R_PLATO, px, True), disk_uc(zz, R_PLATO, px, False)
    bagil = (zz - enk) / np.maximum(enb - enk, 1.0)
    duz = (egim < PLATO_EGIM) & (enb - enk >= TABAN_FARK)
    konum = np.where(duz & (bagil > 0.6), 1, np.where(duz & (bagil < 0.3), -1, 0)).astype(np.int8)
    dolu, alici, sira = _doldur_ve_yonlendir(zz.astype(np.float64))
    bir, duzen = _birikim(dolu, alici, sira)
    bir = bir.reshape(zz.shape)
    kanal = (bir * px * px >= HAVZA_ESIK) & (derin >= VADI_DERINLIK)
    return dict(z=zz, gecerli=gec, egim=egim, fark=fark, derin=derin, plato=plato, konum=konum, kanal=kanal, alici=alici, duzen=duzen,
                cukur=dolu - zz)


def olc(z: np.ndarray, px: float = PX, haric: np.ndarray | None = None, h: dict | None = None) -> dict:
    """z: hazirla() çıktısı. haric: ölçümden çıkarılacak pikseller (dolgu, krater duvarı)."""
    h = h or haritalar(z, px)
    ny, nx = h["z"].shape
    k = int(round((ny * px - CEKIRDEK) / 2 / px))
    ic = np.zeros((ny, nx), bool)
    ic[k:ny - k, k:nx - k] = True
    cekirdek_px = ic.sum()
    ic &= h["gecerli"]
    if haric is not None:
        ic &= ~haric
    s = {"olculen_oran": float(ic.sum() / cekirdek_px)}
    if s["olculen_oran"] < 0.2:
        s.update({o: np.nan for o in OLCUTLER})
        return s
    e = h["egim"][ic]
    s["egim_p50"], s["egim_p90"] = (float(v) for v in np.percentile(e, [50, 90]))
    s["yerel_fark"] = float(np.median(h["fark"][ic]))
    kn = h["kanal"] & ic
    s["vadi_derinlik"] = float(np.median(h["derin"][kn])) if kn.sum() >= 10 else 0.0
    alan_km2 = ic.sum() * px * px / 1e6
    uz, kavsak = _kanal_olc(h["kanal"].ravel(), h["alici"], ic.ravel(), ny, nx)
    uz_km = uz * px / 1000
    s["vadi_yogunluk"] = float(uz_km / alan_km2)
    s["dallanma"] = float(kavsak / uz_km) if uz_km > 1 else 0.0
    s["vadi_aralik"] = _kesit_aralik(h["z"], ic, px)
    s["plato_orani"] = float(h["plato"][ic].mean())
    ust, alt = int((h["konum"][ic] == 1).sum()), int((h["konum"][ic] == -1).sum())
    s["duzluk_konumu"] = (ust - alt) / (ust + alt + 1)
    zz = h["z"]
    d = zz - ndi.gaussian_filter(zz, YON_ARKA / px)
    gy, gx = np.gradient(ndi.gaussian_filter(d, 1.0), px)
    g2 = (gx + 1j * gy)[ic] ** 2
    s["yon_duzeni"] = float(abs(g2.sum()) / max(np.abs(g2).sum(), 1e-12))
    # Yardang belirtisi: paralel VE dallanmayan. Paralel ama dallanan vadiler (ör. fay denetimli) ceza almaz.
    s["yardang"] = s["yon_duzeni"] * float(np.clip(1 - s["dallanma"] / DAL_BASVURU, 0, 1))
    s["yon_derece"] = float((np.degrees(np.angle(g2.sum())) / 2 + 180) % 180)   # sırtların kuzeyden saat yönünde uzanımı
    # Çukurlar değil, birbirine bağlanıp akan vadiler
    ag = kn & (h["cukur"] <= CUKUR_PAY * h["derin"])
    s["vadi_agi"] = float(_en_buyuk_ag(ag.ravel(), h["alici"], h["duzen"], nx, KOL_EN_KISA / px) * px / 1000)
    # Puana girmeyen tanılar
    s["vadi_alani"] = float((h["derin"][ic] >= VADI_DERINLIK).mean())
    s["kapali_cukur"] = float((h["cukur"][ic] > 10).mean())
    s["yukselti_farki"] = float(np.ptp(np.percentile(zz[ic], [1, 99])))
    return s


def krater_maskesi(kraterler: np.ndarray, n: int, px: float) -> np.ndarray:
    """kraterler: (x_m, y_m, cap_m) yerel koordinatta. Küçük kraterin tamamı, büyüğün yalnız duvar halkası işaretlenir."""
    m = np.zeros((n, n), bool)
    if len(kraterler) == 0:
        return m
    c = (np.arange(n) + 0.5) * px - n * px / 2
    X, Y = np.meshgrid(c, -c)
    for x, y, D in kraterler:
        R = D / 2
        r = np.hypot(X - x, Y - y)
        m |= (r <= 1.3 * R) if D < 8000 else ((r >= 0.6 * R) & (r <= 1.15 * R))
    return m
