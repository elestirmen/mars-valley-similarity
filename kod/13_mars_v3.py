"""Sürüm 3: puanlanmış bütün Mars yerlerinin sıralaması, eşikler, kaydırma denetimi ve stereo model araması.
Çıktı: cikti/mars_v3.csv, cikti/dunya_v3.csv, cikti/mars_v3_ozeti.json, veri/stereo_katalog_v3.json
"""
import csv
import importlib
import json
import math
import subprocess
from concurrent.futures import ThreadPoolExecutor

import numpy as np

import alanlar as A
import alanlar_v3 as A3
import kosum as K
import puan as P
import vadi_haritasi as H
from veri import CIKTI, R_MARS, VERI

S2, S3 = importlib.import_module("2_dunya_sinavi"), importlib.import_module("12_sinav_v3")
STAC = "https://stac.astrogeology.usgs.gov/api/collections/{}/items?limit=100&bbox={},{},{},{}"
ODE = ("https://oderest.rsl.wustl.edu/live2/?query=product&results=m&output=JSON&target=mars&ihid=MRO&iid=HIRISE&pt=DTM&limit=100"
       "&westernlon={:.3f}&easternlon={:.3f}&minlat={:.3f}&maxlat={:.3f}")


def _json(u):
    try:
        return json.loads(subprocess.run(["curl", "-s", "-m", "40", u], capture_output=True).stdout)
    except ValueError:
        return {}


def stereo(s):
    """USGS CTX ve HiRISE (STAC) ile PDS HiRISE (ODE) DEM'leri; kaplama = çekirdeğin ürün kutusunda kalan payı."""
    h, la, lo, r = 0.071, s["enlem"], s["boylam"], []
    for c in ("mro_ctx_controlled_usgs_dtms", "mro_hirise_socet_dtms"):
        for t in _json(STAC.format(c, lo - h, la - h, lo + h, la + h)).get("features", []):
            b = t["bbox"]
            kap = max(0, min(lo + h, b[2]) - max(lo - h, b[0])) * max(0, min(la + h, b[3]) - max(la - h, b[1])) / (4 * h * h)
            k = [x["href"] for x in t["assets"].values() if x["href"].lower().endswith(("dtm.tif", "dem.tif", "-adj.tif"))
                 or ("dtm" in x["href"] and x["href"].endswith("A01.tif"))]
            r.append((round(kap, 2), c.split("_")[1], t["id"], k[:1]))
    p = _json(ODE.format(lo % 360 - h, lo % 360 + h, la - h, la + h)).get("ODEResults", {}).get("Products")
    n = 0 if not isinstance(p, dict) else len(p["Product"]) if isinstance(p["Product"], list) else 1
    return dict(ad=s["ad"], usgs=sorted(r, reverse=True)[:6], pds_hirise=n)


