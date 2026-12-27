"""Ek şekiller (İngilizce): Figure S1, yedi yerde yayımlanmış vadi haritası ile puanın saydığı ağ, CTX görüntüsü üstünde.
  python kod/52_ek_sekiller.py  -> cikti_makale/Supplementary_Figure_S1.png"""
import importlib

import numpy as np

import kosum as K
import maske4 as M4
import olcum as o
import vadi_haritasi as VH

S = importlib.import_module("45_makale_sekilleri")
plt = S.plt
AD = {"T001": "Claritas Fossae", "T002": "N Tyrrhena Terra", "T003": "near Gasa crater", "T005": "near Warrego Valles", "T016": "Tyrrhena Terra", "T072": "near Sabis Vallis", "T093": "Vistula Valles"}


def ag_cizgi(z60, haric):
    """Ölçümdekiyle aynı elemeden geçen en büyük bağlı ağın çizgileri (km, çekirdek köşesine göre)."""
    h = o.haritalar(z60)
    n = z60.shape[0]
    k = int(round((n * o.PX - o.CEKIRDEK) / 2 / o.PX))
    ic = np.zeros((n, n), bool)
    ic[k:n - k, k:n - k] = True
    ic &= h["gecerli"] & ~haric
    m = (h["kanal"] & ic & (h["cukur"] <= o.CUKUR_PAY * h["derin"])).ravel()
    a, d = h["alici"], h["duzen"]
    yuk, ana = np.zeros(n * n), np.full(n * n, -1)
    b = lambda p, q: 2 ** .5 if abs(p // n - q // n) + abs(p % n - q % n) == 2 else 1.0
    for p in d[::-1]:
        q = a[p]
        if m[p] and q >= 0 and m[q] and yuk[p] + b(p, q) > yuk[q]:
            yuk[q], ana[q] = yuk[p] + b(p, q), p
    kok, boy, cz = np.full(n * n, -1), {}, {}
    for p in d:
        if not m[p]:
            continue
        q = a[p]
        if q < 0 or not m[q]:
            kok[p] = p
            continue
        if kok[q] < 0 or (ana[q] != p and yuk[p] + b(p, q) < o.KOL_EN_KISA / o.PX):
            continue
        kok[p] = kok[q]
        boy[kok[p]] = boy.get(kok[p], 0) + b(p, q)
        cz.setdefault(kok[p], []).append((p, q))
    e = max(boy, key=boy.get)
    return [(((p % n - k + .5) * .06, (q % n - k + .5) * .06), (8.4 - (p // n - k + .5) * .06, 8.4 - (q // n - k + .5) * .06)) for p, q in cz[e]], boy[e] * .06


def main():
    T = {s["ad"]: s for s in S.tablo("tarama_ilk100.csv")}
    f, e = plt.subplots(2, 4, figsize=(S.GEN, 3.98))
    for x, (ad, yer) in zip(e.flat, AD.items()):
        la, lo = float(T[ad]["enlem"]), float(T[ad]["dogu_boylami"])
        lo = (lo + 180) % 360 - 180
        w = S.mars_penceresi(la, lo)
        kotu, kr = K.mars_maskeleri(la, lo, w)[:2] if False else (np.zeros((300, 300), bool), np.zeros((300, 300), bool))
        c = S.ctx(la, lo)
        u = np.nanpercentile(c, [1, 99])
        x.imshow(c, cmap="gray", vmin=u[0], vmax=u[1], interpolation="lanczos", extent=(0, 8.4, 0, 8.4))
        L, km = ag_cizgi(o.hazirla(w["z"]), kotu | kr)
        for a, b in L:
            x.plot(a, b, color=S.MAVI, lw=1.1, solid_capstyle="round")
        p, _ = VH.parcalar()
        q = p[(np.abs((p[:, 1] + p[:, 3]) / 2 - la) < .2) & (np.abs(((p[:, 0] + p[:, 2]) / 2 - lo + 180) % 360 - 180) < .3)]
        X = lambda b: ((b - lo + 180) % 360 - 180) * VH.KM_DERECE * np.cos(np.radians(la)) + 4.2
        Y = lambda a: (a - la) * VH.KM_DERECE + 4.2
        for a in q:
            x.plot([X(a[0]), X(a[2])], [Y(a[1]), Y(a[3])], color=S.TURUNCU, lw=1.6, solid_capstyle="round")
        S.cerceve(x)
        x.set_title(f"{ad}, {yer}", fontsize=7.2, loc="left", pad=3)
        print(ad, "ağ", round(km, 1), "km (tabloda", T[ad]["vadi_agi_km"], ") haritalı", T[ad]["harita_vadi_km"], flush=True)
    S.cubuk(e[0, 0])
    x = e[1, 3]
    x.axis("off"), x.set(xlim=(0, 1), ylim=(0, 1))
    for y, c, t in ((.80, S.TURUNCU, "mapped valley\n(Alemanno and Orofino, 2017)"), (.52, S.MAVI, "largest connected network\nfound by the score")):
        x.plot([.05, .2], [y, y], color=c, lw=2, solid_capstyle="round"), x.text(.27, y, t, va="center", fontsize=7.2, linespacing=1.3)
    f.subplots_adjust(left=.004, right=.996, top=.95, bottom=.006, wspace=.03, hspace=.12)
    f.savefig(S.HEDEF / "Supplementary_Figure_S1.png", dpi=400, facecolor="white")


if __name__ == "__main__":
    main()
