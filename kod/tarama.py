"""Bütün Mars'ın kaba taraması (kurallar: tarama_tanimi.md). Ölçüm kodu olcum.py'dir; burada yalnız ortak haritalar 84 km'lik bloklarda
bir kez hesaplanır, akış yönü ve puan her kare için pilottaki gibi 18 km'lik pencerede çıkar.

  python kod/tarama.py --isci 3            bütün bloklar (biten parçalar atlanır, indirilmemiş kuşaklar beklemeye kalır)

  python kod/tarama.py --halka --isci 3    Değişiklik 3: 200 km'den büyük kraterlerin halkasına değen eski bloklar yeni maskeyle ölçülür

Sürüm 4: eleme ve puan beş Kapadokya vadisine göredir (tarama_tanimi.md, Değişiklik 1). Yalnız Göreme'ye göre elenmiş eski parçalar
sonda tamamlanır: üst sınırı artık 45'i geçen kareler ölçülür, ötekiler olduğu gibi kalır.
"""
from __future__ import annotations

import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import rasterio
from numba import njit
from rasterio.transform import Affine
from rasterio.warp import Resampling, reproject, transform as warp_transform

import kraterler
import olcum as o
import puan as P
import puan_k
from maske4 import krater_maskesi
import tarama_veri as tv
import veri as v

KM = 59.2747
KUSAK = 85
BLOK, KARE, PAY = 84000.0, 8400.0, 4800.0
KN, CN, PN = 10, 140, 80                    # bloktaki kare sayısı; 60 m ızgarada çekirdek ve pay
N60 = KN * CN + 2 * PN                       # 1560
UST_SINIR = 45.0
CIKTI = v.VERI / "tarama"
UCUZ = ("egim_p50", "egim_p90", "yerel_fark")
UCUZ2 = ("plato_orani", "duzluk_konumu")
ALAN = ["enlem", "boylam", "durum", "puan", "dolgu_orani", "krater_orani", *o.OLCUTLER]   # durum: 0 uygun değil, 1 üst sınırla elendi, 2 puanlandı
PR = json.loads(puan_k.PARAM.read_text(encoding="utf8"))
VB = np.array(list(PR["vadiler"].values()))         # vadi x ölçü
SURUM = 4
SIRA = {k: i for i, k in enumerate(P.AGIRLIK)}


def bloklar() -> list[tuple[int, int, float, float]]:
    """(kuşak, sıra, enlem, boylam)"""
    r, adim = [], 120.0 / KUSAK
    for i in range(KUSAK):
        la = -60 + (i + 0.5) * adim
        en_yakin = max(0.0, abs(la) - adim / 2)
        m = math.ceil(360 * math.cos(math.radians(en_yakin)) * KM * 1000 / BLOK)
        r += [(i, j, la, -180 + (j + 0.5) * 360 / m) for j in range(m)]
    return r


def kare_merkezleri(la, lo):
    a = (np.arange(KN) - (KN - 1) / 2) * KARE
    X, Y = np.meshgrid(a, -a)                # satır kuzeyden güneye
    x, y = warp_transform(v.yerel_crs("mars", la, lo), v.COORD_MARS, X.ravel().tolist(), Y.ravel().tolist())
    return np.array(y), (np.array(x) + 180) % 360 - 180


_ACIK = {}


def _kaynak(ad):
    if ad not in _ACIK:
        d = json.loads((tv.KLASOR / f"{ad}.json").read_text())
        _ACIK[ad] = (rasterio.open(tv.KLASOR / f"{ad}.tif"), Affine(*d["donusum"]))
    return _ACIK[ad]


