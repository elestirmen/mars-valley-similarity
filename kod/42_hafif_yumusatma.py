"""Duyarlılık: Kapadokya (ve ölçekleri veren Dünya yerleri) daha az yumuşatılsaydı Mars puanları ne kadar değişirdi?
Tanım değişmez; hiçbir donmuş dosyaya ya da önbelleğe yazılmaz. Sonuçlar görüldükten sonra yapılan bir ek hesaptır.

  python kod/42_hafif_yumusatma.py      cikti/hafif_yumusatma.json (yeni indirme yok, 4 iş parçacığı)

Eğriler: simdiki (530 m; 0,95, HiRISE'a göre), hafif (290 m; 1,75, CTX stereoya göre), yok (hiç yumuşatılmamış, uç durum).
Her eğride başvuru vadileri, ölçekler ve eşik aynı kurallarla yeniden kurulur; hafif_olcek_sabit'te yalnız başvuru ve eşik değişir.
"""
import csv
import importlib
import json
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy.spatial import cKDTree

import alanlar as A
import alanlar_v3 as A3
import maske4 as M
import olcum as o
import puan as P
import puan_k as Q
import veri as v
from veri import CIKTI, R_MARS, VERI

S2, S3, S4, X = (importlib.import_module(k) for k in ("2_dunya_sinavi", "12_sinav_v3", "22_kapadokya_sinavi", "35_stereo_genis"))
EGRI = {"simdiki": (530.0, 0.95), "hafif": (290.0, 1.75), "yok": None}
oku = lambda ad: list(csv.DictReader(open(CIKTI / ad, encoding="utf-8-sig")))
olculer = lambda t, on="": [{k: float(s[on + k]) for k in o.OLCUTLER} for s in t]
ceyrek = lambda x: [round(float(a), 1) for a in np.percentile(x, [5, 25, 50, 75, 95])]


def dunya(nok, egri):
    """Dünya pencereleri verilen eğriyle; kosum önbelleği kullanılmaz (orada yalnız şimdiki eğri var)."""
    if egri:
        o.AKTARIM = egri
    f = lambda p: o.olc(o.hazirla(o.mesa_gibi(z) if egri else z)) if (z := v.dunya_penceresi(*p)["z"]) is not None else None
    with ThreadPoolExecutor(4) as h:
        return list(h.map(f, nok))


def kur(vadi, zemin):
    """puan.kur ve puan_k.kur ile aynı kural, dosyaya yazmadan."""
    z = P.donustur(zemin)
    q = np.percentile(z, [25, 75], axis=0)
    s = np.maximum(np.maximum((q[1] - q[0]) / 1.349, 0.5 * z.std(0)), [P.EN_AZ_OLCEK.get(k, 0.0) for k in P.AGIRLIK])
    return dict(olcut=list(P.AGIRLIK), agirlik=[a for a, _ in P.AGIRLIK.values()], olcek=s.tolist(), vadiler={a: np.median(P.donustur(m), 0).tolist() for a, m in vadi.items()})


def esik(p, vadi):
    """Bir vadi dışarıda bırakılınca öbürlerine göre aldığı puanın en küçüğü (22_kapadokya_sinavi.py)."""
    d = {a: float(np.median(Q.puanla(m, p, [x for x in Q.AD if x != a])[0])) for a, m in vadi.items()}
    return min(d.values()), d


