"""Genişletilmiş stereo denetimi (kurallar: stereo_tanimi.md, özetleri cikti/dondurma_stereo.json).

  python kod/35_stereo_genis.py --yokla    eşiği geçen karelerin üstündeki model dosyaları hâlâ depoda mı (yalnız başlık istenir)
  python kod/35_stereo_genis.py --ornek    stereo kataloğunun karelerle örtüşmesi ve tohumlu örnek: cikti/stereo_genis_ornek.json (puan ölçülmez)
  python kod/35_stereo_genis.py --dondur   kuralların, örneğin ve kodun özetleri (indirmeden önce, bir kez)
  python kod/35_stereo_genis.py --indir    stereo ve MESA pencereleri, en çok 6 bağlantı: veri/stereo_genis/pencere
  python kod/35_stereo_genis.py --olc      eş ölçüm: cikti/stereo_genis.csv
  python kod/35_stereo_genis.py --ozet     sayılar: cikti/stereo_genis.json

Girdiler (veri/stereo_genis): katalog_ctx.json (USGS CTX stereo modelleri, STAC), pedr_field_matches.csv ve test_pairs.txt (MESA'nın açık kod deposundan;
MESA'nın eğitim ve sınama arşivindeki stereo görüntülerin adları).
"""
import csv
import hashlib
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

os.environ["GDAL_HTTP_MULTIRANGE"] = "SERIAL"              # her iş parçacığı tek bağlantı kullansın
import numba as nb
import numpy as np
import rasterio
from rasterio.warp import Resampling
from scipy import ndimage as ndi

import kosum as K
import maske4 as M
import olcum as o
import puan as P
import puan_k as Q
import veri as v
from veri import CIKTI, KOK, VERI

G = VERI / "stereo_genis"
ORNEK, CSV, JSON, DONMUS = CIKTI / "stereo_genis_ornek.json", CIKTI / "stereo_genis.csv", CIKTI / "stereo_genis.json", CIKTI / "dondurma_stereo.json"
DONUK = ["stereo_tanimi.md", "kod/35_stereo_genis.py", "cikti/stereo_genis_ornek.json", "kod/olcum.py", "kod/puan.py", "kod/puan_k.py", "kod/maske4.py", "kod/kosum.py",
         "kod/kraterler.py", "kod/veri.py", "cikti/puan_parametreleri_k.json"]
GUCLU = json.load(open(CIKTI / "kapadokya_sinavi.json", encoding="utf8"))["guclu"]                      # 36 m ve stereo puanı için
KABA = json.load(open(CIKTI / "tarama_ozeti.json", encoding="utf8"))["guclu"]["esik"]                    # 72 m'lik kaba tarama puanı için
KATMAN = [("85+", 85.0, 101.0, 60), ("80-85", 80.0, 85.0, 100), ("eşik-80", KABA, 80.0, 170), ("60-eşik", 60.0, KABA, 80), ("45-60", 45.0, 60.0, 60), ("<45", -9.0, 45.0, 40)]
GECEN = ("85+", "80-85", "eşik-80")
TOHUM, YEDEK = 35, 0.25
CIFT = 80                                                 # ortak görüntüsü olmayan iki modelle ölçülecek kare: stereonun kendi oynaklığı
ORTME = {"örnek": 0.90, "çift": 0.80}                     # ayak izinin 18 km'lik pencereyi en az örtme payı
ARA_KM, ESKI_KM = 30.0, 20.0                              # aynı gruptan seçilenler arası; daha önce bakılmış yerlere uzaklık
DOLU_CEKIRDEK, DOLU_PENCERE = 0.95, {"örnek": 0.80, "çift": 0.70}     # indirilen modelde veri bulunan en az pay
SUZGEC, KAPADOKYA = (290.0, 1.75), (530.0, 0.95)          # genlik eğrileri 1 / (1 + (L0/L)^p): MESA'nın ölçülen yumuşaklığı; Kapadokya'ya uygulanan (olcum.mesa_gibi)
C, KM, KENAR = K.CEKIRDEK_PX, 59.2747, 18000.0
kisa = lambda s: "_".join(s.split("_")[:3])


# ------------------------------------------------------------------------------------------------ örnek
@nb.njit(cache=True)
def _icinde(px, py, X, Y, a, b):
    c, j = False, b - 1
    for i in range(a, b):
        if (Y[i] > py) != (Y[j] > py) and px < (X[j] - X[i]) * (py - Y[i]) / (Y[j] - Y[i]) + X[i]:
            c = not c
        j = i
    return c


