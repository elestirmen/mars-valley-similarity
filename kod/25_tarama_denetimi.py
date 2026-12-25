"""Taramanın denetimi (tarama_tanimi.md, madde 4).

  python kod/25_tarama_denetimi.py --foy <klasör>      ilk 20, 10 + 10 rastgele Mars karesi ve 4 Dünya tüf vadisi, karışık ve adsız; anahtar cikti/tarama_kor_sirasi.json
  python kod/25_tarama_denetimi.py --stereo <klasör>   CTX / HiRISE stereo modeli araması ve onunla yeniden puan: cikti/tarama_stereo.csv. Kural ilk 10 içindi;
                                                       hiçbirinde model çıkmayınca arama ilk 100'e genişletildi (sıralamayı değiştirmez).
                                                       Buradaki puanlar kenar doldurma hatası içerir; doğrusu kod/36_stereo_duzeltme.py
  python kod/25_tarama_denetimi.py --sonuc <yanit>     kör gözün yanıtı (json: [[numara, vadi 0-2, dallanma 0-2], ...]): cikti/tarama_kor_sonuc.json
"""
import csv
import importlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

import kosum as K
import maske4 as M
import olcum as o
import puan_k as Q
from veri import CIKTI, VERI, mars_penceresi, uzak_dem_penceresi

M3, B = importlib.import_module("13_mars_v3"), importlib.import_module("24_kor_benzerlik")
SIRA = CIKTI / "tarama_kor_sirasi.json"
DUNYA = [("Göreme", 38.640, 34.845), ("Gülşehir", 38.735, 34.600), ("Norchia", 42.335, 11.950), ("Pitigliano", 42.655, 11.695)]


def ilk(n):
    return [s for s in csv.DictReader(open(CIKTI / "tarama_siralama.csv", encoding="utf-8-sig")) if s["haritali"] == "True"][:n]


def kor_foy(klasor):
    klasor.mkdir(parents=True, exist_ok=True)
    d, r = np.load(VERI / "tarama_kareleri.npz"), np.random.default_rng(51)
    S, v = d["S"].astype(float), d["harita_km"]
    L = [("ilk20", s["ad"], "mars", float(s["enlem"]), float(s["boylam"])) for s in ilk(20)]
    for ad, g in (("haritali", v >= 4), ("haritasiz", v < 4)):
        i = r.choice(np.flatnonzero(g & (S[:, 2] > 0) & (np.abs(S[:, 1]) < 179.7)), 10, replace=False)
        L += [(ad, f"{ad}{n}", "mars", float(S[k, 0]), float(S[k, 1])) for n, k in enumerate(i, 1)]
    L += [("dunya", a, "dunya", la, lo) for a, la, lo in DUNYA]
    K.indir([("mars", x[3], x[4]) for x in L if x[2] == "mars"], 14)
    s = [int(i) for i in r.permutation(len(L))]
    for n in range(0, len(L), 10):
        B.foy([B.karo(*L[i][2:]) for i in s[n:n + 10]], [str(n + j + 1) for j in range(len(s[n:n + 10]))], klasor / f"s{n // 10 + 1:02d}.png")
    json.dump(dict(kareler=L, sira=s), open(SIRA, "w", encoding="utf8"), ensure_ascii=False, indent=0)
    print(len(L), "kare")


