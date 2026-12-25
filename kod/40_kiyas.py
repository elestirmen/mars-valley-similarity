"""On ölçülü puanın basit yöntemlerle kıyası (kurallar: kiyas_tanimi.md).

  python kod/40_kiyas.py --dondur      kuralların ve bu dosyanın özeti: cikti/dondurma_kiyas.json
  python kod/40_kiyas.py --orneklem    kareler: veri/kiyas/orneklem.npz (puana bakılmaz)
  python kod/40_kiyas.py --olc [i n]   on ölçü ve geomorphon dağılımları: veri/kiyas/olcum_*.npz (kesilirse kaldığı yerden sürer)
  python kod/40_kiyas.py --sonuc       cikti/kiyas.json, cikti/kiyas_kareler.csv
"""
import csv
import hashlib
import importlib
import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime

import numpy as np
from numba import njit
from rasterio.warp import Resampling
from scipy.stats import rankdata

import alanlar as A
import alanlar_v3 as A3
import kosum as K
import kraterler
import maske4 as M
import olcum as o
import puan as P
import puan_k as Q
import tarama as T
import veri as v
from veri import CIKTI, KOK, VERI

KLASOR = VERI / "kiyas"
N_SINAV, N_RASTGELE = 2000, 4000              # vadili / yakın vadisiz kare; rastgele kare
TOHUM = 20261226
YARICAP = (1200.0, 600.0, 3000.0)             # geomorphon görüş yarıçapı (m): asıl (Jasiewicz ve ark. 2013), iki duyarlılık
DUZLUK = 0.8                                  # derece (Jasiewicz ve ark. 2013)
FL, PK, RI, SH, SP, SL, HL, FS, VL, PT = range(10)
_ = 99
BICIM = np.array([                            # satır: alçalan yön sayısı, sütun: yükselen yön sayısı (Jasiewicz ve Stepinski 2013; GRASS r.geomorphon)
    [FL, FL, FL, FS, FS, VL, VL, VL, PT], [FL, FL, FS, FS, FS, VL, VL, VL, _], [FL, SH, SL, SL, HL, HL, VL, _, _],
    [SH, SH, SL, SL, SL, HL, _, _, _], [SH, SH, SP, SL, SL, _, _, _, _], [RI, RI, SP, SP, _, _, _, _, _],
    [RI, RI, RI, _, _, _, _, _, _], [RI, RI, _, _, _, _, _, _, _], [PK, _, _, _, _, _, _, _, _]])
NB = 10 + 55                                  # dağılım (10 biçim) + komşu biçim çiftleri (55)
OL = o.OLCUTLER
YONTEM = {                                    # ad: ölçülerin ağırlıkları (dönüşüm, ölçek ve başvuru puandakiyle aynı)
    "puan": {k: a for k, (a, _t) in P.AGIRLIK.items()},
    "eğim": {"egim_p50": 1.0},
    "yükselti farkı": {"yerel_fark": 1.0},
    "eğim + yükselti farkı": {"egim_p50": 0.5, "yerel_fark": 0.5},
    "on ölçü, eşit ağırlık": {k: 0.1 for k in P.AGIRLIK},
    "vadi ağı dışındaki dokuz ölçü": {k: a for k, (a, _t) in P._SURUM2.items()},
    "yalnız vadi ağı": {"vadi_agi": 1.0},
}
BASIT = ["eğim", "yükselti farkı", "eğim + yükselti farkı", "geomorphon"]


@njit(cache=True)
def geomorphon(z, px, r_m, esik_derece, k0, k1):
    """[k0, k1) karesindeki hücrelerin biçimi (Jasiewicz ve Stepinski 2013). Görüş çizgisi karenin dışına da uzanır."""
    dy = (-1, -1, -1, 0, 1, 1, 1, 0)
    dx = (1, 0, -1, -1, -1, 0, 1, 1)
    t = math.radians(esik_derece)
    n = z.shape[0]
    art, eks = np.zeros((k1 - k0, k1 - k0), np.int64), np.zeros((k1 - k0, k1 - k0), np.int64)
    for i in range(k0, k1):
        for j in range(k0, k1):
            for d in range(8):
                adim = px * math.sqrt(dy[d] ** 2 + dx[d] ** 2)
                ust, alt, u = -1e9, 1e9, 1
                while u * adim < r_m:
                    a, b = i + u * dy[d], j + u * dx[d]
                    if a < 0 or b < 0 or a >= n or b >= n:
                        break
                    s = (z[a, b] - z[i, j]) / (u * adim)
                    ust, alt = max(ust, s), min(alt, s)
                    u += 1
                if u == 1:
                    continue
                f = math.atan(ust) + math.atan(alt)       # makaledeki tanım: ayak ucu açısı - başucu açısı
                if f > t:
                    art[i - k0, j - k0] += 1
                elif f < -t:
                    eks[i - k0, j - k0] += 1
    return art, eks


