"""Additional checks of the stored results, made after the results of all tests were known. Nothing is measured again.

  .venv/Scripts/python.exe kod/54_additional_checks.py      -> cikti/additional_checks.json (about one minute)

1  specificity: one Cappadocian place left out at a time; places elsewhere with the same valley depth (and slope) as the Cappadocian pool
2  stereo: weighting by score stratum and by presence of mapped valleys; tiles that pass in only one of the two surfaces
3  Moon: rille tiles by median slope, and with equal weight for every rille; Mars comparison with the 2000 tiles of the valley test
4  valley test: network length without the cap at the reference value
5  ratings: each model alone over the 40 random tiles
6  survey: share of passing tiles north of 20 degrees N
"""
import csv
import importlib
import itertools
import json
import math
import re

import numpy as np

from veri import CIKTI, VERI

specificity = importlib.import_module("50_ozgulluk")
comparison = importlib.import_module("40_kiyas")
stereo = importlib.import_module("35_stereo_genis")
scoring, final_score = specificity.P, specificity.Q
MEASURES, STRONG, STRONG_72M, LIST_SIZE = specificity.OL, stereo.GUCLU, 72.1580434807532, specificity.N_LISTE
SEED, MATCH_FACTOR = 91, 1.1
read_csv = lambda name: list(csv.DictReader(open(CIKTI / name, encoding="utf-8-sig")))
rounded = lambda x, n=1: [round(float(v), n) for v in np.atleast_1d(x)]
result, rng = {}, np.random.default_rng(SEED)
parameters = json.loads(final_score.PARAM.read_text(encoding="utf8"))
references = np.array(list(parameters["vadiler"].values()))
survey = np.load(VERI / "tarama_kareleri.npz")
columns, tiles, mapped_km = list(survey["alan"]), survey["S"], survey["harita_km"]
passing = survey["puan"].astype(float) >= STRONG_72M


def transform(values, order):
    with np.errstate(all="ignore"):
        return np.stack([scoring.DONUSUM[scoring.AGIRLIK[k][1]](values[:, order.index(k)].astype(np.float64)) for k in MEASURES], 1)


# 1. Specificity -----------------------------------------------------------------------------------------------------------
sets = read_csv("ozgulluk_besliler.csv")
members = lambda s: {int(s[f"yer{i}"]) for i in range(1, 6)}
local = [(members(s), float(s["ortak_yuzde"])) for s in sets if s["havuz"] == "kapadokya"]
elsewhere = np.array([float(s["ortak_yuzde"]) for s in sets if s["havuz"] == "dunya"])
left_out = []
for place in range(10):
    median = np.median([v for m, v in local if place not in m])
    left_out.append((median, 100 * (elsewhere >= median).mean()))
left_out = np.array(left_out)
pool = json.load(open(VERI / "ozgulluk" / "havuz.json", encoding="utf8"))
value = lambda name, k: np.array([p["olcu"][k] for p in pool[name]])
full = np.flatnonzero(tiles[:, 2] == 2)
measured = transform(tiles[full], columns)
to_references = specificity.uzakliklar(measured, references, parameters)
first = lambda distance: np.argpartition(distance, LIST_SIZE)[:LIST_SIZE]
original = np.zeros(len(full), bool)
original[first(to_references.min(1))] = True
near_goreme = to_references.argmin(1) == list(parameters["vadiler"]).index("Göreme")


def overlaps(name, places, limit):
    distance = specificity.uzakliklar(measured, np.array([pool[name][i]["x"] for i in places]), parameters)
    n = len(places)
    if math.comb(n, 5) <= limit:
        chosen = list(itertools.combinations(range(n), 5))
    else:
        chosen = set()
        while len(chosen) < limit:
            chosen.add(tuple(sorted(rng.choice(n, 5, replace=False).tolist())))
    out = []
    for five in sorted(chosen):
        i = first(distance[:, list(five)].min(1))
        hit = original[i]
        out.append((100 * hit.mean(), 100 * (hit & near_goreme[i]).sum() / (original & near_goreme).sum(), 100 * (hit & ~near_goreme[i]).sum() / (original & ~near_goreme).sum()))
    return np.array(out)


