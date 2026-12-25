"""Ek inceleme 1: vadi genişliği / derinliği ve dallanma açısı (tarama_tanimi.md, Değişiklik 1). Sıralamayı etkilemez.
Her vadi pikselinde akışa dik kesit alınır; kenar yüksekliği, iki yandaki 1,5 km'nin en yükseklerinin alçak olanıdır.

  python kod/23_bicim.py --sentetik    bilinen biçimlerle sınama
  python kod/23_bicim.py               ilk 20 yer ve beş Kapadokya vadisi: cikti/bicim.csv
"""
import csv
import math
import sys

import numpy as np
from scipy import ndimage as ndi

import kosum as K
import maske4 as M
import olcum as o
from veri import CIKTI, dunya_penceresi, mars_penceresi

YARI = 1500.0       # kesitin bir yanı (m)
KOL = 600.0         # kesit alınacak en kısa hat (m)
KOL_AC = (0.0, 600.0)     # kavşak açısı: kolun yönü kavşaktan bu iki uzaklık arasında ölçülür
ADIM = 30.0         # kesit örnek aralığı (m)
EN_AZ_KAVSAK = 5


def _yol(k, alici, vadi, nx, n):
    """Aşağıya doğru n piksel."""
    y = [k]
    while len(y) <= n:
        r = alici[y[-1]]
        if r < 0 or not vadi[r]:
            break
        y.append(r)
    return y


