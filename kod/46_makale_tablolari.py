"""Makalenin İngilizce ek tabloları: cikti_makale/Supplementary_Tables.xlsx. Yalnız cikti/ dosyalarından okur.

  python -X utf8 kod/46_makale_tablolari.py      (openpyxl gerekir)
"""
import csv
import json
import math
import re
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, Side
from openpyxl.utils import get_column_letter

CIKTI = Path(__file__).resolve().parent.parent / "cikti"
HEDEF = CIKTI.parent / "cikti_makale" / "Supplementary_Tables.xlsx"
HEDEF.parent.mkdir(exist_ok=True)
js = lambda y: json.load(open(CIKTI / y, encoding="utf8"))
oku = lambda y: list(csv.DictReader(open(CIKTI / y, encoding="utf-8-sig")))
dogu = lambda x: round(float(x) % 360, 4)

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
BEK = {"yüksek": "similar", "düşük": "dissimilar", "ek sınama: düşük": "dissimilar", "ara": "intermediate, no expectation"}


def s1():
    d = js("kapadokya_sinavi.json")
    r = [[a, *VADI[a], "reference", "", f(p), ""] for a, p in d["disarida"].items()]
    for b in ("yüksek", "ara", "düşük"):
        r += sorted(([YER[a][0], YER[a][1], YER[a][2], BEK[y["beklenti"]], f(y["merkez"]), f(y["ortanca"]), y["en_yakin"]] for a, y in d["yer"].items() if b in y["beklenti"]), key=lambda k: -k[5])
    sayfa("Table S1", "Table S1. Sites on Earth used to set the thresholds and to test the score.",
          ["Site", "Latitude (°N)", "Longitude (°E)", "Expected", "Score, central window", "Score, median of five windows", "Closest reference valley"], r,
          ["The score of each reference valley is measured against the other four. Strong threshold: 73.10 (lowest reference valley). Moderate threshold: 57.29 (highest dissimilar site).",
           "The two intermediate sites were set aside before they were measured and were not used in the test. Coordinates in this workbook are tile centres, rounded to four decimals at most."])


# ------------------------------------------------------------------------------------------------ S2
def s2():
    T = oku("tarama_ilk100.csv")
    BILGI = {"Single Valley": "single valley", "Valley Network": "valley network", "Long Valley": "long valley"}
    r = []
    for s in T:
        ad = s["ad"]
        r.append([ad, "mapped" if s["haritali"] == "True" else "not mapped", int(s["sira"]), f(s["enlem"], 4), f(s["dogu_boylami"], 4), s["en_yakin_resmi_ad"], f(s["puan"]), f(s["kaydirmada_en_az"]), s["en_yakin_vadi"],
                  f(s["vadi_agi_km"], 1), f(s["derinlik_m"], 0), f(s["aralik_m"], 0), f(s["ortanca_egim"]), f(s["harita_vadi_km"], 1), s["harita_turu_yasi"], f(s["claude_0_10"], 1), f(s["codex_0_10"], 1),
                  {"True": "yes", "False": "no"}.get(s["ikisinde_ust_ceyrek"], ""), f(s["stereo_puani"], 1), {"True": "yes", "False": "no"}[s["yeni_alan"]]])
    sayfa("Table S2", "Table S2. Ranked Mars sites: 100 with mapped valleys (T) and 20 without (N).",
          ["Site", "Group", "Rank", "Latitude (°N)", "Longitude (°E)", "Nearest IAU name (distance)", "Score, median of five windows", "Lowest of five windows", "Closest reference valley", "Largest valley network (km)", "Median valley depth (m)",
           "Valley spacing (m)", "Median slope (°)", "Mapped valley length (km)", "Mapped class and age (Alemanno et al., 2018)", "Claude Opus 5.6 rating (0-10)", "GPT-6.3-astra rating (0-10)", "In the upper quarter of both ratings", "Score from stereo elevations", "In the area added by the crater-rule change"], r,
          ["Sites are at least 40 km apart. Fine differences in the order within the list are not reliable (Section 4.2). Rated sites are the 100 mapped ones. Where two stereo models exist, the mean score is given.",
           "Distances to the nearest IAU name are measured to the centre point given in the gazetteer; a long valley may pass closer.",
           "Mapped classes and ages are written as in the source database. Er. and E., early; Mid and M, middle; L, late; Noac. and No, Noachian; Hesp. and He, Hesperian."])