cappadocia = overlaps("kapadokya", range(10), 300)
reached = np.median(cappadocia[:, 0])
similar = {}
for label, keys in (("same_depth", ["vadi_derinlik"]), ("same_depth_and_slope", ["vadi_derinlik", "egim_p50"])):
    keep = np.ones(len(pool["dunya"]), bool)
    for k in keys:
        keep &= (value("dunya", k) >= value("kapadokya", k).min() / MATCH_FACTOR) & (value("dunya", k) <= value("kapadokya", k).max() * MATCH_FACTOR)
    o = overlaps("dunya", np.flatnonzero(keep), 300)
    similar[label] = dict(places=int(keep.sum()), sets=len(o), shared_median=rounded(np.median(o[:, 0]))[0], shared_95=rounded(np.percentile(o[:, 0], [2.5, 97.5])), share_reaching=rounded(100 * (o[:, 0] >= reached).mean())[0])
result["specificity"] = dict(leave_one_out_median=rounded([left_out[:, 0].min(), left_out[:, 0].max()]), leave_one_out_share=rounded([left_out[:, 1].min(), left_out[:, 1].max()]), cappadocian_pool_depth_m=rounded([value("kapadokya", "vadi_derinlik").min(), value("kapadokya", "vadi_derinlik").max()]),
                             found_again_near_goreme=rounded(np.median(cappadocia[:, 1]))[0], found_again_near_other_four=rounded(np.median(cappadocia[:, 2]))[0], **similar)

# 2. Stereo ----------------------------------------------------------------------------------------------------------------
rows = [t for t in read_csv("stereo_genis.csv") if t["grup"] == "örnek"]
column = lambda name: np.array([float(t[name]) for t in rows])
stratum, with_map = np.array([t["katman"] for t in rows]), column("harita_km") >= 4
in_mesa, in_stereo = column("puan_mesa") >= STRONG, column("puan_stereo") >= STRONG
upper = np.isin(stratum, ["85+", "80-85", "eşik-80"])
cell = np.array([f"{s} {m}" for s, m in zip(stratum, with_map)])
score = survey["puan"].astype(float)
bounds = {"85+": score >= 85, "80-85": (score >= 80) & (score < 85), "eşik-80": passing & (score < 80)}
tiles_in = {f"{s} {m}": int((b & ((mapped_km >= 4) == m)).sum()) for s, b in bounds.items() for m in (True, False)}
check = stereo.agirlikli_pay
only_mesa, only_stereo = upper & in_mesa & ~in_stereo, upper & ~in_mesa & in_stereo
in_strata = {s["katman"]: s for s in json.load(open(CIKTI / "ek_hesaplar.json", encoding="utf8"))["stereo_katman"]}
on_mars = lambda key: round(sum(s["mars"] * s[key] / s["ornek"] for s in in_strata.values()))
net = lambda who, name: rounded(np.median(column(name)[who]))[0]
result["stereo"] = dict(passing_at_72m=check(in_stereo[upper], cell[upper], tiles_in, rng), passing_at_36m=check((in_stereo & in_mesa)[upper], cell[upper], tiles_in, rng, in_mesa[upper]),
                        mapped_share_sample=rounded(100 * sum((in_strata[s]["mars"] * in_strata[s]["haritali"] / in_strata[s]["ornek"]) for s in bounds) / passing.sum())[0],
                        mapped_share_survey=rounded(100 * (passing & (mapped_km >= 4)).sum() / passing.sum())[0],
                        only_mesa=dict(tiles=int(only_mesa.sum()), network_mesa=net(only_mesa, "mesa_vadi_agi"), network_stereo=net(only_mesa, "stereo_vadi_agi"), on_mars=on_mars("yalniz_mesa")),
                        only_stereo=dict(tiles=int(only_stereo.sum()), network_mesa=net(only_stereo, "mesa_vadi_agi"), network_stereo=net(only_stereo, "stereo_vadi_agi"), on_mars=on_mars("yalniz_stereo")))

