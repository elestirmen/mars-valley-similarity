"""İlk 10 yerin kör denetimi için föy: ilk 10 Mars yeri, haritada vadisi olmayan 10 yakın yer ve MESA kadar bulanık 4 Dünya yeri karışık sırada.
  python kod/15_kor_foy.py <klasör>     föyü çizer, sırayı cikti/kor_foy_sirasi.json'a yazar (föyde ad, puan ve gezegen yoktur)
"""
import csv
import json
import sys

import numpy as np
from matplotlib.colors import LightSource

import alanlar as A
import alanlar_v3 as A3
import kosum as K
import olcum as o
from veri import CIKTI, dunya_penceresi, mars_penceresi

if __name__ == "__main__":
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    r = np.random.default_rng(31)
    hepsi = {s["ad"]: s for s in csv.DictReader(open(CIKTI / "mars_v3.csv", encoding="utf-8-sig"))}
    ilk = json.load(open(CIKTI / "mars_v3_ozeti.json", encoding="utf8"))["ilk10"]
    yok = sorted(a for a, s in hepsi.items() if s["grup"] == "Mars sınav, yakın vadisiz" and a not in ilk)
    L = [("ilk10", a, float(hepsi[a]["enlem"]), float(hepsi[a]["boylam"])) for a in ilk]
    L += [("vadisiz", a, float(hepsi[a]["enlem"]), float(hepsi[a]["boylam"])) for a in r.choice(yok, 10, replace=False)]
    L += [("dunya", *A.GOREME)] + [("dunya", *x[:3]) for x in (A.DUNYA_SINAMA2[0], A3.DUNYA_SINAMA3[0], A3.DUNYA_SINAMA3[2])]
    L = [L[i] for i in r.permutation(len(L))]
    json.dump([list(map(str, x)) for x in L], open(CIKTI / "kor_foy_sirasi.json", "w", encoding="utf8"), ensure_ascii=False, indent=0)
    for f in range(2):
        fig, e = plt.subplots(3, 4, figsize=(16, 12.5))
        for k, (x, (g, _, la, lo)) in enumerate(zip(e.flat, L[12 * f:12 * f + 12])):
            z = o.mesa_gibi(dunya_penceresi(la, lo)["z"]) if g == "dunya" else mars_penceresi(la, lo)["z"]
            x.imshow(LightSource(315, 45).hillshade(z, vert_exag=2, dx=30, dy=30)[K.CEKIRDEK_PX, K.CEKIRDEK_PX], cmap="gray", vmin=0, vmax=1, interpolation="lanczos")
            x.set_title(f"{12 * f + k + 1}", fontsize=15)
            x.axis("off")
        plt.tight_layout(pad=0.5)
        plt.savefig(f"{sys.argv[1]}/kor{f + 1}.png", dpi=95)
