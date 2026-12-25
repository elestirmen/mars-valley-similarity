"""Ek inceleme 2: adsız kabartmaların iki kör göz tarafından Kapadokya vadilerine benzerlik puanı (kurallar: tarama_tanimi.md, Değişiklik 1 ve 2).

  python kod/24_kor_benzerlik.py --deneme <klasör>    yalnız beş başvuru: föy düzeni ve Codex yolu denenir
  python kod/24_kor_benzerlik.py --hazirla <klasör>   145 kare, iki göz için ayrı dizilişte föyler; anahtar cikti/kor_benzerlik_sirasi.json (klasöre konmaz)
  python kod/24_kor_benzerlik.py --codex <klasör>     Codex föylerini puanlatır (biten föyü atlar): <klasör>/codex/yNN.json
  python kod/24_kor_benzerlik.py --sonuc <klasör>     cikti/kor_benzerlik.csv, cikti/kor_benzerlik.json
Klasörün yolu Codex'e göründüğü için adı nötr olmalı. Claude gözü aynı yönergeyle <klasör>/claude/yNN.json dosyalarını yazar.
"""
import csv
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from matplotlib.colors import LightSource
from PIL import Image, ImageDraw, ImageFont

import alanlar as A
import alanlar_v3 as A3
import kosum as K
import olcum as o
import puan_k as Q
from veri import CIKTI, VERI, dunya_penceresi, mars_penceresi

YONERGE = Path(__file__).with_name("kor_yonerge.txt")
MODEL, CABA = "gpt-6.3-astra", "high"
DUNYA = [("benzer", "Koramaz"), ("benzer", "Norchia"), ("benzer", "Owens"), ("benzemez", "Namib"), ("benzemez", "Kaçkar")]
NOKTA = {"Koramaz": (38.780, 35.660), "Norchia": (42.335, 11.950), "Owens": (37.550, -118.580), "Namib": (-24.700, 15.300), "Kaçkar": (40.840, 41.150)}
KARO, ARA, YAZI = 300, 10, 32
SEMA = {"type": "object", "additionalProperties": False, "required": ["tiles"], "properties": {"tiles": {"type": "array", "items": {
    "type": "object", "additionalProperties": False, "required": ["number", "score", "reference", "reason"], "properties": {
        "number": {"type": "integer"}, "score": {"type": "number"}, "reference": {"type": "string", "enum": list("ABCDE")}, "reason": {"type": "string"}}}}}}


def karo(gezegen, la, lo):
    z = o.mesa_gibi(dunya_penceresi(la, lo)["z"]) if gezegen == "dunya" else mars_penceresi(la, lo)["z"]
    h = LightSource(315, 45).hillshade(z, vert_exag=2, dx=30, dy=30)[K.CEKIRDEK_PX, K.CEKIRDEK_PX]
    assert np.isfinite(h).all(), (gezegen, la, lo)
    return Image.fromarray((np.clip(h, 0, 1) * 255).astype(np.uint8)).resize((KARO, KARO), Image.LANCZOS)