def oku(ad, la, lo, kenar, n30, yontem, nodata, tip):
    """Yerel dosyadan pencere; 180 derece boylamını aşan sütunlar öbür uçtan tamamlanır."""
    s, t = _kaynak(ad)
    crs, h = v.yerel_crs("mars", la, lo), kenar / 2
    k = np.linspace(-h, h, 21)
    X, Y = warp_transform(crs, v.COORD_MARS, np.r_[k, k, np.full(21, -h), np.full(21, h)].tolist(), np.r_[np.full(21, -h), np.full(21, h), k, k].tolist())
    X = lo + (np.array(X) - lo + 180) % 360 - 180
    m = math.pi * v.R_MARS / 180
    c, r = ~t * (X * m, np.array(Y) * m)
    c0, c1, r0, r1 = math.floor(c.min()) - 8, math.ceil(c.max()) + 8, math.floor(r.min()) - 8, math.ceil(r.max()) + 8
    par, b = [], c0
    while b < c1:                            # sütunları [0, en) aralığına böl
        g = b % s.width
        u = min(c1 - b, s.width - g)
        par.append(s.read(1, window=((r0, r1), (g, g + u))))
        b += u
    a = np.hstack(par)
    # Kaynak izdüşümünü blok merkezine kaydır ki 180 derece sınırında kopmasın
    eqc = v.CRS.from_proj4(f"+proj=eqc +lat_ts=0 +lat_0=0 +lon_0={lo} +R={v.R_MARS} +units=m +no_defs")
    tr = Affine.translation(-lo * m, 0) * t * Affine.translation(c0, r0)
    q = np.full((n30, n30), nodata, tip)
    reproject(a, q, src_transform=tr, src_crs=eqc, src_nodata=nodata, dst_transform=Affine(30, 0, -h, 0, -30, h), dst_crs=crs, dst_nodata=nodata, resampling=yontem)
    return q


@njit(cache=True)
def _satir_uc(q, g):
    """Her satırda [-g, g] penceresinin en büyüğü (van Herk / Gil-Werman); kenarda pencere kırpılır."""
    n0, n1 = q.shape
    w = 2 * g + 1
    s = np.empty_like(q)
    n = n1 + 2 * g
    u = (n + w - 1) // w * w
    a, ileri, geri = np.full(u, -np.inf), np.empty(u), np.empty(u)
    for i in range(n0):
        a[g:g + n1] = q[i]
        for j in range(u):
            ileri[j] = a[j] if j % w == 0 else max(ileri[j - 1], a[j])
        for j in range(u - 1, -1, -1):
            geri[j] = a[j] if j % w == w - 1 or j == u - 1 else max(geri[j + 1], a[j])
        for j in range(n1):
            s[i, j] = max(geri[j], ileri[j + w - 1])
    return s


@njit(cache=True)
def _birlestir(s, a, dy, r):
    n0, n1 = s.shape
    for i in range(n0):
        for j in range(n1):
            x = a[r + dy + i, r + j]
            if x > s[i, j]:
                s[i, j] = x


def disk_uc(z, r_m, px, enb):
    """olcum.disk_uc ile aynı sonuç; aynı genişlikteki satır süzgeci bir kez hesaplanır."""
    r = int(round(r_m / px))
    q = np.pad(z.astype(np.float64), r, mode="symmetric")
    if not enb:
        q = -q
    s = np.full(z.shape, -np.inf)
    grup = {}
    for dy in range(-r, r + 1):
        grup.setdefault(int(math.floor(math.sqrt(r * r - dy * dy))), []).append(dy)
    for g, l in grup.items():
        a = _satir_uc(q, g)
        for dy in l:
            _birlestir(s, a, dy, r)
    return s if enb else -s


def _d2(ad, deger):
    """Bir ölçünün beş vadiye ağırlıklı kare uzaklığı."""
    i = SIRA[ad]
    d = np.clip((P.DONUSUM[P.AGIRLIK[ad][1]](np.float64(deger)) - VB[:, i]) / PR["olcek"][i], -P.KIRPMA, P.KIRPMA)
    return PR["agirlik"][i] * (d if ad not in P.TEK_YON else np.minimum(d, 0)) ** 2


