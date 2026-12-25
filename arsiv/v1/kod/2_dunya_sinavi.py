"""Adım 2: puanı Göreme'yle kur, rastgele Dünya karalarıyla ölçekle, sınama alanlarında dene.

  python kod/2_dunya_sinavi.py --zemin   rastgele karalar ve Göreme (sınama alanlarına bakmaz)
  python kod/2_dunya_sinavi.py --sinav   dondurma kaydını denetler, sonra sınama alanlarını puanlar
"""
import csv
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np

import alanlar as A
import kosum as K
import puan as P
from veri import CIKTI, KOK, VERI

N_ZEMIN = 100
DOSYALAR = ["puan_tanimi.md", "kod/olcum.py", "kod/puan.py", "kod/kosum.py", "kod/kraterler.py", "kod/alanlar.py", "kod/veri.py",
            "cikti/puan_parametreleri.json"]


def ozetler():
    return {d: hashlib.sha256((KOK / d).read_bytes().replace(b"\r\n", b"\n")).hexdigest() for d in DOSYALAR}


def zemin_noktalari():
    karolar = set((VERI / "tileList.txt").read_text().split())
    s = []
    for la, lo in A.rastgele_noktalar(1200, A.TOHUM):
        i, j = int(np.floor(la)), int(np.floor(lo))
        ad = f"Copernicus_DSM_COG_10_{'N' if i >= 0 else 'S'}{abs(i):02d}_00_{'E' if j >= 0 else 'W'}{abs(j):03d}_00_DEM"
        if ad in karolar:
            s.append((float(la), float(lo)))
    return s


def zemin(n_aday=150):
    nok = zemin_noktalari()[:n_aday]
    r = K.olc_hepsi([("dunya", la, lo) for la, lo in nok])
    iyi = [(p, m) for p, m in zip(nok, r) if m["bos_orani"] <= 0.02 and m["su_orani"] <= 0.20 and np.isfinite(m["egim_p50"])]
    return iyi[:N_ZEMIN]


def main():
    if "--indir" in sys.argv:
        g = A.bes_pencere(*A.GOREME[1:])
        K.indir([("dunya", *p) for p in g + zemin_noktalari()[:150]])
        return
    gor = K.olc_hepsi([("dunya", *p) for p in A.bes_pencere(*A.GOREME[1:])])
    z = zemin()
    zp = [m for _, m in z]
    if "--zemin" in sys.argv:
        print("geçerli rastgele kara penceresi:", len(z))
        p = P.kur(gor, zp)
        for k, b, s, m in zip(p["olcut"], p["basvuru"], p["olcek"], P.donustur(gor).T):
            print(f"{k:14s} başvuru {b:6.2f}  ölçek {s:5.2f}  Göreme pencereleri {np.round((m - b) / s, 2)}")
        print("Göreme pencerelerinin puanı:", P.puanla(gor)[0].round(1))
        q = P.puanla(zp)[0]
        print("rastgele Dünya puanları %5/50/80/95:", np.percentile(q, [5, 50, 80, 95]).round(1))
        json.dump({"zaman": datetime.now().isoformat(timespec="seconds"), "sha256": ozetler()},
                  open(CIKTI / "dondurma.json", "w"), indent=1)
        print("donduruldu:", CIKTI / "dondurma.json")
        return
    d = json.load(open(CIKTI / "dondurma.json"))
    fark = [k for k, h in ozetler().items() if d["sha256"][k] != h]
    print("dondurma", d["zaman"], "| değişen dosya:", fark or "yok")
    zq = P.puanla(zp)[0]
    sat, ozet = [], {}
    for ad, la, lo, bek in [(*A.GOREME, "başvuru"), *A.DUNYA_SINAMA]:
        r = K.olc_hepsi([("dunya", *p) for p in A.bes_pencere(la, lo)])
        q, u = P.puanla(r)
        ozet[ad] = (q[0], float(np.median(q)), P.yuzdelik(q[0], zq), P.yuzdelik(np.median(q), zq))
        for i, (m, s) in enumerate(zip(r, q)):
            sat.append(dict(grup="Dünya sınama", ad=ad, pencere=i, beklenti=bek, puan=round(float(s), 2),
                            dunya_yuzdelik=P.yuzdelik(s, zq), **{k: m[k] for k in m}))
        print(f"{ad:16s} {bek:18s} merkez {q[0]:5.1f} (%{ozet[ad][2]:3.0f})  beş pencere {np.sort(q).round(1)}  d:",
              " ".join(f"{k[:9]}={x:+.1f}" for k, x in zip(P.AGIRLIK, u[0])))
    gecti = {}
    for t, ad in ((0, "merkez"), (1, "ortanca")):
        y = min(ozet["Ihlara"][t], ozet["Soğanlı"][t])
        n = max(ozet[k][t] for k in ("Konya Ovası", "Büyük Kanyon", "Erciyes yamacı"))
        yz = min(ozet["Ihlara"][t + 2], ozet["Soğanlı"][t + 2])
        gecti[ad] = bool(y > n and yz >= 80)
        print(f"{ad}: yüksek beklenenlerin en düşüğü {y:.1f}, düşük beklenenlerin en yükseği {n:.1f}, en düşük yüzdelik {yz:.0f} -> "
              f"{'GEÇTİ' if gecti[ad] else 'KALDI'}")
    for i, ((la, lo), m, s) in enumerate(zip([p for p, _ in z], zp, zq)):
        sat.append(dict(grup="Dünya rastgele", ad=f"D{i + 1:03d}", pencere=0, enlem=la, boylam=lo, puan=round(float(s), 2),
                        dunya_yuzdelik=P.yuzdelik(s, zq), **m))
    alan = list(dict.fromkeys(k for s in sat for k in s))
    with open(CIKTI / "dunya_puanlari.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, alan)
        w.writeheader()
        w.writerows(sat)
    json.dump(dict(gecti=gecti, ozet=ozet), open(CIKTI / "dunya_sinavi.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
