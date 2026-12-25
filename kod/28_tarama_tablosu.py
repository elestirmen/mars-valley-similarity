"""İlk 100 (haritalı) ve 20 haritasız yerin bütün denetimlerle birleşik tablosu: cikti/tarama_ilk100.csv
--tum: taranan bütün karelerin tablosu, veri/tarama_tum_kareler.csv (büyük olduğu için veri klasöründe).
Resmî yer adları: IAU Gezegen Adları Sözlüğü (USGS), veri/iau. Vadi türü ve yaşı: Alemanno ve ark. (2018)."""
import csv
import json
import sys

import numpy as np
import shapefile

import olcum as o
import puan_k as Q
import vadi_haritasi as H
from veri import CIKTI, R_MARS, VERI


def oku(ad):
    return list(csv.DictReader(open(CIKTI / ad, encoding="utf-8-sig")))


def adlar():
    r = shapefile.Reader(str(VERI / "iau" / "MARS_nomenclature_center_pts"), encoding="utf8")
    f = [x[0] for x in r.fields[1:]]
    return [d for d in (dict(zip(f, x)) for x in r.records()) if "Albedo" not in d["type"]]


def vadi_kaydi(yer):
    """Karedeki haritalanmış vadilerin türü ve en yaşlı olabilecekleri dönem."""
    r = shapefile.Reader(str(H.KLASOR / "vadiler.shp"))
    c = {a: set() for a in yer}
    for s, k in zip(r.shapes(), r.records()):
        if k[0] not in H.TUR or not s.points:
            continue
        p = np.array(s.points) / (H.KM_DERECE * 1000)
        for a, (la, lo) in yer.items():
            y, x = (p[:, 1] - la) * H.KM_DERECE, ((p[:, 0] - lo + 180) % 360 - 180) * H.KM_DERECE * np.cos(np.radians(la))
            if (np.maximum(np.abs(x), np.abs(y)) < 4.2).any():
                c[a].add((k[0], str(k[8]).strip()))
    return c


def main():
    T, B = oku("tarama_siralama.csv"), {x["ad"]: x for x in oku("kor_benzerlik.csv")}
    V, G, ort = {x["ad"]: x["stereo"] for x in json.load(open(CIKTI / "stereo_genis.json", encoding="utf8"))["liste"]}, {x["ad"]: x for x in json.load(open(CIKTI / "tarama_kor_sonuc.json", encoding="utf8"))}, json.load(open(CIKTI / "kor_benzerlik.json", encoding="utf8"))["ikisinde_de_ust_ceyrek"]
    A = adlar()
    la, lo = (np.radians([float(a[k]) for a in A]) for k in ("center_lat", "center_lon"))
    vk = vadi_kaydi({s["ad"]: (float(s["enlem"]), float(s["boylam"])) for s in T if s["ad"][0] == "T"})
    r = []
    for s in T:
        p, q = np.radians(float(s["enlem"])), np.radians(float(s["boylam"]))
        d = R_MARS / 1000 * np.arccos(np.clip(np.sin(p) * np.sin(la) + np.cos(p) * np.cos(la) * np.cos(lo - q), -1, 1))
        i = int(np.argmin(d))
        st = V.get(s["ad"], [])  # geniş denetimin asıl ölçümü (kod/35, A)
        b, g = B.get(s["ad"]), G.get(s["ad"])
        r.append(dict(sira=int(s["ad"][1:]), ad=s["ad"], haritali=s["haritali"], enlem=s["enlem"], dogu_boylami=round(float(s["boylam"]) % 360, 5), en_yakin_resmi_ad=f"{A[i]['name']} ({d[i]:.0f} km)",
                      puan=s["ortanca_puan"], kaydirmada_en_az=s["en_az_puan"], en_yakin_vadi=s["en_yakin_vadi"], guclu=s["guclu"], yeni_alan=s["yeni_alan"], harita_vadi_km=s["harita_vadi_km"],
                      harita_turu_yasi="; ".join(sorted(f"{a}, {y}" for a, y in vk.get(s["ad"], []))), claude_0_10=b["claude"] if b else "", codex_0_10=b["codex"] if b else "", ikisinde_ust_ceyrek=s["ad"] in ort if b else "",
                      kor_goz_vadi_0_2=g["vadi"] if g else "", kor_goz_dallanma_0_2=g["dal"] if g else "", stereo_puani=round(float(np.median(st)), 1) if st else "", vadi_agi_km=round(float(s["vadi_agi"]), 1),
                      derinlik_m=round(float(s["vadi_derinlik"])), aralik_m=round(float(s["vadi_aralik"])), ortanca_egim=round(float(s["egim_p50"]), 2)))
    with open(CIKTI / "tarama_ilk100.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, list(r[0]))
        w.writeheader()
        w.writerows(r)
    print(len(r), "yer; stereo ile güçlü kalan", [x["ad"] for x in r if x["stereo_puani"] != "" and x["stereo_puani"] >= json.load(open(CIKTI / "kapadokya_sinavi.json", encoding="utf8"))["guclu"]])
    for x in r:
        if x["ad"] in ("T001", "T002", "T003", "T004", "T005", "T015", "T016", "T093", "T096"):
            print({k: x[k] for k in ("ad", "dogu_boylami", "en_yakin_resmi_ad", "puan", "harita_turu_yasi", "claude_0_10", "codex_0_10", "stereo_puani")})
    print("ilk 100 yaş:", {y: sum(any(y in z for _, z in vk[a]) for a in vk) for y in {z for v in vk.values() for _, z in v}})


def tum():
    """Taranan her kare; puan 72 m'lik kaba puandır. Elenen karede puan boştur: üst sınırı 45'in altında kaldığı için hesaplanmadı."""
    d = np.load(VERI / "tarama_kareleri.npz")
    S, km, pu, vd, al = d["S"], d["harita_km"], d["puan"], d["vadi"], [str(a) for a in d["alan"]]
    esik = json.load(open(CIKTI / "tarama_ozeti.json", encoding="utf8"))["guclu"]["esik"]
    yer = [al.index(a) for a in o.OLCUTLER]
    with open(VERI / "tarama_tum_kareler.csv", "w", encoding="utf-8-sig") as f:
        f.write("enlem,dogu_boylami,durum,kaba_puan,en_yakin_vadi,kaba_guclu,harita_vadi_km," + ",".join(o.OLCUTLER) + "\n")
        for s, k, p, v in zip(S.tolist(), km.tolist(), pu.tolist(), vd.tolist()):
            t = int(s[2])
            f.write(f"{s[0]:.5f},{s[1] % 360:.5f},{('ölçülemedi', 'elendi', 'puanlandı')[t]},{f'{p:.1f}' if t == 2 else ''},{Q.AD[v] if t == 2 else ''},{int(p >= esik)},{k:.1f},"
                    + (",".join(f"{s[i]:.4g}" for i in yer) if t == 2 else "," * (len(yer) - 1)) + "\n")
    print("kare", len(S), "ölçülebilen", int((S[:, 2] > 0).sum()), "puanlanan", int((S[:, 2] == 2).sum()), "güçlü (kaba)", int((pu >= esik).sum()))


if __name__ == "__main__":
    tum() if "--tum" in sys.argv else main()