def foy(karolar, adlar, yol):
    sat = -(-len(karolar) // 5)
    f = Image.new("L", (5 * KARO + 6 * ARA, sat * (KARO + YAZI + ARA) + ARA), 255)
    d, yz = ImageDraw.Draw(f), ImageFont.truetype("arialbd.ttf", 26)
    for i, (k, a) in enumerate(zip(karolar, adlar)):
        x, y = ARA + (i % 5) * (KARO + ARA), ARA + (i // 5) * (KARO + YAZI + ARA)
        d.text((x + KARO / 2, y), a, fill=0, font=yz, anchor="ma")
        f.paste(k, (x, y + YAZI))
    f.save(yol)


def diz(L, klasor, goz, tohum):
    """L: (grup, ad, gezegen, enlem, boylam). Karışık sırada onarlı föyler; numara -> kare sırası döner."""
    s = np.random.default_rng(tohum).permutation(len(L))
    (klasor / goz).mkdir(parents=True, exist_ok=True)
    for n in range(0, len(L), 10):
        foy([karo(*L[i][2:]) for i in s[n:n + 10]], [str(n + j + 1) for j in range(len(s[n:n + 10]))], klasor / goz / f"s{n // 10 + 1:02d}.png")
    return [int(i) for i in s]


def basvuru(klasor):
    klasor.mkdir(parents=True, exist_ok=True)
    foy([karo("dunya", *v[1:]) for v in Q.VADILER], list("ABCDE"), klasor / "ref.png")


def hazirla(klasor):
    T = [s for s in csv.DictReader(open(CIKTI / "tarama_siralama.csv", encoding="utf-8-sig")) if s["haritali"] == "True"]
    L = [("ilk100", s["ad"], "mars", float(s["enlem"]), float(s["boylam"])) for s in T]
    yer = [(x[3], x[4]) for x in L]
    d, r = np.load(VERI / "tarama_kareleri.npz"), np.random.default_rng(41)
    S, v = d["S"].astype(float), d["harita_km"]
    for grup, g in (("haritali", v >= 4), ("haritasiz", v < 4)):
        i, n = np.flatnonzero(g & (S[:, 2] > 0) & (np.abs(S[:, 1]) < 179.7)), 0
        for k in r.permutation(i):
            if A3._uzak(S[k, 0], S[k, 1], yer, 20):
                n += 1
                L.append((grup, f"{'H' if g[k] and grup == 'haritali' else 'Y'}{n:02d}", "mars", float(S[k, 0]), float(S[k, 1])))
            if n == 20:
                break
    L += [(b, a, "dunya", *NOKTA[a]) for b, a in DUNYA]
    K.indir([("mars", x[3], x[4]) for x in L if x[2] == "mars"], 14)
    basvuru(klasor)
    json.dump(dict(kareler=L, claude=diz(L, klasor, "claude", 42), codex=diz(L, klasor, "codex", 43)), open(CIKTI / "kor_benzerlik_sirasi.json", "w", encoding="utf8"), ensure_ascii=False, indent=0)
    print(len(L), "kare,", {g: sum(x[0] == g for x in L) for g in ("ilk100", "haritali", "haritasiz", "benzer", "benzemez")})


def codex_yolu():
    return str(max(Path(os.environ["LOCALAPPDATA"], "OpenAI/Codex/bin").glob("*/codex.exe"), key=lambda y: y.stat().st_mtime))


def codex(klasor, sakla=False):
    exe, sema = codex_yolu(), klasor / "sema.json"
    sema.write_text(json.dumps(SEMA))
    kapat = [y for k in ("shell_tool", "unified_exec", "memories", "plugins", "apps", "browser_use", "in_app_browser", "computer_use") for y in ("--disable", k)]

    def bir(s):
        y = s.with_name("y" + s.stem[1:] + ".json")
        if y.exists():
            return f"{s.stem} zaten var"
        g = y.with_suffix(".tmp")
        k = [exe, "exec", "-m", MODEL, "-c", f'model_reasoning_effort="{CABA}"', "--ignore-user-config", "--ignore-rules", *([] if sakla else ["--ephemeral"]), "-s", "read-only",
             "--skip-git-repo-check", *kapat, "-C", str(klasor), "--output-schema", str(sema), "-o", str(g), "--json", "-i", str(klasor / "ref.png"), "-i", str(s), "-"]
        r = subprocess.run(k, input=YONERGE.read_text(encoding="utf8"), capture_output=True, text=True, encoding="utf8", errors="replace", timeout=900)
        s.with_suffix(".jsonl").write_text(r.stdout + "\n" + r.stderr, encoding="utf8")
        if r.returncode or not g.exists():
            return f"{s.stem} HATA {r.returncode}: {(r.stdout + r.stderr)[-400:]}"
        n = len(json.loads(g.read_text(encoding="utf8"))["tiles"])
        os.replace(g, y)
        return f"{s.stem} {n} kare"

    with ThreadPoolExecutor(3) as h:
        for m in h.map(bir, sorted((klasor / "codex").glob("s??.png"))):
            print(m, flush=True)


def oku(klasor, goz, sira):
    """Kare sırasına göre puan ve harf; numaralar tam ve tek olmalı."""
    t = [x for y in sorted((klasor / goz).glob("y??.json")) for x in json.loads(y.read_text(encoding="utf8"))["tiles"]]
    assert sorted(x["number"] for x in t) == list(range(1, len(sira) + 1)), f"{goz}: numaralar eksik ya da yinelenmiş"
    assert all(0 <= x["score"] <= 10 and x["reference"] in "ABCDE" for x in t), goz
    p, h = np.zeros(len(sira)), [""] * len(sira)
    for x in t:
        p[sira[x["number"] - 1]], h[sira[x["number"] - 1]] = x["score"], x["reference"]
    return p, h


def sira_bagintisi(a, b):
    def r(x):
        x = np.asarray(x, float)
        return np.array([(x < y).sum() + ((x == y).sum() + 1) / 2 for y in x])
    return float(np.corrcoef(r(a), r(b))[0, 1])


def sonuc(klasor):
    d = json.load(open(CIKTI / "kor_benzerlik_sirasi.json", encoding="utf8"))
    L, puan = d["kareler"], {s["ad"]: float(s["ortanca_puan"]) for s in csv.DictReader(open(CIKTI / "tarama_siralama.csv", encoding="utf-8-sig"))}
    G, B = {g: oku(klasor, g, d[g]) for g in ("claude", "codex")}, np.array([x[0] for x in L])
    ilk, mars = B == "ilk100", ~np.isin(B, ("benzer", "benzemez"))
    r = {g: dict(ortalama={b: round(float(p[B == b].mean()), 2) for b in dict.fromkeys(B.tolist())}, guvenilir=bool(p[B == "benzer"].mean() > p[B == "benzemez"].mean()),
                 sayisal_puanla_bagintisi=round(sira_bagintisi(p[ilk], [puan[x[1]] for x in L if x[0] == "ilk100"]), 3)) for g, (p, _) in G.items()}
    r["iki_goz_bagintisi"] = round(sira_bagintisi(G["claude"][0][mars], G["codex"][0][mars]), 3)
    ust = [p >= np.sort(p[ilk])[::-1][24] for p, _ in G.values()]
    r["ikisinde_de_ust_ceyrek"] = [L[i][1] for i in np.flatnonzero(ilk & ust[0] & ust[1])] if all(r[g]["guvenilir"] for g in G) else None
    json.dump(r, open(CIKTI / "kor_benzerlik.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
    with open(CIKTI / "kor_benzerlik.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["ad", "grup", "enlem", "boylam", "sayisal_puan", "claude", "claude_vadi", "codex", "codex_vadi"])
        for i, x in enumerate(L):
            w.writerow([x[1], x[0], x[3], x[4], puan.get(x[1], ""), *[y for g in G.values() for y in (g[0][i], Q.AD["ABCDE".index(g[1][i])])]])
    print(json.dumps(r, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    is_, kl = sys.argv[1], Path(sys.argv[2])
    if is_ == "--deneme":
        basvuru(kl)
        print("diziliş", ["ABCDE"[i] for i in diz([("ref", v[0], "dunya", *v[1:]) for v in Q.VADILER], kl, "codex", 7)])
        codex(kl, sakla=True)
    else:
        {"--hazirla": hazirla, "--codex": codex, "--sonuc": sonuc}[is_](kl)
