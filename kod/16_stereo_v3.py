"""İlk 10 yerde CTX stereo modeli varsa ölçümü onunla tekrarlar: cikti/stereo_v3.csv. Görsel: <klasör>/stereo_v3_<ad>.png"""
import csv
import json
import sys

import numpy as np
from matplotlib.colors import LightSource

import kosum as K
import olcum as o
import puan as P
from veri import CIKTI, VERI, mars_penceresi, uzak_dem_penceresi

if __name__ == "__main__":
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    hepsi = {s["ad"]: s for s in csv.DictReader(open(CIKTI / "mars_v3.csv", encoding="utf-8-sig"))}
    cik = []
    for t in json.load(open(VERI / "stereo_katalog_v3.json")):
        s = hepsi[t["ad"]]
        la, lo = float(s["enlem"]), float(s["boylam"])
        w = mars_penceresi(la, lo)
        kare = [("MESA", w["z"])]
        for kap, tur, kimlik, url in t["usgs"]:
            if kap < 0.9 or not url:
                continue
            z = uzak_dem_penceresi(url[0], la, lo)
            bos = ~np.isfinite(z)
            dolu = 1 - bos[K.CEKIRDEK_PX, K.CEKIRDEK_PX].mean()
            if dolu < 0.9:
                print(t["ad"], kimlik, f"dolu oran düşük {dolu:.2f}")
                continue
            _, _, kr = K.mars_maskeleri(la, lo, w)
            m = {k: o.olc(o.hazirla(q), haric=kr | bos.reshape(300, 2, 300, 2).any(axis=(1, 3))) for k, q in (("mesa_gibi", o.mesa_gibi(z)), ("ham", z))}
            q = {k: float(P.puanla([v])[0][0]) for k, v in m.items()}
            a, b = o.hazirla(w["z"])[80:220, 80:220], o.hazirla(np.where(bos, np.nanmedian(z), z))[80:220, 80:220]
            r = float(np.corrcoef(a.ravel(), b.ravel())[0, 1])
            cik.append(dict(ad=t["ad"], tur=tur, kimlik=kimlik, puan_mesa=s["puan"], puan_stereo=round(q["mesa_gibi"], 1), puan_stereo_ham=round(q["ham"], 1),
                            ag_mesa=s["vadi_agi"], ag_stereo=round(m["mesa_gibi"]["vadi_agi"], 1), uyum_r=round(r, 2)))
            print(cik[-1])
            kare.append((kimlik[:22], z))
        if len(kare) > 1:
            f, e = plt.subplots(1, len(kare), figsize=(6 * len(kare), 6.3))
            for x, (ad, z) in zip(e, kare):
                x.imshow(LightSource(315, 45).hillshade(z, vert_exag=2, dx=30, dy=30)[K.CEKIRDEK_PX, K.CEKIRDEK_PX], cmap="gray", vmin=0, vmax=1)
                x.set_title(f"{t['ad']} {ad}")
                x.axis("off")
            plt.tight_layout()
            plt.savefig(f"{sys.argv[1]}/stereo_v3_{t['ad']}.png", dpi=70)
    if cik:
        with open(CIKTI / "stereo_v3.csv", "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, list(cik[0]))
            w.writeheader()
            w.writerows(cik)