# ------------------------------------------------------------------------------------------------ S3
def s3():
    ad = {"85+": "85 and above", "80-85": "80-85", "eşik-80": "72.2-80", "60-eşik": "60-72.2", "45-60": "45-60", "<45": "below 45", "liste": "ranked site", "çift": "two-model tile"}
    gr = {"örnek": "random sample", "liste": "ranked site", "çift": "two stereo models"}
    r = [[t["ad"], gr[t["grup"]], ad[t["katman"]], f(t["enlem"], 4), dogu(t["boylam"]), f(t["kaba_puan"]) if float(t["kaba_puan"] or 0) >= 0 else "below 45", f(t["harita_km"], 1), t["model"], f(t["puan_mesa"]), f(t["puan_stereo"]), f(t["puan_ham"]), f(t["puan_stereo_k"]), f(t["puan_mesa_k"]),
          f(t["mesa_vadi_agi"], 1), f(t["stereo_vadi_agi"], 1), t["model2"], f(t["puan_mesa2"]), f(t["puan_stereo2"]), f(t["stereo2_vadi_agi"], 1)] for t in oku("stereo_genis.csv")]
    sayfa("Table S3", "Table S3. Tiles scored from both MESA and CTX stereo elevations.",
          ["Tile", "Group", "Survey score stratum", "Latitude (°N)", "Longitude (°E)", "Survey score (72 m)", "Mapped valley length (km)", "Stereo model", "MESA score (36 m)", "Stereo score, smoothed to MESA detail", "Stereo score, not smoothed",
           "Stereo score, smoothed with Eq. 1", "MESA score, smoothed with Eq. 1", "Largest network, MESA (km)", "Largest network, stereo (km)", "Second stereo model", "MESA score, cells of the second model", "Score from the second stereo model", "Largest network, second stereo model (km)"], r,
          ["Tiles marked below 45 were not measured in full in the survey, because even perfect agreement in the remaining measures would have left them below 45.",
           "Cells without data in the stereo model are masked in both sources, so the MESA score can differ slightly between the two models. A gap of a few per cent can break a network and change a score by several points."])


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
    sira = {(s["kume"], s["ad"]): s for s in oku("ay/siralama.csv") if int(s["sira"]) <= 20}
    kag = {s["ad"]: s for s in oku("ay/kaguya.csv") if s["kaguya1"]}
    al = lambda s, k: sira.get((s["kume"], s["ad"]), {}).get(k, "")
    r = [[ku[s["kume"]], s["ad"], f(s["enlem"], 4), dogu(s["boylam"]), f(s["puan"]), s["vadi"], f(s["krater_orani"], 3), f(s["egim_p50"]), f(s["vadi_derinlik"], 1), f(s["vadi_agi"], 1),
          int(al(s, "sira") or 0) or "", f(al(s, "ortanca"), 1), *(f(kag.get(s["ad"], {}).get(k, ""), 1) for k in ("kaguya1", "kaguya2")), *(kag.get(s["ad"], {}).get(k, "") for k in ("model1", "model2"))] for s in oku("ay/olcumler.csv") if s["puan"]]
    r.sort(key=lambda k: (k[0], -k[4]))
    sayfa("Table S5", "Table S5. Moon tiles scored with the unchanged Cappadocian definition.",
          ["Group", "Tile", "Latitude (°N)", "Longitude (°E)", "Score, central window", "Closest reference valley", "Share covered by craters", "Median slope (°)", "Median valley depth (m)", "Largest valley network (km)", "Rank among the first 20", "Score, median of five windows", "Score from a Kaguya stereo model", "Score from a second Kaguya stereo model", "Kaguya model", "Second Kaguya model"], r,
          ["The first 20 are at least 20 km apart and ranked by the median of five windows. Kaguya models are the version 2.0 terrain models of the U.S. Geological Survey, made from Terrain Camera images and smoothed to the detail of MESA; only six of the 20 sites had a usable one.",
           "Rille tiles are named by the number in the map of Losarcos and Dombard (2026) and the position along the rille. Of 716 tiles, those covered by craters over more than half of their area are left out."])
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


# ------------------------------------------------------------------------------------------------ S7: stereo sınamasının sayımı
def s7():
    E = js("additional_checks.json")["stereo"]
    ad = {"85+": "85 and above", "80-85": "80-85", "eşik-80": "72.2-80", "60-eşik": "60-72.2", "45-60": "45-60", "<45": "below 45"}
    r = [[ad[t["katman"]], t["mars"], t["model_altinda"], t["ornek"], t["haritali"], t["ikisi"], t["yalniz_mesa"], t["yalniz_stereo"], t["hicbiri"]] for t in js("ek_hesaplar.json")["stereo_katman"]]
    sayfa("Table S7", "Table S7. The stereo check by stratum of the survey score: tiles above the strong threshold (73.1) at 36 m in MESA and in stereo.",
          ["Survey score (72 m)", "Tiles on Mars", "Of these, under a usable stereo model", "Tiles in the sample", "Of these, with mapped valleys", "Above in MESA and stereo", "Above in MESA only", "Above in stereo only", "Above in neither"], r,
          ["The first three strata hold the tiles above the survey threshold of 72.2. The main estimate uses these strata only: the sum over strata of (tiles on Mars) x (above in both) / (sample), divided by the same sum for (above in MESA), which gives 59.5%.",
           "With (above in stereo) in the numerator and all sampled tiles in the denominator the share for the survey is 54.0%. Intervals are 95% and drawn from Beta distributions for each stratum.",
           f"Weighted by stratum and by the presence of mapped valleys together, the first share is {E['passing_at_36m']['yuzde']}% (95% interval {E['passing_at_36m']['aralik'][0]}-{E['passing_at_36m']['aralik'][1]}%) and the second {E['passing_at_72m']['yuzde']}% ({E['passing_at_72m']['aralik'][0]}-{E['passing_at_72m']['aralik'][1]}%).",
           "Weighting corrects for the uneven sampling of the strata. It does not correct for other differences between ground with and without stereo models."])


