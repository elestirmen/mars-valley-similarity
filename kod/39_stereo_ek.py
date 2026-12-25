"""Genişletilmiş stereo denetimine ek hesaplar. KURALLARDA YOK: sonuçlar görüldükten sonra, yalnız onları açıklamak için yapıldı.

  python kod/39_stereo_ek.py      cikti/stereo_genis_ek.json (yaklaşık 2 dakika, 4 iş parçacığı, yeni indirme yok)

İki stereo modeli olan karelerde uyuşma ve büyük puan farkları; yalnız bir kaynakta eşiği geçen karelerde vadi ağının uzunluğu; eşiği geçen kare
sayısının tahmini; stereo pencere MESA'ya yatayda oturtulunca geçme payı.
"""
import csv
import importlib
import json
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy import ndimage as ndi

from veri import CIKTI

X = importlib.import_module("35_stereo_genis")
v, o, M, Q, E = X.v, X.o, X.M, X.Q, X.GUCLU
v.VERI = X.G
EN_COK, EN_AZ_BAG = 20, 0.4  # aranan en büyük kayma (30 m'lik piksel); bağıntı bunun altındaysa kaydırılmaz
_pencere = np.outer(np.hanning(600), np.hanning(600))
sutun = lambda t, a: np.array([float(x[a]) for x in t])
yuvarla = lambda x, n=1: [round(float(a), n) for a in x]


def iki_model(D, r, n=4000):
    """Birine göre eşiği geçenin öbüründe de geçme oranı (iki yönlü) ve %95 önyükleme aralığı; 10 puandan büyük farkların sayısı."""
    a, b, ma, mb = (sutun(D, x) for x in ("puan_stereo", "puan_stereo2", "puan_mesa", "puan_mesa2"))
    A, B, MA, MB = (x >= E for x in (a, b, ma, mb))
    ss = lambda i: 200 * (A & B)[i].sum() / (A[i].sum() + B[i].sum())
    ms = lambda i: 200 * ((MA & A)[i].sum() + (MB & B)[i].sum()) / (MA[i].sum() + A[i].sum() + MB[i].sum() + B[i].sum())
    hepsi, I = np.arange(len(D)), [r.integers(0, len(D), len(D)) for _ in range(n)]
    ozet = lambda g: dict(yuzde=round(float(g(hepsi)), 1), aralik=yuvarla(np.percentile([g(i) for i in I], [2.5, 97.5])))
    return dict(kare=len(D), uyusma_stereo_stereo=ozet(ss), uyusma_MESA_stereo=ozet(ms), uyusma_farki=ozet(lambda i: ms(i) - ss(i)),
                on_puandan_buyuk_fark=dict(stereo_stereo=[int((abs(a - b) > 10).sum()), len(D)], MESA_stereo=[int((abs(ma - a) > 10).sum() + (abs(mb - b) > 10).sum()), 2 * len(D)]))


def _kaydir(z, dy, dx):
    r, n = np.full_like(z, np.nan), len(z)
    r[max(0, dy):n + min(0, dy), max(0, dx):n + min(0, dx)] = z[max(0, -dy):n + min(0, -dy), max(0, -dx):n + min(0, -dx)]
    return r


def oturt(k):
    """Stereo pencere tam piksel kaydırılıp MESA'ya oturtulur; iki kaynak aynı hücrelerde yeniden puanlanır."""
    w, z = v.mars_penceresi(k["enlem"], k["boylam"]), X.pencere(k, 0)
    yuksek = lambda y: (y - ndi.gaussian_filter(y, 25)) * _pencere
    a, b = yuksek(np.where(np.isfinite(w["z"]), w["z"], np.nanmedian(w["z"])).astype(float)), yuksek(X.suz(X.esle(w["z"], z)[0], *X.SUZGEC))
    c = np.fft.ifft2(np.fft.fft2(a) * np.conj(np.fft.fft2(b))).real / np.sqrt((a * a).sum() * (b * b).sum())
    c = np.roll(c, (EN_COK, EN_COK), (0, 1))[:2 * EN_COK + 1, :2 * EN_COK + 1]
    dy, dx = (int(x) - EN_COK for x in np.unravel_index(c.argmax(), c.shape)) if c.max() >= EN_AZ_BAG else (0, 0)
    y, bos = X.esle(w["z"], _kaydir(z, dy, dx))
    _, kotu, krater = M.mars_maskeleri(k["enlem"], k["boylam"], w)
    haric = kotu | krater | bos.reshape(300, 2, 300, 2).any(axis=(1, 3))
    puan = lambda h: float(Q.puanla([o.olc(o.hazirla(h), haric=haric)])[0][0])
    return dict(kayma_m=30 * float(np.hypot(dy, dx)), bag_once=float(c[EN_COK, EN_COK]), bag_sonra=float(c.max()), stereo=puan(X.suz(y, *X.SUZGEC)), mesa=puan(w["z"]))


if __name__ == "__main__":
    X.denetle()
    r, T, orn = np.random.default_rng(0), list(csv.DictReader(open(X.CSV, encoding="utf-8-sig"))), json.loads(X.ORNEK.read_text(encoding="utf8"))
    W, L = {k: x["butun_mars"] for k, x in orn["katmanlar"].items() if "butun_mars" in x}, {k["ad"]: k for k in orn["kareler"]}
    A, D = ([t for t in T if t["grup"] == g] for g in ("örnek", "çift"))
    kat, m, s = np.array([t["katman"] for t in A]), sutun(A, "puan_mesa") >= E, sutun(A, "puan_stereo") >= E
    ust, tahmin = np.isin(kat, X.GECEN), lambda g: round(sum(W[k] * g[kat == k].mean() for k in W))
    ag = lambda i: dict(kare=int(i.sum()), MESA_km=round(float(np.median(sutun(A, "mesa_vadi_agi")[i])), 1), stereo_km=round(float(np.median(sutun(A, "stereo_vadi_agi")[i])), 1))
    J = dict(iki_stereo_model=iki_model(D, r), vadi_agi_ortancasi=dict(yalniz_MESA=ag(ust & m & ~s), ikisi_de=ag(ust & m & s), yalniz_stereo=ag(ust & ~m & s)),
             esigi_gecen_kare_tahmini=dict(olculebilen=sum(W.values()), MESA_36m=tahmin(m), stereo=tahmin(s)))
    with ThreadPoolExecutor(4) as h:
        R = list(h.map(oturt, [L[t["ad"]] for t in A if t["katman"] in X.GECEN]))
    g, WG = lambda a: np.array([x[a] for x in R]), {k: W[k] for k in X.GECEN}
    J["yatay_oturtma"] = dict(kare=len(R), kayma_m_ortanca_ve_yuzde90=yuvarla(np.percentile(g("kayma_m"), [50, 90]), 0), yuzey_bagintisi_once_sonra=yuvarla([np.median(g("bag_once")), np.median(g("bag_sonra"))], 2),
                              gecme_payi_once=X.agirlikli_pay(s[ust], kat[ust], WG, r, m[ust]), gecme_payi_sonra=X.agirlikli_pay(g("stereo") >= E, kat[ust], WG, r, g("mesa") >= E))
    (CIKTI / "stereo_genis_ek.json").write_text(json.dumps(J, ensure_ascii=False, indent=1), encoding="utf8")
    print(json.dumps(J, ensure_ascii=False, indent=1))
