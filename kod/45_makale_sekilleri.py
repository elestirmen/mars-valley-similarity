"""Makalenin İngilizce şekilleri (PSS): Figure_1.png ... Figure_7.png. Çıktı cikti_makale/ klasörüne yazılır.

  python kod/45_makale_sekilleri.py            hepsi
  python kod/45_makale_sekilleri.py 1 4        yalnız 1. ve 4. şekil

Sayılar yalnız cikti/ altındaki sonuç dosyalarından okunur; burada yeni bir ölçüm yapılmaz. Genişlik 190 mm, 500 dpi, Arial.
Kabartmalar: 8,4 km, ışık kuzeybatıdan (315 derece, 45 derece yükseklik), düşey abartma 2."""
import csv
import importlib
import json
import sys
from pathlib import Path

import numpy as np

import kosum as K
import olcum as o
import puan_k as Q
import veri as v
from veri import CIKTI, VERI, dunya_penceresi, mars_penceresi, uzak_dem_penceresi

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource, LinearSegmentedColormap
from matplotlib.ticker import MaxNLocator

HEDEF = CIKTI.parent / "cikti_makale"
GEN, DPI, C = 190 / 25.4, 500, K.CEKIRDEK_PX
MAVI, TURUNCU, GRI, YAZI, SOLUK, IZGARA = "#257de0", "#f47230", "#a3a19a", "#191919", "#5c5a55", "#e6e5df"
MAVILER = LinearSegmentedColormap.from_list("mavi", ["#eef5fd", "#b6d5f8", "#6aabf1", "#257de0", "#1757ac", "#0c2f61"])
STIL = {"font.family": "Arial", "font.size": 7.5, "text.color": YAZI, "axes.labelcolor": YAZI, "xtick.color": YAZI, "ytick.color": YAZI, "axes.linewidth": .6,
                     "axes.edgecolor": SOLUK, "xtick.major.width": .6, "ytick.major.width": .6, "axes.labelsize": 7.5, "xtick.labelsize": 7, "ytick.labelsize": 7, "pdf.fonttype": 42}
plt.rcParams.update(STIL)
EN = {"Göreme": "Göreme", "Damsa": "Damsa", "Karlık": "Karlık", "Soğanlı": "Soğanlı", "Ihlara": "Ihlara"}
V = {ad: k for ad, k in zip(Q.AD, Q.VADILER)}
js = lambda y: json.load(open(CIKTI / y, encoding="utf8"))
tablo = lambda y: list(csv.DictReader(open(CIKTI / y, encoding="utf-8-sig")))


def yer(la, lo):
    return f"{abs(la):.1f}°{'N' if la >= 0 else 'S'}, {lo % 360:.1f}°E"


def kabartma(x, z, olcek=False):
    x.imshow(LightSource(315, 45).hillshade(z, vert_exag=2, dx=30, dy=30)[C, C], cmap="gray", vmin=0, vmax=1, interpolation="lanczos", extent=(0, 8.4, 0, 8.4))
    cerceve(x)
    if olcek:
        cubuk(x)


def cubuk(x):
    x.plot([.5, 2.5], [.55, .55], color="white", lw=3.4, solid_capstyle="butt")
    x.plot([.5, 2.5], [.55, .55], color="black", lw=1.4, solid_capstyle="butt")
    x.text(1.5, .85, "2 km", ha="center", va="bottom", fontsize=6.5, color="black", bbox=dict(fc="white", ec="none", pad=.8))


def cerceve(x):
    x.set(xlim=(0, 8.4), ylim=(0, 8.4), xticks=[], yticks=[])
    for k in x.spines.values():
        k.set(color="#8c8a83", linewidth=.5)


def harf(x, h, dx=0.0, dy=1.02, **k):
    x.text(dx, dy, h, transform=x.transAxes, fontsize=9, fontweight="bold", va="bottom", ha="left", **k)


