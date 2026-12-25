"""Sürüm 3 Mars alanları. Boylam 30 derecelik dilimlere bölünür: çift dilimler geliştirme, tek dilimler sınav.
Vadili yerler Alemanno haritasındaki çizgilerden, vadisiz yerler rastgele noktalardan gelir. Seçimde kabartmaya ve puana bakılmaz."""
import math

import numpy as np

import vadi_haritasi as H

TOHUM_GEL, TOHUM_SINAV = 20261224, 20261231
KM = H.KM_DERECE
EN_AZ_VADI = 4.0        # vadili sayılmak için 8,4 km'lik karede en az haritalanmış vadi (km)


def dilim(lon):
    return int(((lon + 180) % 360) // 30)


def _uzak(la, lo, L, km):
    return all(math.hypot((la - a) * KM, ((lo - b + 180) % 360 - 180) * KM * math.cos(math.radians(la))) > km for a, b in L)


def vadili(n, tek, tohum, kacin=()):
    r = np.random.default_rng(tohum)
    p, km = H.parcalar()
    ok = (np.abs(p[:, 1]) < 60) & (np.array([dilim(x) for x in p[:, 0]]) % 2 == tek)
    p, km = p[ok], km[ok]
    c, L = np.cumsum(km), []
    while len(L) < n:
        i = min(int(np.searchsorted(c, r.uniform(0, c[-1]))), len(p) - 1)
        x, y = r.uniform(-2, 2, 2)
        la = p[i, 1] + y / KM
        lo = (p[i, 0] + x / KM / math.cos(math.radians(la)) + 180) % 360 - 180
        if H.vadi_km(la, lo) >= EN_AZ_VADI and _uzak(la, lo, L + list(kacin), 40):
            L.append((round(float(la), 5), round(float(lo), 5)))
    return L


def vadisiz(n, tek, tohum, kacin=()):
    r = np.random.default_rng(tohum + 1)
    L = []
    while len(L) < n:
        la, lo = math.degrees(math.asin(r.uniform(-1, 1) * math.sin(math.radians(60)))), r.uniform(-180, 180)
        if dilim(lo) % 2 == tek and H.vadi_km(la, lo, 18) == 0 and _uzak(la, lo, L + list(kacin), 40):
            L.append((round(float(la), 5), round(float(lo), 5)))
    return L


def yakin_vadisiz(vadililer, tek, tohum, kacin=()):
    """Her vadili yer için 40-150 km ötesinde, 18 km'lik karesinde haritalanmış vadi bulunmayan bir eş. Bulunamazsa atlanır."""
    r = np.random.default_rng(tohum + 2)
    L = []
    for la0, lo0 in vadililer:
        for _ in range(300):
            u, t = r.uniform(40, 150), r.uniform(0, 2 * math.pi)
            la = la0 + u * math.sin(t) / KM
            lo = (lo0 + u * math.cos(t) / KM / math.cos(math.radians(la0)) + 180) % 360 - 180
            if abs(la) < 60 and dilim(lo) % 2 == tek and H.vadi_km(la, lo, 18) == 0 and _uzak(la, lo, L + list(kacin) + list(vadililer), 25):
                L.append((round(float(la), 5), round(float(lo), 5)))
                break
    return L


# Sürüm 3'ün Dünya sınavı. Yalnız kabartmasına bakıldı, hiçbiri ölçülmeden yazıldı.
DUNYA_SINAMA3 = [
    ("Norchia, Tuscia tüf vadileri (İtalya)", 42.335, 11.950, "yüksek"),
    ("Frig Vadisi, Ayazini", 39.010, 30.560, "yüksek"),
    ("Gülşehir", 38.735, 34.600, "yüksek"),
    ("Qaidam yardangları (Çin)", 38.200, 92.700, "düşük"),
    ("Rub al Khali kumulları", 20.500, 53.000, "düşük"),
    ("Kaçkar Dağları", 40.840, 41.150, "düşük"),
    ("Süphan Dağı", 38.930, 42.830, "düşük"),
]
