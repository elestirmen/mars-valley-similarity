"""Kör etiketleme föyü: yeni rastgele Dünya pencerelerinin kabartması, puan hesaplanmadan. Föyde yalnız sıra numarası vardır.

  python kod/4_etiket_foyu.py --indir      pencereleri önbelleğe al (yarıda kalırsa kaldığı yerden sürer)
  python kod/4_etiket_foyu.py <klasör>     100 pencereyi 4 föy halinde çiz
"""
import importlib
import json
import sys

import numpy as np
from matplotlib.colors import LightSource

import alanlar as A
import kosum as K
from veri import CIKTI, dunya_penceresi

S2 = importlib.import_module("2_dunya_sinavi")


def pencereler():
    """İlk 100 geçerli kara penceresi: boşluk <= %2, düz su yüzeyi <= %20 (sınavdaki kuralın aynısı)."""
    s = []
    for la, lo in S2.zemin_noktalari(A.TOHUM2)[:150]:
        c = dunya_penceresi(la, lo)["z"][K.CEKIRDEK_PX, K.CEKIRDEK_PX]
        su = (np.abs(np.diff(c, axis=0))[:, :-1] == 0) & (np.abs(np.diff(c, axis=1))[:-1] == 0)
        if np.isnan(c).mean() <= 0.02 and su.mean() <= 0.20:
            s.append(((la, lo), c))
        if len(s) == 100:
            break
    return s


def main():
    if "--indir" in sys.argv:
        K.indir([("dunya", *p) for p in S2.zemin_noktalari(A.TOHUM2)[:150]] +
                [("dunya", *p) for a in A.DUNYA_SINAMA2 for p in A.bes_pencere(a[1], a[2])], 16)
        print("indirme bitti")
        return
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    p = pencereler()
    json.dump([q[0] for q in p], open(CIKTI / "etiket_pencereleri.json", "w"))
    for f in range(4):
        fig, e = plt.subplots(5, 5, figsize=(15, 15.6))
        for i, x in enumerate(e.flat):
            k = f * 25 + i
            x.imshow(LightSource(315, 45).hillshade(p[k][1], vert_exag=2, dx=30, dy=30), cmap="gray", vmin=0, vmax=1)
            x.set_title(f"{k + 1}   ({np.ptp(p[k][1]):.0f} m)", fontsize=11)
            x.axis("off")
        plt.tight_layout(pad=0.5)
        plt.savefig(f"{sys.argv[1]}/foy{f + 1}.png", dpi=80)
        plt.close(fig)
    print(len(p), "pencere çizildi")


if __name__ == "__main__":
    main()