@nb.njit(cache=True)
def _pay(px, py, h, n, X, Y, a, b):
    """Kenarı 2h km olan karenin çokgen içinde kalan payı (n x n nokta)."""
    cs, s = math.cos(math.radians(py)), 0
    for i in range(n):
        for j in range(n):
            s += _icinde(px + (-h + 2 * h * j / (n - 1)) / (KM * cs), py + (-h + 2 * h * i / (n - 1)) / KM, X, Y, a, b)
    return s / (n * n)


@nb.njit(cache=True)
def _ortus(X, Y, bas, sahip, la, lo):
    """(kare, model, çekirdek payı, pencere payı): çekirdeğinin en az %90'ı bir modelin ayak izinde kalan kareler. la sıralı olmalı."""
    T = []
    S = []
    F = []
    H = []
    for s in range(len(sahip)):
        a, b = bas[s], bas[s + 1]
        x0, x1 = X[a:b].min(), X[a:b].max()
        if x1 - x0 > 10:                          # 180 derece sınırını aşan ayak izi
            continue
        for i in range(np.searchsorted(la, Y[a:b].min()), np.searchsorted(la, Y[a:b].max())):
            if x0 <= lo[i] <= x1 and _icinde(lo[i], la[i], X, Y, a, b):
                f = _pay(lo[i], la[i], 4.2, 9, X, Y, a, b)
                if f >= 0.9:
                    T.append(i)
                    S.append(sahip[s])
                    F.append(f)
                    H.append(_pay(lo[i], la[i], 9.0, 13, X, Y, a, b))
    return np.array(T), np.array(S), np.array(F), np.array(H)


def _birim(la, lo):
    a, b = np.radians(la), np.radians(lo)
    return 3389.5 * np.c_[np.cos(a) * np.cos(b), np.cos(a) * np.sin(b), np.sin(a)]


def arsiv():
    """MESA'nın stereo arşivinde (eğitim + sınama) adı geçen CTX görüntüleri."""
    r = {kisa(x["ortho"]) for x in csv.DictReader(open(G / "pedr_field_matches.csv", encoding="utf8"))}
    return r | {g for s in open(G / "test_pairs.txt") for g in re.findall(r"[A-Z]\d\d_\d{6}_\d{4}", s)}


def yerinde(adresler):
    """Katalogda olup depodan silinmiş modeller var. Yalnız başlık istenir; sonuç saklanır: adres -> yerinde mi."""
    yol = G / "adres_yoklama.json"
    b = json.load(open(yol)) if yol.exists() else {}

    def sor(u):
        for d in range(4):
            try:
                with urllib.request.urlopen(urllib.request.Request(u, method="HEAD"), timeout=30) as r:
                    return r.status == 200
            except urllib.error.HTTPError as e:
                if e.code in (403, 404):
                    return False
            except OSError:
                pass
            time.sleep(1 + d)
        raise RuntimeError("yanıt yok: " + u)

    yeni = [u for u in adresler if u not in b]
    if yeni:
        with ThreadPoolExecutor(6) as h:
            b |= dict(zip(yeni, h.map(sor, yeni)))
        json.dump(b, open(yol, "w"))
    return b


