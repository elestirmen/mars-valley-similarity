# Rules written before the tests (English summary)

The original rules are in Turkish: `puan_tanimi.md` (score), `tarama_tanimi.md` (survey), `stereo_tanimi.md` (stereo check), `kiyas_tanimi.md` (comparison with simpler methods), `ozgulluk_tanimi.md` (other reference places) and `ay_tanimi.md` (Moon). This file summarises them. Where the two differ, the Turkish files apply. No external preregistration service was used; the evidence that the rules came first is the time and the SHA-256 hashes in `cikti/dondurma_*.json`. The wording of the first two files was edited after the tests, as described in `README.md`.

## Score (`puan_tanimi.md`)

**Version 1, 23 December 2026, before any Mars tile was scored.** Nine measures in tiles of 12 km, reference Göreme. The score is 100 exp(−D), where D is the root of the weighted sum of squared differences from the reference, each divided by the spread of that measure over 100 random windows on land and limited to ±3. Test on Earth: Ihlara and Soğanlı must both score higher than the Konya Plain, the Grand Canyon and the flank of Mount Erciyes, and be closer to Göreme than at least 80% of random land. Tiles on Mars are not used if more than 10% of the core lacks original data or more than half is covered by excluded crater ground. The version failed: Soğanlı reached 72%.

**Version 2, 23 December 2026, still before any Mars tile was scored.** The alignment penalty applies only to ground that is parallel and unbranched; the position of flat ground was added; the tile became 8.4 km and the reference moved to the core of Göreme National Park. The change of tile size had not been planned. New test, all three required: (1) Damsa, Koramaz and Owens River Gorge score higher than the Harran Plain, Aladağlar, the flank of Mount Hasan and the Borkou yardangs; (2) all three are closer to Göreme than at least 80% of 100 new random windows; (3) AUC of at least 0.70 against labels given to those windows from shaded relief before scoring. The labels were given by a vision-language model (Claude) that also assisted in designing the score, so they are not independent.

**Version 3, 24 December 2026, after the first Mars scores, before the new test sites were measured.** The highest-scoring places on Mars did not look like valleys, so one measure was added: the length of the largest connected valley network, with a weight of 0.40. The other nine weights were multiplied by 0.60. Valley tiles are defined by the map of Alemanno et al. (2018): at least 4 km of mapped valley in the tile. Even longitude strips of 30° were used for development, odd strips for the test. All four conditions required: (1) Norchia, the Phrygian Valley and Gülşehir score higher than Qaidam, Rub' al Khali, Kaçkar and Süphan; (2) all three are closer than at least 80% of random land; (3) AUC of at least 0.75 for valley tiles against nearby valley-free tiles in the odd strips; (4) at least 15 of the first 20 test tiles are valley tiles. Two valley-free tiles on the 180° meridian could not be read and were removed before the test; the Turkish file mentions only one of them (the other is at 42.67°S, 179.77°E).

## Survey (`tarama_tanimi.md`)

Written on 24 December 2026, before any score at 72 m was seen.

- **Tiles.** 60°S to 60°N, tiles of 8.4 km in blocks of 10 × 10.
- **Coarse survey.** The same code runs on the 72 m overview of MESA. A tile is not measured further once its highest attainable score is below 45. Conditions, checked at the 610 pilot places before the start: rank correlation between 72 m and 36 m scores of at least 0.95; at least 18 of the first 20 pilot places among the first 40 at 72 m; at least 90% of the places above the threshold scoring 45 or more at 72 m.
- **Fine measurement.** The first 1500 valley tiles and the first 300 tiles without mapped valleys are scored again at 36 m.
- **Ranking.** The first 100 valley tiles at least 40 km apart, ordered by the median of five windows (one central, four shifted by 1.5 km). Tiles without mapped valleys are listed separately.
- **Check.** The first 20 sites, 10 random valley tiles, 10 random tiles without mapped valleys and four tuff valleys on Earth are shown without names or scores to a separate reader. Stereo models are sought for the first 10 sites.
- **Prevalence.** The coarse threshold is the value that passes the same number of pilot places as the 36 m threshold.

**Change 1 (24 December, before any candidate list or single tile score was seen).** Version 4 of the score: five reference valleys (Göreme, Damsa, Karlık, Soğanlı, Ihlara), chosen by how well known they are and before measurement; a tile is scored against the closest one. Test, all three required, otherwise version 3 is used: (a) six similar sites on Earth score higher than all dissimilar ones; (b) AUC of at least 0.75 for 1000 valley tiles against 1000 nearby valley-free tiles in the odd strips; (c) at least 75 of the first 100 of these 2000 are valley tiles. The strong threshold is the lowest score of a reference valley against the other four; the moderate threshold is the highest score of the dissimilar sites. Three further examinations were added that cannot change the ranking: valley form, blind visual similarity, and images with literature.

**Change 2 (24 December, before any candidate list was seen).** The two readers of the visual similarity test are Claude and Codex (OpenAI). Both receive the same images and the same instruction (`kod/kor_yonerge.txt`), without place, planet or purpose. The 145 tiles are the 100 ranked sites, 20 random valley tiles, 20 random tiles without mapped valleys, three similar and two dissimilar sites on Earth. A reader whose mean for the similar sites is not above its mean for the dissimilar sites is reported as unreliable.