def bicim(z60, haric=None, en_az=EN_AZ_KAVSAK):
    h = o.haritalar(z60)
    ny, nx = z60.shape
    ic = np.zeros((ny, nx), bool)
    k = int(round((ny * o.PX - o.CEKIRDEK) / 2 / o.PX))
    ic[k:ny - k, k:nx - k] = True
    if haric is not None:
        ic &= ~haric
    ag = h["kanal"] & (h["cukur"] <= o.CUKUR_PAY * h["derin"])
    v, al = ag.ravel(), h["alici"]
    # Yukarıdan gelen en uzun hat ve kollar
    uz, gelen = np.zeros(v.size), {}
    for t in h["duzen"][::-1]:
        r = al[t]
        if not v[t] or r < 0 or not v[r]:
            continue
        d = math.hypot(t // nx - r // nx, t % nx - r % nx)
        gelen.setdefault(r, []).append((uz[t] + d, t))
        uz[r] = max(uz[r], uz[t] + d)
    kol_px = KOL / o.PX
    onceki = {r: max(l)[1] for r, l in gelen.items()}
    # Genişlik / derinlik: yan yana paralel akışlar sayılmasın diye yalnız en az 600 m'lik hatlar
    R, W, D = [], [], []
    s = np.arange(0, YARI + 1, ADIM)
    for p in np.flatnonzero(v & ic.ravel()):
        if uz[p] < kol_px:
            continue
        a = _yol(p, al, v, nx, 5)
        q = p
        for _ in range(5):
            q = onceki.get(q, q)
        dy, dx = a[-1] // nx - q // nx, a[-1] % nx - q % nx
        b = math.hypot(dy, dx)
        if b < 5:
            continue
        ny_, nx_ = dx / b, -dy / b                        # akışa dik birim yön
        y0, x0 = p // nx, p % nx
        yan = [ndi.map_coordinates(h["z"], [y0 + g * ny_ * s / o.PX, x0 + g * nx_ * s / o.PX], order=1, mode="nearest") for g in (1, -1)]
        # Dere çizgisi vadi tabanının ortasında olmayabilir; taban kesitin 300 m içindeki en alçak noktasıdır
        prof = np.r_[yan[1][::-1], yan[0][1:]]
        m = len(s) - 1
        i0 = m - 10 + int(np.argmin(prof[m - 10:m + 11]))
        kenar = min(prof[:i0 + 1].max(), prof[i0:].max())
        der = kenar - prof[i0]
        if der < o.VADI_DERINLIK:
            continue
        yari = prof[i0] + der / 2
        sag, sol = np.flatnonzero(prof[i0:] >= yari), np.flatnonzero(prof[:i0 + 1][::-1] >= yari)
        if len(sag) and len(sol):
            def ara(c, i):
                return i - 1 + (yari - c[i - 1]) / max(c[i] - c[i - 1], 1e-9)
            w = (ara(prof[i0:], sag[0]) + ara(prof[:i0 + 1][::-1], sol[0])) * ADIM
            R.append(w / der), W.append(w), D.append(der)
    aci = []
    for r, l in gelen.items():
        if not ic.ravel()[r]:
            continue
        l = sorted((x for x in l if x[0] >= KOL_AC[1] / o.PX), reverse=True)[:2]
        if len(l) < 2:
            continue
        u = []
        for _, t in l:
            q, d, bas = t, math.hypot(t // nx - r // nx, t % nx - r % nx), None
            while d < KOL_AC[1] / o.PX and q in onceki:
                if bas is None and d >= KOL_AC[0] / o.PX:
                    bas = q
                n = onceki[q]
                d += math.hypot(n // nx - q // nx, n % nx - q % nx)
                q = n
            u.append(np.array([q // nx - bas // nx, q % nx - bas % nx], float))
        c = u[0] @ u[1] / (np.linalg.norm(u[0]) * np.linalg.norm(u[1]))
        aci.append(math.degrees(math.acos(np.clip(c, -1, 1))))
    med = lambda x: float(np.median(x)) if len(x) else float("nan")
    return dict(genislik_derinlik=med(R), genislik_m=med(W), derinlik_m=med(D), kesit=len(R), dallanma_acisi=med(aci) if len(aci) >= en_az else float("nan"),
                kavsak=len(aci))


def sentetik():
    n = 300
    y, x = np.mgrid[:n, :n] * o.PX
    for w, d in ((600, 40), (1200, 40), (1200, 80)):     # yarı derinlikte genişliği w olan üçgen kesitli, güneye eğimli vadiler, 4,2 km arayla
        u = np.abs((x + 900) % 4200 - 2100)
        b = bicim(500 - d * np.clip(1 - u / w, 0, 1) - y * 0.004)
        print(f"beklenen genişlik {w} derinlik {d} oran {w / d:.1f} -> {b['genislik_m']:.0f} {b['derinlik_m']:.0f} {b['genislik_derinlik']:.1f} ({b['kesit']} kesit)")
    for a in (40, 60, 80, 100):                                    # güneye akan ana hatta iki kolu a derece açan Y'ler
        z = np.full((n, n), 0.0)
        for cx in range(1500, 18000, 3000):
            for cy in (7500, 12000):
                dal = np.full((n, n), 1e9)
                for g in (-1, 1):
                    ux, uy = g * math.sin(math.radians(a / 2)), -math.cos(math.radians(a / 2))
                    t = np.clip((x - cx) * ux + (y - cy) * uy, 0, 1600)
                    dal = np.minimum(dal, np.hypot(x - cx - t * ux, y - cy - t * uy))
                t = np.clip(y - cy, 0, 1500)      # alttaki kavşağa ulaşmasın
                dal = np.minimum(dal, np.hypot(x - cx, y - cy - t))
                z = np.maximum(z, 40 * np.clip(1 - dal / 350, 0, 1))
        b = bicim(500 - z - y * 0.02, en_az=1)
        print(f"beklenen açı {a} -> {b['dallanma_acisi']:.0f} ({b['kavsak']} kavşak)")


def main():
    import puan_k as Q
    r = []
    for ad, v in zip(Q.AD, Q.VADILER):
        r.append(dict(ad=ad, gezegen="Dünya", **bicim(o.hazirla(o.mesa_gibi(dunya_penceresi(*v[1:])["z"])))))
    for s in [x for x in csv.DictReader(open(CIKTI / "tarama_siralama.csv", encoding="utf-8-sig")) if x["haritali"] == "True"][:20]:
        la, lo = float(s["enlem"]), float(s["boylam"])
        w = mars_penceresi(la, lo)
        _, kotu, kr = M.mars_maskeleri(la, lo, w)
        r.append(dict(ad=s["ad"], gezegen="Mars", **bicim(o.hazirla(w["z"]), kotu | kr)))
    for x in r:
        print({k: round(v, 1) if isinstance(v, float) else v for k, v in x.items()})
    with open(CIKTI / "bicim.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, list(r[0]))
        w.writeheader()
        w.writerows(r)


if __name__ == "__main__":
    sentetik() if "--sentetik" in sys.argv else main()