def ornek(yalniz_yokla=False):
    kat = json.load(open(G / "katalog_ctx.json"))
    cift = [tuple(kisa(x) for x in k["id"].split("__")) for k in kat]
    d = np.load(VERI / "tarama_kareleri.npz")
    S, q, hkm = d["S"][:, :3].astype(float), d["puan"].astype(float), d["harita_km"].astype(float)
    uy = np.flatnonzero((S[:, 2] > 0) & (np.abs(S[:, 1]) < 179.7))
    uy = uy[np.argsort(S[uy, 0], kind="stable")]
    X, Y, sahip, bas = [], [], [], [0]
    for m, k in enumerate(kat):
        g = k["geo"]
        for p in ([g["coordinates"][0]] if g["type"] == "Polygon" else [p[0] for p in g["coordinates"]]):
            p = np.array(p)[:, :2]
            X.append(p[:, 0]), Y.append(p[:, 1]), sahip.append(m), bas.append(bas[-1] + len(p))
    T, m, f, h = _ortus(np.concatenate(X), np.concatenate(Y), np.array(bas), np.array(sahip), S[uy, 0], S[uy, 1])
    T, ars, mod, gor = uy[T], arsiv(), defaultdict(list), defaultdict(set)
    for t, a, b, c in zip(T, m, f, h):
        gor[t] |= set(cift[a]) & ars
        if b >= 1 and c >= ORTME["çift"]:
            mod[t].append((-round(float(c), 4), kat[a]["id"], int(a)))
    # Daha önce bakılan yerler: ilk 100'ün tamamı ve pilotta stereo puanı görülen yer
    eski = [(float(s["enlem"]), float(s["boylam"])) for s in csv.DictReader(open(CIKTI / "tarama_siralama.csv", encoding="utf-8-sig"))]
    eski += [(float(s["enlem"]), float(s["boylam"])) for s in csv.DictReader(open(CIKTI / "mars_v3.csv", encoding="utf-8-sig"))
             if s["ad"] in {x["ad"] for x in csv.DictReader(open(CIKTI / "stereo_v3.csv", encoding="utf-8-sig"))}]
    E, r = _birim(*np.array(eski).T), np.random.default_rng(TOHUM)
    url = lambda a: kat[a]["var"].get("geoid_adjusted_dem") or kat[a]["var"]["dtm"]
    temiz = lambda t: not gor[t] and np.linalg.norm(E - _birim(S[t, 0], S[t, 1]), axis=1).min() >= ESKI_KM
    kayit = lambda t, ad, grup, katman, n, L: dict(ad=ad, grup=grup, katman=katman, sira=n, enlem=round(float(S[t, 0]), 5), boylam=round(float(S[t, 1]), 5), kaba_puan=round(float(q[t]), 2),
                                                   harita_km=round(float(hkm[t]), 1), arsiv=len(gor[t]), modeller=[dict(id=y[1], ortme=-y[0], url=url(y[2])) for y in L])
    ust = [t for t in sorted(mod) if q[t] >= KABA and temiz(t)]
    bil = yerinde(sorted({url(y[2]) for t in ust for y in mod[t]}))
    print("eşiği geçen karelerin modelleri:", len({y[1] for t in ust for y in mod[t]}), "dosyası olmayan", len({y[1] for t in ust for y in mod[t] if not bil[url(y[2])]}), flush=True)
    if yalniz_yokla:
        return

    def var(y):
        if url(y[2]) not in bil:
            bil.update(yerinde([url(y[2])]))
        return bil[url(y[2])]

    cik, say, kul, sec = [], {}, set(), np.zeros((0, 3))
    for ad, a, b, kota in KATMAN:
        g = (q >= a) & (q < b) & (S[:, 2] > 0)
        ort = np.array(sorted(t for t in mod if g[t] and -min(mod[t])[0] >= ORTME["örnek"]), int)
        cer, n = [t for t in ort if temiz(t)], 0
        for t in r.permutation(cer):
            x = _birim(S[t, 0], S[t, 1])
            if n == math.ceil(kota * (1 + YEDEK)) or (len(sec) and np.linalg.norm(sec - x, axis=1).min() < ARA_KM):
                continue
            # pencereyi en çok örten, kullanılmamış ve dosyası yerinde olan model
            y = next((y for y in sorted(mod[t]) if -y[0] >= ORTME["örnek"] and frozenset(cift[y[2]]) not in kul and var(y)), None)
            if y is None:
                continue
            kul.add(frozenset(cift[y[2]]))
            sec, n = np.vstack([sec, x]), n + 1
            cik.append(kayit(t, f"S{len(cik) + 1:03d}", "örnek", ad, n, [y]))
        say[ad] = dict(butun_mars=int(g.sum()), model_altinda=len(ort), arsivsiz=len(cer), secilen=n, kota=kota)
        print(ad, say[ad], flush=True)
    # Eşiği geçen katmanlardan, ortak görüntüsü olmayan iki modeli bulunan kareler; iki modelin sırası rastgele
    cer, n, sec = {}, 0, np.zeros((0, 3))
    for t in ust:
        L = [y for y in sorted(mod[t]) if var(y)]
        cer[t] = next(([a, b] for i, a in enumerate(L) for b in L[i + 1:] if not set(cift[a[2]]) & set(cift[b[2]])), None)
    cer = {t: L for t, L in cer.items() if L}
    for t in r.permutation(sorted(cer)):
        x = _birim(S[t, 0], S[t, 1])
        if n < math.ceil(CIFT * (1 + YEDEK)) and (not n or np.linalg.norm(sec - x, axis=1).min() >= ARA_KM):
            sec, n = np.vstack([sec, x]), n + 1
            cik.append(kayit(t, f"C{n:03d}", "çift", "çift", n, [cer[t][i] for i in r.permutation(2)]))
    say["çift"] = dict(arsivsiz=len(cer), secilen=n, kota=CIFT)
    print("çift", say["çift"], flush=True)
    # İlk 100'de daha önce modeli bulunan yerler: ayrı grup, örneğe girmez
    yer = {s["ad"]: s for s in csv.DictReader(open(CIKTI / "tarama_siralama.csv", encoding="utf-8-sig"))}
    kim = {k["id"]: a for a, k in enumerate(kat)}
    for s in csv.DictReader(open(CIKTI / "tarama_stereo.csv", encoding="utf-8-sig")):
        y, a = yer[s["ad"]], kim[s["kimlik"]]
        t = np.argmin(np.linalg.norm(_birim(S[:, 0], S[:, 1]) - _birim(float(y["enlem"]), float(y["boylam"])), axis=1))
        if cik[-1]["ad"] == s["ad"]:
            cik[-1]["modeller"].append(dict(id=s["kimlik"], ortme=None, url=url(a)))
        else:
            cik.append(dict(ad=s["ad"], grup="liste", katman="liste", sira=int(s["ad"][1:]), enlem=float(y["enlem"]), boylam=float(y["boylam"]), kaba_puan=float(y["kaba_puan"]),
                            harita_km=float(y["harita_vadi_km"]), arsiv=len(gor[t]), modeller=[dict(id=s["kimlik"], ortme=None, url=url(a))]))
    json.dump(dict(tohum=TOHUM, katalog=len(kat), arsiv_goruntusu=len(ars), modelin_altindaki_kare=len(mod), katmanlar=say, kareler=cik), open(ORNEK, "w", encoding="utf8"), ensure_ascii=False, indent=0)
    print("model altında", len(mod), "kare;", {g: sum(x["grup"] == g for x in cik) for g in ("örnek", "çift", "liste")}, "(yedekler içinde)")