def main():
    assert S3.denetle()
    # Dünya eşikleri
    zq = P.puanla([m for _, m in S2.zemin(tohum=A.TOHUM2)])[0]
    dun, ort = [], {}
    for ad, la, lo, bek in [(*A.GOREME, "başvuru"), *A.DUNYA_SINAMA, *A.DUNYA_SINAMA2, *A3.DUNYA_SINAMA3]:
        nok = A.bes_pencere(la, lo)
        m = K.olc_hepsi([("dunya", *p) for p in nok])
        q = P.puanla(m)[0]
        ort[ad] = (bek, float(q[0]), float(np.median(q)))
        dun += [dict(grup="Dünya", ad=ad, pencere=i, enlem=n[0], boylam=n[1], beklenti=bek, puan=round(float(x), 2),
                     dunya_yuzdelik=P.yuzdelik(x, zq), **t) for i, (n, t, x) in enumerate(zip(nok, m, q))]
    guclu = min(v[2] for v in ort.values() if v[0] == "yüksek")
    orta = max(max(v[1:]) for v in ort.values() if "düşük" in v[0])
    print(f"eşikler: güçlü >= {guclu:.1f}, orta > {orta:.1f}")
    # Mars
    al = json.load(open(CIKTI / "mars_alanlari_v3.json"))
    liste = [(s["grup"], s["ad"], float(s["enlem"]), float(s["boylam"]))
             for s in csv.DictReader(open(CIKTI.parent / "arsiv/v2/cikti/mars_puanlari.csv", encoding="utf-8-sig"))]
    for g, k, h in (("Mars geliştirme, vadili", "gelistirme_vadili", "GV"), ("Mars geliştirme, yakın vadisiz", "gelistirme_yakin", "GY"),
                    ("Mars sınav, vadili", "sinav_vadili", "SV"), ("Mars sınav, yakın vadisiz", "sinav_yakin", "SY"),
                    ("Mars sınav, rastgele vadisiz", "sinav_rastgele", "SR")):
        liste += [(g, f"{h}{i:03d}", *p) for i, p in enumerate(al[k], 1)]
    r = K.olc_hepsi([("mars", *x[2:]) for x in liste])
    ok = [i for i, m in enumerate(r) if S3.uygun(m)]
    q = P.puanla([r[i] for i in ok])[0]
    ras = np.array([x for i, x in zip(ok, q) if liste[i][0] == "Mars rastgele"])
    sat = [dict(grup=liste[i][0], ad=liste[i][1], enlem=liste[i][2], boylam=liste[i][3], puan=round(float(x), 2),
                mars_yuzdelik=round(P.yuzdelik(x, ras), 1), benzerlik="güçlü" if x >= guclu else "orta" if x > orta else "zayıf",
                harita_vadi_km=round(H.vadi_km(*liste[i][2:]), 1), yardang_olabilir=bool(r[i]["yardang"] > 0.3), **r[i]) for i, x in zip(ok, q)]
    sat.sort(key=lambda s: -s["puan"])
    hr = [s for s in sat if s["grup"] == "Mars rastgele"]
    print(f"{len(sat)} yer puanlandı ({len(liste)} yerden); rastgele {len(ras)}: güçlü eşiğini aşan {(ras >= guclu).sum()}, "
          f"bunlardan haritada vadili {sum(s['harita_vadi_km'] >= 4 for s in hr if s['puan'] >= guclu)}; en yüksek {ras.max():.0f}")
    # Birbirine 40 km'den yakın olanların iyisi kalır
    ilk = []
    for s in sat:
        if A3._uzak(s["enlem"], s["boylam"], [(t["enlem"], t["boylam"]) for t in ilk], 40):
            ilk.append(s)
        if len(ilk) == 10:
            break
    nok = [A.bes_pencere(s["enlem"], s["boylam"], R_MARS / 1000) for s in ilk]
    K.indir([("mars", *p) for n in nok for p in n[1:]], 14)
    with ThreadPoolExecutor(6) as h:
        st = list(h.map(stereo, ilk))
    json.dump(st, open(VERI / "stereo_katalog_v3.json", "w"), indent=1)
    kay = {}
    for s, n, t in zip(ilk, nok, st):
        x = P.puanla(K.olc_hepsi([("mars", *p) for p in n]))[0]
        x = x[np.isfinite(x)]
        kay[s["ad"]] = dict(en_az=float(x.min()), ortanca=float(np.median(x)))
        print(f"{s['ad']:17s} {s['enlem']:7.2f} {s['boylam'] % 360:7.2f}D puan {s['puan']:3.0f} (%{s['mars_yuzdelik']:3.0f}) kayınca en az {x.min():3.0f} ortanca {np.median(x):3.0f} "
              f"| harita {s['harita_vadi_km']:4.1f} km, ağ {s['vadi_agi']:4.1f} km, derin {s['vadi_derinlik']:3.0f} m, aralık {s['vadi_aralik'] / 1000:.1f}, eğim {s['egim_p50']:.1f} "
              f"| CTX {[k[0] for k in t['usgs'] if k[1] == 'ctx'][:2]} HiRISE {sum(k[1] == 'hirise' for k in t['usgs'])}+{t['pds_hirise']}")
    for ad, v in (("mars_v3", sat), ("dunya_v3", dun)):
        with open(CIKTI / f"{ad}.csv", "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, list(v[0]))
            w.writeheader()
            w.writerows(v)
    json.dump(dict(guclu=guclu, orta=orta, n=len(sat), rastgele_puan=np.sort(ras).round(2).tolist(), dunya={k: v for k, v in ort.items()},
                   ilk10=[s["ad"] for s in ilk], kaydirma=kay), open(CIKTI / "mars_v3_ozeti.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
