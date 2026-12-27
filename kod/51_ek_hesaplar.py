"""Gönderim öncesi okumada eksik bulunan sayılar (hepsi var olan sonuçlardan, sonradan hesaplanan betimleyici değerler).
  python kod/51_ek_hesaplar.py    -> cikti/ek_hesaplar.json"""
import csv
import importlib
import json
import re
import sys

import numpy as np

from veri import CIKTI, VERI

KY, SG = importlib.import_module("40_kiyas"), importlib.import_module("35_stereo_genis")
oku = lambda y: list(csv.DictReader(open(CIKTI / y, encoding="utf-8-sig")))
js = lambda y: json.load(open(CIKTI / y, encoding="utf8"))
yuv = lambda x, n=3: [round(float(a), n) for a in np.atleast_1d(x)]
c, r = {}, np.random.default_rng(81)

# 1. Stereo sınaması: üç kararın katmanlara göre sayımı
A = [t for t in oku("stereo_genis.csv") if t["grup"] == "örnek"]
orn = json.load(open(SG.ORNEK, encoding="utf8"))["katmanlar"]
c["stereo_katman"] = []
for k, *_ in SG.KATMAN:
    s = [(float(t["puan_mesa"]) >= SG.GUCLU, float(t["puan_stereo"]) >= SG.GUCLU, float(t["harita_km"]) >= 4) for t in A if t["katman"] == k]
    n = lambda m, g: sum(a == m and b == g for a, b, _ in s)
    c["stereo_katman"].append(dict(katman=k, mars=orn[k]["butun_mars"], model_altinda=orn[k]["model_altinda"], ornek=len(s), haritali=sum(x[2] for x in s), ikisi=n(True, True), yalniz_mesa=n(True, False), yalniz_stereo=n(False, True), hicbiri=n(False, False)))

# 2. Ay: olukların payı eksi Mars payının yarısı (oluklar bütün olarak yeniden örneklenir)
o = [x for x in oku("ay/olcumler.csv") if x["kume"] == "oluk" and x["puan"]]
k, p = np.array([re.sub(r" #\d+$", "", x["ad"]) for x in o]), np.array([float(x["puan"]) > SG.GUCLU for x in o])
I = [np.flatnonzero(k == a) for a in sorted(set(k))]
b = np.array([p[np.concatenate([I[i] for i in r.integers(0, len(I), len(I))])].mean() for _ in range(20000)])
m = r.binomial(91, 22 / 91, 20000) / 91
say = {g: [sum(x["kume"] == g for x in oku("ay/olcumler.csv")), sum(x["kume"] == g and bool(x["puan"]) for x in oku("ay/olcumler.csv"))] for g in ("oluk", "adli", "rastgele")}
c["ay"] = dict(oluk=len(I), kare=len(p), gecen=int(p.sum()), fark_yuzde=yuv(100 * (p.mean() - 11 / 91), 1), fark_aralik=yuv(100 * np.percentile(b - m / 2, [2.5, 97.5]), 1), oran=yuv(p.mean() / (22 / 91), 2), oran_aralik=yuv(np.percentile(b / np.maximum(m, 1e-9), [2.5, 97.5]), 2), denenen_olculen=say)

# 3. En benzer %2: puan ile yalnız vadi ağı arasındaki fark (5 derecelik hücreler yeniden örneklenir)
W, d = KY.isler(), np.load(KY.KLASOR / "orneklem.npz")
q = KY.Yontemler(KY.topla("vadiler", len(W["vadiler"])))(KY.topla("rastgele", len(W["rastgele"])))
yer = d["rastgele_yer"]
g = np.all([np.isfinite(x) for x in q.values()], 0)
a, v, h = q["puan"][g], yer[g, 2] >= 4, KY.hucre(yer[g])
n_ = q["yalnız vadi ağı"][g]
_, h = np.unique(h, return_inverse=True)
U = np.split(np.argsort(h, kind="stable"), np.cumsum(np.bincount(h))[:-1])