def blok_olc(la, lo, ust_sinir=UST_SINIR, kn=KN, yalniz=None):
    n60 = kn * CN + 2 * PN
    kenar, n30 = n60 * o.PX, n60 * 2
    z30 = oku("dem", la, lo, kenar, n30, Resampling.bilinear, -9999.0, np.float32)
    z30[z30 == -9999.0] = np.nan
    kotu30 = (oku("maske", la, lo, kenar, n30, Resampling.nearest, 255, np.uint8) != 0) | ~np.isfinite(z30)
    kotu30 |= (oku("bayrak", la, lo, kenar, n30, Resampling.nearest, 0, np.uint8) & 6) != 0
    kotu = kotu30.reshape(n60, 2, n60, 2).max(axis=(1, 3))
    kr = krater_maskesi(kraterler.yakin(la, lo, kenar), n60, o.PX)
    enl, boy = kare_merkezleri(la, lo) if kn == KN else (np.array([la]), np.array([lo]))
    S = np.full((kn * kn, len(ALAN)), np.nan)
    S[:, 0], S[:, 1], S[:, 2] = enl, boy, 0
    ic = [(slice(PN + i * CN, PN + (i + 1) * CN), slice(PN + j * CN, PN + (j + 1) * CN)) for i in range(kn) for j in range(kn)]
    kalan = []
    for q, w in enumerate(ic):
        S[q, 4] = kotu30[2 * w[0].start:2 * w[0].stop, 2 * w[1].start:2 * w[1].stop].mean()
        S[q, 5] = kr[w].mean()
        if S[q, 4] <= 0.10 and S[q, 5] <= 0.5:
            kalan.append(q)
    if yalniz is not None:
        kalan = [q for q in kalan if q in yalniz]
    if not kalan:
        return S
    z = o.hazirla(z30)
    gec = np.isfinite(z)
    zz = z if gec.all() else np.where(gec, z, np.nanmedian(z))
    olc_ = gec & ~(kotu | kr)
    gy, gx = np.gradient(zz, o.PX)
    egim = np.degrees(np.arctan(np.hypot(gx, gy)))
    fark = disk_uc(zz, o.R_YEREL, o.PX, True) - disk_uc(zz, o.R_YEREL, o.PX, False)
    top = {}

    def ele(q, ekle):
        top[q] = top.get(q, 0.0) + sum(_d2(k, x) for k, x in ekle.items())
        for k, x in ekle.items():
            S[q, ALAN.index(k)] = x
        S[q, 3] = 100 * math.exp(-math.sqrt(top[q].min()))
        S[q, 2] = 1
        return S[q, 3] >= ust_sinir

    k2 = []
    for q in kalan:
        w = ic[q]
        m = olc_[w]
        if m.sum() < 0.2 * CN * CN:
            continue                         # ölçülebilen alan az: uygun değil
        e = np.percentile(egim[w][m], [50, 90])
        if ele(q, dict(egim_p50=e[0], egim_p90=e[1], yerel_fark=np.median(fark[w][m]))):
            k2.append(q)
    if not k2:
        return S
    derin = disk_uc(disk_uc(zz, o.R_KAPAMA, o.PX, True), o.R_KAPAMA, o.PX, False) - zz
    plato = (egim < o.PLATO_EGIM) & (derin < o.VADI_DERINLIK) & (disk_uc(derin, o.R_PLATO, o.PX, True) >= o.PLATO_YUKSEK)
    enb, enk = disk_uc(zz, o.R_PLATO, o.PX, True), disk_uc(zz, o.R_PLATO, o.PX, False)
    bagil = (zz - enk) / np.maximum(enb - enk, 1.0)
    duz = (egim < o.PLATO_EGIM) & (enb - enk >= o.TABAN_FARK)
    konum = np.where(duz & (bagil > 0.6), 1, np.where(duz & (bagil < 0.3), -1, 0)).astype(np.int8)
    for q in k2:
        w = ic[q]
        m = olc_[w]
        ust, alt = int((konum[w][m] == 1).sum()), int((konum[w][m] == -1).sum())
        ek = dict(plato_orani=plato[w][m].mean(), duzluk_konumu=(ust - alt) / (ust + alt + 1))
        if not (derin[w][m] >= o.VADI_DERINLIK).any():      # vadi pikseli yoksa üç vadi ölçüsü kesin sıfırdır
            ek.update(vadi_derinlik=0.0, vadi_yogunluk=0.0, vadi_agi=0.0)
        if not ele(q, ek):
            continue
        p = (slice(w[0].start - PN, w[0].stop + PN), slice(w[1].start - PN, w[1].stop + PN))
        zp = np.ascontiguousarray(zz[p]).astype(np.float64)
        dolu, alici, sira = o._doldur_ve_yonlendir(zp)
        bir, duzen = o._birikim(dolu, alici, sira)
        kanal = (bir.reshape(zp.shape) * o.PX * o.PX >= o.HAVZA_ESIK) & (derin[p] >= o.VADI_DERINLIK)
        s = o.olc(zp, haric=(kotu | kr)[p], h=dict(z=zp, gecerli=gec[p], egim=egim[p], fark=fark[p], derin=derin[p], plato=plato[p], konum=konum[p],
                                                   kanal=kanal, alici=alici, duzen=duzen, cukur=dolu - zp))
        S[q, 3] = puan_k.puanla([s], PR)[0][0]
        S[q, 2] = 2
        S[q, 6:] = [s[k] for k in o.OLCUTLER]
    return S