# --------------------------------------------------------------------------------------------- dondurma
def ozetler():
    return {k: hashlib.sha256((KOK / k).read_bytes().replace(b"\r\n", b"\n")).hexdigest() for k in DONUK}


def dondur():
    assert not DONMUS.exists(), "zaten dondurulmuş"
    json.dump(dict(tarih=time.strftime("%Y-%m-%d %H:%M"), sha256=ozetler()), open(DONMUS, "w", encoding="utf8"), ensure_ascii=False, indent=1)
    print("donduruldu:", *DONUK)


def denetle():
    d = json.load(open(DONMUS, encoding="utf8"))["sha256"]
    f = [k for k, h in ozetler().items() if d.get(k) != h]
    assert not f, f"dondurulmuş dosya değişmiş: {f}"


# --------------------------------------------------------------------------------------------- pencereler
def pencere(k, j):
    """Örneğin j. stereo modelinden, veri.uzak_dem_penceresi ile aynı yoldan 18 km'lik 30 m ızgara."""
    if k["grup"] == "liste":
        return v.uzak_dem_penceresi(k["modeller"][j]["url"], k["enlem"], k["boylam"])
    yol = G / "pencere" / f"{k['ad']}_{j}.npz"
    if not yol.exists():
        crs = v.yerel_crs("mars", k["enlem"], k["boylam"])
        n, tr = v.yerel_izgara(KENAR, o.PX_HAM)
        for d in range(3):
            try:
                with rasterio.open(k["modeller"][j]["url"]) as s:
                    a, t = v._pencere_oku(s, s.crs, crs, KENAR)
                    nd, res, ck = s.nodata if s.nodata is not None else -32767.0, abs(s.transform.a), s.crs
                break
            except rasterio.errors.RasterioIOError:
                if d == 2:
                    raise
                time.sleep(3 + 5 * d)
        a = a.astype(np.float32)
        a[(a == np.float32(nd)) | (a < -20000) | (a > 40000)] = np.nan
        z = v._yerele(a, t, ck, crs, n, tr, Resampling.average if o.PX_HAM > 1.5 * res else Resampling.bilinear, np.nan, np.float32)
        yol.parent.mkdir(parents=True, exist_ok=True)
        g = yol.with_suffix(".yarim.npz")
        np.savez_compressed(g, z=z)
        os.replace(g, yol)
    with np.load(yol) as d:
        return d["z"]


def dolu(z):
    g = np.isfinite(z)
    return float(g[C, C].mean()), float(g.mean())


