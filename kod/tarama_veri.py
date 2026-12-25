"""MESA'nın 72 m'lik genel görünümünü (60 G - 60 K) bir kez indirir ve yerel TIFF olarak okunur hale getirir.

COG içinde bir düzeyin karoları art arda durur; ham baytlar olduğu gibi kopyalanır, yalnız başlık yeniden yazılır.
  python kod/tarama_veri.py --boyut    yalnız başlıkları okur, indirilecek miktarı yazar
  python kod/tarama_veri.py --sinir 50 ekvatordan başlayıp en çok 50 GB indirir (yarıda kalırsa kaldığı yerden sürer)
"""
from __future__ import annotations

import json
import os
import struct
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import numpy as np

import veri as v

KLASOR = v.VERI / "mesa72"
DUZEY = 2                        # 0: 18 m, 1: 36 m, 2: 72 m
ENLEM = 60.0
PAY_KM = 60.0                    # bloklar 60 dereceyi biraz aşar
KATMAN = {"dem": v.MESA_DEM, "maske": v.MESA_MASKE, "bayrak": v.MESA_BAYRAK}
PARCA = 16 * 2 ** 20
_BOY = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 6: 1, 7: 1, 8: 2, 9: 4, 10: 8, 11: 4, 12: 8, 13: 4, 16: 8, 17: 8, 18: 8}
_TIP = {3: "<u2", 4: "<u4", 16: "<u8"}


def al(url: str, a: int, n: int) -> bytes:
    for deneme in range(8):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"Range": f"bytes={a}-{a + n - 1}"}), timeout=90) as c:
                b = c.read()
            if len(b) == n:
                return b
        except OSError:
            pass
        time.sleep(2 * (deneme + 1))
    raise RuntimeError(f"okunamadı: {url} {a}+{n}")


def baslik(url: str, duzey: int) -> dict:
    """BigTIFF başlığından istenen düzeyin etiketleri: {etiket: (tip, adet, ham bayt)}"""
    h = al(url, 0, 16)
    assert h[:4] == b"II\x2b\x00", "küçük uçlu BigTIFF bekleniyordu"
    p = struct.unpack("<Q", h[8:16])[0]
    for k in range(duzey + 1):
        n = struct.unpack("<Q", al(url, p, 8))[0]
        d = al(url, p + 8, n * 20 + 8)
        if k == duzey:
            t = {}
            for i in range(n):
                g, ty, c = struct.unpack("<HHQ", d[i * 20:i * 20 + 12])
                z, r = _BOY[ty] * c, d[i * 20 + 12:i * 20 + 20]
                t[g] = (ty, c, r[:z] if z <= 8 else al(url, struct.unpack("<Q", r)[0], z))
            return t
        p = struct.unpack("<Q", d[n * 20:n * 20 + 8])[0]


def dizi(t, g):
    return np.frombuffer(t[g][2], _TIP[t[g][0]]).astype(np.int64)


