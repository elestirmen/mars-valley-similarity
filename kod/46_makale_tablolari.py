"""Makalenin İngilizce ek tabloları: cikti_makale/Supplementary_Tables.xlsx. Yalnız cikti/ dosyalarından okur.

  python -X utf8 kod/46_makale_tablolari.py      (openpyxl gerekir)
"""
import csv
import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, Side
from openpyxl.utils import get_column_letter

CIKTI = Path(__file__).resolve().parent.parent / "cikti"
HEDEF = CIKTI.parent / "cikti_makale" / "Supplementary_Tables.xlsx"
HEDEF.parent.mkdir(exist_ok=True)
js = lambda y: json.load(open(CIKTI / y, encoding="utf8"))
oku = lambda y: list(csv.DictReader(open(CIKTI / y, encoding="utf-8-sig")))
dogu = lambda x: round(float(x) % 360, 5)

W = Workbook()
W.remove(W.active)


def sayfa(ad, baslik, sutun, satir, notlar=(), gen=None):
    s = W.create_sheet(ad)
    s.append([baslik])
    s["A1"].font = Font(name="Arial", size=11, bold=True)
    s.append([])
    s.append(sutun)
    for h in s[3]:
        h.font = Font(name="Arial", size=10, bold=True)
        h.alignment = Alignment(wrap_text=True, vertical="top")
        h.border = Border(bottom=Side(style="thin"), top=Side(style="thin"))
    for r in satir:
        s.append([None if x in ("", None) else x for x in r])
    for i, n in enumerate(notlar):
        h = s.cell(row=len(satir) + 5 + i, column=1, value=n)
        h.font = Font(name="Arial", size=9, italic=True)
    for r in s.iter_rows(min_row=4, max_row=len(satir) + 3):
        for h in r:
            h.font = Font(name="Arial", size=10)
    for i, t in enumerate(sutun):
        en = max([len(str(t)) / 2, *(len(str(r[i])) for r in satir if r[i] is not None)])
        s.column_dimensions[get_column_letter(i + 1)].width = min(46, max(9, en + 2))
    s.freeze_panes = "A4"
    print(ad, len(satir), "satır")


def f(x, b=2):
    return "" if x in ("", None) else round(float(x), b)


# ------------------------------------------------------------------------------------------------ S1
YER = {"Konya Ovası": ("Konya Plain, Türkiye", 37.8, 32.9), "Büyük Kanyon": ("Grand Canyon, USA", 36.1, -112.1), "Erciyes yamacı": ("Mount Erciyes flank, Türkiye", 38.5, 35.4),
       "Bandelier": ("Bandelier, USA", 35.8, -106.29), "Lut yardangları": ("Lut Desert yardangs, Iran", 30.65, 58.15), "Koramaz vadisi (Gesi)": ("Koramaz Valley, Türkiye", 38.78, 35.66),
       "Owens Boğazı (Bishop tüfü)": ("Owens River Gorge, USA", 37.55, -118.58), "Harran Ovası": ("Harran Plain, Türkiye", 36.95, 39.0), "Aladağlar": ("Aladağlar, Türkiye", 37.83, 35.15),
       "Hasandağı yamacı": ("Mount Hasan flank, Türkiye", 38.16, 34.13), "Borkou yardangları (Çad)": ("Borkou yardangs, Chad", 18.8, 19.4), "Çat vadisi (Nevşehir batısı)": ("Çat Valley, Türkiye", 38.66, 34.66),
       "Norchia, Tuscia tüf vadileri (İtalya)": ("Norchia, Italy", 42.335, 11.95), "Frig Vadisi, Ayazini": ("Phrygian Valley (Ayazini), Türkiye", 39.01, 30.56), "Gülşehir": ("Gülşehir, Türkiye", 38.735, 34.6),
       "Qaidam yardangları (Çin)": ("Qaidam yardangs, China", 38.2, 92.7), "Rub al Khali kumulları": ("Rub' al Khali dunes", 20.5, 53.0), "Kaçkar Dağları": ("Kaçkar Mountains, Türkiye", 40.84, 41.15),
       "Süphan Dağı": ("Mount Süphan, Türkiye", 38.93, 42.83), "Pitigliano, Tuscia (İtalya)": ("Pitigliano, Italy", 42.655, 11.695), "Bolkar Dağları": ("Bolkar Mountains, Türkiye", 37.4, 34.6),
       "Namib kumulları": ("Namib dunes, Namibia", -24.7, 15.3)}
