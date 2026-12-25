"""72 m'lik veri pilotun 610 yerinde 36 m'nin yerini tutuyor mu? Koşullar: tarama_tanimi.md. Çıktı: cikti/kaba_yeterlik.json, cikti/kaba_yeterlik.csv"""
import csv
import json
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

import numpy as np
from scipy.stats import spearmanr

import kosum as K
import olcum as o
import puan as P
import veri as v
from veri import CIKTI


def kaba(p):
    w = v.mars_penceresi(*p, seviye=1)
    _, kotu, kr = K.mars_maskeleri(*p, w)
    return o.olc(o.hazirla(w["z"]), haric=kotu | kr)


def main():
    s = list(csv.DictReader(open(CIKTI / "mars_v3.csv", encoding="utf-8-sig")))
    p = [(float(x["enlem"]), float(x["boylam"])) for x in s]
    with ThreadPoolExecutor(14) as h:
        list(h.map(lambda q: v.mars_penceresi(*q, seviye=1) and None, p))
    print("pencereler indi", flush=True)
    with ProcessPoolExecutor(3) as h:
        m = list(h.map(kaba, p, chunksize=8))
    ince, k = np.array([float(x["puan"]) for x in s]), P.puanla(m)[0]
    esik = json.load(open(CIKTI / "mars_v3_ozeti.json", encoding="utf8"))
    si = np.argsort(np.argsort(-k))                       # kaba sıradaki yer
    en20 = np.argsort(-ince)[:20]
    g = ince >= esik["guclu"]
    sonuc = dict(n=len(s), spearman=float(spearmanr(ince, k)[0]), ilk20_kaba40=int((si[en20] < 40).sum()), guclu_45ustu=float((k[g] >= 45).mean()),
                 fark_ortanca=float(np.median(k - ince)), fark_mutlak_p90=float(np.percentile(np.abs(k - ince), 90)),
                 kaba_guclu_esik=float(np.sort(k)[::-1][g.sum() - 1]), kaba_orta_esik=float(np.sort(k)[::-1][(ince > esik["orta"]).sum() - 1]))
    sonuc["gecti"] = bool(sonuc["spearman"] >= 0.95 and sonuc["ilk20_kaba40"] >= 18 and sonuc["guclu_45ustu"] >= 0.9)
    print(json.dumps(sonuc, indent=1))
    for i in en20:
        print(f"{s[i]['ad']:18s} ince {ince[i]:5.1f} kaba {k[i]:5.1f} kaba sıra {si[i] + 1}")
    json.dump(sonuc, open(CIKTI / "kaba_yeterlik.json", "w"), indent=1)
    with open(CIKTI / "kaba_yeterlik.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["ad", "enlem", "boylam", "puan_36m", "puan_72m", *o.OLCUTLER])
        w.writerows([x["ad"], *q, a, round(float(b), 2), *(z[c] for c in o.OLCUTLER)] for x, q, a, b, z in zip(s, p, ince, k, m))


if __name__ == "__main__":
    main()
