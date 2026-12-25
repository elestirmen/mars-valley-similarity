"""Adım 5: Mars pencerelerini indir, ölç, dondurulmuş puanla puanla.

  python kod/5_mars.py --indir   pencereleri önbelleğe al (yarıda kalırsa kaldığı yerden sürer)
  python kod/5_mars.py           ölç ve puanla; cikti/mars_puanlari.csv, cikti/mars_ozeti.json
"""
import csv
import hashlib
import importlib
import json
import sys
from datetime import datetime

import numpy as np

import alanlar as A
import alanlar_mars as AM
import kosum as K
import puan as P
from veri import CIKTI

N_CEKILEN = 260        # çekilen rastgele nokta
N_GECERLI = 150        # dağılıma giren ilk geçerli pencere sayısı


def rastgele():
    return [("mars", float(la), float(lo)) for la, lo in A.rastgele_noktalar(N_CEKILEN, AM.TOHUM_MARS)]


def esikler():
    o = json.load(open(CIKTI / "dunya_sinavi.json", encoding="utf8"))["ozet"].values()
    return (min(v["ortanca"] for v in o if v["beklenti"] == "yüksek"),
            max(max(v["ortanca"], v["merkez"]) for v in o if "düşük" in v["beklenti"]))


def main():
    aday = [("mars", la, lo) for _, la, lo in AM.MARS_ADAY]
    if "--indir" in sys.argv:
        K.indir(aday + rastgele(), 16)
        print("bitti")
        return
    # Dondurulmuş puan değişmemiş olmalı; aday listesi puanlamadan önce kayda geçer
    d = json.load(open(CIKTI / "dondurma.json"))
    oz = importlib.import_module("2_dunya_sinavi").ozetler()
    print("dondurmadan sonra değişen dosya:", [k for k, h in oz.items() if d["sha256"][k] != h] or "yok")
    h = hashlib.sha256(json.dumps(AM.MARS_ADAY).encode()).hexdigest()
    if "mars_aday_sha256" not in d:
        d.update(mars_aday_sha256=h, mars_aday_zaman=datetime.now().isoformat(timespec="seconds"))
        json.dump(d, open(CIKTI / "dondurma.json", "w"), indent=1)
    assert d["mars_aday_sha256"] == h, "aday listesi puanlamadan sonra değişmiş"
    r = K.olc_hepsi(aday + rastgele())
    ra, rr = r[:len(aday)], r[len(aday):]
    uygun = [np.isfinite(m["egim_p50"]) and m["krater_orani"] <= 0.5 for m in rr]
    print(f"rastgele: {len(rr)} çekildi, dolgu yüzünden elenen {sum(m['dolgu_orani'] > 0.1 for m in rr)}, "
          f"krater etkili {sum(m['krater_orani'] > 0.5 for m in rr)}, uygun {sum(uygun)}")
    sec = [i for i, u in enumerate(uygun) if u][:N_GECERLI]
    zq, zd = P.puanla([rr[i] for i in sec])
    guclu, orta = esikler()
    print(f"eşikler: güçlü >= {guclu:.1f}, orta > {orta:.1f} | rastgele Mars (n={len(sec)}) %5/50/80/90/95/en çok: "
          f"{np.percentile(zq, [5, 50, 80, 90, 95, 100]).round(0)}")
    sat = []

    def ekle(grup, ad, n, m, q, u):
        gec = np.isfinite(q)
        sat.append(dict(grup=grup, ad=ad, enlem=n[1], boylam=n[2], puan=round(float(q), 2) if gec else "",
                        mars_yuzdelik=round(P.yuzdelik(q, zq), 1) if gec else "",
                        benzerlik="" if not gec else "güçlü" if q >= guclu else "orta" if q > orta else "zayıf",
                        krater_etkili=m["krater_orani"] > 0.5, yardang_olabilir=bool(m.get("yardang", 0) > 0.3), **m,
                        **{f"d_{k}": round(float(x), 2) for k, x in zip(P.AGIRLIK, u)}))
    qa, ua = P.puanla(ra)
    for (ad, *_), n, m, q, u in zip(AM.MARS_ADAY, aday, ra, qa, ua):
        ekle("Mars aday", ad, n, m, q, u)
    for j, i in enumerate(sec):
        ekle("Mars rastgele", f"M{i + 1:03d}", rastgele()[i], rr[i], zq[j], zd[j])
    sat.sort(key=lambda s: -(s["puan"] if s["puan"] != "" else -1))
    with open(CIKTI / "mars_puanlari.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, list(dict.fromkeys(k for s in sat for k in s)))
        w.writeheader()
        w.writerows(sat)
    for s in [s for i, s in enumerate(sat) if i < 16 or s["grup"] == "Mars aday"]:
        if s["puan"] == "":
            print(s["ad"], "ölçülemedi: dolgu", round(s["dolgu_orani"], 2), "krater", round(s["krater_orani"], 2))
            continue
        print(f"{s['ad'][:26]:26s} {s['enlem']:7.2f} {s['boylam']:8.2f} puan {s['puan']:3.0f} (%{s['mars_yuzdelik']:3.0f}) {s['benzerlik']:5s} "
              f"krater {s['krater_orani']:.2f}{'!' if s['krater_etkili'] else ' '} yard {s['yardang']:.2f} derin {s['vadi_derinlik']:4.0f} "
              f"aralık {s['vadi_aralik'] / 1000:4.1f} yoğ {s['vadi_yogunluk']:.2f} e50 {s['egim_p50']:4.1f} fark {s['yerel_fark']:4.0f} "
              f"plato {s['plato_orani']:.2f} konum {s['duzluk_konumu']:+.2f}")
    json.dump(dict(guclu=guclu, orta=orta, n_rastgele=len(sec), rastgele_puan=np.sort(zq).round(2).tolist(),
                   aday_puan={ad: float(q) for (ad, *_), q in zip(AM.MARS_ADAY, qa)}),
              open(CIKTI / "mars_ozeti.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
