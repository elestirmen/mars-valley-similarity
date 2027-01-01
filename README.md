# A search of Mars for valleys resembling those of Cappadocia

Code, rules, samples, ratings and results for the study "How far can a terrain similarity score be trusted? A search of Mars for valleys resembling those of Cappadocia, Türkiye" by Ahmet Ertuğrul Arık (Cappadocia University, [ORCID 0000-0002-7952-4311](https://orcid.org/0000-0002-7952-4311)). The manuscript has not been published yet.

A score built from ten terrain measures compares tiles 8.4 km wide with five valleys in Cappadocia (Göreme, Damsa, Karlık, Soğanlı, Ihlara). It was applied to 1,802,500 tiles between 60°S and 60°N on Mars, tested against mapped valleys, stereo elevations and simpler methods, compared with the ratings of two vision-language models, repeated with other places on Earth as references, and applied to the Moon.

Version 1.1 adds the test with other reference places (`ozgulluk_tanimi.md`, `kod/50_ozgulluk.py`), some additional numbers, Supplementary Tables S7-S10 and Figure S1. Nothing in version 1.0 has changed except the scripts for the figures and supplementary tables.

Version 1.2 adds further checks of the stored results (`kod/54_additional_checks.py`) and renews the scripts for Figure 2 and the supplementary tables. The scores, samples and results of the earlier versions are unchanged.

File names, code comments and the original rules are in Turkish. The tables below give their meaning, and [RULES_EN.md](RULES_EN.md) summarises the rules in English.

## Scores of all tiles

`tables_en/all_tiles.csv.gz` has one row per tile, 1,802,500 in all.

| Column | Meaning |
|---|---|
| `lat`, `lon_east` | Tile centre in degrees on a sphere of radius 3396.19 km; east longitude, 0-360 |
| `status` | `not_measured`: too much missing data or crater ground (313,565 tiles); `below_45`: the score cannot reach 45, not measured further (455,316); `scored` (1,033,619) |
| `score_72m` | Score from the 72 m overview of MESA, 0-100 |
| `closest_valley` | Reference valley that gives this score |
| `above_threshold` | 1 if the score is at or above the strong threshold for the survey, 72.2 (28,010 tiles) |
| `mapped_valley_km` | Length of valleys in the tile on the map of Alemanno and Orofino (2017); a valley tile has at least 4 km |
| `void_fraction`, `crater_fraction` | Share of the tile without original data; share excluded because of craters |
| `slope_p50_deg`, `slope_p90_deg` | Median and 90th percentile of slope |
| `relief_500m_m` | Highest minus lowest point within 500 m, median |
| `valley_depth_m`, `valley_spacing_m`, `valley_density_per_km` | Depth, spacing and density of channels |
| `flat_upland_fraction`, `flat_position` | Plateau share; position of flat ground, from −1 (low) to +1 (high) |
| `yardang_index` | Alignment index, 0-1 |
| `valley_network_km` | Length of the largest connected valley network |

`veri/tarama_kareleri.npz` holds the same tiles in the form the scripts read (`S` with column names in `alan`, `puan` score, `vadi` index of the closest valley, `harita_km` mapped valley length). The score is `puan`; the column named `puan` inside `S` is an intermediate value.

## Results

All files are in `cikti`.

| Part of the study | Files | Rules | Hashes |
|---|---|---|---|
| Detail of MESA against HiRISE | `ayrinti_duzeyi.csv`, `mesa_aktarim.json` | `puan_tanimi.md` | |
| Parameters of the score | `puan_parametreleri.json` (version 3), `puan_parametreleri_k.json` (version 4) | `puan_tanimi.md`, `tarama_tanimi.md` | |
| Test of version 3 | `sinav_v3.json`, `sinav_v3_puanlar.csv`, `mars_v3.csv` (610 places), `dunya_v3.csv`, `kor_sonuc.json` | `puan_tanimi.md` | `dondurma_v3.json` |
| Test of version 4 and thresholds | `kapadokya_sinavi.json` | `tarama_tanimi.md` | `dondurma_tarama.json` |
| Survey of Mars | `tarama_ozeti.json`, `kaba_yeterlik.*` (72 m against 36 m) | `tarama_tanimi.md` | `dondurma_tarama.json` |
| Ranked sites | `tarama_ilk100.csv` (T001-T100, N001-N020 with all checks), `tarama_siralama.csv`, `tarama_adaylari.csv` (1800 tiles scored at 36 m), `bicim.csv` (valley form) | `tarama_tanimi.md` | `dondurma_tarama.json` |
| Visibility of valleys, blind | `tarama_kor_sirasi.json` (key), `tarama_kor_yanit.json` (answers), `tarama_kor_sonuc.json` | `tarama_tanimi.md` | |
| Visual similarity, two models | `kor_benzerlik_sirasi.json` (tiles and order), `kor_benzerlik_yanit/` (answers with reasons), `kor_benzerlik.csv`, `kor_benzerlik.json`; instruction in `kod/kor_yonerge.txt` | `tarama_tanimi.md` | `dondurma_tarama.json` |
| Stereo check | `stereo_genis_ornek.json` (sample), `stereo_genis.csv`, `stereo_genis.json`; `stereo_genis_ek.json` (added after the results were seen) | `stereo_tanimi.md` | `dondurma_stereo.json` |
| Stereo scores of ranked sites | `tarama_stereo.csv` (first version, with an error at the model edges), `tarama_stereo_duzeltilmis.csv` (corrected) | `stereo_tanimi.md` | |
| Simpler methods | `kiyas.json`, `kiyas_kareler.csv` | `kiyas_tanimi.md` | `dondurma_kiyas.json` |
| Less smoothing of the terrestrial data | `hafif_yumusatma.json` (added after the results were seen) | | |
| Other reference places: is the score specific to Cappadocia? | `ozgulluk.json`, `ozgulluk_besliler.csv` (every set of five), `ozgulluk_havuz.csv` (the places); places as measured in `veri/ozgulluk/havuz.json`; `ozgulluk_ilk.json` (first output, before one line of a check was corrected) | `ozgulluk_tanimi.md` | `dondurma_ozgulluk.json` |
| Additional numbers | `ek_hesaplar.json` (counts of the stereo check by stratum, interval of the lunar contrast, agreement of the two models within groups, and others; added after the results were seen), `ornek_T093.json` (worked example) | | |
| Additional checks | `additional_checks.json` (reference places with the same valley depth or with one place left out, stereo check weighted by the presence of mapped valleys, lunar rilles by slope, network length without a cap, ratings of each model, share north of 20°N; added after the results were seen) | | |
| Moon | `ay/ozet.json`, `ay/olcumler.csv`, `ay/siralama.csv`, `ay/kaguya.csv`, `ay/kor.*` | `ay_tanimi.md` | `dondurma_ay.json` |

In `kor_benzerlik*`, `claude` is Claude Opus 5.6 (Anthropic) and `codex` is GPT-6.3-astra (OpenAI), run through Codex. `arsiv/v1` and `arsiv/v2` hold the rules, code and results of the first two versions of the score.

The hash files record SHA-256 values with line endings converted to LF. Under `degisiklik` they list later changes with time and reason; of the superseded texts only the hashes are given. The last of these changes was made for publication, after all tests: remarks about the working process were removed from `puan_tanimi.md`, `tarama_tanimi.md` and the reasons listed in `dondurma_tarama.json`. No rule, number or date was changed, and the hashes of the texts used in the tests are kept there.

## Code

| Files in `kod` | Purpose |
|---|---|
| `veri.py`, `olcum.py`, `puan.py`, `puan_k.py`, `kosum.py` | Reading elevations, terrain measures, score (version 3 and version 4), cached measurement |
| `kraterler.py`, `maske4.py`, `vadi_haritasi.py` | Craters, crater mask, map of valleys |
| `alanlar*.py`, `ay_alanlar.py` | Lists of sites |
| `1_`, `30_` | Level of detail of the Mars and Moon data |
| `0_`, `2_`, `11_`, `12_`, `13_`, `15_`-`17_` | Development and tests of versions 2 and 3 |
| `tarama.py`, `tarama_veri.py`, `18_`-`22_` | Survey, choice of sites, map, test of version 4 |
| `23_`-`28_` | Valley form, blind ratings, checks, table of sites |
| `31_`, `32_`, `ay.py` | Moon |
| `35_`, `36_`, `38_`, `39_` | Stereo check |
| `40_`, `42_` | Simpler methods; less smoothing |
| `50_` | Test with other reference places |
| `51_`, `53_`, `54_` | Additional numbers; worked example; additional checks |
| `45_`, `46_`, `52_` | Figures, supplementary tables and Figure S1 of the article |

## Reproducing the results

```
pip install -r requirements.txt
cd veri
python -m zipfile -e olcum_onbellegi.zip .
cd ..
python -X utf8 kod/24_kor_benzerlik.py --sonuc cikti/kor_benzerlik_yanit
python -X utf8 kod/25_tarama_denetimi.py --sonuc cikti/tarama_kor_yanit.json
python -X utf8 kod/35_stereo_genis.py --olc
python -X utf8 kod/35_stereo_genis.py --ozet
python -X utf8 kod/40_kiyas.py --sonuc
python -X utf8 kod/50_ozgulluk.py --sonuc
python -X utf8 kod/51_ek_hesaplar.py
python -X utf8 kod/54_additional_checks.py
python -X utf8 kod/46_makale_tablolari.py
python -X utf8 kod/45_makale_sekilleri.py 2 3 5 7
```

These commands run on the files in this repository, without network access. `olcum_onbellegi.zip` holds the terrain measures of the test tiles, so no elevations are needed. The first eight commands rewrite the stored results with identical values; the last two write the supplementary tables and Figures 2, 3, 5 and 7 to `cikti_makale`. The analyses were run with Python 3.12 on Windows.

`kod/12_sinav_v3.py` (test of version 3) also needs two public files: [tileList.txt](https://copernicus-dem-30m.s3.amazonaws.com/tileList.txt) in `veri`, and the shapefile from https://doi.org/10.5281/zenodo.1051038 in `veri/alemanno2018`, renamed to `vadiler.shp`, `.shx`, `.dbf` and `.prj`. `kod/11_gelistirme_v3.py` needs the same files and overwrites `cikti/puan_parametreleri.json` with trial weights; restore that file afterwards.

The other scripts read elevations from public servers. The survey itself (`tarama_veri.py`, `tarama.py`, `20_ince.py`) downloads 61 GB and takes several hours. The place names (`28_`) need `MARS_nomenclature_center_pts` from the Gazetteer of Planetary Nomenclature in `veri/iau`. The Moon scripts need `Lines.zip` from https://doi.org/10.5281/zenodo.20516852 in `veri/ay/rille`, the lunar nomenclature file `moon.zip` in `veri/ay/ad`, and the crater database of Robbins (2019) in `veri/ay/krater`. The catalogue of stereo models changes with time; the sample was drawn from its state on 25 December 2026.

## Words used in names and columns

*ad* name, *aday* candidate, *aralık* spacing, *ay* Moon, *benzer* / *benzemez* similar / dissimilar, *boylam* longitude, *dallanma* branching, *derinlik* depth, *dondurma* record of hashes, *dünya* Earth, *eğim* slope, *enlem* latitude, *eşik* threshold, *geçen* above the threshold, *göz* reader, *güçlü* strong, *haritalı* with mapped valleys, *havuz* pool, *beşli* set of five, *kaba* coarse (72 m), *kare* tile, *katman* stratum, *kaydırma* shifted windows, *kıyas* comparison, *kör* blind, *krater* crater, *küme* group, *oluk* rille, *ortanca* median, *örnek* sample, *özet* summary, *pencere* window, *plato* plateau, *puan* score, *sınav* test, *sıra* rank, *tanım* definition, *tarama* survey, *vadi* valley, *vadi ağı* valley network, *vadili* / *vadisiz* with / without mapped valleys, *yanıt* answer, *yer* site, *yoğunluk* density.

## Limits

A high score means that the measured terrain resembles one of the five valleys. The score is not specific to Cappadocia: other dissected places on Earth, used as references, select much the same tiles. It does not show how a valley formed, and fine differences in the order of the 100 sites are not reliable. No geomorphologist has examined the sites. The person who designed the score also set the rules of the tests. The elevations used for the survey are estimates of a neural network; stereo elevations confirmed 54-60% of the tiles above the threshold. A single site should be checked against a stereo model before use.

## Licence

Code: MIT ([LICENSE](LICENSE)). Data, rules and results: CC BY-SA 4.0 ([LICENSE-DATA.md](LICENSE-DATA.md), which also lists the third-party sources).
