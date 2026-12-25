"""Sürüm 4 puanı: başvuru tek Göreme değil, beş Kapadokya vadisi. Ölçüler, ağırlıklar ve ölçekler sürüm 3'ünkidir (puan.py donmuş).
Tanım: tarama_tanimi.md, "Kapadokya başvurusu"."""
from __future__ import annotations

import json

import numpy as np

import alanlar as A
import puan as P

PARAM = P.KOK / "cikti" / "puan_parametreleri_k.json"
VADILER = [A.GOREME, ("Damsa", 38.530, 34.930), ("Karlık", 38.560, 35.000), ("Soğanlı", 38.345, 34.970), ("Ihlara", 38.265, 34.295)]
AD = ["Göreme", "Damsa", "Karlık", "Soğanlı", "Ihlara"]


def kur() -> dict:
    import kosum as K
    p = json.loads(P.PARAM.read_text(encoding="utf8"))
    b = {}
    for ad, v in zip(AD, VADILER):
        b[ad] = np.median(P.donustur(K.olc_hepsi([("dunya", *n) for n in A.bes_pencere(*v[1:])])), 0).tolist()
    r = {"olcut": p["olcut"], "agirlik": p["agirlik"], "olcek": p["olcek"], "vadiler": b}
    PARAM.write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf8")
    return r


def uzakliklar(X: np.ndarray, p: dict, vadiler: list[str], olcut: list[int] | None = None) -> np.ndarray:
    """X: dönüştürülmüş ölçüler (N x 10). Her vadiye ağırlıklı kare uzaklık (N x vadi). olcut verilirse yalnız o ölçüler toplanır (alt sınır)."""
    j = list(range(len(p["olcut"]))) if olcut is None else olcut
    w, s, D = np.array(p["agirlik"]), np.array(p["olcek"]), []
    tek = np.array([k in P.TEK_YON for k in p["olcut"]])
    for a in vadiler:
        d = np.clip((X - np.array(p["vadiler"][a])) / s, -P.KIRPMA, P.KIRPMA)
        d = np.where(tek, np.minimum(d, 0), d)
        D.append((w[j] * d[:, j] ** 2).sum(1))
    return np.stack(D, 1)


def puanla(olcumler: list[dict], p: dict | None = None, vadiler: list[str] | None = None) -> tuple[np.ndarray, np.ndarray]:
    """En yakın vadiye benzerlik puanı ve her vadiye ayrı puan (N x vadi)."""
    p = p or json.loads(PARAM.read_text(encoding="utf8"))
    Q = 100 * np.exp(-np.sqrt(uzakliklar(P.donustur(olcumler), p, vadiler or list(p["vadiler"]))))
    return Q.max(1), Q
