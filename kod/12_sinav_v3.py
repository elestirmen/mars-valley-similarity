"""Sürüm 3 sınavı.
  python kod/12_sinav_v3.py --dondur   puanı kurar, dosya özetlerini kaydeder
  python kod/12_sinav_v3.py            dondurma kaydını denetler, sınavı yapar: cikti/sinav_v3.json, cikti/sinav_v3_puanlar.csv
"""
import csv
import hashlib
import importlib
import json
import sys
from datetime import datetime

import numpy as np

import alanlar as A
import alanlar_v3 as A3
import kosum as K
import puan as P
import vadi_haritasi as H
from veri import CIKTI, KOK

S2 = importlib.import_module("2_dunya_sinavi")
DOSYALAR = ["puan_tanimi.md", *(f"kod/{k}.py" for k in ("olcum", "puan", "kosum", "kraterler", "alanlar", "alanlar_v3", "vadi_haritasi", "veri", "12_sinav_v3")),
            "cikti/puan_parametreleri.json", "cikti/mars_alanlari_v3.json"]
KAYIT = CIKTI / "dondurma_v3.json"


def ozetler():
    return {d: hashlib.sha256((KOK / d).read_bytes().replace(b"\r\n", b"\n")).hexdigest() for d in DOSYALAR}


def uygun(m):
    return m["dolgu_orani"] <= 0.10 and m["krater_orani"] <= 0.5 and np.isfinite(m["egim_p50"])


def denetle():
    d = json.load(open(KAYIT))
    fark = [k for k, h in ozetler().items() if d["sha256"][k] != h]
    print("dondurma", d["zaman"], "| değişen dosya:", fark or "yok")
    return not fark


def main():
    if "--dondur" in sys.argv:
        gor = K.olc_hepsi([("dunya", *p) for p in A.bes_pencere(*A.GOREME[1:])])
        P.kur(gor, [m for _, m in S2.zemin()])
        json.dump({"zaman": datetime.now().isoformat(timespec="seconds"), "sha256": ozetler()}, open(KAYIT, "w"), indent=1)
        print("donduruldu; Göreme pencereleri:", P.puanla(gor)[0].round(0))
        return
    assert denetle(), "dondurulmuş dosya değişmiş"
    zq = P.puanla([m for _, m in S2.zemin(tohum=A.TOHUM2)])[0]
    yer = {}
    for ad, la, lo, bek in A3.DUNYA_SINAMA3:
        q = P.puanla(K.olc_hepsi([("dunya", *p) for p in A.bes_pencere(la, lo)]))[0]
        yer[ad] = dict(beklenti=bek, enlem=la, boylam=lo, merkez=float(q[0]), ortanca=float(np.median(q)),
                       merkez_yuzde=P.yuzdelik(q[0], zq), ortanca_yuzde=P.yuzdelik(np.median(q), zq))
        print(f"{ad[:38]:38s} {bek:6s} merkez {q[0]:3.0f} (%{yer[ad]['merkez_yuzde']:3.0f}) ortanca {np.median(q):3.0f} (%{yer[ad]['ortanca_yuzde']:3.0f})")
    yuk, dus = ([v for v in yer.values() if v["beklenti"] == b] for b in ("yüksek", "düşük"))
    k1 = all(min(v[t] for v in yuk) > max(v[t] for v in dus) for t in ("merkez", "ortanca"))
    k2 = all(v[t] >= 80 for v in yuk for t in ("merkez_yuzde", "ortanca_yuzde"))
    al, sat = json.load(open(CIKTI / "mars_alanlari_v3.json")), []
    for g in ("sinav_vadili", "sinav_yakin", "sinav_rastgele"):
        r = K.olc_hepsi([("mars", *p) for p in al[g]])
        i = [k for k, m in enumerate(r) if uygun(m)]
        print(f"{g}: {len(i)}/{len(r)} pencere uygun")
        for k, q in zip(i, P.puanla([r[k] for k in i])[0]):
            sat.append(dict(grup=g, enlem=al[g][k][0], boylam=al[g][k][1], puan=float(q), harita_vadi_km=H.vadi_km(*al[g][k]), **r[k]))
    q, g = np.array([s["puan"] for s in sat]), np.array([s["grup"] for s in sat])
    a_yakin, a_rast = S2.auc(q[g == "sinav_vadili"], q[g == "sinav_yakin"]), S2.auc(q[g == "sinav_vadili"], q[g == "sinav_rastgele"])
    ilk = np.argsort(-q)[:20]
    n20 = int((g[ilk] == "sinav_vadili").sum())
    k3, k4 = a_yakin >= 0.75, n20 >= 15
    print(f"1. sıralama {'geçti' if k1 else 'KALDI'} | 2. yüzdelik {'geçti' if k2 else 'KALDI'} | 3. vadili / yakın vadisiz AUC {a_yakin:.2f} "
          f"{'geçti' if k3 else 'KALDI'} (rastgele vadisize karşı {a_rast:.2f}) | 4. ilk 20'de vadili {n20} {'geçti' if k4 else 'KALDI'}")
    ag = np.array([s["vadi_agi"] for s in sat])
    print(f"bilgi: yalnız vadi ağı ölçüsü AUC {S2.auc(ag[g == 'sinav_vadili'], ag[g == 'sinav_yakin']):.2f}")
    with open(CIKTI / "sinav_v3_puanlar.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, list(sat[0]))
        w.writeheader()
        w.writerows(sorted(sat, key=lambda s: -s["puan"]))
    json.dump(dict(siralama=k1, yuzdelik=k2, auc_yakin=a_yakin, auc_rastgele=a_rast, ilk20_vadili=n20, gecti=bool(k1 and k2 and k3 and k4), yer=yer,
                   n={x: int((g == x).sum()) for x in set(g)}), open(CIKTI / "sinav_v3.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
