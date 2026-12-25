"""Kör değerlendirme: puanı, yeri ve amacı bilmeyen ayrı bir yapay zekâ gözü 24 kareyi 0-2 arası etiketledi (24 Aralık 2026).
A: uzun bir vadi var mı, B: dallanıyor mu. Sıra: cikti/kor_foy_sirasi.json. Sonuç: cikti/kor_sonuc.json"""
import csv
import json

from veri import CIKTI

ETIKET_A = [1, 2, 1, 1, 2, 0, 1, 0, 1, 0, 0, 2, 2, 2, 1, 0, 1, 2, 0, 0, 2, 1, 2, 0]
ETIKET_B = [0, 1, 0, 0, 2, 0, 0, 0, 0, 0, 0, 2, 2, 2, 0, 0, 0, 2, 0, 0, 2, 0, 1, 0]

if __name__ == "__main__":
    sira = json.load(open(CIKTI / "kor_foy_sirasi.json", encoding="utf8"))
    ilk = json.load(open(CIKTI / "mars_v3_ozeti.json", encoding="utf8"))["ilk10"]
    p = {s["ad"]: s["puan"] for s in csv.DictReader(open(CIKTI / "mars_v3.csv", encoding="utf-8-sig"))}
    r = [dict(kare=i, grup=x[0], ad=x[1], vadi=a, dal=b, puan=p.get(x[1], ""), sira=ilk.index(x[1]) + 1 if x[1] in ilk else "")
         for i, (x, a, b) in enumerate(zip(sira, ETIKET_A, ETIKET_B), 1)]
    for g in ("dunya", "ilk10", "vadisiz"):
        v = [x for x in r if x["grup"] == g]
        print(f"{g}: belirgin vadi {sum(x['vadi'] == 2 for x in v)}, belirsiz {sum(x['vadi'] == 1 for x in v)}, yok {sum(x['vadi'] == 0 for x in v)} / {len(v)}")
        for x in sorted(v, key=lambda x: x["sira"] or 0):
            print("   ", x["sira"], x["ad"][:30], "vadi", x["vadi"], "dal", x["dal"], "kare", x["kare"], "puan", x["puan"])
    json.dump(r, open(CIKTI / "kor_sonuc.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