# ------------------------------------------------------------------------------------------------ S8: özgüllük
def s8():
    E = js("additional_checks.json")["specificity"]
    c, r = js("ozgulluk.json"), []
    for k, t in (("kapadokya", "Other places in Cappadocia"), ("dunya", "Dissected places elsewhere on Earth"), ("benzer", "The same, with similar slope, relief and valley depth")):
        y = c[k]
        r.append([t, y["yer"], y["besli"], y["ortak"][2], y["ortak"][0], y["ortak"][4], y.get("p", ""), y["ortak_haritali"][2], y["ortak_haritali"][0], y["ortak_haritali"][4], y["auc"][2], y["auc"][0], y["auc"][4]])
    r.append(["Selection by network length alone", "", "", c["yalniz_ag_ortak"], "", "", "", c["yalniz_ag_ortak_haritali"], "", "", js("kiyas.json")["vadi_sinamasi"]["yontem"]["yalnız vadi ağı"]["auc"], "", ""])
    for k, t in (("same_depth", "Elsewhere on Earth, with the valley depth of the Cappadocian places"), ("same_depth_and_slope", "The same, with similar median slope as well")):
        y = E[k]
        r.append([t, y["places"], y["sets"], y["shared_median"], *y["shared_95"], round(y["share_reaching"] / 100, 3), *[""] * 6])
    ad = {"egim_p50": "Median slope (°)", "egim_p90": "Steep slope (°)", "yerel_fark": "Local relief (m)", "vadi_derinlik": "Valley depth (m)", "vadi_agi": "Network length (km)"}
    r += [[""] * 13, ["Places in the pools", "Latitude (°N)", "Longitude (°E)", *ad.values(), "In the similar group", "", "", "", ""]]
    r += [["Cappadocia" if t["havuz"] == "kapadokya" else "elsewhere", f(t["enlem"], 4), dogu(t["boylam"]), *(f(t[k], 1) for k in ad), {"True": "yes", "False": "no"}.get(t["benzer"], ""), "", "", "", ""] for t in oku("ozgulluk_havuz.csv")]
    sayfa("Table S8", "Table S8. Is the score specific to Cappadocia? Five other places in the role of the five reference valleys.",
          ["Source of the five places", "Places", "Sets of five", "Tiles shared with the original list of 28,010, median (%)", "2.5th percentile", "97.5th percentile", "Share of sets reaching the median of the Cappadocian sets", "Mapped tiles shared (first 9742 of 48,507), median (%)", "2.5th percentile", "97.5th percentile", "AUC, valley test, median", "2.5th percentile", "97.5th percentile"], r,
          ["Rule set before the result: the score is specific if the share in the seventh column is at most 0.05 for places elsewhere on Earth, weakly specific up to 0.25, and not specific above it.",
           "Similar group: median slope, steep slope, local relief and valley depth between the lowest reference value divided by 1.25 and the highest multiplied by 1.25.",
           "Tiles that the survey had not measured in full could enter the lists of some sets with steep terrain. If all of them did, the share in the seventh column would be 0.27 for places elsewhere on Earth and 0.72 for the similar group.",
           f"The two rows on valley depth were added after the result was known: depth, and then depth and median slope, between the lowest Cappadocian value divided by 1.1 and the highest multiplied by 1.1. When each Cappadocian place was left out in turn, {E['leave_one_out_share'][0]:.0f}-{E['leave_one_out_share'][1]:.0f}% of the sets from elsewhere reached the median of the remaining Cappadocian sets.",
           f"The Cappadocian sets found again {E['found_again_near_goreme']:.0f}% (median) of the original tiles whose closest reference was Göreme and {E['found_again_near_other_four']:.0f}% of the others."])


