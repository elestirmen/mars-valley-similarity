"""Sürüm 4 (beş vadili başvuru) sınavı ve eşikleri; kurallar: tarama_tanimi.md, Değişiklik 1. Çıktı: cikti/kapadokya_sinavi.json"""
import csv
import importlib
import json

import numpy as np

import alanlar as A
import alanlar_v3 as A3
import kosum as K
import puan as P
import puan_k as Q
import tarama as T
from veri import CIKTI

I20, S2 = importlib.import_module("20_ince"), importlib.import_module("2_dunya_sinavi")
YENI = [("Pitigliano, Tuscia (İtalya)", 42.655, 11.695, "yüksek"), ("Bolkar Dağları", 37.400, 34.600, "düşük"), ("Namib kumulları", -24.700, 15.300, "düşük")]


def ust_puan(S, p):
    """Kare puanı; üst sınırla elenmiş karelerde, bilinen ölçülerle ulaşılabilecek en yüksek puan."""
    X = np.full((len(S), len(p["olcut"])), np.nan)
    for j, k in enumerate(p["olcut"]):
        X[:, j] = P.DONUSUM[P.AGIRLIK[k][1]](S[:, T.ALAN.index(k)])
    D = np.zeros((len(S), len(p["vadiler"])))
    w, s = np.array(p["agirlik"]), np.array(p["olcek"])
    for i, a in enumerate(p["vadiler"]):
        d = np.clip((X - np.array(p["vadiler"][a])) / s, -P.KIRPMA, P.KIRPMA)
        t = [j for j, k in enumerate(p["olcut"]) if k in P.TEK_YON]
        d[:, t] = np.minimum(d[:, t], 0)
        D[:, i] = np.nansum(w * d ** 2, 1)
    q = 100 * np.exp(-np.sqrt(D))
    q[S[:, 2] == 0] = np.nan
    return q


def main():
    p, yer = json.loads(Q.PARAM.read_text(encoding="utf8")), {}
    for ad, la, lo, b in [*A.DUNYA_SINAMA, *A.DUNYA_SINAMA2, *A3.DUNYA_SINAMA3, *YENI]:
        if ad in ("Ihlara", "Soğanlı") or ad.startswith("Damsa"):
            continue
        q, v = Q.puanla(K.olc_hepsi([("dunya", *n) for n in A.bes_pencere(la, lo)]), p)
        yer[ad] = dict(beklenti=b, merkez=float(q[0]), ortanca=float(np.median(q)), en_yakin=Q.AD[int(v[0].argmax())])
        print(f"{ad[:36]:36s} {b[:14]:14s} merkez {q[0]:3.0f} ortanca {np.median(q):3.0f} en yakın {yer[ad]['en_yakin']}")
    yuk, dus = [v for v in yer.values() if v["beklenti"] == "yüksek"], [v for v in yer.values() if "düşük" in v["beklenti"]]
    a = all(min(v[t] for v in yuk) > max(v[t] for v in dus) for t in ("merkez", "ortanca"))
    # Birini dışarıda bırak
    dis = {}
    for ad, v in zip(Q.AD, Q.VADILER):
        q, _ = Q.puanla(K.olc_hepsi([("dunya", *n) for n in A.bes_pencere(*v[1:])]), p, [x for x in Q.AD if x != ad])
        dis[ad] = float(np.median(q))
    guclu, orta = min(dis.values()), max(max(v["merkez"], v["ortanca"]) for v in dus)
    # Mars
    S, v = I20.birlestir()
    n0, q = len(S), ust_puan(S, p).max(1)
    pil = [(float(s["enlem"]), float(s["boylam"])) for s in csv.DictReader(open(CIKTI / "mars_v3.csv", encoding="utf-8-sig"))]
    tek = np.array([A3.dilim(x) % 2 == 1 for x in S[:, 1]])
    yakin_p, km = np.zeros(n0, bool), A3.KM
    for la, lo in pil:
        yakin_p |= np.hypot((S[:, 0] - la) * km, ((S[:, 1] - lo + 180) % 360 - 180) * km * np.cos(np.radians(la))) < 20
    ok = (S[:, 2] > 0) & tek & ~yakin_p
    r = np.random.default_rng(20270101)
    vad = np.flatnonzero(ok & (v >= 4))
    from scipy.spatial import cKDTree
    xyz = lambda i: np.c_[np.cos(np.radians(S[i, 0])) * np.cos(np.radians(S[i, 1])), np.cos(np.radians(S[i, 0])) * np.sin(np.radians(S[i, 1])), np.sin(np.radians(S[i, 0]))]
    yok = np.flatnonzero(ok & (v == 0))
    yok = yok[cKDTree(xyz(np.flatnonzero(v >= 4))).query(xyz(yok))[0] < 150 / 3396.19]
    x, y = r.choice(vad, 1000, replace=False), r.choice(yok, 1000, replace=False)
    auc = S2.auc(q[x], q[y])
    n100 = int((np.argsort(-np.r_[q[x], q[y]])[:100] < 1000).sum())
    b, c = auc >= 0.75, n100 >= 75
    print(f"taranmış {n0} kare, enlem {S[:, 0].min():.0f}..{S[:, 0].max():.0f}; havuz vadili {len(vad)}, yakın vadisiz {len(yok)}")
    print(f"(a) Dünya {'geçti' if a else 'KALDI'} | (b) AUC {auc:.3f} {'geçti' if b else 'KALDI'} | (c) ilk 100'de vadili {n100} {'geçti' if c else 'KALDI'}")
    print("dışarıda bırakma:", {k: round(z) for k, z in dis.items()}, f"| güçlü >= {guclu:.1f}, orta > {orta:.1f}")
    json.dump(dict(gecti=bool(a and b and c), dunya=bool(a), auc=auc, ilk100_vadili=n100, taranan=n0, guclu=guclu, orta=orta, disarida=dis, yer=yer),
              open(CIKTI / "kapadokya_sinavi.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
