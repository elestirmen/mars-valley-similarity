"""Ay pilotu (kurallar: ay_tanimi.md, özetleri cikti/dondurma_ay.json).

  python kod/31_ay_pilot.py --dondur   kuralların ve kodun özetini yazar (puandan önce, bir kez)
  python kod/31_ay_pilot.py --indir    SLDEM2015 pencereleri; adlı yerlerin karesi vadiye oturtulur (cikti/ay/kareler_son.json)
  python kod/31_ay_pilot.py --olc      ölçüm ve puan: cikti/ay/olcumler.csv
  python kod/31_ay_pilot.py --sirala   sınama, yaygınlık, kaydırılmış pencereler, son sıra: cikti/ay/siralama.csv, cikti/ay/ozet.json
"""
import csv
import hashlib
import json
import math
import sys
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

import numpy as np

import alanlar as A
import ay
import ay_alanlar as B
import olcum as o
import puan_k as Q
from veri import CIKTI, KOK

AY = CIKTI / "ay"
DONUK = ["ay_tanimi.md", "kod/ay.py", "kod/ay_alanlar.py", "kod/31_ay_pilot.py", "cikti/ay/kareler.json", "cikti/ay/aktarim.json", "kod/olcum.py", "kod/puan.py",
         "kod/puan_k.py", "kod/maske4.py", "cikti/puan_parametreleri_k.json"]
GUCLU, ORTA = (json.load(open(CIKTI / "kapadokya_sinavi.json", encoding="utf8"))[k] for k in ("guclu", "orta"))


def ozetler():
    return {k: hashlib.sha256((KOK / k).read_bytes().replace(b"\r\n", b"\n")).hexdigest() for k in DONUK}


def denetle():
    d = json.load(open(CIKTI / "dondurma_ay.json", encoding="utf8"))["sha256"]
    f = [k for k, h in ozetler().items() if d.get(k) != h]
    assert not f, f"dondurulmuş dosya değişmiş: {f}"


def oturt(la, lo):
    """4,2 km adımlı dokuz konumdan, ortalama vadi derinliği en büyük olan."""
    z = o.hazirla(ay.mesa_gibi(ay.sldem(la, lo), "sldem"))
    d, n, y = o.haritalar(z)["derin"], int(8400 / o.PX), []
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            a, b = 150 + i * n // 2 - n // 2, 150 + j * n // 2 - n // 2
            y.append((float(d[a:a + n, b:b + n].mean()), -i * 4.2, j * 4.2))
    _, k, d_ = max(y)
    return round(la + k / B.DERECE, 4), round(lo + d_ / B.DERECE / math.cos(math.radians(la)), 4)


def indir(L, iplik=4):
    t, n = time.time(), 0
    with ThreadPoolExecutor(iplik) as h:
        for _ in h.map(lambda p: ay.sldem(*p) is None, L):
            n += 1
            if n % 50 == 0:
                print(n, "/", len(L), round(time.time() - t), "sn", flush=True)


def _olc(p):
    return ay.olc(*p, ay.sldem(*p), "sldem")


def olc_hepsi(L):
    ay.kraterler()
    with ProcessPoolExecutor(3) as h:
        return list(h.map(_olc, L, chunksize=4))


def puanla(M):
    p, q = np.full(len(M), np.nan), np.full((len(M), 5), np.nan)
    i = [k for k, m in enumerate(M) if np.isfinite(m["egim_p50"]) and m["krater_orani"] <= 0.5]
    if i:
        p[i], q[i] = Q.puanla([M[k] for k in i])
    return p, q


def yaz(yol, r):
    with open(yol, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, list(r[0]))
        w.writeheader()
        w.writerows(r)


def wilson(k, n, z=1.96):
    m, y = (k + z * z / 2) / (n + z * z), z * math.sqrt(k * (n - k) / n + z * z / 4) / (n + z * z)
    return [round(100 * max(0, m - y), 1), round(100 * (m + y), 1)]


def oku():
    return list(csv.DictReader(open(AY / "olcumler.csv", encoding="utf-8-sig")))


