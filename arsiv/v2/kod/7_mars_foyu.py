"""Adım 7: Mars pencerelerinin kör etiket föyü. 25 aday ve 150 rastgele pencere karışık sırada, ad ve puan gösterilmeden.
  python kod/7_mars_foyu.py <klasör>
"""
import csv
import json
import sys

import numpy as np
from matplotlib.colors import LightSource

import kosum as K
from veri import CIKTI, mars_penceresi

if __name__ == "__main__":
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    s = sorted(csv.DictReader(open(CIKTI / "mars_puanlari.csv", encoding="utf-8-sig")), key=lambda x: x["ad"])
    s = [s[i] for i in np.random.default_rng(7).permutation(len(s))]
    json.dump([x["ad"] for x in s], open(CIKTI / "mars_etiket_sirasi.json", "w", encoding="utf8"), ensure_ascii=False)
    for f in range(0, len(s), 36):
        fig, e = plt.subplots(6, 6, figsize=(15, 15.8))
        for x in e.flat:
            x.axis("off")
        for k, (x, y) in enumerate(zip(e.flat, s[f:f + 36])):
            c = mars_penceresi(float(y["enlem"]), float(y["boylam"]))["z"][K.CEKIRDEK_PX, K.CEKIRDEK_PX]
            x.imshow(LightSource(315, 45).hillshade(c, vert_exag=2, dx=30, dy=30), cmap="gray", vmin=0, vmax=1)
            x.set_title(f"{f + k + 1}  ({np.nanmax(c) - np.nanmin(c):.0f} m)", fontsize=10)
        plt.tight_layout(pad=0.4)
        plt.savefig(f"{sys.argv[1]}/mfoy{f // 36 + 1}.png", dpi=80)
        plt.close(fig)
    print(len(s), "pencere çizildi")
