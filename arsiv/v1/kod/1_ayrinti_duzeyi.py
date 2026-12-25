"""Adım 1: iki veri kümesinin gerçek ayrıntı düzeyi. Puan hesabı içermez, aday bölge kullanmaz.

- MESA (18 m) ile aynı yerdeki HiRISE stereo DEM'lerin güç spektrumu oranı ve uyumluluğu (aday dışı, engebeli yerler).
  USGS CTX stereo DEM'leri de denendi, ama 500 m'den kısa dalga boylarında gürültülü oldukları için kullanılmadı.
- GLO-30 ile 3DEP 10 m'nin güç spektrumu oranı (Bandelier ve Büyük Kanyon)
Çıktı: cikti/ayrinti_duzeyi.csv, cikti/ayrinti_duzeyi.png, cikti/mesa_aktarim.json (Dünya DEM'lerine uygulanacak eğri)
"""
import csv
import json
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from rasterio.errors import RasterioIOError
from scipy import ndimage as ndi

from veri import CIKTI, VERI, dunya_penceresi, mars_penceresi, uzak_dem_penceresi

PX = 20.0
TNM = "https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/13/TIFF/current/{0}/USGS_13_{0}.tif"
KENAR = 4000.0            # HiRISE şeridine sığan kare
SECILEN = {"Hale 1": ("Hale", "DTEEC_030715"), "Hale 2": ("Hale", "DTEEC_014153"), "Hale 3": ("Hale", "DTEEC_013019"),
           "Hale 4": ("Hale", "DTEEC_033695"), "Hale 5": ("Hale", "DTEED_030003"),
           "Eberswalde 1": ("Eberswalde", "DTEEC_020324"), "Eberswalde 2": ("Eberswalde", "DTEEC_016065"),
           "Holden 1": ("Holden", "DTEEC_019612"), "Holden 2": ("Holden", "DTEEC_015999"),
           "Melas": ("Melas/Candor", "DTEED_016686"), "Juventae 1": ("Juventae", "DTEEC_004291"),
           "Juventae 2": ("Juventae", "DTEEC_002379"), "Mawrth": ("Mawrth", "DTEEC_025123"),
           "Nili": ("Nili", "DTEEC_045071"), "Jezero": ("Jezero", "DTEED_042328")}
_H = json.load(open(VERI / "hirise_ayrinti_adaylari.json", encoding="utf8"))
ALAN = {}
for _k, (_b, _i) in SECILEN.items():
    _t = [t for t in _H[_b] if t[0].startswith(_i)][0]
    ALAN[_k] = ("mars", (_t[1][1] + _t[1][3]) / 2, (_t[1][0] + _t[1][2]) / 2, _t[2])
ALAN["Bandelier"] = ("dunya", 35.800, -106.290, TNM.format("n36w107"))
ALAN["Büyük Kanyon"] = ("dunya", 36.100, -112.100, TNM.format("n37w113"))
BANT = np.array([60, 80, 100, 125, 160, 200, 250, 320, 400, 500, 640, 800, 1000, 1300])


def oku(k):
    try:
        return _oku(k)
    except RasterioIOError as e:           # katalogda görünüp dosyası olmayan ürünler var (HTTP 404)
        print(k, "okunamadı:", str(e)[:60])
        bos = np.full((int(KENAR / PX),) * 2, np.nan)
        return bos, bos


def _oku(k):
    g, la, lo, url = ALAN[k]
    if g == "mars":
        a = mars_penceresi(la, lo, KENAR, PX, seviye=None)["z"]
        b = uzak_dem_penceresi(url, la, lo, KENAR, PX, seviye=2)
    else:
        a = dunya_penceresi(la, lo, KENAR, PX)["z"]
        b = uzak_dem_penceresi(url, la, lo, KENAR, PX, gezegen=g)
    return a, b


def hazir(z):
    g = np.isfinite(z)
    y, x = np.mgrid[0:z.shape[0], 0:z.shape[1]]
    A = np.column_stack([x[g], y[g], np.ones(g.sum())])[::37]
    c, *_ = np.linalg.lstsq(A, z[g][::37], rcond=None)
    r = np.where(g, z - (c[0] * x + c[1] * y + c[2]), 0.0)
    h = np.hanning(z.shape[0])
    return r * h[:, None] * h[None]