VADI = {"Göreme": (38.640, 34.845), "Damsa": (38.530, 34.930), "Karlık": (38.560, 35.000), "Soğanlı": (38.345, 34.970), "Ihlara": (38.265, 34.295)}
BEK = {"yüksek": "similar", "düşük": "dissimilar", "ek sınama: düşük": "dissimilar", "ara": "intermediate, not used in the test"}


def s1():
    d = js("kapadokya_sinavi.json")
    r = [[a, *VADI[a], "reference", "", f(p), ""] for a, p in d["disarida"].items()]
    for b in ("yüksek", "ara", "düşük"):
        r += sorted(([YER[a][0], YER[a][1], YER[a][2], BEK[y["beklenti"]], f(y["merkez"]), f(y["ortanca"]), y["en_yakin"]] for a, y in d["yer"].items() if b in y["beklenti"]), key=lambda k: -k[5])
    sayfa("Table S1", "Table S1. Sites on Earth used to set the thresholds and to test the score.",
          ["Site", "Latitude (°N)", "Longitude (°E)", "Expected", "Score, central window", "Score, median of five windows", "Closest reference valley"], r,
          ["The score of each reference valley is measured against the other four. Strong threshold: 73.10 (lowest reference valley). Moderate threshold: 57.29 (highest dissimilar site)."])


# ------------------------------------------------------------------------------------------------ S2
def s2():
    T = oku("tarama_ilk100.csv")
    BILGI = {"Single Valley": "single valley", "Valley Network": "valley network", "Long Valley": "long valley"}
    r = []
    for s in T:
        ad = s["ad"]
        r.append([ad, "mapped" if s["haritali"] == "True" else "not mapped", int(s["sira"]), f(s["enlem"], 5), f(s["dogu_boylami"], 5), s["en_yakin_resmi_ad"], f(s["puan"]), f(s["kaydirmada_en_az"]), s["en_yakin_vadi"],
                  f(s["vadi_agi_km"], 1), f(s["derinlik_m"], 0), f(s["aralik_m"], 0), f(s["ortanca_egim"]), f(s["harita_vadi_km"], 1), s["harita_turu_yasi"], f(s["claude_0_10"], 1), f(s["codex_0_10"], 1),
                  {"True": "yes", "False": "no"}.get(s["ikisinde_ust_ceyrek"], ""), f(s["stereo_puani"], 1), {"True": "yes", "False": "no"}[s["yeni_alan"]]])
    sayfa("Table S2", "Table S2. Ranked Mars sites: 100 with mapped valleys (T) and 20 without (N).",
          ["Site", "Group", "Rank", "Latitude (°N)", "Longitude (°E)", "Nearest IAU name (distance)", "Score, median of five windows", "Lowest of five windows", "Closest reference valley", "Largest valley network (km)", "Median valley depth (m)",
           "Valley spacing (m)", "Median slope (°)", "Mapped valley length (km)", "Mapped class and age (Alemanno et al., 2018)", "Claude Opus 5.6 rating (0-10)", "GPT-6.3-astra rating (0-10)", "In the upper quarter of both ratings", "Score from stereo elevations", "In ground added by the crater-rule change"], r,
          ["Sites are at least 40 km apart. The order within the list carries no meaning (Section 4). Rated sites are the 100 mapped ones. Where two stereo models exist, the mean score is given.",
           "Distances to the nearest IAU name are measured to the centre point given in the gazetteer; a long valley may pass closer.",
           "Ages: Er., early; Mid, middle; E-M, early to middle; Noac., Noachian; Hesp., Hesperian; as written in the source database."])