def kaydet(f, n):
    HEDEF.mkdir(parents=True, exist_ok=True)
    f.savefig(HEDEF / f"Figure_{n}.png", dpi=DPI, facecolor="white")
    if n in (2, 5, 7):                                                    # yalnız çizim içerenler vektör olarak da
        f.savefig(HEDEF / f"Figure_{n}.pdf", facecolor="white")
    plt.close(f)
    print(f"Figure_{n}", "yazıldı", flush=True)


def sade(x, eksen="x", kenar=("top", "right", "left")):
    x.grid(axis=eksen, color=IZGARA, lw=.6)
    x.set_axisbelow(True)
    for k in kenar:
        x.spines[k].set_visible(False)
    x.tick_params(length=0)


def aralik(x, y, d, renk, p="yuzde"):
    x.plot(d["aralik"], [y, y], color=renk, lw=1.6, solid_capstyle="round")
    x.plot(d[p], y, "o", color=renk, ms=5.5, mec="white", mew=.8)


# ------------------------------------------------------------------------------------------------ 1: başvuru vadileri
def ag(x, z60):
    """Puanın saydığı vadi hatları ve bunların en büyük bağlı ağı (olcum.olc ile aynı eleme)."""
    h = o.haritalar(z60)
    n = z60.shape[0]
    k = int(round((n * o.PX - o.CEKIRDEK) / 2 / o.PX))
    m = h["kanal"] & (h["cukur"] <= o.CUKUR_PAY * h["derin"])
    a = h["alici"]
    x.imshow(h["derin"][k:n - k, k:n - k], cmap="Greys", vmin=0, vmax=120, extent=(0, 8.4, 0, 8.4), interpolation="bilinear")
    for p in np.flatnonzero(m.ravel()):
        q = a[p]
        if q >= 0 and m.ravel()[q]:
            i, j, i2, j2 = p // n, p % n, q // n, q % n
            if min(i, j, i2, j2) >= k and max(i, j, i2, j2) < n - k:
                x.plot([(j - k + .5) * .06, (j2 - k + .5) * .06], [8.4 - (i - k + .5) * .06, 8.4 - (i2 - k + .5) * .06], color=MAVI, lw=1.0, solid_capstyle="round")
    cerceve(x)


def sekil1():
    p = js("puan_parametreleri_k.json")
    j = p["olcut"].index("vadi_agi")
    f, e = plt.subplots(3, 5, figsize=(GEN, 4.62))
    for i, (ad, k) in enumerate(V.items()):
        z = dunya_penceresi(*k[1:])["z"]
        b = o.mesa_gibi(z)
        kabartma(e[0, i], z, i == 0)
        kabartma(e[1, i], b)
        ag(e[2, i], o.hazirla(b))
        e[0, i].set_title(EN[ad], fontsize=8, loc="left", pad=3)
        e[2, i].set_xlabel(f"largest network {np.expm1(p['vadiler'][ad][j]):.0f} km", fontsize=7, labelpad=3)
    for x, t in zip(e[:, 0], ("(a) Copernicus GLO-30", "(b) Smoothed to Mars detail", "(c) Depth and valley lines")):
        x.set_ylabel(t, fontsize=7.5, labelpad=4)
    f.subplots_adjust(left=.028, right=.998, top=.965, bottom=.035, wspace=.03, hspace=.03)
    kaydet(f, 1)


# ------------------------------------------------------------------------------------------------ 2: Dünya sınaması
DUNYA_AD = {"Konya Ovası": "Konya Plain, Türkiye", "Büyük Kanyon": "Grand Canyon, USA", "Erciyes yamacı": "Mount Erciyes flank, Türkiye", "Lut yardangları": "Lut Desert yardangs, Iran",
            "Koramaz vadisi (Gesi)": "Koramaz Valley, Türkiye", "Owens Boğazı (Bishop tüfü)": "Owens River Gorge, USA", "Harran Ovası": "Harran Plain, Türkiye", "Aladağlar": "Aladağlar, Türkiye",
            "Hasandağı yamacı": "Mount Hasan flank, Türkiye", "Borkou yardangları (Çad)": "Borkou yardangs, Chad", "Norchia, Tuscia tüf vadileri (İtalya)": "Norchia, Italy",
            "Frig Vadisi, Ayazini": "Phrygian Valley, Türkiye", "Gülşehir": "Gülşehir, Türkiye", "Qaidam yardangları (Çin)": "Qaidam yardangs, China", "Rub al Khali kumulları": "Rub' al Khali dunes",
            "Kaçkar Dağları": "Kaçkar Mountains, Türkiye", "Süphan Dağı": "Mount Süphan, Türkiye", "Pitigliano, Tuscia (İtalya)": "Pitigliano, Italy", "Bolkar Dağları": "Bolkar Mountains, Türkiye",
            "Namib kumulları": "Namib dunes, Namibia", "Bandelier": "Bandelier, USA", "Çat vadisi (Nevşehir batısı)": "Çat Valley, Türkiye"}


