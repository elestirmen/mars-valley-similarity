"""Adım 8: puan, gözle verilen "platoya oyulmuş vadi" etiketiyle Mars'ta ne kadar uyuşuyor? Sonuç: cikti/mars_etiket_sonucu.json"""
import csv
import json

import numpy as np

from veri import CIKTI

# Etiketler ad ve puan gösterilmeyen föyden verildi (Claude). İlk 11 pencere daha önce puanlarıyla görülmüştü; tam kör değildir.
BELIRGIN, KISMEN = [41, 44, 52, 128, 174], [14, 57, 74, 101, 136]

if __name__ == "__main__":
    s = {x["ad"]: x for x in csv.DictReader(open(CIKTI / "mars_puanlari.csv", encoding="utf-8-sig"))}
    sira = json.load(open(CIKTI / "mars_etiket_sirasi.json", encoding="utf8"))
    et = {ad: 2 if i in BELIRGIN else 1 if i in KISMEN else 0 for i, ad in enumerate(sira, 1)}
    ad = [a for a in s if s[a]["puan"]]
    q = np.array([float(s[a]["puan"]) for a in ad])
    e = np.array([et[a] for a in ad])

    def auc(m):
        return float((np.sign(np.subtract.outer(q[m], q[e == 0])) / 2 + 0.5).mean())

    print(f"AUC evet/hayır {auc(e >= 1):.2f}, belirgin/hayır {auc(e == 2):.2f}; n={(e >= 1).sum()} evet, {(e == 0).sum()} hayır")
    yer = {a: int((q > float(s[a]['puan'])).sum()) + 1 for a in ad}
    for a in sorted((a for a in ad if et[a]), key=lambda a: yer[a]):
        x = s[a]
        print(f"{a:18s} etiket {et[a]} sıra {yer[a]:3d}/{len(ad)} puan {float(x['puan']):.0f} (%{float(x['mars_yuzdelik']):.0f}) derinlik {float(x['vadi_derinlik']):.0f} m | en çok ayrılan:",
              sorted(((k[2:], float(v)) for k, v in x.items() if k.startswith("d_")), key=lambda t: -abs(t[1]))[:3])
    json.dump(dict(auc=auc(e >= 1), auc_belirgin=auc(e == 2), etiket={a: et[a] for a in ad if et[a]}, sira={a: yer[a] for a in ad if et[a]}, n=len(ad)),
              open(CIKTI / "mars_etiket_sonucu.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