**Change 3 (24 December, before any candidate list or single tile score was seen).** The excluded wall of craters wider than 200 km is limited to 40 km inside and 15 km outside the rim, because the original rule removed 57,043 tiles that are not crater wall. Condition: AUC of at least 0.75 in the ground added; otherwise it is listed separately.

## Stereo check (`stereo_tanimi.md`)

Written on 25 December 2026, before any stereo score of the sample was seen. The method was developed at 11 places whose stereo scores were already known; they are not in the sample.

- **Sample.** Tiles inside a CTX stereo model of the U.S. Geological Survey, in six strata of the 72 m score, drawn at random from the highest stratum down. Tiles under models that use an image known from the training of MESA are avoided. One tile per model, at least 30 km apart. A replacement enters only for listed technical reasons, never because of a score. A further 80 tiles with two stereo models without a common image are measured separately.
- **Measurement.** Both surfaces are measured with the same code and masks. Version A smooths the stereo surface to the detail of MESA: 1 / (1 + (290 m / L)^1.75). Version B uses the curve applied to the terrestrial data.
- **Main result.** The share of tiles above 73.1 in MESA at 36 m that are also above it in stereo, weighted by the number of tiles in each stratum on Mars, with a 95% interval.
- **Reading fixed beforehand.** Lower end of the interval at 75% or more: most of the similarity is also in the real surface. Between 50% and 75%: usually also in the real surface, but a single site needs a stereo check. Below 50%: not reliable for single sites. If the interquartile range of the score difference exceeds the range of the list (5.5 points), no meaning is given to the order within the list.

`kod/39_stereo_ek.py` was written after the results were seen, to explain them, and is not part of these rules.

## Comparison with simpler methods (`kiyas_tanimi.md`)

Written on 25 December 2026, before any result of the comparison was seen. The score's own results were known.

- **Methods.** Median slope; local relief; both with equal weight; geomorphon patterns with the settings of Jasiewicz et al. (2013). All use the same tiles, surface, masks and five valleys. Parts of the score (network length alone, the other nine measures, equal weights) are reported for information.
- **Valley test.** 2000 valley tiles and 2000 nearby valley-free tiles from the odd strips; AUC with intervals from resampling 5° cells 10,000 times.
- **Appearance test.** Rank correlation with the mean rating of the two readers, on 40 random tiles.
- **Decision.** For each simpler method the difference and its 98.75% interval are given. Interval below zero: the simpler method is better. Interval containing zero: not distinguishable. Interval above zero but difference below 0.02 (0.05 in the appearance test): better, but the difference does not matter. Otherwise the score is better.
- No result of the comparison changes the score, the thresholds or the ranking.

The rules mention ratings by people that would replace those of the models. This was planned but not carried out; no human ratings were collected.

## Other reference places (`ozgulluk_tanimi.md`)

Written on 27 December 2026, after the results of all other tests were known and before any result of this one was seen.

- **Question.** If five other places replace the five Cappadocian valleys, are other tiles selected on Mars, and do places elsewhere on Earth change the selection more than other places in Cappadocia do?
- **Places.** Random points on land between 60°S and 60°N outside central Anatolia (first 500 with a Copernicus tile) and in a box around the reference valleys (38.15-38.85°N, 34.20-35.20°E; 120 points, continued to at most 400 until at least 8 places remain). Measured like the references, median of five windows. A place is kept if its valley network is at least 29.8 km long, the shortest of the five references. Places in Cappadocia lie at least 8.4 km from the references and from each other. A subgroup of the places elsewhere has slope, relief and valley depth close to those of the references.
- **Calculation.** 500 random sets of five from each group (all sets if there are fewer). Each set replaces the five valleys, and the 28,010 tiles with the highest scores are selected. The result is the share of these tiles that are also on the original list.
- **Decision.** *p* is the share of the sets from elsewhere that reach the median of the Cappadocian sets. At most 0.05: the list depends on the references being Cappadocian. Up to 0.25: weakly. Above 0.25: the score is not specific to Cappadocia, and the main claim of the study is narrowed.
- Tiles that the survey had not measured in full receive an upper limit of their score; if more than 5% of the selection of the median set could come from them, they are measured before the decision.

After the result was seen, one line of a check in the script was corrected; the decision and all numbers stayed the same.

## Moon (`ay_tanimi.md`)

Written on 24 December 2026, before any lunar score was computed. Score and thresholds are unchanged.

- **Tiles.** Every 8.4 km along rilles wider than 1 km in the map of Losarcos and Dombard (2026); all places named Rima or Vallis; 300 random points. All between 58°S and 58°N.
- **Test.** AUC of at least 0.75 for rille tiles against random tiles. Otherwise the score is said not to separate valleys from other ground on the Moon and the ranking is given for information only.
- **Prevalence.** The share of rille tiles above the strong threshold is compared with that of 91 valley tiles on Mars. At half of the Martian share or more: the score does not separate valleys carved by water from channels carved by lava. Below half, with intervals that do not overlap: the score rises clearly less often on lunar rilles. Anything else: undecided.
- **Check.** The first 20 sites are scored again with Kaguya stereo models and shown to Claude in two separate sessions, without names or purpose. Being the same model, they do not count as two independent readers.
