"""Bütün Mars taramasının haritası: eşiği geçen karelerin 2,5 derecelik kutulardaki payı ve ilk 10 yer. Çıktı: cikti/gorsel_tarama/mars_haritasi.png"""
import csv
import json

import numpy as np

import tarama as T
from veri import CIKTI, VERI

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import MaxNLocator

plt.rcParams.update({"font.family": "Segoe UI", "font.size": 11, "text.color": "#0b0b0b", "axes.labelcolor": "#52514e", "xtick.color": "#52514e", "ytick.color": "#52514e"})
KUTU = 2.5
BOLGE = {"Arabia Terra": (21, 6), "Terra Sabaea": (4, 44), "Valles Marineris": (-14, -62), "Tharsis": (2, -106), "Hellas": (-43, 70), "Terra Cimmeria": (-33, 146),
         "Noachis Terra": (-46, 4), "Elysium": (24, 147), "Terra Sirenum": (-38, -152), "Isidis": (13, 88), "Argyre": (-50, -43), "Amazonis": (24, -160)}
RENK = LinearSegmentedColormap.from_list("mavi", ["#eef4fc", "#b7d3f6", "#6da7ec", "#2a78d6", "#184f95", "#0d2f5c"])


def pay(S, pul):
    a = np.floor((S[:, 0] + 60) / KUTU).clip(0, 120 / KUTU - 1).astype(int) * int(360 / KUTU) + np.floor((S[:, 1] + 180) / KUTU).clip(0, 360 / KUTU - 1).astype(int)
    n = int(120 / KUTU * 360 / KUTU)
    uy, hep = np.bincount(a, S[:, 2] > 0, n), np.bincount(a, minlength=n)
    with np.errstate(invalid="ignore", divide="ignore"):
        p = np.where(uy >= np.maximum(5, 0.1 * hep), 100 * np.bincount(a, pul, n) / uy, np.nan)
    return p.reshape(int(120 / KUTU), int(360 / KUTU)), hep.reshape(int(120 / KUTU), int(360 / KUTU)) > 0


def main():
    (CIKTI / "gorsel_tarama").mkdir(exist_ok=True)
    d = np.load(VERI / "tarama_kareleri.npz")
    S, v = d["S"], d["harita_km"]
    es = json.load(open(CIKTI / "tarama_ozeti.json", encoding="utf8"))["guclu"]["esik"]
    g = d["puan"] >= es
    y = CIKTI / "tarama_siralama.csv"
    ilk = [s for s in csv.DictReader(open(y, encoding="utf-8-sig")) if s["haritali"] == "True"][:10] if y.exists() else []
    f, e = plt.subplots(2, 1, figsize=(14, 9.6), layout="constrained")
    for x, pul, t in ((e[0], g, "Ölçüleri Kapadokya vadilerine yakın kareler"), (e[1], g & (v >= 4), "Bunlardan uzman haritasında da vadi bulunanlar")):
        p, dolu = pay(S, pul)
        x.imshow(np.where(dolu & np.isnan(p), 1, np.nan), origin="lower", extent=(-180, 180, -60, 60), cmap="Greys", vmin=0, vmax=4, interpolation="nearest")
        im = x.imshow(p, origin="lower", extent=(-180, 180, -60, 60), cmap=RENK, vmin=0, vmax=np.nanpercentile(p, 99), interpolation="nearest")
        c = f.colorbar(im, ax=x, shrink=0.75, pad=0.01, extend="max")
        c.set_label("kutudaki karelerin yüzdesi")
        c.locator = MaxNLocator(5, integer=True)
        c.update_ticks()
        c.outline.set_visible(False)
        x.set_title(t, loc="left", fontsize=13)
        for ad, (la, lo) in BOLGE.items():
            x.text(lo, la, ad, ha="center", va="center", fontsize=9, color="#52514e", bbox=dict(fc=(1, 1, 1, 0.65), ec="none", pad=1))
        x.set_xticks(range(-180, 181, 60), ["180° D", "240° D", "300° D", "0°", "60° D", "120° D", "180° D"])
        x.set_yticks(range(-60, 61, 30), ["60° G", "30° G", "0°", "30° K", "60° K"])
        x.tick_params(length=0, pad=7)
        x.spines[:].set_color("#c3c2b7")
    for i, s in enumerate(ilk, 1):
        la, lo = float(s["enlem"]), float(s["boylam"])
        e[1].plot(lo, la, "o", ms=17, mfc="white", mec="#0b0b0b", mew=1.2)
        e[1].text(lo, la, str(i), ha="center", va="center", fontsize=9.5, fontweight="bold")
    f.savefig(CIKTI / "gorsel_tarama" / "mars_haritasi.png", dpi=130)


if __name__ == "__main__":
    main()