def sonuc(yol):
    d, y = json.load(open(SIRA, encoding="utf8")), json.loads(Path(yol).read_text(encoding="utf8"))
    assert sorted(x[0] for x in y) == list(range(1, len(d["sira"]) + 1))
    r = [dict(kare=n, grup=d["kareler"][d["sira"][n - 1]][0], ad=d["kareler"][d["sira"][n - 1]][1], vadi=a, dal=b) for n, a, b in y]
    for g in ("dunya", "ilk20", "haritali", "haritasiz"):
        t = [x for x in r if x["grup"] == g]
        print(f"{g}: belirgin {sum(x['vadi'] == 2 for x in t)}, silik {sum(x['vadi'] == 1 for x in t)}, yok {sum(x['vadi'] == 0 for x in t)} / {len(t)} |", {x["ad"]: (x["vadi"], x["dal"]) for x in sorted(t, key=lambda x: x["ad"])})
    json.dump(r, open(CIKTI / "tarama_kor_sonuc.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)


def _yeniden(s, t, klasor):
    """Yerin stereo modelleriyle (en çok üç, kimlikteki görüntü çifti farklı) yeniden ölçümü."""
    la, lo, cik, gor = float(s["enlem"]), float(s["boylam"]), [], set()
    for kap, tur, kimlik, url in t["usgs"]:
        cift = kimlik[:26]
        if kap < 0.5 or not url or cift in gor or len(cik) == 3:
            continue
        try:
            z = uzak_dem_penceresi(url[0], la, lo)
        except Exception as e:
            print("  ", s["ad"], kimlik, "okunamadı:", repr(e)[:120], flush=True)
            continue
        bos = ~np.isfinite(z)
        dolu = 1 - bos[K.CEKIRDEK_PX, K.CEKIRDEK_PX].mean()
        if dolu < 0.9:
            print("  ", s["ad"], kimlik, f"dolu payı düşük {dolu:.2f}", flush=True)
            continue
        gor.add(cift)
        w = mars_penceresi(la, lo)
        _, _, kr = M.mars_maskeleri(la, lo, w)
        m = {k: o.olc(o.hazirla(q), haric=kr | bos.reshape(300, 2, 300, 2).any(axis=(1, 3))) for k, q in (("mesa_gibi", o.mesa_gibi(z)), ("ham", z))}
        q = {k: float(Q.puanla([x])[0][0]) for k, x in m.items()}
        a, b = o.hazirla(w["z"])[80:220, 80:220], o.hazirla(np.where(bos, np.nanmedian(z), z))[80:220, 80:220]
        cik.append(dict(ad=s["ad"], tur=tur, kimlik=kimlik, dolu=round(dolu, 2), puan_mesa=round(float(s["puan"]), 1), puan_stereo=round(q["mesa_gibi"], 1), puan_stereo_ham=round(q["ham"], 1),
                        ag_mesa=round(float(s["vadi_agi"]), 1), ag_stereo=round(m["mesa_gibi"]["vadi_agi"], 1), derinlik_mesa=round(float(s["vadi_derinlik"]), 1),
                        derinlik_stereo=round(m["mesa_gibi"]["vadi_derinlik"], 1), egim_mesa=round(float(s["egim_p50"]), 1), egim_stereo=round(m["mesa_gibi"]["egim_p50"], 1),
                        uyum_r=round(float(np.corrcoef(a.ravel(), b.ravel())[0, 1]), 2)))
        print("  ", cik[-1], flush=True)
        np.savez_compressed(klasor / f"{s['ad']}_{len(cik)}.npz", z=z.astype(np.float32))
    return cik


def stereo(klasor):
    klasor.mkdir(parents=True, exist_ok=True)
    T = ilk(100)
    with ThreadPoolExecutor(8) as h:
        st = list(h.map(M3.stereo, [dict(ad=s["ad"], enlem=float(s["enlem"]), boylam=float(s["boylam"])) for s in T]))
    json.dump(st, open(CIKTI / "tarama_stereo_katalog.json", "w"), indent=1)
    var = [(s, t) for s, t in zip(T, st) if t["usgs"] or t["pds_hirise"]]
    print("katalogda modeli olan yer:", [(s["ad"], len(t["usgs"]), t["pds_hirise"]) for s, t in var], flush=True)
    with ThreadPoolExecutor(3) as h:
        cik = [c for r in h.map(lambda a: _yeniden(*a, klasor), var) for c in r]
    if cik:
        with open(CIKTI / "tarama_stereo.csv", "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, list(cik[0]))
            w.writeheader()
            w.writerows(cik)
    print("yeniden puanlanan yer:", len({c["ad"] for c in cik}), "/", len(T))


if __name__ == "__main__":
    {"--foy": lambda y: kor_foy(Path(y)), "--stereo": lambda y: stereo(Path(y)), "--sonuc": sonuc}[sys.argv[1]](sys.argv[2])
