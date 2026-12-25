"""Blok yolu, pilotun pencere yoluyla aynı sonucu veriyor mu? Bir blokta kare merkezleri 72 m veriyle iki yoldan ölçülür."""
import importlib
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np

import olcum as o
import puan as P
import tarama as T
import veri as v

if __name__ == "__main__":
    la, lo = float(sys.argv[1]), float(sys.argv[2])
    T.blok_olc(la, lo)                                  # numba derlemesi süreye karışmasın
    t = time.time()
    S = T.blok_olc(la, lo)
    t1 = time.time() - t
    A = T.blok_olc(la, lo, ust_sinir=-1)                # erken eleme kapalı
    d, da = S[:, 2], A[:, 2]
    print(f"blok {t1:.1f} sn; uygun değil {(d == 0).sum()}, üst sınırla elenen {(d == 1).sum()}, puanlanan {(d == 2).sum()}, en yüksek {np.nanmax(A[:, 3]):.1f}")
    e = d == 1
    print("elenenlerin gerçek puanı en çok", np.nanmax(A[e, 3], initial=0).round(1), "| üst sınır >= gerçek:", bool((S[e, 3] >= A[e, 3] - 1e-9).all()), "| ortak puanlar aynı:", bool(np.array_equal(S[d == 2], A[d == 2])))
    q = [i for i in np.linspace(0, 99, 12).astype(int) if da[i] == 2]
    kaba = importlib.import_module("18_kaba_yeterlik").kaba
    with ThreadPoolExecutor(8) as h:
        list(h.map(lambda i: v.mars_penceresi(A[i, 0], A[i, 1], seviye=1) and None, q))
    m = [kaba((A[i, 0], A[i, 1])) for i in q]
    p = P.puanla(m)[0]
    print("puan  pencere:", p.round(1), "\n      blok:   ", A[q, 3].round(1))
    f = np.array([[A[i, T.ALAN.index(k)] - s[k] for k in o.OLCUTLER] for i, s in zip(q, m)])
    print("ölçü farkı (en büyük mutlak):", dict(zip(o.OLCUTLER, np.abs(f).max(0).round(3))))