# ------------------------------------------------------------------------------------------------ S3
def s3():
    ad = {"85+": "85 and above", "80-85": "80-85", "eşik-80": "72.2-80", "60-eşik": "60-72.2", "45-60": "45-60", "<45": "below 45", "liste": "ranked site", "çift": "two-model tile"}
    gr = {"örnek": "random sample", "liste": "ranked site", "çift": "two stereo models"}
    r = [[t["ad"], gr[t["grup"]], ad[t["katman"]], f(t["enlem"], 5), dogu(t["boylam"]), f(t["kaba_puan"]), f(t["harita_km"], 1), t["model"], f(t["puan_mesa"]), f(t["puan_stereo"]), f(t["puan_ham"]), f(t["puan_stereo_k"]), f(t["puan_mesa_k"]),
          f(t["mesa_vadi_agi"], 1), f(t["stereo_vadi_agi"], 1)] for t in oku("stereo_genis.csv")]
    sayfa("Table S3", "Table S3. Tiles scored from both MESA and CTX stereo elevations.",
          ["Tile", "Group", "Survey score stratum", "Latitude (°N)", "Longitude (°E)", "Survey score (72 m)", "Mapped valley length (km)", "Stereo model", "MESA score (36 m)", "Stereo score, smoothed to MESA detail", "Stereo score, not smoothed",
           "Stereo score, smoothed with Eq. 1", "MESA score, smoothed with Eq. 1", "Largest network, MESA (km)", "Largest network, stereo (km)"], r)


# ------------------------------------------------------------------------------------------------ S4
def s4():
    J = js("kiyas.json")
    AD = {"puan": "Similarity score", "eğim": "Median slope", "yükselti farkı": "Local relief", "eğim + yükselti farkı": "Median slope and local relief", "geomorphon": "Geomorphons, Wave-Hedges, 1200 m", "on ölçü, eşit ağırlık": "Ten measures, equal weights",
          "vadi ağı dışındaki dokuz ölçü": "Nine measures, without network length", "yalnız vadi ağı": "Network length only", "geomorphon, Jensen-Shannon": "Geomorphons, Jensen-Shannon distance", "geomorphon, yalnız biçim payları": "Geomorphons, class shares only",
          "geomorphon, 600 m": "Geomorphons, 600 m radius", "geomorphon, 3000 m": "Geomorphons, 3000 m radius"}
    r = []
    for k, t in AD.items():
        a, b, c, d = J["vadi_sinamasi"]["yontem"][k], J["rastgele"]["yontem"][k], J["gorunus"]["rastgele 40"]["yontem"][k], J["dunya"]["yontem"][k]
        bos = k == "puan"
        r.append([t, a["auc"], *a["aralik"], "" if bos else a["puanin_ustunlugu"], *(("", "") if bos else a["fark_aralik98_75"]), b["ust_vadili_yuzde"], "" if bos else b["puanla_ortak_yuzde"], c["sira_bagintisi"], *c["aralik"], d["auc"]])
    sayfa("Table S4", "Table S4. The similarity score against simpler methods and against its own parts.",
          ["Method", "AUC, valley test", "95% interval, low", "95% interval, high", "Score minus method", "98.75% interval, low", "98.75% interval, high", "Tiles with mapped valleys among the 80 most similar of 4000 random tiles (%)", "Of these 80, shared with the score (%)",
           "Rank correlation with model ratings, 40 random tiles", "95% interval, low", "95% interval, high", "AUC, Earth sites"], r,
          ["Valley test: 2000 tiles with at least 4 km of mapped valleys and 2000 nearby tiles without, from longitude strips not used to develop the score. Intervals from 10,000 resamplings of 5° cells.",
           "The Earth comparison favours the score, which was developed with some of these sites."])