def _al(k):
    """Bir kare için bütün pencereler; dönüş: kare ölçülemiyorsa nedeni, ölçülebiliyorsa boş yazı."""
    try:
        for j in range(len(k["modeller"])):
            a, b = dolu(pencere(k, j))
            if a < DOLU_CEKIRDEK or b < DOLU_PENCERE[k["grup"]]:
                return f"modelde boşluk ({a:.2f}, {b:.2f})"
        w = v.mars_penceresi(k["enlem"], k["boylam"])
        kotu, _, kr = M.mars_maskeleri(k["enlem"], k["boylam"], w)
        ic = slice(K._K // 2, 300 - K._K // 2)
        if kotu[C, C].mean() > 0.10 or kr[ic, ic].mean() > 0.50:
            return "MESA boşluğu ya da krater"
        return ""
    except Exception as e:
        return "okunamadı: " + repr(e)[:120]


def indir():
    denetle()
    v.VERI = G                                            # MESA pencereleri de veri/stereo_genis/pencere altına
    t0, L, dis = time.time(), json.load(open(ORNEK, encoding="utf8"))["kareler"], {}
    with ThreadPoolExecutor(6) as h:
        for ad, kota in [(x[0], x[3]) for x in KATMAN] + [("çift", CIFT)]:
            aday, al, i = [k for k in L if k["katman"] == ad], [], 0
            while len(al) < kota and i < len(aday):
                par = aday[i:i + kota - len(al)]
                i += len(par)
                for k, neden in zip(par, h.map(_al, par)):
                    if neden:
                        dis[k["ad"]] = neden
                    else:
                        al.append(k["ad"])
                    if (len(al) + len(dis)) % 25 == 0:
                        print(f"  {ad}: {len(al)}/{kota}, dışarıda toplam {len(dis)}, {time.time() - t0:.0f} sn", flush=True)
            print(ad, "alınan", len(al), "bakılan", i, "/", len(aday), flush=True)
            json.dump(dict(alinan=al), open(G / f"alinan_{ad.replace('<', 'alt')}.json", "w"))
    json.dump(dis, open(G / "disarida.json", "w", encoding="utf8"), ensure_ascii=False, indent=0)
    print("bitti", round(time.time() - t0), "sn; dışarıda:", dis)


# ------------------------------------------------------------------------------------------------ ölçüm
def suz(z, L0, p, bol=None):
    """Genliği dalga boyuna göre 1 / (1 + (L0/L)^p) ile çarpar; kenar payı olcum.mesa_gibi ile aynı. bol: zaten uygulanmış eğri, ona bölünür (en çok 1)."""
    n = z.shape[0]
    q = np.pad(z.astype(np.float64), n // 4, mode="reflect", reflect_type="odd")
    f = np.fft.fftfreq(q.shape[0], o.PX_HAM)
    k, m = np.hypot(*np.meshgrid(f, f)), q.mean()
    e = 1 / (1 + (L0 * k) ** p)
    if bol:
        e = np.minimum(1, e * (1 + (bol[0] * k) ** bol[1]))
    r = np.fft.ifft2(np.fft.fft2(q - m) * e).real + m
    return r[n // 4:n // 4 + n, n // 4:n // 4 + n]


def esle(a, z, s=15):
    """Modelin boş hücreleri MESA yüzeyiyle dolar, araya iki yüzeyin yumuşatılmış farkı eklenir (450 m). Doldurulan hücreler de döner."""
    g = np.isfinite(z) & np.isfinite(a)
    a = np.where(np.isfinite(a), a, np.nanmedian(a)).astype(np.float64)
    d = np.where(g, z - a, 0.0)
    ort = np.median(d[g])
    w = np.maximum(ndi.gaussian_filter(g.astype(np.float64), s), 1e-3)
    return np.where(g, z, a + ort + ndi.gaussian_filter(np.where(g, d - ort, 0.0), s) / w), ~g


def _olc(k):
    """Aynı kare, aynı maske, aynı kod; yalnız yükseklik kaynağı farklı."""
    yol = G / "olcum" / f"{k['ad']}.json"
    if yol.exists():
        return json.loads(yol.read_text(encoding="utf8"))
    w = v.mars_penceresi(k["enlem"], k["boylam"])
    _, kotu, kr = M.mars_maskeleri(k["enlem"], k["boylam"], w)
    r = []
    for j in range(len(k["modeller"])):
        z = pencere(k, j)
        a, b = dolu(z)
        x, bos = esle(w["z"], z)
        h = kotu | kr | bos.reshape(300, 2, 300, 2).any(axis=(1, 3))
        tam = np.where(np.isfinite(w["z"]), w["z"], np.nanmedian(w["z"]))
        yuz = {"mesa": w["z"], "stereo": suz(x, *SUZGEC), "ham": x, "stereo_k": o.mesa_gibi(x), "mesa_k": suz(tam, *KAPADOKYA, bol=SUZGEC)}
        ince = lambda u: float(np.nanstd((u - ndi.gaussian_filter(u, 4))[C, C]))
        r.append(dict(cekirdek_dolu=a, pencere_dolu=b, gurultu=ince(x), gurultu_mesa=ince(tam),
                      olcu={ad: {n: float(m[n]) for n in o.OLCUTLER} for ad, m in ((ad, o.olc(o.hazirla(u), haric=h)) for ad, u in yuz.items())}))
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(json.dumps(r), encoding="utf8")
    return r


def olc():
    denetle()
    t0, L = time.time(), json.load(open(ORNEK, encoding="utf8"))["kareler"]
    al = {a for ad in [x[0] for x in KATMAN] + ["çift"] for a in json.load(open(G / f"alinan_{ad.replace('<', 'alt')}.json"))["alinan"]}
    L = [k for k in L if k["ad"] in al or k["grup"] == "liste"]
    lis, L = [k for k in L if k["grup"] == "liste"], [k for k in L if k["grup"] != "liste"]
    with ThreadPoolExecutor(4) as h:
        R = list(h.map(_olc, lis))                        # bu yerlerin pencereleri eski önbellekte
        v.VERI, L = G, lis + L
        for i, r in enumerate(h.map(_olc, L[len(lis):]), len(lis) + 1):
            R.append(r)
            if i % 50 == 0:
                print(i, "/", len(L), round(time.time() - t0), "sn", flush=True)
    dort = [x for x in json.loads(Q.PARAM.read_text(encoding="utf8"))["vadiler"] if x != "Ihlara"]
    sat = []
    for k, r in zip(L, R):
        s = {x: k[x] for x in ("ad", "grup", "katman", "enlem", "boylam", "kaba_puan", "harita_km", "arsiv")}
        for j, m in enumerate(r):
            e = "" if j == 0 else str(j + 1)
            s |= {f"model{e}": k["modeller"][j]["id"], f"cekirdek_dolu{e}": round(m["cekirdek_dolu"], 3), f"pencere_dolu{e}": round(m["pencere_dolu"], 3), f"gurultu{e}": round(m["gurultu"], 3)}
            for ad in m["olcu"]:
                p, hepsi = Q.puanla([m["olcu"][ad]])
                s |= {f"puan_{ad}{e}": round(float(p[0]), 2), f"vadi_{ad}{e}": Q.AD[int(hepsi[0].argmax())], f"puan4_{ad}{e}": round(float(Q.puanla([m["olcu"][ad]], vadiler=dort)[0][0]), 2)}
            s |= {f"{ad}{e}_{n}": round(m["olcu"][ad][n], 5) for ad in ("mesa", "stereo") for n in o.OLCUTLER}
        sat.append(s)
    alan = list(dict.fromkeys(a for s in sat for a in s))
    with open(CSV, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, alan)
        w.writeheader(), w.writerows(sat)
    print("ölçülen", len(sat), "kare,", round(time.time() - t0), "sn")


# ------------------------------------------------------------------------------------------------- özet
def wilson(x, n, z=1.96):
    if n == 0:
        return [None, None]
    p, d = x / n, 1 + z * z / n
    m, e = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(100 * (m - e), 1), round(100 * (m + e), 1)]


def pay(g):
    g = np.asarray(g, bool)
    return dict(n=len(g), gecen=int(g.sum()), yuzde=round(100 * float(g.mean()), 1) if len(g) else None, aralik=wilson(int(g.sum()), len(g)))


def agirlikli_pay(gecti, kat, W, r, taban=None, n=20000):
    """Katman paylarının ağırlıklı toplamı; taban verilirse tabanda olanların içindeki pay. Aralık Jeffreys dağılımından çekilir."""
    b = np.ones(len(kat), bool) if taban is None else np.asarray(taban, bool)
    s = {k: (int((kat == k).sum()), int((b & (kat == k)).sum()), int((gecti & b & (kat == k)).sum())) for k in W}
    s = {k: x for k, x in s.items() if x[0]}
    B = {k: np.ones(n) if taban is None else r.beta(x[1] + 0.5, x[0] - x[1] + 0.5, n) for k, x in s.items()}
    c = sum(W[k] * B[k] * r.beta(x[2] + 0.5, x[1] - x[2] + 0.5, n) for k, x in s.items()) / sum(W[k] * B[k] for k in s)
    p = sum(W[k] * x[2] / x[0] for k, x in s.items()) / max(1e-9, sum(W[k] * x[1] / x[0] for k, x in s.items()))
    return dict(yuzde=round(100 * p, 1), aralik=[round(100 * float(a), 1) for a in np.percentile(c, [2.5, 97.5])], n=sum(x[1] for x in s.values()), gecen=sum(x[2] for x in s.values()))


def _sira(x, w):
    i = np.argsort(x, kind="stable")
    c = np.cumsum(w[i]) - w[i] / 2
    s = np.empty(len(x))
    s[i] = c
    return s


def spearman(x, y, w=None):
    w = np.ones(len(x)) if w is None else np.asarray(w, float)
    a, b = _sira(np.asarray(x), w), _sira(np.asarray(y), w)
    a, b = a - np.average(a, weights=w), b - np.average(b, weights=w)
    return round(float((w * a * b).sum() / math.sqrt((w * a * a).sum() * (w * b * b).sum())), 3)


def ozet():
    denetle()
    r, T = np.random.default_rng(TOHUM), list(csv.DictReader(open(CSV, encoding="utf-8-sig")))
    orn = json.load(open(ORNEK, encoding="utf8"))
    par = json.loads(Q.PARAM.read_text(encoding="utf8"))
    olc_, s = np.array(par["olcek"]), lambda t, a: np.array([float(x[a]) if x.get(a) else np.nan for x in t])
    A, B, D = ([t for t in T if t["grup"] == g] for g in ("örnek", "liste", "çift"))
    kat, W = np.array([t["katman"] for t in A]), {x[0]: orn["katmanlar"][x[0]]["butun_mars"] for x in KATMAN}
    m, st = s(A, "puan_mesa"), s(A, "puan_stereo")
    WG, ust = {k: W[k] for k in GECEN}, np.isin(kat, GECEN)
    w = np.array([W[k] / (kat == k).sum() for k in kat])
    don = lambda t, a: P.donustur([{n: float(y[f"{a}_{n}"]) for n in P.AGIRLIK} for y in t])
    X, XD = {a: don(A, a) for a in ("mesa", "stereo")}, {a: don(D, a) for a in ("mesa", "stereo", "mesa2", "stereo2")}
    puan = lambda Y: 100 * np.exp(-np.sqrt(Q.uzakliklar(Y, par, list(par["vadiler"])).min(1)))
    assert np.abs(puan(X["mesa"]) - m).max() < 0.1 and np.abs(puan(X["stereo"]) - st).max() < 0.1
    g, gm = st >= GUCLU, m >= GUCLU
    ceyrek = lambda x: [round(float(a), 1) for a in np.percentile(x, [25, 50, 75])] if len(x) else None
    ag = lambda gecti, taban=None, W_=WG: agirlikli_pay(gecti, kat, W_, r, taban)
    i = np.flatnonzero(ust)
    ob = [spearman(m[j], st[j]) for j in (r.choice(i, len(i)) for _ in range(1000))]
    sonuc = dict(kare=len(A), esik=GUCLU, kaba_esik=KABA, disarida=json.load(open(G / "disarida.json", encoding="utf8")))
    # A: stereo MESA kadar yumuşatılmış (asıl); B: ikisi de Kapadokya'ya uygulanan yumuşatmayla
    sonuc["A_MESAda_geçenlerin_stereoda_geçme_payı"] = ag(g, gm)
    sonuc["A_taramada_geçenlerin_stereoda_geçme_payı"] = ag(g)
    sonuc["A_taramada_geçenlerin_36m_MESAda_geçme_payı"] = ag(gm)
    sk, mk = s(A, "puan_stereo_k") >= GUCLU, s(A, "puan_mesa_k") >= GUCLU
    sonuc["B_MESAda_geçenlerin_stereoda_geçme_payı"] = ag(sk, gm)
    sonuc["B_MESAda_geçenlerin_aynı_yumuşatmayla_MESAda_geçme_payı"] = ag(mk, gm)
    sonuc["B_aynı_yumuşatmayla_MESAda_geçenlerin_stereoda_geçme_payı"] = ag(sk, mk)
    sonuc["katmanlar"] = {k: dict(stereo=pay(g[kat == k]), mesa=pay(gm[kat == k]), fark_çeyrekler=ceyrek((st - m)[kat == k])) for k in W}
    dil = {"eşik-80": (m >= GUCLU) & (m < 80), "80-85": (m >= 80) & (m < 85), "85+": m >= 85}
    sonuc["MESA_puanına_göre"] = {k: dict(stereo=pay(g[b]), fark_çeyrekler=ceyrek((st - m)[b])) for k, b in dil.items()}
    sonuc["ilk100_için_MESA_85_üstü"] = dict(eşiği_geçen=pay(g[m >= 85]), stereoda_da_85_üstü=pay(st[m >= 85] >= 85), eşiği_geçen_B=pay(sk[m >= 85]), eşiği_geçen_B_MESA=pay(mk[m >= 85]), stereo_puanı_çeyrekler=ceyrek(st[m >= 85]),
                                           haritalı=dict(eşiği_geçen=pay(g[(m >= 85) & (s(A, "harita_km") >= 4)]), fark_çeyrekler=ceyrek((st - m)[(m >= 85) & (s(A, "harita_km") >= 4)])))
    sonuc["yaygınlık"] = dict(tarama_yuzde=round(100 * sum(WG.values()) / sum(W.values()), 2), MESA_36m=ag(gm, None, W), stereo=ag(g, None, W), stereoda_geçip_MESAda_geçmeyen=ag(g & ~gm, None, W))
    sonuc["sıra_bağıntısı"] = dict(eşiği_geçenler=spearman(m[ust], st[ust]), eşiği_geçenler_aralık=[round(float(a), 2) for a in np.percentile(ob, [2.5, 97.5])], bütün_örnek=spearman(m, st), bütün_kareler_ağırlıklı=spearman(m, st, w))
    gur = s(A, "gurultu") <= np.percentile(s(A, "gurultu")[ust], 75)
    hk = s(A, "harita_km") >= 4
    sonuc["duyarlılık_A"] = dict(süzgeçsiz=ag(s(A, "puan_ham") >= GUCLU, gm), dört_vadi=ag(s(A, "puan4_stereo") >= GUCLU, s(A, "puan4_mesa") >= GUCLU), en_gürültülü_çeyrek_yok=ag(g, gm & gur), haritalı=ag(g, gm & hk), haritasız=ag(g, gm & ~hk))
    # Stereo modellerin kendi oynaklığı: ortak görüntüsü olmayan iki model, aynı kareler
    y = {a: s(D, f"puan_{a}") for a in ("mesa", "stereo", "mesa2", "stereo2")}
    uyus = lambda *c: round(100 * float(sum(2 * ((a >= GUCLU) & (b >= GUCLU)).sum() for a, b in c) / max(1, sum((a >= GUCLU).sum() + (b >= GUCLU).sum() for a, b in c))), 1)
    ss, ms = [(y["stereo"], y["stereo2"])], [(y["mesa"], y["stereo"]), (y["mesa2"], y["stereo2"])]
    of = lambda c: round(float(np.median(np.concatenate([np.abs(a - b) for a, b in c]))), 1)
    sonuc["iki_stereo_model"] = dict(kare=len(D), stereo_geçme=pay(np.r_[y["stereo"], y["stereo2"]] >= GUCLU)["yuzde"], ikisi_de_geçen=int(((y["stereo"] >= GUCLU) & (y["stereo2"] >= GUCLU)).sum()),
                                     birine_göre_geçenin_öbüründe_geçmesi=dict(stereo_stereo=uyus(*ss), MESA_stereo=uyus(*ms)), fark_ortanca_mutlak=dict(stereo_stereo=of(ss), MESA_stereo=of(ms)),
                                     sıra_bağıntısı=dict(stereo_stereo=spearman(*ss[0]), MESA_stereo=[spearman(*c) for c in ms]))
    # Ölçü ölçü: puandaki ölçek biriminde sapma ve dağılım; tek ölçü değişince puan ne kadar oynuyor
    mad, sat = lambda a: 1.4826 * np.median(np.abs(a - np.median(a))), {}
    for j, n in enumerate(P.AGIRLIK):
        d, Y = (X["stereo"][:, j] - X["mesa"][:, j]) / olc_[j], X["mesa"].copy()
        Y[:, j] = X["stereo"][:, j]
        e = puan(Y) - puan(X["mesa"])
        ds, dm = mad((XD["stereo2"][:, j] - XD["stereo"][:, j]) / olc_[j]), mad(np.r_[XD["stereo"][:, j] - XD["mesa"][:, j], XD["stereo2"][:, j] - XD["mesa2"][:, j]] / olc_[j])
        sat[n] = dict(mesa_ortanca=round(float(np.median(s(A, f"mesa_{n}")[ust])), 3), stereo_ortanca=round(float(np.median(s(A, f"stereo_{n}")[ust])), 3), sapma=round(float(np.median(d[ust])), 2),
                      dağılım=round(float(mad(d[ust])), 2), sıra=spearman(X["mesa"][:, j], X["stereo"][:, j]), puan_etkisi=round(float(e[ust].mean()), 1), puan_etkisi_mutlak=round(float(np.abs(e[ust]).mean()), 1),
                      çiftte_dağılım=dict(MESA_stereo=round(float(dm), 2), stereo_stereo=round(float(ds), 2)), MESA_payı=round(float(max(0.0, 1 - 0.5 * (ds / dm) ** 2)), 2) if dm > 0 else None)
    sonuc["ölçüler_eşiği_geçenlerde"] = dict(sorted(sat.items(), key=lambda x: -x[1]["puan_etkisi_mutlak"]))
    # İlk 100 listesi
    iki = lambda t, a: [float(t[f"puan_{a}{e}"]) for e in ("", "2") if t.get(f"puan_{a}{e}")]
    sonuc["liste"] = [dict(ad=t["ad"], mesa=iki(t, "mesa"), stereo=iki(t, "stereo"), stereo_k=iki(t, "stereo_k"), pencere_dolu=float(t["pencere_dolu"]), arsiv=int(t["arsiv"])) for t in B]
    json.dump(sonuc, open(JSON, "w", encoding="utf8"), ensure_ascii=False, indent=1)
    print(json.dumps(sonuc, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    {"--yokla": lambda: ornek(True), "--ornek": ornek, "--dondur": dondur, "--indir": indir, "--olc": olc, "--ozet": ozet}[sys.argv[1]]()
