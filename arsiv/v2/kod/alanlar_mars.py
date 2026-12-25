"""Mars alan listeleri. Dondurulmuş Dünya listesinden ayrı dosyada tutulur."""
import math

# ---- Mars ----
TOHUM_MARS = 20261225
MARS_BOLGE = [
    # IAU gezegen adları sözlüğündeki merkez koordinatları (gezegenmerkezli, doğu boylamı; 23 Aralık 2026'da okundu)
    ("Medusae Fossae", -2.17, 195.80), ("Warrego Valles", -41.84, 267.85), ("Nanedi Valles", 5.05, 311.38),
    ("Nirgal Vallis", -28.16, 318.32), ("Aeolis Mons", -5.08, 137.85),
]
# IAU'dan doğrulanan Medusae Fossae Oluşumu altbölgeleri: Eumenides Dorsum (4,79; 203,60), Gordii Dorsum (4,11; 215,86),
# Lucus Planum (-4,99; 182,83), Zephyria Planum (-1,08; 153,73).
# Aday pencereler 200 km'lik genel kabartmaya bakılarak, puan hesaplanmadan yerleştirildi:
# (ad, harita merkezi enlem, boylam, doğuya km, kuzeye km)
_MARS_YER = [
    ("Warrego Valles 1", -41.84, 267.85, -12, -50), ("Warrego Valles 2", -41.84, 267.85, -50, -35),
    ("Warrego Valles 3", -41.84, 267.85, 30, -38), ("Warrego Valles 4", -41.84, 267.85, -70, 40),
    ("Nanedi Valles 1", 5.05, 311.38, 24, 50), ("Nanedi Valles 2", 5.05, 311.38, -35, 35),
    ("Nanedi Valles 3", 5.05, 311.38, 13, -20), ("Nanedi Valles 4", 5.05, 311.38, -38, 12),
    ("Nirgal Vallis 1", -28.16, 318.32, -72, 38), ("Nirgal Vallis 2", -28.16, 318.32, -62, 60),
    ("Nirgal Vallis 3", -28.16, 318.32, -30, 22), ("Nirgal Vallis 4", -28.16, 318.32, 0, -5),
    ("Aeolis Mons 1 (batı)", -5.08, 137.85, -35, 5), ("Aeolis Mons 2 (güneybatı)", -5.08, 137.85, -38, -10),
    ("Aeolis Mons 3 (kuzeydoğu)", -5.08, 137.85, 28, 12), ("Aeolis Mons 4 (kuzey)", -5.08, 137.85, -5, 30),
    ("MFF Medusae Fossae 1", -2.17, 195.80, 28, 48), ("MFF Medusae Fossae 2", -2.17, 195.80, 55, 45),
    ("MFF Eumenides Dorsum 1", 4.4, 203.5, 28, -5), ("MFF Eumenides Dorsum 2", 4.4, 203.5, 60, 60),
    ("MFF Zephyria güneyi 1", -5.0, 150.5, -20, 25), ("MFF Zephyria güneyi 2", -5.0, 150.5, -35, 60),
    ("MFF Zephyria güneyi 3", -5.0, 150.5, 45, -75), ("MFF Gordii Dorsum", 4.0, 216.0, 15, 0),
    ("MFF Lucus Planum", -4.0, 182.0, 60, -80),
]
_KM_DERECE = 59.2747
MARS_ADAY = [(ad, round(la + y / _KM_DERECE, 4), round((lo + x / _KM_DERECE / math.cos(math.radians(la)) + 180) % 360 - 180, 4))
             for ad, la, lo, x, y in _MARS_YER]