def bantlar(a, b):
    """Dalga boyu bandı başına: genlik oranı sqrt(Paa/Pbb) ve uyumluluk |Pab|^2/(Paa Pbb)."""
    A, B = np.fft.fft2(hazir(a)), np.fft.fft2(hazir(b))
    # yatay kaymayı faz ilişkisiyle gider
    s = np.fft.ifft2(A * np.conj(B)).real
    i, j = np.unravel_index(s.argmax(), s.shape)
    n = a.shape[0]
    f = np.fft.fftfreq(n, PX)
    FX, FY = np.meshgrid(f, f)
    i, j = (i + n // 2) % n - n // 2, (j + n // 2) % n - n // 2
    B = B * np.exp(-2j * np.pi * (FX * j + FY * i) * PX)
    k = np.hypot(FX, FY)
    sat = []
    for u, v in zip(BANT[:-1], BANT[1:]):
        m = (k <= 1 / u) & (k > 1 / v)
        pa, pb = (np.abs(A[m]) ** 2).sum(), (np.abs(B[m]) ** 2).sum()
        c = np.abs((A[m] * np.conj(B[m])).sum()) ** 2 / (pa * pb)
        sat.append((float(np.sqrt(u * v)), float(np.sqrt(pa / pb)), float(c)))
    return np.array(sat), (j * PX, i * PX)


def main():
    if "--indir" in sys.argv:
        with ThreadPoolExecutor(12) as h:
            for k, (a, b) in zip(ALAN, h.map(oku, ALAN)):
                print(k, "dolu oran:", round(float(np.isfinite(a).mean()), 3), round(float(np.isfinite(b).mean()), 3))
        return
    S = {}
    for k in ALAN:
        a, b = oku(k)
        ortak = np.isfinite(a) & np.isfinite(b)
        if ortak.mean() < 0.93:
            print(k, "atlandı, ortak dolu oran:", round(float(ortak.mean()), 3))
            continue
        # Küçük boşlukları yumuşak doldur: diğer DEM + yavaş değişen fark. Sıfırla doldurmak sahte keskin kenar üretiyordu.
        w = np.maximum(ndi.gaussian_filter(ortak.astype(float), 15), 1e-3)
        fark = ndi.gaussian_filter(np.where(ortak, b - a, 0.0), 15) / w
        b = np.where(np.isfinite(b), b, a + fark)
        S[k], kay = bantlar(a, b)
        print(k, "kayma (m):", kay)
    dalga = next(iter(S.values()))[:, 0]
    with open(CIKTI / "ayrinti_duzeyi.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["dalga_boyu_m"] + [f"{k} {t}" for k in S for t in ("genlik oranı", "uyumluluk")])
        for i, d in enumerate(dalga):
            w.writerow([round(d)] + [round(v, 3) for k in S for v in S[k][i, 1:]])
    M = [k for k in S if ALAN[k][0] == "mars"]
    D = [k for k in S if ALAN[k][0] == "dunya"]
    g = np.array([S[k][:, 1] for k in M])
    u = np.array([S[k][:, 2] for k in M])
    gd = np.array([S[k][:, 1] for k in D]).mean(0)
    # Aktarım eğrisi: G(L) = 1 / (1 + (L0/L)^p), medyan orana en küçük karelerle
    med = np.median(g, 0)
    L0, q = np.meshgrid(np.arange(100, 1500, 10.0), np.arange(0.4, 4.01, 0.05), indexing="ij")
    hata = sum((1 / (1 + (L0 / d) ** q) - m) ** 2 for d, m in zip(dalga, med))
    i = np.unravel_index(hata.argmin(), hata.shape)
    akt = dict(L0=float(L0[i]), p=float(q[i]), yer=M)
    json.dump(akt, open(CIKTI / "mesa_aktarim.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
    print(len(M), "yer; dalga | MESA/HiRISE medyan [en az, en çok] | uyumluluk medyan | uydurulan | GLO-30/3DEP")
    for j, d in enumerate(dalga):
        print(f"{d:6.0f} | {med[j]:.2f} [{g[:, j].min():.2f}, {g[:, j].max():.2f}] | {np.median(u[:, j]):.2f} | "
              f"{1 / (1 + (akt['L0'] / d) ** akt['p']):.2f} | {gd[j]:.2f}")
    print(akt)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    f, e = plt.subplots(1, 2, figsize=(11, 4.2), sharex=True)
    for k in S:
        d = ALAN[k][0] == "dunya"
        for t in (0, 1):
            e[t].plot(dalga, S[k][:, t + 1], color="#2a78d6" if d else "#eb6834", lw=2, alpha=0.75)
    e[0].plot([], [], color="#eb6834", lw=2, label="Mars: MESA / HiRISE")
    e[0].plot([], [], color="#2a78d6", lw=2, label="Dünya: GLO-30 / 3DEP 10 m (2 yer)")
    e[0].legend(frameon=False, fontsize=9)
    e[0].set(xscale="log", title="Genlik oranı (1 = ayrıntı tam)", xlabel="dalga boyu (m)", ylim=(0, 1.6))
    e[1].set(xscale="log", title="Uyumluluk (1 = aynı biçim)", xlabel="dalga boyu (m)", ylim=(0, 1.05))
    for x in e:
        x.grid(alpha=0.25)
        x.spines[["top", "right"]].set_visible(False)
        x.set_xticks([60, 100, 200, 500, 1000], ["60", "100", "200", "500", "1000"])
    plt.tight_layout()
    plt.savefig(CIKTI / "ayrinti_duzeyi.png", dpi=130)


if __name__ == "__main__":
    main()
