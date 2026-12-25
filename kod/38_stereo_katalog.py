"""Genişletilmiş stereo denetiminin girdileri (35_stereo_genis.py'den önce bir kez): veri/stereo_genis.

  python kod/38_stereo_katalog.py            USGS CTX stereo modellerinin kataloğu (yaklaşık 0,4 GB indirir) ve MESA'nın açık kod deposundaki iki liste
  python kod/38_stereo_katalog.py --hirise   HiRISE modellerinin kataloğu (yalnız örtüşme sayımı için kullanıldı)

Katalog zamanla değişir; dondurulmuş örnek 25 Aralık 2026'daki hâliyle çekildi (44.628 model). İnmiş dilimler yeniden istenmez.
"""
import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

from veri import VERI

G = VERI / "stereo_genis"
STAC = "https://stac.astrogeology.usgs.gov/api/collections/{}/items?limit=500&bbox={},{},{},{}"
MESA = "https://raw.githubusercontent.com/planetarydems/mesa/main/data/"


def al(url, *sec):
    for d in range(5):
        r = subprocess.run(["curl", "-s", "-f", "-m", "90", *sec, url], capture_output=True)
        if r.returncode == 0 and r.stdout:
            return r.stdout
        time.sleep(2 + 3 * d)
    raise RuntimeError(f"alınamadı: {url} (curl {r.returncode})")


def katalog(kol, cikti, adim_b, adim_e, klasor=None, en_cok=None):
    """Mars dilimlere bölünür (dilim başına bir bağlantı, en çok 6); her model için kimlik, ayak izi ve dosya adresleri saklanır."""
    par = (klasor or G) / cikti
    par.mkdir(parents=True, exist_ok=True)

    def dilim(k):
        b, e = k
        yol, u, h = par / f"{b}_{e}.json", STAC.format(kol, b, e, b + adim_b, e + adim_e), []
        if yol.exists():
            return
        while u:
            j = json.loads(al(u))
            h += [dict(id=f["id"], bbox=f["bbox"], geo=f["geometry"], var={a: x["href"] for a, x in f["assets"].items()}, gsd=f["properties"].get("gsd")) for f in j["features"]]
            u = next((x["href"] for x in j.get("links", []) if x["rel"] == "next"), None)
        yol.write_text(json.dumps(h))

    D = [(b, e) for b in range(-180, 180, adim_b) for e in range(-66, 66, adim_e)][:en_cok]
    with ThreadPoolExecutor(6) as h:
        list(h.map(dilim, D))
    hep = {f["id"]: f for b, e in D for f in json.loads((par / f"{b}_{e}.json").read_text())}
    par.with_suffix(".json").write_text(json.dumps(list(hep.values())))
    print(cikti, len(hep), "model")


def main():
    G.mkdir(parents=True, exist_ok=True)
    if "--hirise" in sys.argv:
        return katalog("mro_hirise_socet_dtms", "katalog_hirise", 60, 66)
    for ad in ("pedr_field_matches.csv", "test_pairs.txt"):
        if not (G / ad).exists():
            (G / ad).write_bytes(al(MESA + ad))
    katalog("mro_ctx_controlled_usgs_dtms", "katalog_ctx", 30, 22)


if __name__ == "__main__":
    main()