# ------------------------------------------------------------------------------------------------ S5
def s5():
    ku = {"oluk": "sinuous rille", "adli": "named rille or valley", "rastgele": "random"}
    r = [[ku[s["kume"]], s["ad"], f(s["enlem"], 4), dogu(s["boylam"]), f(s["puan"]), s["vadi"], f(s["krater_orani"], 3), f(s["egim_p50"]), f(s["vadi_derinlik"], 1), f(s["vadi_agi"], 1)] for s in oku("ay/olcumler.csv") if s["puan"]]
    r.sort(key=lambda k: (k[0], -k[4]))
    sayfa("Table S5", "Table S5. Moon tiles scored with the unchanged Cappadocian definition.",
          ["Group", "Tile", "Latitude (°N)", "Longitude (°E)", "Score, central window", "Closest reference valley", "Share covered by craters", "Median slope (°)", "Median valley depth (m)", "Largest valley network (km)"], r,
          ["Rille tiles are named by the number in the map of Losarcos and Dombard (2026) and the position along the rille. Of 716 tiles, those covered by craters over more than half of their area are left out."])
    return len(r)


# ------------------------------------------------------------------------------------------------ S6
def s6():
    d, r = js("hafif_yumusatma.json"), []
    ad = {"simdiki": "Used in this study (Eq. 1)", "hafif": "Lighter smoothing", "hafif_olcek_sabit": "Lighter smoothing, scales unchanged", "yok": "No smoothing"}
    for k, y in d.items():
        if not isinstance(y, dict) or "esik" not in y:
            continue
        g, st = y["disarida"], y["stereo_payi"]
        r.append([ad.get(k, k), y["esik"], y["kaba_esik"], *[g[a] for a in VADI], y["dunya_yuksek_en_az"], y["dunya_dusuk_en_cok"], y["mars_sinavi_auc"], y["gecen_kare"], y["gecen_yuzde"], y["gecen_haritali"], st["yuzde"], *st["aralik"], y.get("simdikiyle", {}).get("liste_100_esigi_gecen", [100, 100])[1], y.get("simdikiyle", {}).get("liste_100_sira_bagintisi", "")])
    sayfa("Table S6", "Table S6. Effect of how strongly the terrestrial elevations are smoothed.",
          ["Smoothing of terrestrial elevations", "Strong threshold, 36 m", "Strong threshold, 72 m", *[f"{a}, against the other four" for a in VADI], "Lowest similar Earth site", "Highest dissimilar Earth site", "AUC on Mars", "Tiles above the threshold", "% of measurable tiles",
           "Of these, with mapped valleys", "Confirmed by stereo (%)", "95% interval, low", "95% interval, high", "Ranked sites (of 100) above the threshold", "Rank correlation with the order in Table S2"], r,
          ["Lighter smoothing uses the curve of Eq. (1) with L0 = 290 m and p = 1.75, the detail of MESA measured against CTX stereo models. In each row the reference values, scales and thresholds were set again by the same rules, except where noted.",
           "The AUC compares 1000 valley tiles with 1000 nearby valley-free tiles, drawn by the rule of the version 4 test but from the whole survey, so its value differs from the one in Table 2."])


# ------------------------------------------------------------------------------------------------ Text S1
def metin1():
    s = W.create_sheet("Text S1")
    s.column_dimensions["A"].width = 110
    s["A1"] = "Text S1. Instruction given to both vision-language models."
    s["A1"].font = Font(name="Arial", size=11, bold=True)
    for i, x in enumerate((CIKTI.parent / "kod" / "kor_yonerge.txt").read_text(encoding="utf8").strip().split("\n\n")):
        h = s.cell(row=i + 3, column=1, value=x)
        h.font, h.alignment = Font(name="Arial", size=10), Alignment(wrap_text=True, vertical="top")
    print("Text S1", i + 1, "paragraf")


s1(), s2(), s3(), s4()
print("Ay", s5())
s6(), metin1()
HEDEF.parent.mkdir(parents=True, exist_ok=True)
W.properties.creator = "Ahmet Ertuğrul Arık"
W.properties.title = "Supplementary Tables"
W.save(HEDEF)
print(HEDEF)