# 3. Moon ------------------------------------------------------------------------------------------------------------------
rille = [t for t in read_csv("ay/olcumler.csv") if t["kume"] == "oluk" and t["puan"]]
slope, above = np.array([float(t["egim_p50"]) for t in rille]), np.array([float(t["puan"]) >= STRONG for t in rille])
name = np.array([re.sub(r" #\d+$", "", t["ad"]) for t in rille])
groups = [(0, 1), (1, 2), (2, 4), (4, 90)]
longest = sorted(set(name), key=lambda n: -(name == n).sum())[:2]
valley_tiles = transform(comparison.topla("vadili", 2000), comparison.OL)
valley_score = 100 * np.exp(-np.sqrt(specificity.uzakliklar(valley_tiles, references, parameters).min(1)))
result["moon"] = dict(rilles=len(set(name)), rilles_with_a_passing_tile=len(set(name[above])), two_longest=dict(rilles=longest, tiles=int(np.isin(name, longest).sum()), passing=int((np.isin(name, longest) & above).sum())), equal_weight_per_rille=rounded(100 * np.mean([above[name == n].mean() for n in sorted(set(name))]))[0],
                      by_median_slope=[dict(slope=g, tiles=int(((slope >= g[0]) & (slope < g[1])).sum()), passing=int((above & (slope >= g[0]) & (slope < g[1])).sum())) for g in groups],
                      network_km_of_passing=rounded(np.median([float(t["vadi_agi"]) for t, a in zip(rille, above) if a]))[0], mars_2000_valley_tiles_passing=rounded(100 * np.nanmean(valley_score >= STRONG_72M))[0])

# 4. Valley test with the uncapped length ------------------------------------------------------------------------------------
length = lambda group, n: comparison.topla(group, n)[:, comparison.OL.index("vadi_agi")]
random_length, random_map = length("rastgele", 4000), np.load(comparison.KLASOR / "orneklem.npz")["rastgele_yer"][:, 2] >= 4
top = np.argsort(-np.nan_to_num(random_length, nan=-1))[:80]
result["uncapped_network_length"] = dict(auc=round(float(comparison.auc(length("vadili", 2000), length("vadisiz", 2000))), 3), mapped_among_first_80=rounded(100 * random_map[top].mean())[0])

# 5. Ratings, each model alone ---------------------------------------------------------------------------------------------
rated = [t for t in read_csv("kor_benzerlik.csv") if t["grup"] in ("haritali", "haritasiz")]
similarity = {t["ad"]: float(t["puan"]) for t in read_csv("kiyas_kareler.csv")}
x = np.array([similarity[t["ad"]] for t in rated])
result["ratings_40_random"] = {}
for model in ("claude", "codex"):
    y = np.array([float(t[model]) for t in rated])
    draws = [comparison.spearman(x[i], y[i]) for i in rng.integers(0, len(x), (4000, len(x)))]
    result["ratings_40_random"][model] = dict(tiles=len(x), rho=rounded(comparison.spearman(x, y), 2)[0], interval=rounded(np.percentile(draws, [2.5, 97.5]), 2))

# 6. North -----------------------------------------------------------------------------------------------------------------
north = tiles[:, 0] > 20
result["north_of_20N"] = dict(passing_percent=rounded(100 * (passing & north).sum() / passing.sum())[0], passing_with_map_percent=rounded(100 * (passing & north & (mapped_km >= 4)).sum() / (passing & (mapped_km >= 4)).sum())[0])

json.dump(result, open(CIKTI / "additional_checks.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
print(json.dumps(result, ensure_ascii=False, indent=1))