def dunya_listesi():
    """(grup, ad, puan): başvuru vadileri öbür dördüne göre, benzemesi ve benzememesi beklenen yerler, sınavda kullanılmayan iki ara yer ('ara')."""
    d = js("kapadokya_sinavi.json")
    L = [("ref", a, p) for a, p in d["disarida"].items()]
    L += [({"yüksek": "benzer", "ara": "ara"}.get(y["beklenti"], "benzemez"), DUNYA_AD[a], y["ortanca"]) for a, y in d["yer"].items()]
    return d, L


def sekil2():
    d, L = dunya_listesi()
    f, x = plt.subplots(figsize=(140 / 25.4, 4.75))
    y, orta = 0, []
    for g, r, m, t in (("ref", YAZI, "D", "Reference valleys\n(against the other four)"), ("benzer", MAVI, "o", "Tuff valleys,\nexpected similar"), ("ara", GRI, "^", "Tuff terrain,\nset aside beforehand"), ("benzemez", TURUNCU, "s", "Other terrain,\nexpected dissimilar")):
        S = sorted([k for k in L if k[0] == g], key=lambda k: -k[2])
        b = y
        for _, ad, p in S:
            x.plot(p, y, m, color=r, ms=5, mec="white", mew=.6)
            x.text(-1.5, y, ad, ha="right", va="center", fontsize=7)
            y += 1
        orta.append(((b + y - 1) / 2, t))
        y += .7
    for q, t, h in ((d["guclu"], f"strong, {d['guclu']:.1f}", "left"), (d["orta"], f"moderate, {d['orta']:.1f}", "right")):
        x.axvline(q, color=SOLUK, lw=.8, ls=(0, (4, 2)), zorder=1)
        x.text(q + (1 if h == "left" else -1), -1.0, t, ha=h, va="center", fontsize=7, color=SOLUK)
    for q, t in orta:
        x.text(101.5, q, t, ha="left", va="center", fontsize=7, color=SOLUK)
    x.set(xlim=(0, 100), ylim=(y - .3, -1.6), yticks=[], xlabel="Similarity score")
    sade(x)
    f.subplots_adjust(left=.30, right=.79, top=.995, bottom=.095)
    kaydet(f, 2)


# ------------------------------------------------------------------------------------------------ 3: Mars haritası
BOLGE = {"Arabia Terra": (21, 6), "Terra Sabaea": (4, 44), "Valles Marineris": (-14, -62), "Tharsis": (2, -106), "Hellas": (-43, 70), "Terra Cimmeria": (-33, 146),
         "Noachis Terra": (-46, 4), "Elysium": (24, 147), "Terra Sirenum": (-38, -152), "Isidis": (13, 88), "Argyre": (-50, -43), "Amazonis": (24, -160)}
SECILEN = ("T001", "T003", "T016", "T072", "T093")


