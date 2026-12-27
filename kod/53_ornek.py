"""İşlenmiş örnek: T093'ün merkez penceresinde on ölçü, dönüşümleri ve Ihlara'dan farkları (ek tablo S10).
  python kod/53_ornek.py    -> cikti/ornek_T093.json    (MESA penceresini okur, ağ gerekir)"""
import csv
import json

import numpy as np

import kosum as K
import kraterler
import maske4 as M4
import olcum as o
import puan as P
import puan_k as Q
import veri as v
from veri import CIKTI

s, = (t for t in csv.DictReader(open(CIKTI / "tarama_siralama.csv", encoding="utf-8-sig")) if t["ad"] == "T093")
la, lo = float(s["enlem"]), float(s["boylam"])
w = v.mars_penceresi(la, lo)
kotu, kr = K.mars_maskeleri(la, lo, w)[1], M4.krater_maskesi(kraterler.yakin(la, lo, 300 * o.PX), 300, o.PX)
m = o.olc(o.hazirla(w["z"]), haric=kotu | kr)
p = json.loads(Q.PARAM.read_text(encoding="utf8"))
x, (q, L), b = P.donustur([m])[0], Q.puanla([m]), np.array(p["vadiler"]["Ihlara"])
d = np.clip((x - b) / np.array(p["olcek"]), -P.KIRPMA, P.KIRPMA)
d = np.where([k in P.TEK_YON for k in p["olcut"]], np.minimum(d, 0), d)
assert abs(100 * np.exp(-np.sqrt((np.array(p["agirlik"]) * d ** 2).sum())) - q[0]) < 1e-6
json.dump(dict(puan=float(q[0]), ham={k: m[k] for k in p["olcut"]}, x=x.tolist(), basvuru=b.tolist(), d=d.tolist(), olcek=p["olcek"], agirlik=p["agirlik"], olcut=p["olcut"],
               vadiler={k: float(z) for k, z in zip(p["vadiler"], L[0])}), open(CIKTI / "ornek_T093.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
print("T093 merkez penceresi", round(float(q[0]), 1))
