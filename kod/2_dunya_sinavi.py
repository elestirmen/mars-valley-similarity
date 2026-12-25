"""Adım 2: Dünya sınavı (sürüm 2).

  python kod/2_dunya_sinavi.py --dondur   puanı Göreme ve ilk rastgele karalarla kurar, dosya özetlerini kaydeder
  python kod/2_dunya_sinavi.py            dondurma kaydını denetler, yeni sınav alanlarını puanlar
"""
import csv
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np

import alanlar as A
import kosum as K
import puan as P
from veri import CIKTI, KOK, VERI

N_ZEMIN = 100
DOSYALAR = ["puan_tanimi.md", "kod/olcum.py", "kod/puan.py", "kod/kosum.py", "kod/kraterler.py", "kod/alanlar.py", "kod/veri.py",
            "cikti/puan_parametreleri.json", "cikti/etiketler.json", "cikti/etiket_pencereleri.json"]


def ozetler():
    return {d: hashlib.sha256((KOK / d).read_bytes().replace(b"\r\n", b"\n")).hexdigest() for d in DOSYALAR}


def zemin_noktalari(tohum=A.TOHUM):
    karolar = set((VERI / "tileList.txt").read_text().split())
    s = []
    for la, lo in A.rastgele_noktalar(1200, tohum):
        i, j = int(np.floor(la)), int(np.floor(lo))
        ad = f"Copernicus_DSM_COG_10_{'N' if i >= 0 else 'S'}{abs(i):02d}_00_{'E' if j >= 0 else 'W'}{abs(j):03d}_00_DEM"
        if ad in karolar:
            s.append((float(la), float(lo)))
    return s


def zemin(n_aday=150, tohum=A.TOHUM):
    nok = zemin_noktalari(tohum)[:n_aday]
    r = K.olc_hepsi([("dunya", la, lo) for la, lo in nok])
    iyi = [(p, m) for p, m in zip(nok, r) if m["bos_orani"] <= 0.02 and m["su_orani"] <= 0.20 and np.isfinite(m["egim_p50"])]
    return iyi[:N_ZEMIN]


def auc(evet, hayir):
    return float((np.sign(np.subtract.outer(evet, hayir)) / 2 + 0.5).mean())


def main():
    gor = K.olc_hepsi([("dunya", *p) for p in A.bes_pencere(*A.GOREME[1:])])
    if "--dondur" in sys.argv:
        P.kur(gor, [m for _, m in zemin()])
        json.dump({"zaman": datetime.now().isoformat(timespec="seconds"), "sha256": ozetler()},
                  open(CIKTI / "dondurma.json", "w"), indent=1)
        print("donduruldu; Göreme pencereleri:", P.puanla(gor)[0].round(0))
        return
    d = json.load(open(CIKTI / "dondurma.json"))
    print("dondurma", d["zaman"], "| değişen dosya:", [k for k, h in ozetler().items() if d["sha256"][k] != h] or "yok")
    z = zemin(tohum=A.TOHUM2)
    assert [list(p) for p, _ in z] == json.load(open(CIKTI / "etiket_pencereleri.json")), "etiketlenen pencereler farklı"
    zp = [m for _, m in z]
    zq = P.puanla(zp)[0]
    et = json.load(open(CIKTI / "etiketler.json", encoding="utf8"))
    etiket = np.array([2 if i in et["2"] else 1 if i in et["1"] else 0 for i in range(1, 101)])
    sat, ozet = [], {}
    gruplar = [("başvuru", [(*A.GOREME, "başvuru")]), ("geliştirme", A.DUNYA_SINAMA), ("sınav", A.DUNYA_SINAMA2)]
    for grup, liste in gruplar:
        for ad, la, lo, bek in liste:
            nok = A.bes_pencere(la, lo)
            r = K.olc_hepsi([("dunya", *p) for p in nok])
            q, u = P.puanla(r)
            ozet[ad] = dict(grup=grup, beklenti=bek, merkez=float(q[0]), ortanca=float(np.median(q)),
                            merkez_yuzde=P.yuzdelik(q[0], zq), ortanca_yuzde=P.yuzdelik(np.median(q), zq))
            for i, (n, m, s) in enumerate(zip(nok, r, q)):
                sat.append(dict(grup=f"Dünya {grup}", ad=ad, pencere=i, enlem=n[0], boylam=n[1], beklenti=bek,
                                puan=round(float(s), 2), dunya_yuzdelik=P.yuzdelik(s, zq), **m))
            print(f"{grup:10s} {ad[:26]:26s} {bek[:10]:10s} merkez {q[0]:3.0f} (%{ozet[ad]['merkez_yuzde']:3.0f}) ortanca {np.median(q):3.0f} "
                  f"(%{ozet[ad]['ortanca_yuzde']:3.0f}) d:", " ".join(f"{k[:6]}={x:+.1f}" for k, x in zip(P.AGIRLIK, np.median(u, 0))))
    S = {k: v for k, v in ozet.items() if v["grup"] == "sınav"}
    k1 = all(min(v[t] for v in S.values() if v["beklenti"] == "yüksek") > max(v[t] for v in S.values() if v["beklenti"] == "düşük")
             for t in ("merkez", "ortanca"))
    k2 = all(v[t] >= 80 for v in S.values() if v["beklenti"] == "yüksek" for t in ("merkez_yuzde", "ortanca_yuzde"))
    a1, a2 = auc(zq[etiket >= 1], zq[etiket == 0]), auc(zq[etiket == 2], zq[etiket == 0])
    print(f"1. sıralama: {'geçti' if k1 else 'KALDI'}   2. yüzdelik: {'geçti' if k2 else 'KALDI'}   "
          f"3. seçicilik: AUC {a1:.2f} (belirgin olanlar {a2:.2f}) {'geçti' if a1 >= 0.70 else 'KALDI'}")
    s = np.argsort(-zq)
    print("en benzer 12 pencerenin etiketi:", etiket[s[:12]].tolist(), "| evet etiketlilerin sırası:",
          sorted(int(np.where(s == i)[0][0]) + 1 for i in np.where(etiket >= 1)[0]))
    for i, ((la, lo), m, q) in enumerate(zip([p for p, _ in z], zp, zq)):
        sat.append(dict(grup="Dünya rastgele", ad=f"D{i + 1:03d}", pencere=0, enlem=la, boylam=lo, beklenti=f"etiket {etiket[i]}",
                        puan=round(float(q), 2), dunya_yuzdelik=P.yuzdelik(q, zq), **m))
    alan = list(dict.fromkeys(k for s in sat for k in s))
    with open(CIKTI / "dunya_puanlari.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, alan)
        w.writeheader()
        w.writerows(sat)
    json.dump(dict(siralama=k1, yuzdelik=k2, auc=a1, auc_belirgin=a2, gecti=bool(k1 and k2 and a1 >= 0.70), ozet=ozet),
              open(CIKTI / "dunya_sinavi.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