def sekil3():
    H = importlib.import_module("21_harita")
    plt.rcParams.update(plt.rcParamsDefault), plt.rcParams.update(STIL)      # 21_harita kendi yazı ayarını getiriyor
    d = np.load(VERI / "tarama_kareleri.npz")
    S, h = d["S"], d["harita_km"]
    g = d["puan"] >= js("tarama_ozeti.json")["guclu"]["esik"]
    T = {s["ad"]: s for s in tablo("tarama_siralama.csv")}
    f, e = plt.subplots(2, 1, figsize=(GEN, 5.35), layout="constrained")
    for x, pul, t in ((e[0], g, "(a) Tiles above the strong-similarity threshold"), (e[1], g & (h >= 4), "(b) Tiles above the threshold that also contain mapped valleys")):
        p, dolu = H.pay(S, pul)
        x.imshow(np.where(dolu & np.isnan(p), 1, np.nan), origin="lower", extent=(-180, 180, -60, 60), cmap="Greys", vmin=0, vmax=4, interpolation="nearest")
        im = x.imshow(p, origin="lower", extent=(-180, 180, -60, 60), cmap=MAVILER, vmin=0, vmax=np.nanpercentile(p, 99), interpolation="nearest")
        c = f.colorbar(im, ax=x, shrink=.8, pad=.01, extend="max", aspect=22)
        c.set_label("% of measurable tiles in 2.5° cell", fontsize=7)
        c.locator = MaxNLocator(5, integer=True)
        c.update_ticks()
        c.ax.tick_params(length=0, labelsize=6.5)
        c.outline.set_visible(False)
        x.set_title(t, loc="left", fontsize=8)
        x.set_xticks(range(-180, 181, 60), ["180°", "240°E", "300°E", "0°", "60°E", "120°E", "180°"])
        x.set_yticks(range(-60, 61, 30), ["60°S", "30°S", "0°", "30°N", "60°N"])
        x.tick_params(length=0, pad=3)
        for k in x.spines.values():
            k.set(color="#c3c2b7", linewidth=.5)
    for ad, (la, lo) in BOLGE.items():
        e[0].text(lo, la, ad, ha="center", va="center", fontsize=6.3, color=YAZI, bbox=dict(fc=(1, 1, 1, .72), ec="none", pad=.8))
    for s in tablo("tarama_siralama.csv"):
        if s["haritali"] == "True" and s["ad"] not in SECILEN:
            e[1].plot(float(s["boylam"]), float(s["enlem"]), ".", ms=2.6, color=TURUNCU)
    for ad in SECILEN:
        la, lo = float(T[ad]["enlem"]), float(T[ad]["boylam"])
        e[1].plot(lo, la, "o", ms=5, mfc=TURUNCU, mec=YAZI, mew=.8)
        e[1].annotate(ad, (lo, la), xytext=(0, 5.5), textcoords="offset points", ha="center", fontsize=6.6, fontweight="bold", bbox=dict(fc=(1, 1, 1, .8), ec="none", pad=.6))
    kaydet(f, 3)


# ------------------------------------------------------------------------------------------------ 4: seçilmiş yerler
YER_AD = {"T001": "Claritas Fossae", "T003": "near Gasa crater", "T016": "Tyrrhena Terra", "T072": "near Sabis Vallis", "T093": "Vistula Valles"}


def ctx(la, lo):
    R = importlib.import_module("27_goruntu")
    return uzak_dem_penceresi(R.CTX, la, lo, 8400, 6.0).astype(float)


def sekil4():
    T = {s["ad"]: s for s in tablo("tarama_siralama.csv")}
    f, e = plt.subplots(3, 5, figsize=(GEN, 4.95))
    for i, ad in enumerate(SECILEN):
        s = T[ad]
        la, lo, a = float(s["enlem"]), float(s["boylam"]), s["en_yakin_vadi"]
        kabartma(e[0, i], o.mesa_gibi(dunya_penceresi(*V[a][1:])["z"]), i == 0)
        kabartma(e[1, i], mars_penceresi(la, lo)["z"])
        c = ctx(la, lo)
        u = np.nanpercentile(c, [1, 99])
        e[2, i].imshow(c, cmap="gray", vmin=u[0], vmax=u[1], interpolation="lanczos", extent=(0, 8.4, 0, 8.4))
        cerceve(e[2, i])
        e[0, i].set_title(f"{EN[a]}", fontsize=7.5, loc="left", pad=3)
        e[1, i].set_title(f"{ad}, score {float(s['ortanca_puan']):.0f}", fontsize=7.5, loc="left", pad=3)
        e[2, i].set_title(f"{YER_AD[ad]}", fontsize=7, loc="left", pad=3)
    for x, t in zip(e[:, 0], ("(a) Closest reference", "(b) Mars, MESA", "(c) Mars, CTX")):
        x.set_ylabel(t, fontsize=7.5, labelpad=4)
    f.subplots_adjust(left=.028, right=.998, top=.965, bottom=.006, wspace=.03, hspace=.10)
    kaydet(f, 4)


