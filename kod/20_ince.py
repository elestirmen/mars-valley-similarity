"""Kaba taramanın sonuçlarını birleştirir, seçilen kareleri 36 m veriyle yeniden puanlar ve sıralar (kurallar: tarama_tanimi.md).

  python kod/20_ince.py --ozet    yalnız birleştirme ve yaygınlık: cikti/tarama_ozeti.json, veri/tarama_kareleri.npz
  python kod/20_ince.py           ardından ince ölçüm ve kaydırma: cikti/tarama_adaylari.csv, cikti/tarama_siralama.csv
"""
import csv
import hashlib
import importlib
import json
import sys

import numpy as np

import alanlar as A
import alanlar_v3 as A3
import kosum as K
import maske4 as M
import olcum as o
import puan_k as Q
import tarama as T
import vadi_haritasi as H
from veri import CIKTI, KOK, R_MARS, VERI

S3, S4 = importlib.import_module("12_sinav_v3"), importlib.import_module("22_kapadokya_sinavi")
HARITALI, HARITASIZ, KAYDIR = 1500, 300, 100
C = {k: i for i, k in enumerate(T.ALAN)}


def denetle():
    d = json.load(open(CIKTI / "dondurma_tarama.json"))["sha256"]
    f = [k for k, h in d.items() if hashlib.sha256((KOK / k).read_bytes().replace(b"\r\n", b"\n")).hexdigest() != h]
    print("tarama dondurması, değişen dosya:", f or "yok")
    return not f and S3.denetle()


def birlestir():
    """Bütün kareler (N x alan) ve karedeki haritalanmış vadi uzunluğu (km)."""
    d = [np.load(y) for y in sorted(T.CIKTI.glob("k*_??.npz"))]
    S = np.concatenate([x["S"].reshape(-1, len(T.ALAN)) for x in d]).astype(np.float64)
    p, km = H.parcalar()
    pla, plo = (p[:, 1] + p[:, 3]) / 2, (p[:, 0] + p[:, 2]) / 2
    s = np.argsort(pla)
    pla, plo, km = pla[s], plo[s], km[s]
    h, v = 4.2 / H.KM_DERECE, np.zeros(len(S))
    a, b = np.searchsorted(pla, S[:, 0] - h), np.searchsorted(pla, S[:, 0] + h, "right")
    for i in np.flatnonzero(b > a):
        dx = np.abs((plo[a[i]:b[i]] - S[i, 1] + 180) % 360 - 180) * np.cos(np.radians(S[i, 0]))
        v[i] = km[a[i]:b[i]][dx <= h].sum()
    return S, v


def yeni_alan():
    """Değişiklik 3 ile ölçülebilir olan kareler (eski kuralda büyük krater halkası yüzünden elenmişti)."""
    r = []
    for y in sorted(T.CIKTI.glob("k*_??.npz")):
        with np.load(y) as d:
            S = d["S"].reshape(-1, len(T.ALAN))
            r.append((d["S_d2"].reshape(-1, len(T.ALAN))[:, 2] == 0) & (S[:, 2] > 0) if "S_d2" in d.files else np.zeros(len(S), bool))
    return np.concatenate(r)


def yeni_alan_sinavi(S, v, q, yeni):
    """Yeni alanda haritalı / yakın haritasız ayrımı; havuz tanımı 22_kapadokya_sinavi.py ile aynı."""
    from scipy.spatial import cKDTree
    S2, r = importlib.import_module("2_dunya_sinavi"), np.random.default_rng(20270102)
    a, b = np.radians(S[:, 0]), np.radians(S[:, 1])
    X = np.c_[np.cos(a) * np.cos(b), np.cos(a) * np.sin(b), np.sin(a)]
    vad, yok = np.flatnonzero(yeni & (v >= 4)), np.flatnonzero(yeni & (v == 0))
    yok = yok[cKDTree(X[v >= 4]).query(X[yok])[0] < 150 / 3396.19]
    x, y = (r.choice(i, min(1000, len(i)), replace=False) for i in (vad, yok))
    auc = float(S2.auc(q[x], q[y]))
    print(f"yeni alan: {int(yeni.sum())} kare, haritalı {len(vad)}, yakın haritasız {len(yok)}; AUC {auc:.3f} {'geçti' if auc >= 0.75 else 'KALDI, ana sıralamaya katılmaz'}", flush=True)
    return auc


def kaba_esik(esik):
    """Pilotun 610 yerinde 36 m puanıyla aynı sayıda yeri geçiren 72 m puanı."""
    oku = lambda ad: Q.puanla([{k: float(s[k]) for k in o.OLCUTLER} for s in csv.DictReader(open(CIKTI / ad, encoding="utf-8-sig"))])[0]
    ince_, kaba_ = oku("mars_v3.csv"), oku("kaba_yeterlik.csv")
    return float(np.sort(kaba_)[::-1][int((ince_ >= esik).sum()) - 1])