def dagilim(z, haric, r_m, px=o.PX):
    """Çekirdekteki biçimlerin payı ve yan yana gelen biçim çiftlerinin payı; ölçüm dışı hücreler sayılmaz."""
    k = int(round((z.shape[0] * px - o.CEKIRDEK) / 2 / px))
    zz = np.where(np.isfinite(z), z, np.nanmedian(z))
    art, eks = geomorphon(zz.astype(np.float64), px, r_m, DUZLUK, k, z.shape[0] - k)
    b = BICIM[eks, art]
    ic = (np.isfinite(z) & ~haric)[k:z.shape[0] - k, k:z.shape[0] - k]
    h = np.bincount(b[ic], minlength=10).astype(float)
    c = np.zeros((10, 10))
    for x, y, w in ((b[:, 1:], b[:, :-1], ic[:, 1:] & ic[:, :-1]), (b[1:], b[:-1], ic[1:] & ic[:-1])):
        np.add.at(c, (np.minimum(x, y)[w], np.maximum(x, y)[w]), 1)
    c = c[np.triu_indices(10)]
    return np.r_[h / max(h.sum(), 1), c / max(c.sum(), 1)]


def wh(h, R):
    """Normalleştirilmiş Wave-Hedges benzerliği (Jasiewicz ve ark. 2013): kutuların min/max oranlarının ortalaması; ikisi de boş kutunun oranı 1."""
    b, k = np.maximum(h, R), np.minimum(h, R)
    return np.where(b > 0, k / np.where(b > 0, b, 1), 1.0).mean(-1)


def jsd(h, R):
    """Jensen-Shannon ıraksaması (bit): h (N x B), R (B)."""
    m = (h + R) / 2
    with np.errstate(divide="ignore", invalid="ignore"):
        f = lambda p: np.where(p > 0, p * np.log2(p / m), 0.0).sum(-1)
        return (f(h) + f(np.broadcast_to(R, h.shape))) / 2


o.disk_uc = T.disk_uc                          # aynı sonuç, daha hızlı


def _olc_pencere(z, haric):
    s = o.olc(z, haric=haric)
    return np.r_[[s[k] for k in OL], np.concatenate([dagilim(z, haric, r) for r in YARICAP])]


def olc72(la, lo):
    """72 m'lik yerel veriden tek kare; maskeler taramadakiyle aynı (tarama.blok_olc)."""
    n60 = T.CN + 2 * T.PN
    kenar, n30 = n60 * o.PX, n60 * 2
    z30 = T.oku("dem", la, lo, kenar, n30, Resampling.bilinear, -9999.0, np.float32)
    z30[z30 == -9999.0] = np.nan
    kotu = (T.oku("maske", la, lo, kenar, n30, Resampling.nearest, 255, np.uint8) != 0) | ~np.isfinite(z30)
    kotu |= (T.oku("bayrak", la, lo, kenar, n30, Resampling.nearest, 0, np.uint8) & 6) != 0
    kr = M.krater_maskesi(kraterler.yakin(la, lo, kenar), n60, o.PX)
    return _olc_pencere(o.hazirla(z30), kotu.reshape(n60, 2, n60, 2).max(axis=(1, 3)) | kr)


def olc_mars36(la, lo):
    w = v.mars_penceresi(la, lo)
    _k, kotu, kr = M.mars_maskeleri(la, lo, w)
    return _olc_pencere(o.hazirla(w["z"]), kotu | kr)


def olc_dunya(la, lo):
    z = o.hazirla(o.mesa_gibi(v.dunya_penceresi(la, lo)["z"]))
    return _olc_pencere(z, np.zeros(z.shape, bool))


