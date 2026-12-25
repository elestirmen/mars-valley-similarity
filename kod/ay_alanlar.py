"""Ay'da ölçülecek kareler (kurallar: ay_tanimi.md). Hiçbir puan kullanılmaz.
Çıktı: cikti/ay/kareler.json"""
import json
import math
import struct
import zipfile

import numpy as np

import alanlar as A
import ay
from veri import CIKTI

ADIM, TOHUM, SINIR = 8.4, 20261225, 58.0
DERECE = math.pi * ay.R_AY / 180000       # km


def uzak(la, lo, yer, km):
    if not len(yer):
        return True
    y = np.asarray(yer, float)
    a, b = math.radians(la), np.radians(y[:, 0])
    c = np.sin(a) * np.sin(b) + np.cos(a) * np.cos(b) * np.cos(np.radians(y[:, 1] - lo))
    return bool((np.degrees(np.arccos(np.clip(c, -1, 1))) * DERECE >= km).all())


def dbf(b):
    n, h, r = struct.unpack("<IHH", b[4:12])
    al, i, o = {}, 32, 1
    while b[i] != 13:
        al[b[i:i + 11].split(b"\0")[0].decode()] = (o, b[i + 16])
        o += b[i + 16]
        i += 32
    return [{a: b[h + k * r + o:h + k * r + o + L].decode("utf8", "replace").strip("\0 ") for a, (o, L) in al.items()} for k in range(n)]


def oluklar():
    """Haritalanmış kıvrımlı oluklar: (ad, enlem-boylam dizileri). Çökme çukuru zincirleri (Sauro) alınmaz."""
    with zipfile.ZipFile(ay.KLASOR / "rille" / "Lines.zip") as z:
        T, b = dbf(z.read("shplines-zip.dbf")), z.read("shplines-zip.shp")
    i, r = 100, []
    for t in T:
        L = struct.unpack(">i", b[i + 4:i + 8])[0] * 2
        k = b[i + 8:i + 8 + L]
        np_, nn = struct.unpack("<ii", k[36:44])
        bas = list(struct.unpack(f"<{np_}i", k[44:44 + 4 * np_])) + [nn]
        xy = np.frombuffer(k, "<f8", 2 * nn, 44 + 4 * np_).reshape(-1, 2)
        if not t["label"].startswith("Sauro"):
            r.append((t["label"], [xy[a:c][:, ::-1] for a, c in zip(bas[:-1], bas[1:])]))
        i += 8 + L
    return r


def harita_kareleri():
    """Her oluk boyunca 8,4 km'de bir kare; öncekine 6 km'den yakın olan atlanır."""
    r = []
    for ad, P in oluklar():
        n = 0
        for p in P:
            d = np.hypot(np.diff(p[:, 0]), np.diff(p[:, 1]) * np.cos(np.radians(p[:-1, 0]))) * DERECE
            s = np.r_[0, np.cumsum(d)]
            for t in np.arange(min(ADIM / 2, s[-1] / 2), s[-1], ADIM):
                la, lo = float(np.interp(t, s, p[:, 0])), float(np.interp(t, s, p[:, 1]))
                lo = (lo + 180) % 360 - 180
                if abs(la) < SINIR and uzak(la, lo, [x[2:] for x in r], 6):
                    n += 1
                    r.append(("oluk", f"{ad} #{n}", round(la, 4), round(lo, 4)))
    return r


def adli():
    with zipfile.ZipFile(ay.KLASOR / "ad" / "moon.zip") as z:
        T = dbf(z.read("MOON_nomenclature_center_pts.dbf"))
    return [("adli", t["clean_name"], round(float(t["center_lat"]), 4), round((float(t["center_lon"]) + 180) % 360 - 180, 4)) for t in T
            if t["type"].split(",")[0] in ("Rima", "Vallis") and abs(float(t["center_lat"])) < SINIR]


def rastgele(n=300):
    return [("rastgele", f"R{i + 1:03d}", round(float(a), 4), round(float(b), 4)) for i, (a, b) in enumerate(A.rastgele_noktalar(n, TOHUM, SINIR))]


if __name__ == "__main__":
    L = harita_kareleri() + adli() + rastgele()
    json.dump(L, open(CIKTI / "ay" / "kareler.json", "w", encoding="utf8"), ensure_ascii=False, indent=0)
    print({g: sum(x[0] == g for x in L) for g in ("oluk", "adli", "rastgele")}, "oluk sayısı", len(oluklar()))
    for ad, P in oluklar():
        print(ad.split("_(")[0], [round(float(v), 1) for v in P[0][0]], end="; ")
