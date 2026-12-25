"""İlk 100 yerden stereo modeli olan 10 yerin düzeltilmiş puanı, raporun beş vadisiyle: cikti/tarama_stereo_duzeltilmis.csv.
İlk denetimin yumuşatmasıyla (B); raporda ve sayfada geniş denetimin asıl ölçümü (kod/35, A: cikti/stereo_genis.json) kullanılır.

İlk denetim (kod/25, cikti/tarama_stereo.csv) modelin örtmediği pencere kenarlarını tek bir düz değerle dolduruyordu; kenarda oluşan yapay uçurum
su yollarını bozup puanı düşürüyordu. Doldurma yöntemi video/film_stereo.py'dekiyle aynı; yerler, modeller, yumuşatma ve puan tanımı değişmedi.
  python kod/36_stereo_duzeltme.py"""
import csv
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent.parent / "video")]
import film_stereo as F
from veri import CIKTI

oku = lambda ad: list(csv.DictReader(open(CIKTI / ad, encoding="utf-8-sig")))
F.DORT = list(json.loads(F.Q.PARAM.read_text(encoding="utf8"))["vadiler"])
assert len(F.DORT) == 5, F.DORT
ESIK = json.load(open(CIKTI / "kapadokya_sinavi.json", encoding="utf8"))["guclu"]
eski = oku("tarama_stereo.csv")
kat = {t["ad"]: t for t in json.load(open(CIKTI / "tarama_stereo_katalog.json"))}
yer = {s["ad"]: (float(s["enlem"]), float(s["boylam"])) for s in oku("tarama_siralama.csv")}
url = {(a, u[2]): u[3][0] for a in {s["ad"] for s in eski} for u in kat[a]["usgs"] if u[3]}
with ThreadPoolExecutor(3) as h:
    R = list(h.map(F.puanla, [(s["ad"], *yer[s["ad"]], s["kimlik"], url[s["ad"], s["kimlik"]]) for s in eski]))
for s, r in zip(eski, R):
    # aynı düz doldurma ilk denetimin puanını vermeli; vermiyorsa karşılaştırma geçersizdir
    assert abs(float(s["puan_stereo"]) - r["puan_duz_dolgu"]) < 0.15, (s["ad"], s["puan_stereo"], r["puan_duz_dolgu"])
with open(CIKTI / "tarama_stereo_duzeltilmis.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, list(R[0]))
    w.writeheader()
    w.writerows(R)
for r in R:
    print(*r.values())
print("eşik", round(ESIK, 1), "| her doldurma biçiminde en düşük:", {k: min(r[k] for r in R) for k in ("puan", "puan_tek_fark", "puan_genis_fark")})