def sinav_havuzu(S, km):
    """Sınavın kareleri (22_kapadokya_sinavi.py ile aynı kural, taramanın tamamında): haritalı ve yakınındaki haritasız 1000'er kare."""
    ok, sir = (S[:, 2] > 0) & (((S[:, 1] + 180) % 360) // 30 % 2 == 1), np.argsort(S[:, 0])
    enlem = S[sir, 0]
    for s in oku("mars_v3.csv"):
        la, lo = float(s["enlem"]), float(s["boylam"])
        i = sir[slice(*np.searchsorted(enlem, [la - 21 / A3.KM, la + 21 / A3.KM]))]
        ok[i] &= np.hypot((S[i, 0] - la) * A3.KM, ((S[i, 1] - lo + 180) % 360 - 180) * A3.KM * np.cos(np.radians(la))) >= 20
    xyz, r = birim(S), np.random.default_rng(20270101)
    vad, yok = np.flatnonzero(ok & (km >= 4)), np.flatnonzero(ok & (km == 0))
    yok = yok[cKDTree(xyz[km >= 4]).query(xyz[yok])[0] < 150 / 3396.19]
    return r.choice(vad, 1000, replace=False), r.choice(yok, 1000, replace=False)


def birim(S):
    a, b = np.radians(S[:, 0]), np.radians(S[:, 1])
    return np.c_[np.cos(a) * np.cos(b), np.cos(a) * np.sin(b), np.sin(a)]


def yer_listesi(puan, xyz, n):
    """Kaba puanla, birbirinden en az 40 km uzak ilk n kare; bütün haritalı kareler içinden."""
    r = []
    for i in np.argsort(-puan, kind="stable"):
        if not r or np.linalg.norm(xyz[r] - xyz[i], axis=1).min() * 3396.19 > 40:
            r.append(i)
        if len(r) == n:
            return xyz[r]


def liste(puan, ad, n=100):
    """Puan sırasıyla, birbirinden en az 40 km uzak ilk n haritalı aday (20_ince.py)."""
    ilk = []
    for i in np.argsort(-puan, kind="stable"):
        x = ad[i]
        if x["haritali"] == "True" and A3._uzak(float(x["enlem"]), float(x["boylam"]), [(float(ad[j]["enlem"]), float(ad[j]["boylam"])) for j in ilk], 40):
            ilk.append(i)
        if len(ilk) == n:
            break
    return ilk


def main():
    X.denetle()
    d = np.load(VERI / "tarama_kareleri.npz")
    S, km = d["S"].astype(np.float64), d["harita_km"]
    olculdu, uygun, har = S[:, 2] == 2, S[:, 2] > 0, km >= 4
    zemin = [n for n, _ in S2.zemin()]
    yerler = [(a, la, lo, b) for a, la, lo, b in [*A.DUNYA_SINAMA, *A.DUNYA_SINAMA2, *A3.DUNYA_SINAMA3, *S4.YENI] if a not in ("Ihlara", "Soğanlı") and not a.startswith("Damsa")]
    bes = lambda la, lo: A.bes_pencere(la, lo)
    par, vadi, yer = {}, {}, {}
    for e, g in EGRI.items():
        V = dunya([n for x in Q.VADILER for n in bes(*x[1:])], g)
        vadi[e] = {a: V[5 * i:5 * i + 5] for i, a in enumerate(Q.AD)}
        par[e] = kur(vadi[e], dunya(zemin, g))
        Y = dunya([n for x in yerler for n in bes(*x[1:3])], g)
        yer[e] = {x[0]: (x[3], Y[5 * i:5 * i + 5]) for i, x in enumerate(yerler)}
        print(e, "ölçüldü", flush=True)
    par["hafif_olcek_sabit"], vadi["hafif_olcek_sabit"], yer["hafif_olcek_sabit"] = {**par["hafif"], "olcek": par["simdiki"]["olcek"]}, vadi["hafif"], yer["hafif"]
    don = json.loads(Q.PARAM.read_text(encoding="utf8"))
    print("şimdiki eğri donmuş değerleri veriyor mu: başvuru en büyük fark %.1e, ölçek %.1e" % (
        max(np.abs(np.array(don["vadiler"][a]) - par["simdiki"]["vadiler"][a]).max() for a in Q.AD), np.abs(np.array(don["olcek"]) - par["simdiki"]["olcek"]).max()))
    ix, iy = sinav_havuzu(S, km)
    aday, sira, pilot, kaba = oku("tarama_adaylari.csv"), [s for s in oku("tarama_siralama.csv") if s["haritali"] == "True"], olculer(oku("mars_v3.csv")), olculer(oku("kaba_yeterlik.csv"))
    pen = [[m for m in (M.mars(*n) for n in A.bes_pencere(float(s["enlem"]), float(s["boylam"]), R_MARS / 1000)) if S3.uygun(m)] for s in sira]
    st = [t for t in oku("stereo_genis.csv") if t["grup"] == "örnek"]
    kat, W = np.array([t["katman"] for t in st]), {k: x["butun_mars"] for k, x in json.loads(X.ORNEK.read_text(encoding="utf8"))["katmanlar"].items() if "butun_mars" in x}
    WG, H, J = {k: W[k] for k in X.GECEN}, {}, {}
    for e, p in par.items():
        es, dis = esik(p, vadi[e])
        q = np.nan_to_num(S4.ust_puan(S, p), nan=-1)
        pu, ust = np.where(olculdu, q.max(1), -1), q.max(1)
        k_es = float(np.sort(Q.puanla(kaba, p)[0])[::-1][int((Q.puanla(pilot, p)[0] >= es).sum()) - 1])
        yq = {a: (b, Q.puanla(m, p)[0]) for a, (b, m) in yer[e].items()}
        t = {f: [float(g(z)) for b, z in yq.values() if f in b] for f, g in (("yüksek", np.median), ("düşük", np.median))}
        ms, ss = Q.puanla(olculer(st, "mesa_"), p)[0], Q.puanla(olculer(st, "stereo_"), p)[0]
        H[e] = dict(es=es, k_es=k_es, pu=pu, vadi=q.argmax(1), aday=Q.puanla(olculer(aday), p)[0], liste=np.array([np.median(Q.puanla(m, p)[0]) for m in pen]))
        J[e] = dict(esik=round(es, 1), kaba_esik=round(k_es, 1), disarida={a: round(x, 1) for a, x in dis.items()}, olcek=[round(x, 3) for x in p["olcek"]],
                    vadi_agi_km={a: round(float(np.median([m["vadi_agi"] for m in x])), 1) for a, x in vadi[e].items()},
                    vadi_derinlik_m={a: round(float(np.median([m["vadi_derinlik"] for m in x])), 1) for a, x in vadi[e].items()},
                    egim_p50={a: round(float(np.median([m["egim_p50"] for m in x])), 2) for a, x in vadi[e].items()},
                    dunya_yuksek_en_az=round(min(t["yüksek"]), 1), dunya_dusuk_en_cok=round(max(t["düşük"]), 1), mars_sinavi_auc=round(S2.auc(ust[ix], ust[iy]), 3),
                    gecen_kare=int((pu >= k_es).sum()), gecen_yuzde=round(100 * float((pu >= k_es).sum()) / uygun.sum(), 2), gecen_haritali=int((har & (pu >= k_es)).sum()),
                    elenmis_olup_gecebilecek=int(((S[:, 2] == 1) & (ust >= k_es)).sum()), en_yakin_vadi={a: int(((pu >= k_es) & (H[e]["vadi"] == i)).sum()) for i, a in enumerate(Q.AD)},
                    stereo_payi=X.agirlikli_pay(ss >= es, kat, WG, np.random.default_rng(0), ms >= es))
    a = H["simdiki"]
    eski = a["pu"] >= a["k_es"]
    L0, xh = liste(a["aday"], aday), birim(S[har])
    ortak = lambda x, y: int((cKDTree(y).query(x)[0] * 3396.19 <= 40).sum())
    print("şimdiki: eşik %.4f, kaba %.4f, geçen %d; liste ortancası dosyadakiyle en büyük fark %.3f; ilk 100 aynı mı: %s" % (
        a["es"], a["k_es"], eski.sum(), np.abs(a["liste"] - [float(s["ortanca_puan"]) for s in sira]).max(), {(aday[i]["enlem"], aday[i]["boylam"]) for i in L0} == {(s["enlem"], s["boylam"]) for s in sira}))
    for e in ("hafif", "hafif_olcek_sabit", "yok"):
        b = H[e]
        yeni, ms_, L1 = b["pu"] >= b["k_es"], olculdu & (a["pu"] >= 45), liste(b["aday"], aday)
        kaba1500 = lambda h: set(np.flatnonzero(har)[np.argsort(-h["pu"][har])][:1500].tolist())
        r0, r1 = np.argsort(np.argsort(-a["liste"])) + 1, np.argsort(np.argsort(-b["liste"])) + 1
        J[e]["simdikiyle"] = dict(
            puan_farki_eski_gecenlerde=ceyrek((b["pu"] - a["pu"])[eski]), puan_farki_45_ustunde=ceyrek((b["pu"] - a["pu"])[ms_]),
            esige_gore_fark_eski_gecenlerde=ceyrek(((b["pu"] - b["k_es"]) - (a["pu"] - a["k_es"]))[eski]), sira_bagintisi_eski_gecenlerde=round(X.spearman(a["pu"][eski], b["pu"][eski]), 3),
            ikisinde_de_gecen=int((eski & yeni).sum()), eskiden_dusen=int((eski & ~yeni).sum()), yeni_giren=int((~eski & yeni).sum()),
            en_yakin_vadi_degisen_yuzde=round(100 * float((a["vadi"] != b["vadi"])[eski & yeni].mean()), 1),
            liste_100_puan=ceyrek(b["liste"]), liste_100_fark=ceyrek(b["liste"] - a["liste"]), liste_100_esigi_gecen=[int((h["liste"] >= h["es"]).sum()) for h in (a, b)],
            liste_100_sira_bagintisi=round(X.spearman(a["liste"], b["liste"]), 3), yeni_ilk100de_kalan=len({*L0} & {*L1}), ilk_1500_kaba_ortak=len(kaba1500(a) & kaba1500(b)),
            kaba_ilk100_yeni_ilk100de=ortak(yer_listesi(a["pu"][har], xh, 100), yer_listesi(b["pu"][har], xh, 100)), kaba_ilk100_yeni_ilk500de=ortak(yer_listesi(a["pu"][har], xh, 100), yer_listesi(b["pu"][har], xh, 500)),
            yerler={s["ad"]: dict(once=round(float(a["liste"][i]), 1), sonra=round(float(b["liste"][i]), 1), sira=[int(r0[i]), int(r1[i])]) for i, s in enumerate(sira) if s["ad"] in ("T001", "T002", "T003", "T072", "T093")})
    (CIKTI / "hafif_yumusatma.json").write_text(json.dumps(J, ensure_ascii=False, indent=1), encoding="utf8")
    for e, x in J.items():
        print("##", e, json.dumps(x, ensure_ascii=False))


if __name__ == "__main__":
    main()
