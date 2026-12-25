"""Adım 9: yan yana kabartma görselleri ve puan dağılımı.

Her karede: 8,4 km, ışık kuzeybatıdan (315 derece, 45 derece yükseklik), düşey abartma 2, aynı gri aralığı.
Çıktı: cikti/gorsel/*.png
"""
import csv
import json

import numpy as np
from matplotlib.colors import LightSource

import alanlar as A
import kosum as K
import olcum as o
from veri import CIKTI, dunya_penceresi, mars_penceresi

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({"font.family": "Segoe UI", "font.size": 11, "text.color": "#0b0b0b", "axes.labelcolor": "#52514e",
                     "xtick.color": "#52514e", "ytick.color": "#52514e"})
G = CIKTI / "gorsel"
C = K.CEKIRDEK_PX


def s1(x, b=0):
    return f"{x:.{b}f}".replace(".", ",").replace("-", "\u2212")


def yer(s):
    la, lo = float(s["enlem"]), float(s["boylam"]) % 360
    return f"{s1(abs(la), 1)}° {'K' if la >= 0 else 'G'}, {s1(lo, 1)}° D"


def kabartma(ax, z):
    ax.imshow(LightSource(315, 45).hillshade(z, vert_exag=2, dx=30, dy=30)[C, C], cmap="gray", vmin=0, vmax=1, interpolation="lanczos")
    n = 2000 / 30
    ax.plot([14, 14 + n], [264, 264], color="white", lw=8, solid_capstyle="butt")
    ax.plot([14, 14 + n], [264, 264], color="black", lw=3, solid_capstyle="butt")
    ax.text(14 + n / 2, 252, "2 km", ha="center", va="bottom", fontsize=10, bbox=dict(fc="white", ec="none", pad=1.5))
    ax.set_xticks([])
    ax.set_yticks([])
    for k in ax.spines.values():
        k.set_color("#c3c2b7")


def main():
    G.mkdir(exist_ok=True)
    sat = [s for s in csv.DictReader(open(CIKTI / "mars_puanlari.csv", encoding="utf-8-sig")) if s["puan"] and s["krater_etkili"] == "False"]
    ilk5 = sat[:5]
    # Gözle "belirgin" denen beş Mars penceresinin en yüksek puanlısı
    w3 = next(s for s in sat if s["ad"] == "Warrego Valles 3")
    gz = dunya_penceresi(*A.GOREME[1:])["z"]
    gb = o.mesa_gibi(gz)
    gm = K.dunya(*A.GOREME[1:])

    def mz(s):
        return mars_penceresi(float(s["enlem"]), float(s["boylam"]))["z"]

    def alt(m):
        return (f"ortanca eğim {s1(float(m['egim_p50']), 1)}°,  vadi derinliği {float(m['vadi_derinlik']):.0f} m,  "
                f"vadi aralığı {s1(float(m['vadi_aralik']) / 1000, 1)} km")

    for i, s in enumerate(ilk5 + [w3], 1):
        f, e = plt.subplots(1, 3, figsize=(15, 5.75))
        for x, z, t, a in zip(e, (gz, gb, mz(s)),
                              ("Göreme, 30 m ayrıntı", "Göreme, Mars verisi kadar bulanık", f"Mars: {s['ad']}  ({yer(s)})"),
                              ("Copernicus GLO-30", alt(gm), alt(s))):
            kabartma(x, z)
            x.set_title(t, fontsize=13, loc="left")
            x.set_xlabel(a, fontsize=10.5, loc="left")
        f.text(0.008, 0.012, f"Puan {float(s['puan']):.0f}/100, rastgele Mars yerleri arasında yüzdeliği {float(s['mars_yuzdelik']):.0f}. "
               "Kareler 8,4 km, ışık kuzeybatıdan, düşey abartma 2. Veri: Copernicus GLO-30, MESA v1.",
               fontsize=9.5, color="#52514e")
        f.subplots_adjust(left=0.008, right=0.992, top=0.93, bottom=0.115, wspace=0.03)
        ad = f"{i}_{s['ad']}" if i <= 5 else f"ek_belirgin_vadi_{s['ad']}"
        f.savefig(G / (ad.replace(" ", "_") + ".png"), dpi=130)
        plt.close(f)

    f, e = plt.subplots(2, 4, figsize=(15, 8.1))
    kare = [("Göreme, 30 m ayrıntı", gz), ("Göreme, Mars verisi kadar bulanık", gb)]
    kare += [(f"{i}. {s['ad']}, puan {float(s['puan']):.0f}", mz(s)) for i, s in enumerate(ilk5, 1)]
    kare += [(f"Belirgin vadili: {w3['ad']}, puan {float(w3['puan']):.0f}", mz(w3))]
    for x, (t, z) in zip(e.flat, kare):
        kabartma(x, z)
        x.set_title(t, fontsize=11, loc="left")
    f.subplots_adjust(left=0.006, right=0.994, top=0.965, bottom=0.01, wspace=0.03, hspace=0.1)
    f.savefig(G / "ozet_ilk5.png", dpi=120)
    plt.close(f)

    # Puan dağılımı: rastgele yerler gri, aday pencereler nokta
    oz = json.load(open(CIKTI / "mars_ozeti.json", encoding="utf8"))
    r = np.array(oz["rastgele_puan"])
    gruplar = [("Warrego Valles", "Warrego"), ("Medusae Fossae Oluşumu", "MFF"), ("Aeolis Mons (Gale)", "Aeolis"),
               ("Nanedi Valles", "Nanedi"), ("Nirgal Vallis", "Nirgal")]
    f, (a, b) = plt.subplots(2, 1, figsize=(9.5, 5.6), sharex=True, height_ratios=[1.15, 1], layout="constrained")
    a.hist(r, bins=np.arange(0, 101, 5), color="#b9b8b0", rwidth=0.94)
    a.set_title("150 rastgele Mars yeri", loc="left", fontsize=12)
    a.set_ylabel("yer sayısı")
    for i, (ad, k) in enumerate(gruplar):
        q = [v for t, v in oz["aday_puan"].items() if k in t]
        b.scatter(q, [i] * len(q), s=70, color="#2a78d6", edgecolor="white", lw=1.5, zorder=3)
    b.set_yticks(range(5), [g[0] for g in gruplar], color="#0b0b0b")
    b.set_ylim(4.6, -0.6)
    b.set_title("25 aday pencere", loc="left", fontsize=12)
    b.set_xlabel("Göreme'ye benzerlik puanı (100 = Göreme'nin kendisi)")
    for x in (a, b):
        x.axvline(oz["guclu"], color="#52514e", lw=1, ls=(0, (4, 3)), zorder=1)
        x.grid(axis="x" if x is b else "y", color="#e1e0d9", lw=0.8)
        x.set_axisbelow(True)
        x.spines[["top", "right", "left"]].set_visible(False)
        x.tick_params(length=0)
    a.text(oz["guclu"] + 1, a.get_ylim()[1] * 0.93, "Göreme'ye benzemesi beklenen\nDünya yerlerinin en düşüğü", va="top", fontsize=10, color="#52514e",
           bbox=dict(fc="white", ec="none", pad=1))
    b.set_xlim(0, 100)
    f.savefig(G / "puan_dagilimi.png", dpi=140)
    print(sorted(p.name for p in G.iterdir()), "| güçlü eşiğini aşan rastgele:", int((r >= oz["guclu"]).sum()), "/", len(r))


if __name__ == "__main__":
    main()