def ozet(S, v, pu, vadi, ek):
    y, e = json.load(open(CIKTI / "kapadokya_sinavi.json", encoding="utf8")), {}
    uy, har = S[:, C["durum"]] > 0, v >= 4
    for ad in ("guclu", "orta"):
        es = kaba_esik(y[ad])
        g = pu >= es
        e[ad] = dict(esik=es, kare=int(g.sum()), uygunlarda_yuzde=round(100 * g.sum() / uy.sum(), 2), haritali=int((g & har).sum()),
                     haritalilarda_yuzde=round(100 * (g & har).sum() / max((uy & har).sum(), 1), 1),
                     haritasizlarda_yuzde=round(100 * (g & ~har).sum() / max((uy & ~har).sum(), 1), 2),
                     en_yakin_vadi={a: int((g & (vadi == i)).sum()) for i, a in enumerate(Q.AD)})
    r = dict(kare=len(S), uygun=int(uy.sum()), haritali_uygun=int((uy & har).sum()), enlem=[float(S[:, 0].min()), float(S[:, 0].max())], en_yuksek_kaba=float(pu.max()), **ek, **e)
    json.dump(r, open(CIKTI / "tarama_ozeti.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
    np.savez_compressed(VERI / "tarama_kareleri.npz", S=S.astype(np.float32), harita_km=v.astype(np.float32), puan=pu.astype(np.float32), vadi=vadi.astype(np.int8), alan=np.array(T.ALAN))
    print(json.dumps(r, indent=1, ensure_ascii=False), flush=True)


def ince(noktalar):
    K.indir([("mars", *p) for p in noktalar], 14)
    return M.olc_hepsi(noktalar)


def yaz(ad, r):
    with open(CIKTI / ad, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, list(r[0]))
        w.writeheader()
        w.writerows(r)


def main():
    assert denetle(), "dondurulmuş dosya değişmiş"
    S, v = birlestir()
    q = S4.ust_puan(S, json.loads(Q.PARAM.read_text(encoding="utf8")))
    pu, vadi = np.where(S[:, C["durum"]] == 2, np.nan_to_num(q, nan=-1).max(1), -1), np.nan_to_num(q, nan=-1).argmax(1)
    eski = T.eskiler()
    print("beş vadiye göre tamamlanmamış parça:", len(eski))
    yeni = yeni_alan()
    assert not T.halka_isleri(), "büyük halkalar yeniden ölçülmemiş (tarama.py --halka)"
    auc = yeni_alan_sinavi(S, v, np.nan_to_num(q, nan=-1).max(1), yeni)
    ozet(S, v, pu, vadi, dict(yeni_alan_kare=int(yeni.sum()), yeni_alan_auc=auc))
    if "--ozet" in sys.argv:
        return
    assert not eski and len(S) == 100 * len(T.bloklar()), "tarama bitmemiş"
    sinav = json.load(open(CIKTI / "kapadokya_sinavi.json", encoding="utf8"))
    assert sinav["gecti"]
    esik = sinav["guclu"]
    # 180 derece boylamına değen pencereler pilotun okuma yoluyla açılamıyor; sayıları yazılır
    sinir = np.abs(S[:, 1]) >= 179.7
    aday = np.ones(len(S), bool) if auc >= 0.75 else ~yeni
    secim = []
    for har, n in ((True, HARITALI), (False, HARITASIZ)):
        i = np.flatnonzero(((v >= 4) == har) & aday)
        i = i[np.argsort(-pu[i])][:n]
        print("haritalı" if har else "haritasız", "seçilen kaba puan aralığı", pu[i].min().round(1), pu[i].max().round(1), "| 180 derece yüzünden atlanan", int(sinir[i].sum()))
        secim += [int(k) for k in i[~sinir[i]]]
    m = ince([(S[k, 0], S[k, 1]) for k in secim])
    r = []
    for k, x in zip(secim, m):
        if S3.uygun(x):
            t, w = Q.puanla([x])
            r.append(dict(enlem=round(S[k, 0], 5), boylam=round(S[k, 1], 5), haritali=bool(v[k] >= 4), harita_vadi_km=round(v[k], 1), kaba_puan=round(pu[k], 2), yeni_alan=bool(yeni[k]),
                          puan=round(float(t[0]), 2), en_yakin_vadi=Q.AD[int(w[0].argmax())], **x))
    r.sort(key=lambda x: -x["puan"])
    yaz("tarama_adaylari.csv", r)
    print("kaba / ince puan farkı ortancası", np.median([x["puan"] - x["kaba_puan"] for x in r]).round(2))
    son = []
    for har in (True, False):
        ilk = []
        for x in r:
            if x["haritali"] == har and A3._uzak(x["enlem"], x["boylam"], [(t["enlem"], t["boylam"]) for t in ilk], 40):
                ilk.append(x)
            if len(ilk) == (KAYDIR if har else 20):
                break
        nok = [A.bes_pencere(x["enlem"], x["boylam"], R_MARS / 1000) for x in ilk]
        q = ince([p for n in nok for p in n])
        for i, x in enumerate(ilk):
            t = [float(Q.puanla([y])[0][0]) for y in q[5 * i:5 * i + 5] if S3.uygun(y)]
            son.append(dict(ad="", ortanca_puan=round(float(np.median(t)), 2), en_az_puan=round(min(t), 2), pencere=len(t), **x))
    son.sort(key=lambda x: (not x["haritali"], -x["ortanca_puan"]))
    n = {True: 0, False: 0}
    for x in son:
        n[x["haritali"]] += 1
        x["ad"] = f"{'T' if x['haritali'] else 'N'}{n[x['haritali']]:03d}"
        x["guclu"] = bool(x["haritali"] and x["ortanca_puan"] >= esik)
    yaz("tarama_siralama.csv", son)
    for x in [y for y in son if y["haritali"]][:20] + [y for y in son if not y["haritali"]][:5]:
        print(f"{x['ad']} {x['enlem']:7.2f} {x['boylam'] % 360:7.2f}D ortanca {x['ortanca_puan']:.0f} en az {x['en_az_puan']:.0f} merkez {x['puan']:.0f} en yakın {x['en_yakin_vadi']} | harita {x['harita_vadi_km']:.0f} km, ağ {x['vadi_agi']:.0f} km, "
              f"derin {x['vadi_derinlik']:.0f} m, aralık {x['vadi_aralik'] / 1000:.1f} km, eğim {x['egim_p50']:.1f}")


if __name__ == "__main__":
    main()