# ------------------------------------------------------------------------------------------------ S9: ayrıntı eşitlemesi
HIRISE = []          # 1_ayrinti_duzeyi.py'deki seçim; dosyası olmayan iki ürün (Hale 4, Juventae 2) çizelgede yer almaz
_var = {k.split(" genlik")[0] for k in oku("ayrinti_duzeyi.csv")[0] if "genlik" in k}
_aday = json.load(open(CIKTI.parent / "veri" / "hirise_ayrinti_adaylari.json", encoding="utf8"))
for _a, _b, _i in re.findall(r'"([^"]+)": \("([^"]+)", "(DTEE[CD]_\d+)"\)', (CIKTI.parent / "kod" / "1_ayrinti_duzeyi.py").read_text(encoding="utf8")):
    if _a in _var:
        _t = next(t for t in _aday[_b] if t[0].startswith(_i))
        HIRISE.append(f"{_t[0]} ({(_t[1][1] + _t[1][3]) / 2:.2f}, {((_t[1][0] + _t[1][2]) / 2) % 360:.2f})")
assert len(HIRISE) == 13


def s9():
    r = [[t["dalga_m"], t["ceyrek"][1], t["ceyrek"][0], t["ceyrek"][2], *t["en_az_en_cok"], t["egri"][0]] for t in js("ek_hesaplar.json")["genlik"]]
    sayfa("Table S9", "Table S9. Amplitude of relief in MESA relative to HiRISE stereo models at 13 places, and the fitted curve (Eq. 1).",
          ["Wavelength (m)", "Median ratio", "25th percentile", "75th percentile", "Lowest", "Highest", "Eq. (1)"], r,
          ["HiRISE stereo models, with the centre of the 4 km square compared (°N, °E): " + "; ".join(HIRISE) + ".",
           "The ratio is the square root of the ratio of spectral power in bands of wavelength. The curve was fitted to the medians by least squares. The same procedure with CTX stereo models gave L0 = 290 m and p = 1.75."])


# ------------------------------------------------------------------------------------------------ S10: işlenmiş örnek
TERS = {"egim_p50": math.exp, "egim_p90": math.exp, "yerel_fark": math.expm1, "vadi_derinlik": lambda v: math.exp(v) - 2, "vadi_aralik": math.exp, "vadi_yogunluk": lambda v: v * v, "plato_orani": float, "duzluk_konumu": float, "yardang": float, "vadi_agi": math.expm1}


def s10():
    c = js("ornek_T093.json")
    ad = dict(zip(c["olcut"], ["Median slope (°)", "Steep slope (°)", "Local relief (m)", "Valley depth (m)", "Valley spacing (m)", "Valley density (km/km²)", "Plateau share", "Position of flat ground", "Alignment index", "Network length (km)"]))
    r = [[ad[k], round(c["ham"][k], 3), round(x, 3), round(b, 3), round(s, 3), round(g, 3), w, round(w * g * g, 4)] for k, x, b, s, g, w in zip(c["olcut"], c["x"], c["basvuru"], c["olcek"], c["d"], [round(a, 3) for a in c["agirlik"]])]
    r.append(["Sum of the last column", "", "", "", "", "", "", round(sum(a * g * g for a, g in zip(c["agirlik"], c["d"])), 4)])
    P = js("puan_parametreleri_k.json")
    r += [[""] * 8, ["Reference values, transformed", *P["vadiler"], "", ""]]
    r += [[ad[k], *(round(P["vadiler"][v][i], 3) for v in P["vadiler"]), "", ""] for i, k in enumerate(P["olcut"])]
    r += [[""] * 8, ["Reference values, in the units of Table 1", *P["vadiler"], "", ""]]
    r += [[ad[k], *(round(TERS[k](P["vadiler"][v][i]), 2) for v in P["vadiler"]), "", ""] for i, k in enumerate(P["olcut"])]
    sayfa("Table S10", "Table S10. Worked example, the central window of site T093 against Ihlara, and the values of the five reference valleys.",
          ["Measure", "Value", "Transformed", "Reference, transformed", "Scale", "Difference d", "Weight w", "w d²"], r,
          [f"Score = 100 exp(-sqrt(sum)) = {c['puan']:.1f}. Scores against the other references: " + ", ".join(f"{k} {v:.1f}" for k, v in c["vadiler"].items() if k != "Ihlara") + ". The network of T093 is longer than that of Ihlara, so its difference is set to zero.",
           "The median of the five windows is the score in Table 3.",
           "Reference values are medians of five windows, taken measure by measure on the transformed scale."])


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
s6(), s7(), s8(), s9(), s10(), metin1()
HEDEF.parent.mkdir(parents=True, exist_ok=True)
W.properties.creator = "Ahmet Ertuğrul Arık"
W.properties.title = "Supplementary Tables"
W.save(HEDEF)
print(HEDEF)
