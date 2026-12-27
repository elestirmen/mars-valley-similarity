"""Puan Kapadokya'ya özgü mü? Kurallar: ozgulluk_tanimi.md

  python kod/50_ozgulluk.py --dondur    kuralların ve bu dosyanın özeti: cikti/dondurma_ozgulluk.json
  python kod/50_ozgulluk.py --dunya     rastgele Dünya ve Kapadokya yerlerinin ölçümü: veri/ozgulluk/havuz.json
  python kod/50_ozgulluk.py --sonuc     cikti/ozgulluk.json, cikti/ozgulluk_besliler.csv, cikti/ozgulluk_havuz.csv
"""
import csv
import hashlib
import importlib
import json
import math
import sys
import time
from datetime import datetime

import numpy as np

import alanlar as A
import kosum as K
import puan as P
import puan_k as Q
from veri import CIKTI, VERI

KOK, KLASOR = P.KOK, VERI / "ozgulluk"
DONUK = ["ozgulluk_tanimi.md", "kod/50_ozgulluk.py"]
OL = list(P.AGIRLIK)
AG_EN_AZ, AG_ON, KM = 29.8, 25.0, 8.4
N_BESLI, N_LISTE, N_HARITALI = 500, 28010, 9742
_ozet = lambda f: hashlib.sha256((KOK / f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def dondur():
    json.dump(dict(zaman=datetime.now().isoformat(timespec="seconds"), sha256={f: _ozet(f) for f in DONUK}), open(CIKTI / "dondurma_ozgulluk.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
    print("donduruldu:", *DONUK)


def denetle():
    k = json.load(open(CIKTI / "dondurma_ozgulluk.json", encoding="utf8"))["sha256"]
    print("özgüllük dondurması, değişen dosya:", [f for f in k if k[f] != _ozet(f)] or "yok")


def uzak(a, b):
    f1, f2, dl = math.radians(a[0]), math.radians(b[0]), math.radians(a[1] - b[1])
    return 6371 * math.acos(min(1.0, math.sin(f1) * math.sin(f2) + math.cos(f1) * math.cos(f2) * math.cos(dl)))


def dunya_noktalari(n=500):
    s = []
    for la, lo in A.rastgele_noktalar(8000, 71):
        if 37 <= la <= 40 and 33 <= lo <= 37:
            continue
        if (math.floor(la), math.floor(lo)) in KARO:
            s.append((float(la), float(lo)))
        if len(s) == n:
            break
    return s


KARO = set()


def karolar():
    import re
    for x in open(VERI / "tileList.txt"):
        m = re.search(r"([NS])(\d\d)_00_([EW])(\d\d\d)_00", x)
        if m:
            KARO.add((int(m[2]) * (1 if m[1] == "N" else -1), int(m[4]) * (1 if m[3] == "E" else -1)))


def kapadokya_noktalari(n):
    r = np.random.default_rng(72)
    return [(float(a), float(b)) for a, b in np.c_[r.uniform(38.15, 38.85, 400), r.uniform(34.20, 35.20, 400)][:n]]


def gecerli(m):
    return m.get("su_orani", 0) <= 0.10 and m.get("bos_orani", 0) <= 0.02 and all(np.isfinite(m[k]) for k in OL)


def olc(nokta, ad):
    """Merkezi, sonra ağı 25 km'yi geçenlerin dört komşusunu ölçer; geçerli ve ağı yeten yerlerin beş pencere ortancasını verir."""
    t0 = time.time()
    J = [("dunya", *n) for n in nokta]
    K.indir(J, 14)
    M = K.olc_hepsi(J)
    sec = [i for i, m in enumerate(M) if gecerli(m) and m["vadi_agi"] >= AG_ON]
    print(ad, len(nokta), "nokta,", sum(map(gecerli, M)), "geçerli,", len(sec), "ön elemeyi geçti,", round(time.time() - t0), "sn", flush=True)
    J = [("dunya", *n) for i in sec for n in A.bes_pencere(*nokta[i])[1:]]
    K.indir(J, 14)
    M2 = K.olc_hepsi(J)
    h = []
    for s, i in enumerate(sec):
        b = [M[i], *M2[4 * s:4 * s + 4]]
        if all(map(gecerli, b)):
            h.append(dict(enlem=nokta[i][0], boylam=nokta[i][1], olcu={k: float(np.median([m[k] for m in b])) for k in OL}, x=np.median(P.donustur(b), 0).tolist()))
    print(ad, len(h), "yer beş pencerede geçerli,", sum(x["olcu"]["vadi_agi"] >= AG_EN_AZ for x in h), "ağ koşulunu sağlıyor,", round(time.time() - t0), "sn", flush=True)
    return h


def dunya():
    denetle()
    KLASOR.mkdir(parents=True, exist_ok=True)
    karolar()
    y = KLASOR / "havuz.json"
    d = json.load(open(y, encoding="utf8")) if y.exists() else {}
    if "kapadokya" not in d:
        n = 120
        while True:
            h = [x for x in olc(kapadokya_noktalari(n), "Kapadokya") if x["olcu"]["vadi_agi"] >= AG_EN_AZ]
            s = []
            for x in h:
                p = (x["enlem"], x["boylam"])
                if all(uzak(p, v[1:]) >= KM for v in Q.VADILER) and all(uzak(p, (z["enlem"], z["boylam"])) >= KM for z in s):
                    s.append(x)
            print("Kapadokya havuzu", len(s), flush=True)
            if len(s) >= 8 or n >= 400:
                break
            n = min(400, n + 100)
        d["kapadokya"], d["kapadokya_nokta"] = s, n
        json.dump(d, open(y, "w", encoding="utf8"))
    if "dunya" not in d:
        d["dunya"] = [x for x in olc(dunya_noktalari(), "Dünya") if x["olcu"]["vadi_agi"] >= AG_EN_AZ]
        json.dump(d, open(y, "w", encoding="utf8"))
    print({k: len(v) if isinstance(v, list) else v for k, v in d.items()})


def uzakliklar(X, B, p):
    """X: N x 10 dönüştürülmüş (NaN = ölçülmemiş, uzaklığı sıfır), B: başvuru x 10. float32 N x başvuru, ağırlıklı kare uzaklık."""
    w, s = np.array(p["agirlik"], np.float32), np.array(p["olcek"], np.float32)
    D = np.zeros((len(X), len(B)), np.float32)
    for j, k in enumerate(p["olcut"]):
        x = X[:, j].astype(np.float32)
        for i, b in enumerate(np.asarray(B, np.float32)[:, j]):
            d = np.clip((x - b) / s[j], -P.KIRPMA, P.KIRPMA)
            if k in P.TEK_YON:
                d = np.minimum(d, 0)
            D[:, i] += np.nan_to_num(w[j] * d * d)
    return D


def besliler(n, r):
    t, L = math.comb(n, 5), set()
    while len(L) < min(N_BESLI, t):
        L.add(tuple(sorted(r.choice(n, 5, replace=False).tolist())))
    return sorted(L)


def sonuc():
    denetle()
    t0 = time.time()
    p = json.loads(Q.PARAM.read_text(encoding="utf8"))
    d = np.load(VERI / "tarama_kareleri.npz")
    alan, S, vk = list(d["alan"]), d["S"], d["harita_km"]
    ic = [alan.index(k) for k in OL]
    tam, ust = np.flatnonzero(S[:, 2] == 2), np.flatnonzero(S[:, 2] == 1)
    with np.errstate(all="ignore"):
        cev = lambda i: np.stack([P.DONUSUM[P.AGIRLIK[k][1]](S[i][:, c].astype(np.float64)) for k, c in zip(OL, ic)], 1)
        XT, XU = cev(tam), cev(ust)
    V5 = np.array(list(p["vadiler"].values()))
    d5 = uzakliklar(XT, V5, p).min(1)
    fark = np.abs(100 * np.exp(-np.sqrt(d5)) - d["puan"][tam]).max()          # S'deki puan sütunu eski bloklarda sürüm 3'ündür
    ilk = lambda q, n: np.argpartition(q, n)[:n]                      # en küçük uzaklık = en yüksek puan
    asil = np.zeros(len(tam), bool)
    asil[ilk(d5, N_LISTE)] = True
    h = np.flatnonzero(vk[tam] >= 4)
    asil_h = np.zeros(len(h), bool)
    asil_h[ilk(d5[h], N_HARITALI)] = True
    KY = importlib.import_module("40_kiyas")
    with np.errstate(all="ignore"):
        XS = {k: np.stack([P.DONUSUM[P.AGIRLIK[o][1]](KY.topla(k, 2000)[:, KY.OL.index(o)]) for o in OL], 1) for k in ("vadili", "vadisiz")}
    hv = json.load(open(KLASOR / "havuz.json", encoding="utf8"))
    ters = {"log": np.exp, "log1": lambda v: np.exp(v) - 1, "log2": lambda v: np.exp(v) - 2}
    benzer = np.ones(len(hv["dunya"]), bool)
    for k in ("egim_p50", "egim_p90", "yerel_fark", "vadi_derinlik"):
        a = ters[P.AGIRLIK[k][1]](V5[:, OL.index(k)])
        x = np.array([z["olcu"][k] for z in hv["dunya"]])
        benzer &= (x >= a.min() / 1.25) & (x <= a.max() * 1.25)
    HV = {"kapadokya": np.array([z["x"] for z in hv["kapadokya"]]), "dunya": np.array([z["x"] for z in hv["dunya"]]), "benzer": np.array([z["x"] for z, b in zip(hv["dunya"], benzer) if b]).reshape(-1, len(OL))}
    r, c, satir = np.random.default_rng(73), {}, []
    for ad, B in HV.items():
        if len(B) < 6:
            print(ad, "havuzu küçük:", len(B))
            c[ad] = dict(yer=len(B))
            continue
        T_, U_ = uzakliklar(XT, B, p), uzakliklar(XU, B, p)
        SV, SN = uzakliklar(XS["vadili"], B, p), uzakliklar(XS["vadisiz"], B, p)
        L = []
        for b in besliler(len(B), r):
            q = T_[:, b].min(1)
            i = ilk(q, N_LISTE)
            es = q[i].max()
            qh = q[h]
            L.append((100 * asil[i].mean(), 100 * asil_h[ilk(qh, N_HARITALI)].mean(), 100 * (U_[:, b].min(1) < es).sum() / N_LISTE, KY.auc(-SV[:, b].min(1), -SN[:, b].min(1)), 100 * math.exp(-math.sqrt(es))))
            satir.append([ad, *b, *(round(float(x), 4) for x in L[-1])])
        L = np.array(L)
        q_ = lambda j: [round(float(x), 3 if j == 3 else 1) for x in np.percentile(L[:, j], [2.5, 25, 50, 75, 97.5])]
        c[ad] = dict(yer=len(B), besli=len(L), ortak=q_(0), ortak_haritali=q_(1), olculmemis_olasi=q_(2), auc=q_(3), esik=q_(4), _o=L[:, 0].tolist(), _h=L[:, 1].tolist())
        print(ad, {k: v for k, v in c[ad].items() if k[0] != "_"}, round(time.time() - t0), "sn", flush=True)
    ag = S[tam, alan.index("vadi_agi")]
    c["yalniz_ag_ortak"] = round(100 * float(asil[np.argsort(-ag, kind="stable")[:N_LISTE]].mean()), 1)
    c["yalniz_ag_ortak_haritali"] = round(100 * float(asil_h[np.argsort(-ag[h], kind="stable")[:N_HARITALI]].mean()), 1)
    c["rastgele_beklenen"] = round(100 * N_LISTE / 1488935, 1)
    for ad in ("dunya", "benzer"):
        if "_o" in c.get(ad, {}):
            c[ad]["p"] = round(float((np.array(c[ad]["_o"]) >= np.median(c["kapadokya"]["_o"])).mean()), 3)
            c[ad]["p_haritali"] = round(float((np.array(c[ad]["_h"]) >= np.median(c["kapadokya"]["_h"])).mean()), 3)
    p_ = c["dunya"]["p"]
    c["karar"] = "Kapadokya'ya bağlı" if p_ <= .05 else "zayıf bağlı" if p_ <= .25 else "özgü değil"
    c["denetim_puan_farki"] = float(fark)
    for v in c.values():
        if isinstance(v, dict):
            v.pop("_o", 0), v.pop("_h", 0)
    json.dump(c, open(CIKTI / "ozgulluk.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
    with open(CIKTI / "ozgulluk_besliler.csv", "w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows([["havuz", *(f"yer{i}" for i in range(1, 6)), "ortak_yuzde", "ortak_haritali_yuzde", "olculmemis_olasi_yuzde", "auc", "esik_puan"], *satir])
    with open(CIKTI / "ozgulluk_havuz.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["havuz", "sira", "enlem", "boylam", "benzer", *OL])
        for ad in ("kapadokya", "dunya"):
            for i, z in enumerate(hv[ad]):
                w.writerow([ad, i, round(z["enlem"], 5), round(z["boylam"], 5), bool(benzer[i]) if ad == "dunya" else "", *(round(z["olcu"][k], 4) for k in OL)])
    print({k: v for k, v in c.items() if not isinstance(v, dict)}, "dunya p", c["dunya"]["p"])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    {"--dondur": dondur, "--dunya": dunya, "--sonuc": sonuc}[sys.argv[1]]()
