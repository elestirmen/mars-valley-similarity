"""Bütün Dünya ve Mars pencerelerinin puan ve ölçümleri tek dosyada: cikti/butun_alanlar.csv
Uzunluklar metre, eğimler derece, vadi yoğunluğu km/km2. gozle_etiket: 2 belirgin, 1 kısmen, 0 platoya oyulmuş vadi yok (yalnız Mars)."""
import csv
import json

from veri import CIKTI

if __name__ == "__main__":
    et = json.load(open(CIKTI / "mars_etiket_sonucu.json", encoding="utf8"))["etiket"]
    r = []
    for g, d in (("Dünya", "dunya_puanlari"), ("Mars", "mars_puanlari")):
        for s in csv.DictReader(open(CIKTI / f"{d}.csv", encoding="utf-8-sig")):
            r.append({"gezegen": g, **s, **({"gozle_etiket": et.get(s["ad"], 0)} if g == "Mars" else {})})
    k = list(dict.fromkeys(x for s in r for x in s))
    bas = ["gezegen", "grup", "ad", "pencere", "enlem", "boylam", "beklenti", "puan", "dunya_yuzdelik", "mars_yuzdelik", "benzerlik", "gozle_etiket",
           "krater_etkili", "yardang_olabilir"]
    with open(CIKTI / "butun_alanlar.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, bas + [x for x in k if x not in bas])
        w.writeheader()
        w.writerows(r)
    print(len(r), "satır")