def pay(x, i, s):
    m = int(round(s * len(i)))
    return 100 * KY.ust_pay(x[i], v[i], m)


tum = np.arange(len(a))
c["ust_paylar"] = {}
for s in (.01, .02, .05, .10):
    F = np.array([[pay(a, i, s), pay(n_, i, s)] for i in (np.concatenate([U[j] for j in r.integers(0, len(U), len(U))]) for _ in range(2000))])
    c["ust_paylar"][str(s)] = dict(kare=int(round(s * len(a))), puan=yuv(pay(a, tum, s), 1), ag=yuv(pay(n_, tum, s), 1), fark=yuv(pay(a, tum, s) - pay(n_, tum, s), 1), fark_aralik=yuv(np.percentile(F[:, 0] - F[:, 1], [2.5, 97.5]), 1))
c["ag_tam_puan_kare"], c["hucre"] = int((n_ >= 99.9999).sum()), len(U)

# 4. İki modelin grup içi uyumu ve ilk 100'de puanla bağıntının aralığı
T = oku("kor_benzerlik.csv")
c["model_uyumu"] = {}
for gr in ("ilk100", "haritali", "haritasiz"):
    L = np.array([(float(t["claude"]), float(t["codex"]), float(t["sayisal_puan"] or "nan")) for t in T if t["grup"] == gr])
    B = [r.integers(0, len(L), len(L)) for _ in range(4000)]
    c["model_uyumu"][gr] = dict(n=len(L), rho=yuv(KY.spearman(L[:, 0], L[:, 1]), 2), aralik=yuv(np.percentile([KY.spearman(L[i, 0], L[i, 1]) for i in B], [2.5, 97.5]), 2))
    if gr == "ilk100":
        c["puan_model_ilk100"] = {ad: dict(rho=yuv(KY.spearman(L[:, 2], L[:, j]), 2), aralik=yuv(np.percentile([KY.spearman(L[i, 2], L[i, j]) for i in B], [2.5, 97.5]), 2)) for j, ad in enumerate(("claude", "codex"))}

# 5. Ayrıntı eşitlemesi: 13 yerin genlik oranı
E = oku("ayrinti_duzeyi.csv")
L0, pp = js("mesa_aktarim.json")["L0"], js("mesa_aktarim.json")["p"]
c["genlik"] = []
for t in E:
    x = np.array([float(z) for y, z in t.items() if y.endswith("genlik oranı") and z and not y.startswith(("Bandelier", "Büyük Kanyon"))])          # iki Dünya yeri dışarıda
    l = float(t["dalga_boyu_m"])
    c["genlik"].append(dict(dalga_m=l, yer=len(x), ceyrek=yuv(np.percentile(x, [25, 50, 75]), 2), en_az_en_cok=yuv([x.min(), x.max()], 2), egri=yuv(1 / (1 + (L0 / l) ** pp), 2)))

# 6. Genişlik / derinlik
B_ = oku("bicim.csv")
for gz in sorted({t["gezegen"] for t in B_}):
    x = np.array([float(t["genislik_derinlik"]) for t in B_ if t["gezegen"] == gz])
    c.setdefault("genislik_derinlik", {})[gz] = dict(yer=len(x), ceyrek=yuv(np.percentile(x, [25, 50, 75]), 1), en_az_en_cok=yuv([x.min(), x.max()], 1))
s = js("hafif_yumusatma.json")["hafif"]["simdikiyle"]
c["hafif_yumusatma"] = {k: s[k] for k in ("liste_100_sira_bagintisi", "yeni_ilk100de_kalan", "liste_100_esigi_gecen", "ikisinde_de_gecen")}
json.dump(c, open(CIKTI / "ek_hesaplar.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
sys.stdout.reconfigure(encoding="utf-8")
for k, v_ in c.items():
    print(k, json.dumps(v_, ensure_ascii=False))