# ------------------------------------------------------------------------------------------------ 5: stereo denetimi
def sekil6():
    X = importlib.import_module("35_stereo_genis")
    T, J, L = tablo("stereo_genis.csv"), js("stereo_genis.json"), {k["ad"]: k for k in js("stereo_genis_ornek.json")["kareler"]}
    A, B = [t for t in T if t["grup"] == "örnek"], [t for t in T if t["grup"] == "liste"]
    s = lambda t, a: np.array([float(k[a]) for k in t])
    f = plt.figure(figsize=(GEN, 5.35))
    g = f.add_gridspec(2, 1, height_ratios=[1.38, 1], left=.0, right=1, top=1, bottom=0)
    ust, alt = g[0].subgridspec(1, 2, width_ratios=[1, 1.12]), g[1].subgridspec(1, 4)
    x = f.add_subplot(ust[0])
    gec = np.array([t["katman"] in X.GECEN for t in A])
    m, st = s(A, "puan_mesa"), s(A, "puan_stereo")
    for q, r, k, ad in ((~gec, GRI, "o", "sampled below the threshold"), (gec, MAVI, "o", "sampled above the threshold")):
        x.plot(m[q], st[q], k, color=r, ms=3.4, alpha=.75, mec="white", mew=.3, label=ad)
    x.plot(s(B, "puan_mesa"), s(B, "puan_stereo"), "D", color=TURUNCU, ms=4.6, mec=YAZI, mew=.5, label="ranked sites with a stereo model")
    x.axvline(X.GUCLU, color=SOLUK, lw=.8, ls=(0, (4, 2))), x.axhline(X.GUCLU, color=SOLUK, lw=.8, ls=(0, (4, 2)))
    x.set(xlim=(0, 100), ylim=(0, 100), xlabel="Score from MESA elevations", ylabel="Score from stereo elevations", aspect="equal")
    x.legend(loc="lower right", bbox_to_anchor=(1.01, .02), fontsize=6.5, frameon=True, framealpha=1, edgecolor="none", handletextpad=.1, borderpad=.2)
    sade(x, "both", ("top", "right"))
    harf(x, "(a)", -.19, .98)
    x.set_position([.075, .505, .36, .478])
    x = f.add_subplot(ust[1])
    U = J["MESA_puanına_göre"]
    D = J["duyarlılık_A"]
    c = js("stereo_genis_ek.json")["iki_stereo_model"]
    sat = [("All above the threshold\n(weighted)", J["A_MESAda_geçenlerin_stereoda_geçme_payı"], MAVI), ("MESA score 73-80", U["eşik-80"]["stereo"], MAVI), ("MESA score 80-85", U["80-85"]["stereo"], MAVI),
           ("MESA score 85 and above", U["85+"]["stereo"], MAVI), ("With mapped valleys\n(weighted)", D["haritalı"], MAVI), ("Without mapped valleys\n(weighted)", D["haritasız"], MAVI),
           ("One stereo model against\nanother (76 tiles)", c["uyusma_stereo_stereo"], YAZI)]
    y = [0, 1.1, 2, 2.9, 4.1, 5.1, 6.3]
    for i, (t, d, r) in zip(y, sat):
        aralik(x, i, d, r)
        x.text(d["yuzde"], i - .23, f"{100 * d['gecen'] / d['n'] if 'MESA score' in t else d['yuzde']:.0f}%", ha="center", va="bottom", fontsize=7)
    x.set_yticks(y, [t for t, *_ in sat])
    x.set(xlim=(30, 100), ylim=(6.8, -.75), xlabel="Tiles confirmed by stereo elevations (%)")
    sade(x)
    harf(x, "(b)", -.56, .98)
    x.set_position([.685, .505, .30, .478])
    # altta: listenin en yüksek stereo puanlı, haritalı yeri T093 ve yalnız MESA'da geçen karelerin ortancası
    ds = [t for t in A if t["katman"] in X.GECEN and float(t["puan_mesa"]) >= X.GUCLU and float(t["puan_stereo"]) < X.GUCLU]
    ds.sort(key=lambda t: float(t["puan_mesa"]) - float(t["puan_stereo"]))
    ort = ds[len(ds) // 2]
    t93 = next(t for t in B if t["ad"] == "T093")
    print("yalnız MESA'da geçen", len(ds), "| ortanca kare", ort["ad"], ort["enlem"], ort["boylam"], ort["puan_mesa"], ort["puan_stereo"], "harita", ort["harita_km"])
    v.VERI = X.G
    for i, (t, ad) in enumerate(((t93, "T093"), (ort, "sample tile"))):
        k = L.get(t["ad"], dict(enlem=float(t["enlem"]), boylam=float(t["boylam"]), grup="liste"))
        v.VERI = VERI if t is t93 else X.G
        w = mars_penceresi(float(t["enlem"]), float(t["boylam"]))["z"]
        if "modeller" not in k:
            raise SystemExit("T093 için model adresi yok")
        z, _ = X.esle(w, X.pencere(k, 0))
        for j, (q, h, p) in enumerate(((w, "MESA", t["puan_mesa"]), (X.suz(z, *X.SUZGEC), "stereo", t["puan_stereo"]))):
            x = f.add_subplot(alt[2 * i + j])
            kabartma(x, q, i == 0 and j == 0)
            x.set_title(f"{ad}, {h}: {float(p):.0f}", fontsize=7.5, loc="left", pad=3)
            x.set_position([.012 + (2 * i + j) * .2455 + i * .006, .008, .236, .236 * GEN / 5.35])
            if j == 0:
                harf(x, "(c)" if i == 0 else "(d)", 0, 1.075)
    v.VERI = VERI
    kaydet(f, 6)


# ------------------------------------------------------------------------------------------------ 6: basit yöntemler ve görünüş
YONTEM = [("puan", "Similarity score"), ("yalnız vadi ağı", "Network length only"), ("eğim", "Median slope"), ("yükselti farkı", "Local relief"), ("eğim + yükselti farkı", "Slope and relief"), ("geomorphon", "Geomorphons")]


def sekil5():
    J, G = js("kiyas.json"), tablo("kor_benzerlik.csv")
    f, e = plt.subplots(2, 2, figsize=(GEN, 4.9), gridspec_kw=dict(height_ratios=[1, 1.12]))
    x = e[0, 0]
    for i, (k, t) in enumerate(YONTEM):
        d = J["vadi_sinamasi"]["yontem"][k]
        aralik(x, i, d, MAVI if i == 0 else SOLUK, "auc")
        x.text(d["aralik"][1] + .006, i, f"{d['auc']:.2f}", va="center", fontsize=7)
    x.set_yticks(range(len(YONTEM)), [t for _, t in YONTEM])
    x.set(xlim=(.65, .87), ylim=(5.5, -.5), xlabel="AUC, valley against nearby valley-free tiles")
    sade(x)
    harf(x, "(a)", -.42, .98)
    x = e[0, 1]
    for i, (k, t) in enumerate(YONTEM):
        d = J["gorunus"]["rastgele 40"]["yontem"][k]
        aralik(x, i, d, MAVI if i == 0 else SOLUK, "sira_bagintisi")
        x.text(d["aralik"][1] + .02, i, f"{d['sira_bagintisi']:.2f}", va="center", fontsize=7)
    x.set_yticks(range(len(YONTEM)), [t for _, t in YONTEM])
    x.set(xlim=(0, .9), ylim=(5.5, -.5), xlabel="Rank correlation with model ratings, 40 random tiles")
    sade(x)
    harf(x, "(b)", -.42, .98)
    x = e[1, 0]
    grup = [("ilk100", "Top 100\nMars sites"), ("haritali", "Random,\nmapped valley"), ("haritasiz", "Random,\nno valley"), ("benzer", "Earth,\nsimilar"), ("benzemez", "Earth,\ndissimilar")]
    r = np.random.default_rng(3)
    for i, (k, _) in enumerate(grup):
        for goz, c, dx in (("claude", MAVI, -.19), ("codex", TURUNCU, .19)):
            q = np.array([float(s[goz]) for s in G if s["grup"] == k])
            x.plot(i + dx + r.uniform(-.11, .11, len(q)), q, "o", ms=2.2, color=c, alpha=.45, mew=0)
            x.plot([i + dx - .15, i + dx + .15], [q.mean()] * 2, color=YAZI, lw=1.5, solid_capstyle="butt")
    x.plot([], [], "o", ms=4, color=MAVI, label="Claude Opus 5.6"), x.plot([], [], "o", ms=4, color=TURUNCU, label="GPT-6.3-astra"), x.plot([], [], color=YAZI, lw=1.5, label="mean")
    x.legend(loc="upper left", bbox_to_anchor=(-.01, 1.12), ncol=3, fontsize=6.5, frameon=False, handletextpad=.3, columnspacing=1.2, handlelength=1.2)
    x.set_xticks(range(5), [t for _, t in grup], fontsize=6.6)
    x.set(ylim=(-.2, 10), ylabel="Rated similarity (0-10)")
    sade(x, "y", ("top", "right"))
    harf(x, "(c)", -.135, 1.02)
    x = e[1, 1]
    for k, c, m, t in (("haritasiz", GRI, "s", "random, no valley"), ("haritali", TURUNCU, "D", "random, mapped valley"), ("ilk100", MAVI, "o", "top 100")):
        q = [s for s in tablo("kiyas_kareler.csv") if s["grup"] == k]         # goz: iki modelin ortalaması
        x.plot([float(s["puan"]) for s in q], [float(s["goz"]) for s in q], m, ms=3.4, color=c, alpha=.8, mec="white", mew=.3, label=t)
    x.legend(loc="upper left", fontsize=6.5, frameon=False, handletextpad=.2)
    x.set(xlim=(0, 100), ylim=(-.2, 10), xlabel="Similarity score", ylabel="Mean model rating (0-10)")
    sade(x, "both", ("top", "right"))
    harf(x, "(d)", -.135, 1.02)
    f.subplots_adjust(left=.155, right=.985, top=.975, bottom=.09, wspace=.50, hspace=.42)
    for x in e[1]:
        q = x.get_position()
        x.set_position([q.x0 - (.085 if x is e[1, 0] else .085), q.y0, q.width + .085, q.height])
    kaydet(f, 5)


# ------------------------------------------------------------------------------------------------ 7: puan Kapadokya'ya özgü mü
def sekil7():
    r, c = tablo("ozgulluk_besliler.csv"), js("ozgulluk.json")
    f, e = plt.subplots(1, 2, figsize=(GEN, 2.5), gridspec_kw=dict(width_ratios=(1.5, 1)))
    L = [("kapadokya", "Other places in Cappadocia", TURUNCU), ("dunya", "Dissected places\nelsewhere on Earth", MAVI), ("benzer", "The same, with similar\nslope, relief and depth", "#0c2f61")]
    for x, k, b, o_, bas in ((e[0], "ortak_yuzde", np.arange(0, 101, 2.5), "ortak", "Tiles shared with the original list (%)"), (e[1], "auc", np.arange(.75, .8451, .0025), "auc", "AUC, valley against nearby valley-free tiles")):
        for i, (h, t, renk) in enumerate(L):
            q = np.array([float(s[k]) for s in r if s["havuz"] == h])
            n, _ = np.histogram(q, b)
            taban = 2 - i
            x.stairs(taban + .64 * n / n.max(), b, baseline=taban, fill=True, color=renk, alpha=.55, lw=0)
            x.plot([np.median(q)] * 2, [taban, taban + .70], color=YAZI, lw=1.2)
            x.text(np.median(q), taban + .71, f"{np.median(q):.0f}%" if k == "ortak_yuzde" else f"{np.median(q):.2f}", ha="center", va="bottom", fontsize=7)
        x.set(ylim=(0, 3.12), xlabel=bas, yticks=[2.25, 1.25, .25] if x is e[0] else [])
        sade(x)
    e[0].set_yticklabels([f"{t}\n({c[h]['besli']} sets)" for h, t, _ in L], linespacing=1.15)
    e[0].set_xlim(0, 85), e[1].set_xlim(.76, .84)
    for x, v, t, y in ((e[0], c["yalniz_ag_ortak"], "network\nlength alone", 2.98), (e[1], js("kiyas.json")["vadi_sinamasi"]["yontem"]["puan"]["auc"], "original\nscore", 2.98)):
        x.axvline(v, color=SOLUK, lw=1.1, ls=(0, (3, 2)), zorder=.9)
        x.text(v + (-1.2 if x is e[0] else .001), y, t, ha="right" if x is e[0] else "left", va="top", fontsize=6.8, color=SOLUK, linespacing=1.05)
    harf(e[0], "(a)", -.36, .97), harf(e[1], "(b)", -.06, .97)
    f.subplots_adjust(left=.19, right=.985, top=.955, bottom=.175, wspace=.12)
    kaydet(f, 7)


# ------------------------------------------------------------------------------------------------ 8: Ay
def sekil8():
    import ay
    y = js("ay/ozet.json")["yayginlik"]
    ad = [("Mars vadili", "Mars, mapped valleys"), ("Ay oluk", "Moon, sinuous rilles"), ("Ay adlı", "Moon, named rilles and valleys"), ("Mars rastgele", "Mars, random"), ("Ay rastgele", "Moon, random")]
    f = plt.figure(figsize=(GEN, 3.75))
    x = f.add_axes([.215, .645, .60, .345])
    for i, (k, t) in enumerate(ad):
        d = y[k]["guclu"]
        aralik(x, i, d, TURUNCU if k.startswith("Mars") else MAVI)
        x.text(max(d["aralik"][1], d["yuzde"]) + .8, i, f"{d['yuzde']:.1f}% ({d['sayi']}/{y[k]['n']})", va="center", fontsize=7)
    x.set_yticks(range(5), [t for _, t in ad])
    x.set(xlim=(0, 40), ylim=(4.5, -.5), xlabel="Tiles above the strong-similarity threshold (%)")
    sade(x)
    f.text(.004, .965, "(a)", fontsize=9, fontweight="bold", va="center")
    S = {s["ad"]: s for s in tablo("ay/siralama.csv")}
    T = {s["ad"]: s for s in tablo("tarama_siralama.csv")}
    aykare = lambda n: ay.mesa_gibi(ay.sldem(float(S[n]["enlem"]), float(S[n]["boylam"])), "sldem")
    P = [("Damsa", o.mesa_gibi(dunya_penceresi(*V["Damsa"][1:])["z"]), "reference"), ("Mars, T072", mars_penceresi(float(T["T072"]["enlem"]), float(T["T072"]["boylam"]))["z"], f"score {float(T['T072']['ortanca_puan']):.0f}"),
         ("Moon, near R. Maupertuis", aykare("133 #7"), f"score {float(S['133 #7']['ortanca']):.0f}"), ("Moon, Vallis Schröteri", aykare("55 #10"), f"score {float(S['55 #10']['ortanca']):.0f}"),
         ("Moon, crater rim", aykare("R225"), f"score {float(S['R225']['ortanca']):.0f}")]
    for i, (t, z, b) in enumerate(P):
        x = f.add_axes([.003 + i * .1995, .008, .196, .196 * GEN / 3.75])
        kabartma(x, z, i == 0)
        x.set_title(f"{t}, {b}" if len(t) < 12 else f"{t}: {b.split()[-1]}", fontsize=6.7, loc="left", pad=3)
    f.text(.004, .475, "(b)", fontsize=9, fontweight="bold", va="center")
    kaydet(f, 8)


if __name__ == "__main__":
    for n in sys.argv[1:] or "12345678":
        globals()[f"sekil{n}"]()