def _dusuk_oncelik():
    if os.name == "nt":
        import ctypes
        k = ctypes.windll.kernel32
        k.GetCurrentProcess.restype = ctypes.c_void_p
        k.SetPriorityClass(ctypes.c_void_p(k.GetCurrentProcess()), 0x4000)      # normalin altı: başka işleri yavaşlatmasın


def _parca(a):
    ad, bl = a
    for deneme in range(3):
        # İndirme sürerken dosya büyür; açık dosya yalnız açıldığı andaki boyu görür. Her parçada yeniden açılır.
        while _ACIK:
            _ACIK.popitem()[1][0].close()
        try:
            S = np.stack([blok_olc(la, lo) for _, _, la, lo in bl])
            break
        except rasterio.errors.RasterioIOError as e:
            hata = repr(e.__cause__ or e)[:200]
            time.sleep(5)
    else:
        return ad, 0, hata
    g = CIKTI / f"{ad}.tmp.npz"
    np.savez_compressed(g, S=S.astype(np.float32), blok=np.array(bl), surum=SURUM)
    os.replace(g, CIKTI / f"{ad}.npz")
    return ad, len(bl), None


def yeni_ust(S):
    """Elenmiş karelerin bilinen ölçülerle beş vadiden birine göre ulaşabileceği en yüksek puan."""
    D = np.zeros((len(S), len(VB)))
    for k in (*UCUZ, *UCUZ2, "vadi_derinlik", "vadi_yogunluk", "vadi_agi"):
        x = S[:, ALAN.index(k)].astype(float)
        g = np.isfinite(x)
        D[g] += np.array([_d2(k, y) for y in x[g]]).reshape(-1, len(VB))
    return 100 * np.exp(-np.sqrt(D.min(1)))


def _tamamla(ad):
    """Eski (yalnız Göreme'ye göre elenmiş) parçayı beş vadiye göre tamamlar."""
    while _ACIK:
        _ACIK.popitem()[1][0].close()
    y = CIKTI / f"{ad}.npz"
    with np.load(y) as d:
        S, bl = d["S"], d["blok"]
    n = 0
    for b in range(len(S)):
        e = np.flatnonzero(S[b, :, 2] == 1)
        q = set(e[yeni_ust(S[b, e]) >= UST_SINIR].tolist()) if len(e) else set()
        if q:
            Y = blok_olc(bl[b, 2], bl[b, 3], yalniz=q)
            i = sorted(q)
            S[b, i] = Y[i]
            n += len(i)
    g = CIKTI / f"{ad}.tmp.npz"
    np.savez_compressed(g, S=S, blok=bl, surum=SURUM)
    os.replace(g, y)
    return ad, n


def eskiler():
    r = []
    for y in sorted(CIKTI.glob("k*_??.npz")):
        with np.load(y) as d:
            if "surum" not in d.files:
                r.append(y.stem)
    return r


