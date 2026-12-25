"""Adım 3: Dünya sınavının tanısı. Dondurulmuş puanı DEĞİŞTİRMEZ; "neden böyle çıktı" sorusuna bakar. Mars verisi kullanmaz.

a) Ölçütler tek tek çıkarılınca sıralama nasıl değişiyor   b) Dünya DEM'i MESA gibi bulanıklaştırılmasaydı ne olurdu
c) Göreme'ye en çok benzeyen rastgele kara pencereleri nasıl yerler (cikti/dunya_benzerleri.png)
"""
import importlib
import json
import sys

import numpy as np

import alanlar as A
import kosum as K
import puan as P
from veri import CIKTI, dunya_penceresi

S2 = importlib.import_module("2_dunya_sinavi")
AD = [A.GOREME[0]] + [s[0] for s in A.DUNYA_SINAMA]
KISA = ["Göreme", "Ihlara", "Soğanlı", "Konya", "B.Kanyon", "Erciyes", "Bandelier", "Lut"]


def topla(bulanik, noktalar):
    m = {ad: K.olc_hepsi([("dunya", *p, bulanik) for p in A.bes_pencere(la, lo)]) for ad, la, lo, *_ in [A.GOREME, *A.DUNYA_SINAMA]}
    return m, K.olc_hepsi([("dunya", *p, bulanik) for p in noktalar])


def yaz(et, m, z, p):
    zq = P.puanla(z, p)[0]
    q = [float(np.median(P.puanla(m[a], p)[0])) for a in AD]
    y = [P.yuzdelik(v, zq) for v in q]
    print(f"{et:26s}" + " ".join(f"{a:5.0f}(%{b:3.0f})" for a, b in zip(q, y)))
    return zq


def main():
    z = S2.zemin()
    nok = [n for n, _ in z]
    if "--ham" in sys.argv:
        m, zz = topla(False, nok)
        yedek = P.PARAM.read_text(encoding="utf8")
        try:
            p = P.kur(m[AD[0]], zz)
        finally:
            P.PARAM.write_text(yedek, encoding="utf8")      # dondurulmuş parametreler yerinde kalır
        print(" " * 26 + " ".join(f"{k:>11s}" for k in KISA))
        yaz("bulanıklaştırma yok", m, zz, p)
        return
    m, zz = topla(True, nok)
    p0 = json.loads(P.PARAM.read_text(encoding="utf8"))
    print(" " * 26 + " ".join(f"{k:>11s}" for k in KISA))
    zq = yaz("dondurulmuş puan", m, zz, p0)
    for i, k in enumerate(p0["olcut"]):
        p = dict(p0, agirlik=[0 if j == i else a / (1 - p0["agirlik"][i]) for j, a in enumerate(p0["agirlik"])])
        yaz("- " + k, m, zz, p)
    print("Soğanlı pencerelerinde yön düzeni:", [round(x["yon_duzeni"], 2) for x in m["Soğanlı"]], "uzanım (derece):",
          [round(x["yon_derece"]) for x in m["Soğanlı"]])
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LightSource
    sira = np.argsort(-zq)[:5]
    kare = [(a, *next((s[1], s[2]) for s in [A.GOREME, *A.DUNYA_SINAMA] if s[0] == a), float(np.median(P.puanla(m[a])[0])))
            for a in ("Göreme çevresi", "Ihlara", "Soğanlı", "Bandelier", "Erciyes yamacı")]
    kare += [(f"rastgele {nok[i][0]:.2f}, {nok[i][1]:.2f}", *nok[i], float(zq[i])) for i in sira]
    f, e = plt.subplots(2, 5, figsize=(17, 8.2))
    for x, (ad, la, lo, q) in zip(e.flat, kare):
        c = dunya_penceresi(la, lo)["z"][100:500, 100:500]
        x.imshow(LightSource(315, 45).hillshade(c, vert_exag=2, dx=30, dy=30), cmap="gray", vmin=0, vmax=1)
        x.set_title(f"{ad}\npuan {q:.0f}", fontsize=10)
        x.set_xticks([])
        x.set_yticks([])
        x.plot([20, 153], [380, 380], color="white", lw=7, solid_capstyle="butt")
        x.plot([20, 153], [380, 380], color="black", lw=3, solid_capstyle="butt")
        x.text(86, 366, "4 km", ha="center", fontsize=9, bbox=dict(fc="white", ec="none", pad=1.5))
    f.suptitle("Üst: bilinen alanlar.  Alt: 100 rastgele kara penceresinden Göreme'ye en çok benzeyen beşi.  "
               "12 km'lik kareler, ışık kuzeybatıdan, düşey abartma 2, GLO-30", fontsize=11)
    plt.tight_layout(h_pad=2.0)
    plt.savefig(CIKTI / "dunya_benzerleri.png", dpi=110)


if __name__ == "__main__":
    main()
