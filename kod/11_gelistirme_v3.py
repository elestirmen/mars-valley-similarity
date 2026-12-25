"""Sürüm 3'ün geliştirilmesi: vadi ağı ölçüsünün ağırlığı yalnız daha önce kullanılmış yerlerde ve geliştirme dilimlerinde denenir."""
import csv
import importlib
import json

import numpy as np

import alanlar as A
import kosum as K
import puan as P
import vadi_haritasi as H
from veri import CIKTI

S2 = importlib.import_module("2_dunya_sinavi")


def uygun(m):
    return m["dolgu_orani"] <= 0.10 and m["krater_orani"] <= 0.5 and np.isfinite(m["egim_p50"])


def main():
    al = json.load(open(CIKTI / "mars_alanlari_v3.json"))
    esk = [s for s in csv.DictReader(open(CIKTI.parent / "arsiv/v2/cikti/mars_puanlari.csv", encoding="utf-8-sig"))]
    et = json.load(open(CIKTI / "mars_etiket_sonucu.json", encoding="utf8"))["etiket"]
    yer = [A.GOREME, *A.DUNYA_SINAMA, *A.DUNYA_SINAMA2]
    gor = K.olc_hepsi([("dunya", *p) for p in A.bes_pencere(*A.GOREME[1:])])
    zem = [m for _, m in S2.zemin()]
    z2 = [m for _, m in S2.zemin(tohum=A.TOHUM2)]
    ym = K.olc_hepsi([("dunya", x[1], x[2]) for x in yer])
    grup = {"eski": [(float(s["enlem"]), float(s["boylam"])) for s in esk], "vadili": al["gelistirme_vadili"], "yakin": al["gelistirme_yakin"]}
    r = {k: K.olc_hepsi([("mars", *p) for p in v]) for k, v in grup.items()}
    e = json.load(open(CIKTI / "etiketler.json", encoding="utf8"))
    de = np.array([2 if i in e["2"] else 1 if i in e["1"] else 0 for i in range(1, 101)])
    ok = {k: np.array([uygun(m) for m in v]) for k, v in r.items()}
    me = np.array([et.get(s["ad"], 0) for s in esk])[ok["eski"]]
    hk = np.array([H.vadi_km(*p) for p in grup["eski"]])[ok["eski"]]
    print("uygun:", {k: f"{v.sum()}/{len(v)}" for k, v in ok.items()})
    m = {k: [a for a, b in zip(v, ok[k]) if b] for k, v in r.items()}
    print("vadi ağı km, ortanca: Göreme", np.median([x["vadi_agi"] for x in gor]).round(1),
          {k: float(np.median([x["vadi_agi"] for x in v]).round(1)) for k, v in m.items()})
    for W in (0.0, 0.2, 0.4, 0.5, 0.6):
        P.AGIRLIK = {**{k: (a * (1 - W), t) for k, (a, t) in P._SURUM2.items()}, "vadi_agi": (W, "log1")}
        p = P.kur(gor, zem)
        q = {k: P.puanla(v, p)[0] for k, v in m.items()}
        qe, qy, qz = q["eski"], P.puanla(ym, p)[0], P.puanla(z2, p)[0]
        a = S2.auc
        ilk = np.argsort(-np.r_[q["vadili"], q["yakin"]])[:15]
        print(f"W={W}: vadili / yakın vadisiz {a(q['vadili'], q['yakin']):.2f}, / rastgele {a(q['vadili'], qe[hk == 0]):.2f} | ilk 15'te vadili "
              f"{(ilk < len(q['vadili'])).sum()} | göz evet {a(qe[me > 0], qe[me == 0]):.2f}, belirgin {a(qe[me == 2], qe[me == 0]):.2f} | "
              f"Dünya {a(qz[de > 0], qz[de == 0]):.2f}, belirgin {a(qz[de == 2], qz[de == 0]):.2f}\n     "
              + " ".join(f"{x[0][:7]}={v:.0f}" for x, v in zip(yer, qy)))
    for k in ("vadi_agi", "vadi_derinlik", "vadi_yogunluk", "yerel_fark"):
        x = {g: np.array([t[k] for t in v]) for g, v in m.items()}
        print(f"tek başına {k}: vadili / yakın vadisiz {S2.auc(x['vadili'], x['yakin']):.2f}")


if __name__ == "__main__":
    main()
