"""Ay pilotunun denetimi (kurallar: ay_tanimi.md, "Denetim").

  python kod/32_ay_denetim.py --kaguya            ilk 20 yer USGS Kaguya modelleriyle: cikti/ay/kaguya.csv
  python kod/32_ay_denetim.py --foy <klasör>      kör göz föyleri (anahtar cikti/ay/kor_sirasi.json)
  python kod/32_ay_denetim.py --kor <klasör>      <klasör>/goz1|goz2/yNN.json yanıtlarından cikti/ay/kor.csv, cikti/ay/kor.json
"""
import csv
import importlib
import json
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np

import ay
import kosum as K
import olcum as o
import puan_k as Q
from veri import CIKTI

P, KB = importlib.import_module("31_ay_pilot"), importlib.import_module("24_kor_benzerlik")
_karo = KB.karo


def karo(gezegen, la, lo):
    if gezegen != "ay":
        return _karo(gezegen, la, lo)
    h = KB.LightSource(315, 45).hillshade(ay.mesa_gibi(ay.sldem(la, lo), "sldem"), vert_exag=2, dx=30, dy=30)[K.CEKIRDEK_PX, K.CEKIRDEK_PX]
    assert np.isfinite(h).all(), (la, lo)
    return KB.Image.fromarray((np.clip(h, 0, 1) * 255).astype(np.uint8)).resize((KB.KARO, KB.KARO), KB.Image.LANCZOS)


KB.karo = karo
oku = lambda yol: list(csv.DictReader(open(yol, encoding="utf-8-sig")))


def _is(a):
    la, lo = a
    return [(k, g, ay.olc(la, lo, z, "kaguya")) for k, g, z in ay.pencereler(la, lo)]


def kaguya():
    T = oku(P.AY / "siralama.csv")[:20]
    N = [(float(s["enlem"]), float(s["boylam"])) for s in T]
    with ThreadPoolExecutor(6) as h:
        list(h.map(lambda n: len(ay.pencereler(*n)), N))
    ay.kraterler()
    with ProcessPoolExecutor(3) as h:
        M = list(h.map(_is, N))
    r = []
    for s, m in zip(T, M):
        p = P.puanla([x[2] for x in m])[0] if m else []
        r.append(dict(sira=s["sira"], kume=s["kume"], ad=s["ad"], enlem=s["enlem"], boylam=s["boylam"], sldem_puan=s["puan"], sldem_ortanca=s["ortanca"],
                      **{f"kaguya{i + 1}": round(float(p[i]), 1) if i < len(p) else "" for i in (0, 1)}, **{f"model{i + 1}": m[i][0] if i < len(m) else "" for i in (0, 1)}))
        print(*[v for k, v in r[-1].items() if not k.startswith("model")])
    P.yaz(P.AY / "kaguya.csv", r)


def foy(klasor):
    T, O = oku(P.AY / "siralama.csv")[:20], [s for s in P.oku() if s["puan"] != ""]
    L = [("ay ilk 20", s["ad"], "ay", float(s["enlem"]), float(s["boylam"])) for s in T]
    r = np.random.default_rng(51)
    for g in ("oluk", "rastgele"):
        n = 0
        H = [s for s in O if s["kume"] == g]
        for i in r.permutation(len(H)):
            la, lo = float(H[i]["enlem"]), float(H[i]["boylam"])
            if P.B.uzak(la, lo, [x[3:] for x in L if x[2] == "ay"], 8.4):
                L.append((f"ay {g}", H[i]["ad"], "ay", la, lo))
                n += 1
            if n == 10:
                break
    M = [s for s in oku(CIKTI / "tarama_siralama.csv") if s["haritali"] == "True"][:10]
    L += [("mars ilk 10", s["ad"], "mars", float(s["enlem"]), float(s["boylam"])) for s in M]
    L += [(b, a, "dunya", *KB.NOKTA[a]) for b, a in KB.DUNYA]
    KB.basvuru(klasor)
    json.dump(dict(kareler=L, goz1=KB.diz(L, klasor, "goz1", 52), goz2=KB.diz(L, klasor, "goz2", 53)), open(P.AY / "kor_sirasi.json", "w", encoding="utf8"), ensure_ascii=False)
    print(len(L), "kare")


def kor(klasor):
    d = json.load(open(P.AY / "kor_sirasi.json", encoding="utf8"))
    L, G = d["kareler"], {g: KB.oku(klasor, g, d[g]) for g in ("goz1", "goz2")}
    B = np.array([x[0] for x in L])
    r = {g: dict(ortalama={b: round(float(p[B == b].mean()), 2) for b in dict.fromkeys(B.tolist())}, guvenilir=bool(p[B == "benzer"].mean() > p[B == "benzemez"].mean())) for g, (p, _) in G.items()}
    r["iki_goz_bagintisi"] = round(KB.sira_bagintisi(G["goz1"][0], G["goz2"][0]), 3)
    json.dump(r, open(P.AY / "kor.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
    P.yaz(P.AY / "kor.csv", [dict(kume=x[0], ad=x[1], enlem=x[3], boylam=x[4], goz1=G["goz1"][0][i], goz1_vadi=Q.AD["ABCDE".index(G["goz1"][1][i])], goz2=G["goz2"][0][i],
                                  goz2_vadi=Q.AD["ABCDE".index(G["goz2"][1][i])]) for i, x in enumerate(L)])
    print(json.dumps(r, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "--kaguya":
        kaguya()
    else:
        {"--foy": foy, "--kor": kor}[sys.argv[1]](Path(sys.argv[2]))