def _is(a):
    try:
        return {"72": olc72, "36": olc_mars36, "dunya": olc_dunya}[a[0]](a[1], a[2])
    except Exception as e:                    # okunamayan kare sayılır ve yazılır
        print("OKUNAMADI", a, repr(e)[:120], flush=True)
        return np.full(len(OL) + NB * len(YARICAP), np.nan)


def dunya_yerleri():
    """22_kapadokya_sinavi.py'nin Dünya sınavındaki yerler; 'ara' ve başvurudaki yerler alınmaz."""
    S4 = importlib.import_module("22_kapadokya_sinavi")
    L = [*A.DUNYA_SINAMA, *A.DUNYA_SINAMA2, *A3.DUNYA_SINAMA3, *S4.YENI]
    return [x for x in L if not (x[0] in ("Ihlara", "Soğanlı") or x[0].startswith("Damsa") or "ara" == x[3])]


def orneklem():
    from scipy.spatial import cKDTree
    d, r = np.load(VERI / "tarama_kareleri.npz"), np.random.default_rng(TOHUM)
    S, vk = d["S"].astype(float), d["harita_km"]
    a, b = np.radians(S[:, 0]), np.radians(S[:, 1])
    X = np.c_[np.cos(a) * np.cos(b), np.cos(a) * np.sin(b), np.sin(a)]
    pil = np.array([(float(s["enlem"]), float(s["boylam"])) for s in csv.DictReader(open(CIKTI / "mars_v3.csv", encoding="utf-8-sig"))])
    pa, pb = np.radians(pil[:, 0]), np.radians(pil[:, 1])
    uzak = cKDTree(np.c_[np.cos(pa) * np.cos(pb), np.cos(pa) * np.sin(pb), np.sin(pa)]).query(X)[0] > 20 / 3396.19
    tek = ((S[:, 1] + 180) % 360 // 30).astype(int) % 2 == 1
    yakin = cKDTree(X[vk >= 4]).query(X)[0] < 150 / 3396.19
    ok = (S[:, 2] > 0) & (np.abs(S[:, 1]) < 179.7)
    sec = lambda m, n: r.choice(np.flatnonzero(m), n, replace=False)
    g = dict(vadili=sec(ok & tek & uzak & (vk >= 4), N_SINAV), vadisiz=sec(ok & tek & uzak & (vk == 0) & yakin, N_SINAV), rastgele=sec(ok & tek, N_RASTGELE))
    yon = {k: S[ok & ~tek & m][:, [T.ALAN.index(x) for x in ("egim_p50", "yerel_fark")]] for k, m in (("vadili", vk >= 4), ("vadisiz", (vk == 0) & yakin))}
    KLASOR.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(KLASOR / "orneklem.npz", **g, **{f"{k}_yer": np.c_[S[i, :2], vk[i]] for k, i in g.items()}, **{f"yon_{k}": x for k, x in yon.items()})
    print({k: len(x) for k, x in g.items()}, "havuz", int((ok & tek & uzak & (vk >= 4)).sum()), int((ok & tek & uzak & (vk == 0) & yakin).sum()), int((ok & tek).sum()))


def isler():
    """{küme: [(tür, enlem, boylam), ...]}; beş pencereli yerlerde pencereler art arda."""
    L = [tuple(x) for x in json.load(open(CIKTI / "kor_benzerlik_sirasi.json", encoding="utf8"))["kareler"]]
    s = {"vadiler": [("dunya", *n) for x in Q.VADILER for n in A.bes_pencere(*x[1:])],
         "dunya": [("dunya", *n) for x in dunya_yerleri() for n in A.bes_pencere(x[1], x[2])],
         "goz": [("36", *n) for x in L if x[2] == "mars" for n in A.bes_pencere(x[3], x[4], v.R_MARS / 1000)]}
    if (KLASOR / "orneklem.npz").exists():
        d = np.load(KLASOR / "orneklem.npz")
        s.update({k: [("72", *map(float, x[:2])) for x in d[f"{k}_yer"]] for k in ("vadili", "vadisiz", "rastgele")})
    return s


def olc(isci=3):
    t0, W = time.time(), isler()
    with ProcessPoolExecutor(isci, initializer=T._dusuk_oncelik) as h:
        for ad, L in W.items():
            sira = sorted(range(len(L)), key=lambda i: (round(-L[i][1], 0), L[i][2])) if L[0][0] == "72" else list(range(len(L)))
            for p in range(0, len(L), 500):
                y = KLASOR / f"olcum_{ad}_{p // 500:02d}.npz"
                if y.exists():
                    continue
                i = sira[p:p + 500]
                X = np.array(list(h.map(_is, [L[j] for j in i], chunksize=5)))
                g = KLASOR / f"{y.stem}.tmp.npz"
                np.savez_compressed(g, i=np.array(i), X=X.astype(np.float32))
                os.replace(g, y)
                print(f"{y.stem} {len(i)} kare, {time.time() - t0:.0f} sn", flush=True)
    print("ölçüm bitti", flush=True)


def topla(ad, n):
    X = np.full((n, len(OL) + NB * len(YARICAP)), np.nan)
    for y in sorted(KLASOR.glob(f"olcum_{ad}_??.npz")):
        d = np.load(y)
        X[d["i"]] = d["X"]
    return X


def bes(X):
    return X.reshape(-1, 5, X.shape[1])


class Yontemler:
    """Her yöntemin, bir karenin beş vadiden en çok benzediğine benzerliği (büyük = benzer)."""

    def __init__(self, Xv):
        self.p = json.loads(Q.PARAM.read_text(encoding="utf8"))
        h = np.nanmean(bes(Xv)[:, :, len(OL):], 1)                       # vadinin dağılımı: beş pencerenin ortalaması
        self.R = [h[:, i * NB:(i + 1) * NB] for i in range(len(YARICAP))]

    def __call__(self, X):
        D = np.array([[P.DONUSUM[P.AGIRLIK[k][1]](np.float64(x)) for k, x in zip(OL, s)] for s in X[:, :len(OL)]])
        s = {}
        for ad, w in YONTEM.items():
            p = dict(self.p, agirlik=[w.get(k, 0.0) / sum(w.values()) for k in self.p["olcut"]])
            j = [i for i, k in enumerate(self.p["olcut"]) if k in w]
            s[ad] = 100 * np.exp(-np.sqrt(Q.uzakliklar(D, p, list(p["vadiler"]), j).min(1)))
        for i, r in enumerate(YARICAP):
            h = X[:, len(OL) + i * NB:len(OL) + (i + 1) * NB]
            bos = ~np.isfinite(h).all(1)
            ek = "" if i == 0 else f", {r:.0f} m"
            s["geomorphon" + ek] = np.where(bos, np.nan, 100 * np.max([wh(h[:, 10:], R[10:]) for R in self.R[i]], 0))
            if i == 0:
                s["geomorphon, Jensen-Shannon"] = 100 * (1 - np.min([jsd(h[:, 10:], R[10:]) for R in self.R[i]], 0))
                s["geomorphon, yalnız biçim payları"] = 100 * (1 - np.min([jsd(h[:, :10], R[:10]) for R in self.R[i]], 0))
        return s


def auc(a, b):
    r = rankdata(np.r_[a, b])
    return float((r[:len(a)].sum() - len(a) * (len(a) + 1) / 2) / (len(a) * len(b)))


def spearman(x, y):
    x, y = rankdata(x), rankdata(y)
    return float(np.corrcoef(x, y)[0, 1]) if x.std() > 0 and y.std() > 0 else 0.0


def ust_pay(q, dogru, n):
    """En yüksek n karede doğru olanların payı; eşit değerler ortalamayla paylaşılır."""
    e = np.sort(q)[::-1][n - 1]
    u, t = q > e, q == e
    return float((dogru[u].sum() + (n - u.sum()) * dogru[t].mean()) / n)


def karar(fark, alt, ust, pay=0.02):
    if ust < 0:
        return "basit yöntem daha iyi"
    if alt <= 0:
        return "ayırt edilemedi"
    return "puan daha iyi" if fark >= pay else "puan daha iyi, ama fark önemsiz"


def hucre(yer):
    return (np.floor((yer[:, 0] + 90) / 5) * 1000 + np.floor((yer[:, 1] + 180) / 5)).astype(int)


def sonuc():
    denetle()
    W, d = isler(), np.load(KLASOR / "orneklem.npz")
    X = {k: topla(k, len(L)) for k, L in W.items()}
    Y = Yontemler(X["vadiler"])
    c = {"okunamayan": {k: int(np.isnan(x[:, 0]).sum()) for k, x in X.items()}}
    # 1. Vadi sınaması
    q = Y(np.vstack([X["vadili"], X["vadisiz"]]))
    yer, vadi = np.vstack([d["vadili_yer"], d["vadisiz_yer"]]), np.r_[np.ones(N_SINAV, bool), np.zeros(N_SINAV, bool)]
    g = np.all([np.isfinite(x) for x in q.values()], 0)
    q, yer, vadi = {k: x[g] for k, x in q.items()}, yer[g], vadi[g]
    ad = list(q)
    M_ = np.array([q[k] for k in ad])

    def f(i):
        a = np.array([auc(m[vadi[i]], m[~vadi[i]]) for m in M_[:, i]])
        return np.r_[a, a[0] - a]
    n, t = len(ad), f(np.arange(len(vadi)))
    with ProcessPoolExecutor(3) as h:
        s = np.vstack(list(h.map(_boot_auc, [(M_, vadi, hucre(yer), TOHUM + k, 1000) for k in range(10)])))
    a95, a98 = np.percentile(s, [2.5, 97.5], axis=0), np.percentile(s, [0.625, 99.375], axis=0)
    c["vadi_sinamasi"] = {"vadili": int(vadi.sum()), "vadisiz": int((~vadi).sum()), "hucre": len(np.unique(hucre(yer))), "yontem": {k: dict(
        auc=round(t[i], 3), aralik=[round(float(z), 3) for z in a95[:, i]], puanin_ustunlugu=round(t[n + i], 3), fark_aralik95=[round(float(z), 3) for z in a95[:, n + i]],
        fark_aralik98_75=[round(float(z), 3) for z in a98[:, n + i]], ilk200_vadili=round(100 * ust_pay(q[k], vadi, 200), 1),
        **({"karar": karar(t[n + i], *a98[:, n + i])} if k in BASIT else {})) for i, k in enumerate(ad)}}
    yon = {}
    for j, k in enumerate(("egim_p50", "yerel_fark")):
        isaret = 1 if auc(d["yon_vadili"][:, j], d["yon_vadisiz"][:, j]) >= 0.5 else -1
        ham = np.r_[X["vadili"][:, OL.index(k)], X["vadisiz"][:, OL.index(k)]][g] * isaret
        yon[k] = dict(yon="büyük olan" if isaret > 0 else "küçük olan", auc=round(auc(ham[vadi], ham[~vadi]), 3))
    c["vadi_sinamasi"]["ham_olcu"] = yon
    # 2. Rastgele kareler: en benzer yüzde 2
    q = Y(X["rastgele"])
    vk, g = d["rastgele_yer"][:, 2], np.all([np.isfinite(x) for x in q.values()], 0)
    m = int(round(0.02 * g.sum()))
    ilk = {k: set(np.argsort(-x[g], kind="stable")[:m].tolist()) for k, x in q.items()}
    c["rastgele"] = {"kare": int(g.sum()), "ust_sayi": m, "butun_vadili_yuzde": round(100 * float((vk[g] >= 4).mean()), 1), "yontem": {
        k: dict(ust_vadili_yuzde=round(100 * ust_pay(x[g], vk[g] >= 4, m), 1), puanla_ortak_yuzde=round(100 * len(ilk[k] & ilk["puan"]) / m, 1), puanla_sira=round(spearman(x[g], q["puan"][g]), 3)) for k, x in q.items()}}
    # 3. Dünya sınaması
    D = dunya_yerleri()
    q = {k: np.nanmedian(x.reshape(-1, 5), 1) for k, x in Y(X["dunya"]).items()}
    iyi = np.array([x[3] == "yüksek" for x in D])
    c["dunya"] = {"benzer": [x[0] for x, b in zip(D, iyi) if b], "benzemez": [x[0] for x, b in zip(D, iyi) if not b], "yontem": {
        k: dict(auc=round(auc(x[iyi], x[~iyi]), 3), tam_ayrim=bool(x[iyi].min() > x[~iyi].max()), en_dusuk_benzer=round(float(x[iyi].min()), 1), en_yuksek_benzemez=round(float(x[~iyi].max()), 1)) for k, x in q.items()}}
    # 4. Görünüş sınaması
    c["gorunus"], satir = gorunus(Y(X["goz"]), {k: x for k, x in goz_puanlari().items()})
    json.dump(c, open(CIKTI / "kiyas.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
    with open(CIKTI / "kiyas_kareler.csv", "w", newline="", encoding="utf-8-sig") as h:
        w = csv.DictWriter(h, list(satir[0]))
        w.writeheader()
        w.writerows(satir)
    print("yazıldı: cikti/kiyas.json")


def _boot_auc(a):
    M_, vadi, kume, tohum, B = a
    r = np.random.default_rng(tohum)
    _ad, g = np.unique(kume, return_inverse=True)
    uye = np.split(np.argsort(g, kind="stable"), np.cumsum(np.bincount(g))[:-1])
    s = []
    for _i in range(B):
        i = np.concatenate([uye[k] for k in r.integers(0, len(uye), len(uye))])
        u, w = vadi[i], [m[i] for m in M_]
        b = np.array([auc(x[u], x[~u]) for x in w])
        s.append(np.r_[b, b[0] - b])
    return np.array(s)


def goz_puanlari():
    """140 Mars karesi, kor_benzerlik_sirasi.json'daki sırayla: grup, ad ve iki yapay zekânın ortalaması."""
    R = {s["ad"]: s for s in csv.DictReader(open(CIKTI / "kor_benzerlik.csv", encoding="utf-8-sig"))}
    L = [x for x in json.load(open(CIKTI / "kor_benzerlik_sirasi.json", encoding="utf8"))["kareler"] if x[2] == "mars"]
    return dict(ad=[x[1] for x in L], grup=np.array([x[0] for x in L]), goz=np.array([(float(R[x[1]]["claude"]) + float(R[x[1]]["codex"])) / 2 for x in L]))


def gorunus(q5, G, B=10000):
    """Yöntemlerin sırası, gözle verilen benzerliğin sırasını tutuyor mu? İnsan puanları gelince aynı işlev onlarla çağrılır (41_etiketleme_cozumleme.py)."""
    q = {k: np.nanmedian(x.reshape(-1, 5), 1) for k, x in q5.items()}
    y, r40 = G["goz"], G["grup"] != "ilk100"
    ad, r, c = list(q), np.random.default_rng(TOHUM), {}
    for kume, m in (("rastgele 40", r40), ("ilk 100", ~r40), ("140 karenin hepsi", np.ones(len(y), bool))):
        i0 = np.flatnonzero(m & np.all([np.isfinite(x) for x in q.values()], 0))
        t = np.array([spearman(q[k][i0], y[i0]) for k in ad])
        s = []
        for _i in range(B if kume == "rastgele 40" else 2000):
            i = r.choice(i0, len(i0))
            b = np.array([spearman(q[k][i], y[i]) for k in ad])
            s.append(np.r_[b, b[0] - b])
        a95, a98 = np.percentile(s, [2.5, 97.5], axis=0), np.percentile(s, [0.625, 99.375], axis=0)
        n = len(ad)
        c[kume] = {"kare": len(i0), "yontem": {k: dict(sira_bagintisi=round(t[j], 3), aralik=[round(float(z), 3) for z in a95[:, j]], puanin_ustunlugu=round(t[0] - t[j], 3),
                   fark_aralik98_75=[round(float(z), 3) for z in a98[:, n + j]], **({"karar": karar(t[0] - t[j], *a98[:, n + j], 0.05)} if k in BASIT and kume == "rastgele 40" else {})) for j, k in enumerate(ad)}}
    return c, [dict(ad=a, grup=g, goz=e, **{k: round(float(q[k][i]), 2) for k in ad}) for i, (a, g, e) in enumerate(zip(G["ad"], G["grup"], y))]


DONUK = ["kiyas_tanimi.md", "kod/40_kiyas.py"]
_ozet = lambda f: hashlib.sha256((KOK / f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def dondur():
    json.dump(dict(zaman=datetime.now().isoformat(timespec="seconds"), sha256={f: _ozet(f) for f in DONUK}), open(CIKTI / "dondurma_kiyas.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
    print("donduruldu:", *DONUK)


def denetle():
    k = json.load(open(CIKTI / "dondurma_kiyas.json", encoding="utf8"))["sha256"]
    f = [x for x, h in k.items() if _ozet(x) != h]
    print("kıyas dondurması, değişen dosya:", f or "yok")
    assert not f


if __name__ == "__main__":
    {"--dondur": dondur, "--orneklem": orneklem, "--olc": olc, "--sonuc": sonuc}[sys.argv[1]]()