def _halka(a):
    """Değişiklik 3: büyük krater halkasına değen blokları yeni maskeyle ölçer; eski ölçüm dosyada S_d2 olarak kalır."""
    ad, bl = a
    while _ACIK:
        _ACIK.popitem()[1][0].close()
    y = CIKTI / f"{ad}.npz"
    with np.load(y) as d:
        S, blok = d["S"].copy(), d["blok"]
    eski = S.copy()
    for b in bl:
        S[b] = blok_olc(blok[b, 2], blok[b, 3])
    g = CIKTI / f"{ad}.tmp.npz"
    np.savez_compressed(g, S=S, S_d2=eski, blok=blok, surum=5)
    os.replace(g, y)
    return ad, len(bl), int(((eski[:, :, 2] == 0) & (S[:, :, 2] > 0)).sum())


def halka_isleri():
    import maske4
    r = []
    for y in sorted(CIKTI.glob("k*_??.npz")):
        with np.load(y) as d:
            if int(d["surum"]) >= 5:
                continue
            bl = [i for i, b in enumerate(d["blok"]) if maske4.halkaya_degiyor(b[2], b[3], 67000)]
        if bl:
            r.append((y.stem, bl))
    return r


def halka(isci):
    assert not eskiler() and not yapilacak(bloklar()), "tarama bitmemiş"
    es, t0, n = halka_isleri(), time.time(), 0
    print(f"{len(es)} parça, {sum(len(b) for _, b in es)} blok yeniden ölçülecek", flush=True)
    with ProcessPoolExecutor(isci, initializer=_dusuk_oncelik) as h:
        for i, (ad, k, yeni) in enumerate(h.map(_halka, es), 1):
            n += yeni
            print(f"{ad} {k} blok, {i}/{len(es)}, yeni açılan kare {n}, {(time.time() - t0) / 60:.1f} dk", flush=True)
    print("halka bitti", flush=True)


def yapilacak(hepsi):
    """İndirilmiş kuşakların bitmemiş parçaları, ekvatordan kutuplara."""
    y = tv.KLASOR / "hazir.json"
    if not y.exists():
        return []
    alt, ust = json.loads(y.read_text())
    r = []
    for i in range(KUSAK):
        b = [x for x in hepsi if x[0] == i]
        if b[0][2] - 0.9 >= alt and b[0][2] + 0.9 <= ust:
            r += [(f"k{i:02d}_{j // 24:02d}", b[j:j + 24]) for j in range(0, len(b), 24)]
    r.sort(key=lambda a: abs(a[1][0][2]))
    return [a for a in r if not (CIKTI / f"{a[0]}.npz").exists()]


def main():
    CIKTI.mkdir(parents=True, exist_ok=True)
    isci = int(sys.argv[sys.argv.index("--isci") + 1]) if "--isci" in sys.argv else 3
    if "--halka" in sys.argv:
        return halka(isci)
    hepsi, t0, n, ardisik = bloklar(), time.time(), 0, 0
    with ProcessPoolExecutor(isci, initializer=_dusuk_oncelik) as h:
        while True:
            son = (tv.KLASOR / "indirme_bitti").exists()          # listeden önce bakılır ki son kuşaklar atlanmasın
            kal = yapilacak(hepsi)
            if not kal and son:
                break
            if not kal:
                time.sleep(30)
                continue
            for ad, k, hata in h.map(_parca, kal[:60]):
                n += k
                if hata:
                    print(f"{ad} OKUNAMADI, sonra yeniden denenecek: {hata}", flush=True)
                    ardisik += 1
                    if ardisik > 20:
                        raise SystemExit("çok sayıda parça okunamıyor, durduruldu")
                    continue
                ardisik = 0
                print(f"{ad} bitti, {n} blok, {(time.time() - t0) / n:.2f} sn/blok", flush=True)
        print("indirilmiş kuşakların hepsi tarandı", flush=True)
        es, t0 = eskiler(), time.time()
        for i, (ad, k) in enumerate(h.map(_tamamla, es), 1):
            print(f"{ad} tamamlandı ({k} kare), {i}/{len(es)}, {(time.time() - t0) / i:.1f} sn/parça", flush=True)
    print("tarama bitti", flush=True)


if __name__ == "__main__":
    main()