def sirala():
    S = [s for s in oku() if s["puan"] != ""]
    p, g = np.array([float(s["puan"]) for s in S]), np.array([s["kume"] for s in S])
    a, b = p[g == "oluk"], p[g == "rastgele"]
    auc = float(((a[:, None] > b).mean() + .5 * (a[:, None] == b).mean()))
    M = list(csv.DictReader(open(CIKTI / "mars_v3.csv", encoding="utf-8-sig")))
    mp, mk = Q.puanla([{k: float(s[k]) for k in o.OLCUTLER} for s in M])[0], np.array([float(s["krater_orani"]) for s in M])
    mg = np.array([s["grup"] for s in M])
    K = {"Ay oluk": a, "Ay adlı": p[g == "adli"], "Ay rastgele": b, "Mars vadili": mp[(mg == "Mars sınav, vadili") & (mk <= .5)],
         "Mars rastgele": mp[np.isin(mg, ("Mars rastgele", "Mars sınav, rastgele vadisiz")) & (mk <= .5)]}
    y = {}
    for k, v in K.items():
        y[k] = dict(n=len(v), ortanca=round(float(np.median(v)), 1))
        for ad, e in (("guclu", GUCLU), ("orta", ORTA)):
            c = int((v >= e).sum())
            y[k][ad] = dict(sayi=c, yuzde=round(100 * c / len(v), 1), aralik=wilson(c, len(v)))
    ol, r = np.array([s["ad"].split(" #")[0] for s in S if s["kume"] == "oluk"]), np.random.default_rng(1)
    par = {u: a[ol == u] for u in np.unique(ol)}
    for ad, e in (("guclu", GUCLU), ("orta", ORTA)):
        t = [100 * (np.concatenate([par[u] for u in r.choice(list(par), len(par))]) >= e).mean() for _ in range(4000)]
        y["Ay oluk"][ad]["aralik"] = [round(float(v), 1) for v in np.percentile(t, [2.5, 97.5])]
    x, m = y["Ay oluk"]["guclu"], y["Mars vadili"]["guclu"]
    yorum = "ayıramıyor" if x["yuzde"] >= m["yuzde"] / 2 else "belirgin seyrek" if x["aralik"][1] < m["aralik"][0] else "belirsiz"
    sec = []
    for i in np.argsort(-p):
        la, lo = float(S[i]["enlem"]), float(S[i]["boylam"])
        if B.uzak(la, lo, [(float(t["enlem"]), float(t["boylam"])) for t in sec], 20):
            sec.append(S[i])
        if len(sec) == 30:
            break
    W = [w for s in sec for w in A.bes_pencere(float(s["enlem"]), float(s["boylam"]), ay.R_AY / 1000)[1:]]
    indir(W)
    olcu = olc_hepsi(W)
    q = puanla(olcu)[0].reshape(-1, 4)
    for s, k in zip(sec, q):
        t = [float(s["puan"]), *k]
        s.update(ortanca=round(float(np.nanmedian(t)), 1), en_dusuk=round(float(np.nanmin(t)), 1), en_yuksek=round(float(np.nanmax(t)), 1), pencere=int(np.isfinite(t).sum()))
    sec.sort(key=lambda s: -s["ortanca"])
    yaz(AY / "siralama.csv", [{"sira": i + 1, **{k: s[k] for k in ("kume", "ad", "enlem", "boylam", "ortanca", "en_dusuk", "en_yuksek", "pencere", "puan", "vadi", "krater_orani", *o.OLCUTLER)}}
                              for i, s in enumerate(sec)])
    r = dict(auc=round(auc, 3), sinama="geçti" if auc >= .75 else "kaldı", yorum=yorum, guclu_esik=GUCLU, orta_esik=ORTA, yayginlik=y)
    json.dump(r, open(AY / "ozet.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
    print(json.dumps(r, ensure_ascii=False))
    for i, s in enumerate(sec):
        print(i + 1, s["kume"], s["ad"], s["enlem"], s["boylam"], "ortanca", s["ortanca"], f"[{s['en_dusuk']}, {s['en_yuksek']}]", s["vadi"])


def main():
    if "--dondur" in sys.argv:
        yol = CIKTI / "dondurma_ay.json"
        assert not yol.exists(), "zaten donmuş"
        json.dump(dict(zaman=time.strftime("%Y-%m-%dT%H:%M:%S"), sha256=ozetler()), open(yol, "w", encoding="utf8"), ensure_ascii=False, indent=1)
        return
    denetle()
    if "--indir" in sys.argv:
        L = json.load(open(AY / "kareler.json", encoding="utf8"))
        indir([(x[2], x[3]) for x in L])
        with ProcessPoolExecutor(3) as h:
            y = list(h.map(oturt, *zip(*[(x[2], x[3]) for x in L if x[0] == "adli"]), chunksize=4))
        indir(y)
        L = [x for x in L if x[0] != "adli"] + [["adli", x[1], *k] for x, k in zip([x for x in L if x[0] == "adli"], y)]
        json.dump(L, open(AY / "kareler_son.json", "w", encoding="utf8"), ensure_ascii=False, indent=0)
        print(len(L), "kare hazır")
    if "--olc" in sys.argv:
        L = json.load(open(AY / "kareler_son.json", encoding="utf8"))
        M = olc_hepsi([(x[2], x[3]) for x in L])
        p, q = puanla(M)
        yaz(AY / "olcumler.csv", [dict(kume=x[0], ad=x[1], enlem=x[2], boylam=x[3], puan="" if np.isnan(k) else round(float(k), 2), vadi="" if np.isnan(k) else Q.AD[int(np.argmax(v))],
                                       benzerlik="ölçülemedi" if np.isnan(k) else "güçlü" if k >= GUCLU else "orta" if k >= ORTA else "zayıf", **m) for x, m, k, v in zip(L, M, p, q)])
        print("ölçülen", int(np.isfinite(p).sum()), "/", len(L))
    if "--sirala" in sys.argv:
        sirala()


if __name__ == "__main__":
    main()
