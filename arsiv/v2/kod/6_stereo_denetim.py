"""Adım 6: ilk sıradaki Mars yerlerinde denetim.
a) Pencere 1,5 km kaydırılınca puan ne oluyor (ilk 5)
b) CTX stereo DEM varsa aynı ölçümler onunla tekrar (USGS, HiRISE kataloglarında bu yerler için ürün yok)
  python kod/6_stereo_denetim.py --katalog   ilk 10 yer ve iki aday için USGS kataloğunu sorar (veri/stereo_katalog.json)
  python kod/6_stereo_denetim.py             denetim; cikti/stereo_denetim.csv
PDS arşivindeki HiRISE DEM'leri ayrıca ODE REST ile soruldu (23 Aralık 2026): ilk beş yerin hiçbirinde yok.
"""
import csv
import json
import subprocess
import sys

import numpy as np

import alanlar as A
import kosum as K
import olcum as o
import puan as P
from veri import CIKTI, R_MARS, VERI, mars_penceresi, uzak_dem_penceresi

STAC = "https://stac.astrogeology.usgs.gov/api/collections/{}/items?limit=100&bbox={},{},{},{}"


def katalog(sira):
    """Her yer için pencere çekirdeğini kaplama oranı, kimlik ve DEM adresi (en iyi kaplayan 6 ürün)."""
    h, r = 0.071, []
    for s in sira[:10] + [s for s in sira if s["ad"] in ("Warrego Valles 3", "MFF Lucus Planum")]:
        la, lo = float(s["enlem"]), float(s["boylam"])
        for c in ("mro_ctx_controlled_usgs_dtms", "mro_hirise_socet_dtms"):
            j = json.loads(subprocess.run(["curl", "-s", "-m", "45", STAC.format(c, lo - h, la - h, lo + h, la + h)], capture_output=True).stdout)
            o = []
            for t in j["features"]:
                b = t["bbox"]
                kap = max(0, min(lo + h, b[2]) - max(lo - h, b[0])) * max(0, min(la + h, b[3]) - max(la - h, b[1])) / (4 * h * h)
                k = [x["href"] for x in t["assets"].values() if x["href"].lower().endswith(("dtm.tif", "dem.tif", "-adj.tif"))
                     or ("dtm" in x["href"] and x["href"].endswith("A01.tif"))]
                o.append((round(kap, 2), t["id"], k[:1]))
            r.append((s["ad"], c.split("_")[1], sorted(o, reverse=True)[:6]))
    json.dump(r, open(VERI / "stereo_katalog.json", "w"), indent=1)


if __name__ == "__main__":
    sira = [s for s in csv.DictReader(open(CIKTI / "mars_puanlari.csv", encoding="utf-8-sig")) if s["puan"]]
    if "--katalog" in sys.argv:
        katalog(sira)
        sys.exit()
    ilk5 = [s for s in sira if s["krater_etkili"] == "False"][:5]
    nok = {s["ad"]: A.bes_pencere(float(s["enlem"]), float(s["boylam"]), R_MARS / 1000) for s in ilk5}
    K.indir([("mars", *p) for n in nok.values() for p in n], 12)
    cik = []
    for ad, n in nok.items():
        q = P.puanla([K.mars(*p) for p in n])[0]
        w = mars_penceresi(*n[0])
        print(f"{ad:18s} merkez {q[0]:.0f}, kaydırılmış {np.sort(q[1:]).round(0)}, ortanca {np.median(q):.0f}; "
              f"tipik hatası 10 m'yi aşan alan %{100 * (w['bsinif'][K.CEKIRDEK_PX, K.CEKIRDEK_PX] > 0).mean():.0f}")
        cik.append(dict(ad=ad, tur="kaydırma", puan_merkez=round(float(q[0]), 1), puan_en_az=round(float(q.min()), 1),
                        puan_ortanca=round(float(np.median(q)), 1)))
    kat = {(a, c): v for a, c, v in json.load(open(VERI / "stereo_katalog.json"))}
    for s in sira:
        aday = [t for t in kat.get((s["ad"], "ctx"), []) if t[0] >= 0.99 and t[2]]
        if not aday:
            continue
        la, lo = float(s["enlem"]), float(s["boylam"])
        for kap, kimlik, url in aday[:2]:
            try:
                z = uzak_dem_penceresi(url[0], la, lo)
            except Exception as e:
                print(s["ad"], kimlik[:26], "okunamadı", str(e)[:50])
                continue
            c = z[K.CEKIRDEK_PX, K.CEKIRDEK_PX]
            if np.isfinite(c).mean() < 0.9:
                print(s["ad"], kimlik[:26], "dolu oran düşük:", round(float(np.isfinite(c).mean()), 2))
                continue
            w = mars_penceresi(la, lo)
            _, kotu, kr = K.mars_maskeleri(la, lo, w)
            bos = ~np.isfinite(z)
            haric = kr | bos.reshape(300, 2, 300, 2).any(axis=(1, 3))
            sat = dict(ad=s["ad"], tur="CTX stereo", kimlik=kimlik, puan_mesa=float(s["puan"]))
            # Stereo DEM Dünya DEM'i gibi işlenir (MESA kadar bulanıklaştırılır); ikinci sayı bulanıklaştırmadan
            for t, q in (("stereo_mesa_gibi", o.mesa_gibi(z)), ("stereo_ham", z)):
                m = o.olc(o.hazirla(q), haric=haric)
                sat[f"puan_{t}"] = round(float(P.puanla([m])[0][0]), 1)
                sat.update({f"{k}_{t}": round(m[k], 3) for k in ("egim_p50", "yerel_fark", "vadi_derinlik", "vadi_yogunluk", "duzluk_konumu")})
            a = o.hazirla(w["z"])[80:220, 80:220]
            b = o.hazirla(np.where(bos, np.nanmedian(z), z))[80:220, 80:220]
            sat["bicim_uyumu_r"] = round(float(np.corrcoef((a - a.mean()).ravel(), (b - b.mean()).ravel())[0, 1]), 2)
            cik.append(sat)
            print(f"{s['ad']:16s} {kimlik[:26]} MESA {float(s['puan']):.0f} -> stereo {sat['puan_stereo_mesa_gibi']:.0f} "
                  f"(bulanıklaştırmadan {sat['puan_stereo_ham']:.0f}); yükselti deseni r={sat['bicim_uyumu_r']}; "
                  f"derinlik MESA {float(s['vadi_derinlik']):.0f}, stereo {sat['vadi_derinlik_stereo_ham']:.0f} m")
    with open(CIKTI / "stereo_denetim.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, list(dict.fromkeys(k for s in cik for k in s)))
        w.writeheader()
        w.writerows(cik)