def plan(url: str) -> dict:
    """Gereken karo satırları ve bayt aralığı."""
    t = baslik(url, DUZEY)
    en, boy, k = int(dizi(t, 256)[0]), int(dizi(t, 257)[0]), int(dizi(t, 322)[0])
    kx, ky = -(-en // k), -(-boy // k)
    of, by = dizi(t, 324).reshape(ky, kx), dizi(t, 325).reshape(ky, kx)
    enl = ENLEM + PAY_KM / 59.2747
    r0, r1 = int((90 - enl) / 180 * boy) // k, int((90 + enl) / 180 * boy) // k + 1
    o, b = of[r0:r1], by[r0:r1]
    bas, son = int(o[b > 0].min()), int((o + b)[b > 0].max())
    return dict(t=t, t_karo=k, en=en, boy=boy, kx=kx, ky=ky, r0=r0, r1=r1, of=of, by=by, bas=bas, son=son, net=int(b.sum()))


def sira_ve_konum(p: dict, veri_bas: int):
    """Karo satırları ekvatordan kutuplara doğru indirilir ve dosyaya bu sırayla yazılır."""
    orta = p["ky"] / 2
    s = sorted(range(p["r0"], p["r1"]), key=lambda r: (abs(r + 0.5 - orta), r))
    bas = {r: int(p["of"][r][p["by"][r] > 0].min()) for r in s}
    boy = {r: int((p["of"][r] + p["by"][r]).max()) - bas[r] for r in s}
    yer, k = {}, veri_bas
    for r in s:
        yer[r] = k
        k += boy[r]
    return s, bas, boy, yer


def tiff_yaz(f, p: dict, bas: dict, yer: dict, veri_bas: int):
    """Yerel TIFF başlığı: karo konumları indirilen dosyaya göre; kapsam dışı satırlar boş (bayt sayısı 0)."""
    of, by = np.zeros_like(p["of"]), np.zeros_like(p["by"])
    for r in yer:
        by[r] = p["by"][r]
        of[r] = np.where(by[r] > 0, p["of"][r] - bas[r] + yer[r], 0)
    t = {g: x for g, x in p["t"].items() if g not in (254, 324, 325, 42112)}
    t[324] = (16, of.size, of.astype("<u8").tobytes())
    t[325] = (16, by.size, by.astype("<u8").tobytes())
    ek, girdi, konum = b"", b"", 16 + 8 + len(t) * 20 + 8
    for g in sorted(t):
        ty, c, r = t[g]
        if len(r) <= 8:
            x = r.ljust(8, b"\0")
        else:
            x = struct.pack("<Q", konum + len(ek))
            ek += r + b"\0" * (-len(r) % 8)
        girdi += struct.pack("<HHQ", g, ty, c) + x
    b = b"II\x2b\x00\x08\x00\x00\x00" + struct.pack("<Q", 16) + struct.pack("<Q", len(t)) + girdi + struct.pack("<Q", 0) + ek
    assert len(b) <= veri_bas, len(b)
    f.seek(0)
    f.write(b.ljust(veri_bas, b"\0"))


def indir(ad: str, url: str, sinir_gb: float, iplik: int = 16):
    import rasterio
    p = plan(url)
    yol, kayit = KLASOR / f"{ad}.tif", KLASOR / f"{ad}_satirlar.json"
    veri_bas = 2 ** 20 * (2 + p["of"].size * 16 // 2 ** 20)
    sira, bas, boy, yer = sira_ve_konum(p, veri_bas)
    bitti = json.loads(kayit.read_text()) if kayit.exists() and yol.exists() else []
    if not bitti:
        with open(yol, "wb") as f:
            tiff_yaz(f, p, bas, yer, veri_bas)
        with rasterio.open(url, overview_level=DUZEY - 1) as s:
            assert (s.width, s.height) == (p["en"], p["boy"])
            json.dump(dict(donusum=list(s.transform)[:6], en=s.width, boy=s.height, nodata=s.nodata), open(KLASOR / f"{ad}.json", "w"))
    inen, t0, top = sum(boy[r] for r in bitti), time.time(), 0
    with open(yol, "r+b") as f, ThreadPoolExecutor(iplik) as h:
        if ad != "dem":                      # maskeler küçük: satırlar paralel iner, sırayla yazılır
            kalan = [r for r in sira if r not in bitti]
            for r, b in zip(kalan, h.map(lambda r: al(url, bas[r], boy[r]), kalan)):
                f.seek(yer[r])
                f.write(b)
            bitti += kalan
            kayit.write_text(json.dumps(bitti))
            inen = sum(boy.values())
        for r in sira:
            if r in bitti:
                continue
            if (inen + boy[r]) / 1e9 > sinir_gb:
                print(f"{ad}: {inen / 1e9:.1f} GB'ta duruldu, kalan {sum(boy[x] for x in sira if x not in bitti) / 1e9:.1f} GB", flush=True)
                break
            par = [(a, min(PARCA, boy[r] - a)) for a in range(0, boy[r], PARCA)]
            f.seek(yer[r])
            for b in h.map(lambda x: al(url, bas[r] + x[0], x[1]), par):
                f.write(b)
            f.flush()
            os.fsync(f.fileno())
            bitti.append(r)
            inen, top = inen + boy[r], top + boy[r]
            kayit.write_text(json.dumps(bitti))
            if ad == "dem":
                en_ust, en_alt = 90 - min(bitti) * p["t_karo"] / p["boy"] * 180, 90 - (max(bitti) + 1) * p["t_karo"] / p["boy"] * 180
                (KLASOR / "hazir.json").write_text(json.dumps([en_alt, en_ust]))
            if len(bitti) % 5 == 0:
                print(f"{ad}: {len(bitti)}/{len(sira)} satır, {inen / 1e9:.1f} GB, {top / 1e6 / (time.time() - t0):.0f} MB/sn", flush=True)
    print(ad, "bitti:", len(bitti), "satır,", round(inen / 1e9, 2), "GB", flush=True)


if __name__ == "__main__":
    KLASOR.mkdir(parents=True, exist_ok=True)
    if "--boyut" in sys.argv:
        for ad, u in KATMAN.items():
            p = plan(u)
            print(ad, p["en"], p["boy"], "karo satırları", p["r0"], p["r1"], "/", p["ky"], "aralık GB", round((p["son"] - p["bas"]) / 1e9, 2), "net GB", round(p["net"] / 1e9, 2),
                  "etiketler", {g: x[2][:4].hex() for g, x in p["t"].items() if x[1] < 5})
    else:
        (KLASOR / "indirme_bitti").unlink(missing_ok=True)
        for ad in ("maske", "bayrak", "dem"):
            indir(ad, KATMAN[ad], float(sys.argv[sys.argv.index("--sinir") + 1]) if "--sinir" in sys.argv else 50.0)
        (KLASOR / "indirme_bitti").touch()
