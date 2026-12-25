"""Ek inceleme 3: ilk 20 yerin 6 m'lik CTX görüntüsü (MESA mozaiği) ve ilk 20 için HiRISE görüntüsü listesi.
Çıktı: cikti/gorsel_tarama/ctx/<ad>.png (8,4 km'lik kare), cikti/tarama_hirise.json"""
import importlib
import json
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image

from veri import CIKTI, MESA, uzak_dem_penceresi

D, M3 = importlib.import_module("25_tarama_denetimi"), importlib.import_module("13_mars_v3")
CTX = MESA + "ctx_image/mesa_ctx_image_6m_v1.tif"
G = CIKTI / "gorsel_tarama" / "ctx"


def goruntu(s):
    a = uzak_dem_penceresi(CTX, float(s["enlem"]), float(s["boylam"]), 8400, 6.0).astype(float)
    a[a <= 0] = np.nan
    d, u = np.nanpercentile(a, [1, 99])
    Image.fromarray((np.clip(np.nan_to_num((a - d) / (u - d)), 0, 1) * 255).astype(np.uint8)).save(G / f"{s['ad']}.png")
    return s["ad"], a.shape, round(float(np.isfinite(a).mean()), 3)


def hirise(s):
    la, lo, h = float(s["enlem"]), float(s["boylam"]) % 360, 0.071
    p = M3._json(M3.ODE.replace("pt=DTM", "pt=RDRV11").format(lo - h, lo + h, la - h, la + h))["ODEResults"].get("Products")
    p = p.get("Product", []) if isinstance(p, dict) else []
    p = p if isinstance(p, list) else [p]
    return dict(ad=s["ad"], hirise=sorted({(x["Observation_id"], x.get("Comment", "")) for x in p}))


if __name__ == "__main__":
    G.mkdir(parents=True, exist_ok=True)
    T = D.ilk(20)
    with ThreadPoolExecutor(5) as h:
        for x in h.map(goruntu, T):
            print(*x, flush=True)
        r = list(h.map(hirise, T))
    json.dump(r, open(CIKTI / "tarama_hirise.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
    for x in r:
        print(x["ad"], x["hirise"])
