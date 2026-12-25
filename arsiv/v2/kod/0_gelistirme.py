"""Sürüm 2 puanının geliştirilmesi: yalnız ilk sınavda kullanılmış ("yanmış") alanlar ve rastgele pencereler.
Bağımsız sınav değildir."""
import importlib

import numpy as np

import alanlar as A
import kosum as K
import puan as P

S2 = importlib.import_module("2_dunya_sinavi")

if __name__ == "__main__":
    K.indir([("dunya", *p) for a in [A.GOREME, *A.DUNYA_SINAMA] for p in A.bes_pencere(a[1], a[2])])
    gor = K.olc_hepsi([("dunya", *p) for p in A.bes_pencere(*A.GOREME[1:])])
    z = S2.zemin()
    p = P.kur(gor, [m for _, m in z])
    zq = P.puanla([m for _, m in z])[0]
    print("Göreme pencereleri", P.puanla(gor)[0].round(0), "| rastgele %50/80/95", np.percentile(zq, [50, 80, 95]).round(0))
    for ad, la, lo, bek in A.DUNYA_SINAMA:
        q, d = P.puanla(K.olc_hepsi([("dunya", *n) for n in A.bes_pencere(la, lo)]))
        print(f"{ad:16s} {bek:18s} {np.median(q):4.0f} (%{P.yuzdelik(np.median(q), zq):3.0f}) {np.sort(q).round(0)} d:",
              " ".join(f"{k[:7]}={x:+.1f}" for k, x in zip(P.AGIRLIK, np.median(d, 0))))
    print("en benzer rastgele:", [(round(z[i][0][0], 2), round(z[i][0][1], 2), round(float(zq[i]))) for i in np.argsort(-zq)[:12]])
