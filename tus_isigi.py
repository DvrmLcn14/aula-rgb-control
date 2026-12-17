"""
AULA RGB CONTROL v3.2 - Aula klavyeleri icin on dokuz efekt:
  1) TUS: sadece bastigin tus yanar, birakinca sonerek kaybolur.
  2) KARA DELIK: bastigin tus cekim merkezi olur; cevresindeki isiklar
     halkalar halinde o tusa dogru daralip icine duser, merkezde parlak
     bir cekirdek olusur.
  3) MATRIX: yukaridan asagi yesil kod yagmuru akar; bir tusa bastiginda
     o sutundaki yagmur beyaz baslikli kirmizi bir dalga halinde
     yukari dogru geri seker.
  4) WPM ATESI: yazma hizina (WPM) gore klavye isinir; yavas yazarken buz
     mavisi, hizlandikca turuncu, cok hizli yazarken beyaz/kirmizi nitro
     modu ve tuş altlarindan sacilan kivicimlar.
  5) SIVI: klavye neon siviyla dolu bir yuzey gibi davranir; her tus basisi
     bir damla dalgalanmasi yaratir, dalgalar yayilip kendi kendine durulur.
     Uzerinde yavas bir calma (tilt) hareketi de vardir.
  6) EKOLAYZER: bilgisayardan calan ses FFT ile bas/mid/tiz bantlarina
     ayrilir; klavye soldan saga 14 sutunlu canli bir ses barina donusur.
  7) BAS SOK DALGASI: her bas vurusu klavyenin tam ortasindan (G/H
     arasindan) disari dogru yayilan neon bir sok dalgasi cikarir.
     (G veya H tusuna basmak da bir dalga tetikler.)
  8) BOLUNME: klavye once tek renk (mavi) yanar; her tus basisi
     klavyeyi bastigin tusun hizasindan dort rastgele renk bolgesine
     boler; bolunme cizgileri beyaz yanar. Her basista bolunme yeri
     ve renkler rastgele yenilenir.
  9) ARABA: pixel art kirmizi spor araba klavye uzerinde tus
     pikselleriyle cizilir (kirmizi govde, mavi camlar, gri jantlar).
  10) RASTGELE RENK: klavye tek renk (mavi) baslar; her tus basisi
     tum klavyeyi rastgele yeni bir renge cevirir.
  11) GELISMIS DALGA: basilan tustan dairesel dalgalar disari yayilir;
     dalga ilerledikce renk degistirir, birden cok tus birden cok
     dalga olusturur. Hizi ve yayilma mesafesi ayarlanabilir.
  12) AURORA FLOW: kuzey isiklari gibi yesil/mor/mavi tonlar tuslarin
     uzerinde surekli ve yumusak gecislerle akar.
  13) METEOR YAGMURU: farkli renklerde isik meteorlari klavyenin bir
     ucundan digerine gecer, arkalarinda kisa sureli isik izi birakir.
  14) NEFES (Breathing Gradient): klavye topluca yavasca parlar ve
     kararir; her bolge farkli renkte, kesintisiz gecislerle nefes alir.
  15) ALEV (Fire): turuncu/kirmizi/sari isiklar rastgele hareket eder,
     gercek alev gibi citirdayarak dans eder.
  16) SES TEPKISI: sistem sesine tepki verir; bas yukseldikce isiklar
     guclenir, ritme gore renk degisir.
  17) YILDIZLI GECE: koyu mavi/mor gecede rastgele tuslar aniden parlar,
     sonra yavasca soner (yildiz parlamasi).
  18) DISKO 1: her tus farkli renk, surekli renk degisi.
  19) DISKO 2: klavke tamamen beyaz; basilan tuslar 5 sn boyunca disko.

DALGA uygulamasinin (Apex 3 TKL dalga efekti) Aula WIN60 HE uyarlamasi.

Gerekenler:
    - aula_hid.py bu dosyayla AYNI klasorde olmali
    - pip install GEREKMEZ (sadece Python standart kutuphanesi)
    - Klavye USB kablo ile bagli olmali, Aula Hub KAPALI olmali.

Calistir:  python tus_isigi.py    (ya da baslat.bat)
Ayarlar, ayni klasordeki ayarlar.json dosyasina otomatik kaydedilir.
Uygulama kapaninca klavyenin eski isik ayari geri yuklenir.
"""

import colorsys
import ctypes
import ctypes.wintypes as wt
import json
import math
import os
import queue
import random
import re
import sys
import threading
import time
import tkinter as tk
from collections import deque
from tkinter import colorchooser

from aula_hid import (MAX_TUS, MOD_OZEL, AulaWin60, hid_cihazlarini_listele,
                     klavye_bul)
from ses_motoru import SesMotoru
from guncelleme import (GuncellemeHatasi, guncelleme_kontrol,
                        indir_ve_hazirla, guncelleme_baslat)

SURUM = "v3.2"
# PyInstaller ile paketlendiginde ayarlar exe'nin yanina yazilsin
KLASOR = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))
AYAR_DOSYASI = os.path.join(KLASOR, "ayarlar.json")

VARSAYILAN = {
    "efekt": "tus",             # "tus"/"kara_delik"/"matrix"/"wpm_atesi"/"sivi"/"ekolayzer"/"bas_ripple"/"bolunme"/"araba"/"rastgele"/"dalga"/"aurora"/"meteor"/"nefes"/"alev"/"ses_tepki"/"yildiz"/"disko1"/"disko2"
    "dalga_hizi": 6.0,          # dalganin yayilma hizi (tus/sn)  [sadece dalga efekti]
    "dalga_mesafesi": 6.0,      # dalganin ulastigi azami uzaklik (tus) [sadece dalga efekti]
    "disko_hizi": 1.0,          # disko renk donus hizi carpani [sadece disko efektleri]
    "parlaklik": 100,           # tus isigi parlakligi, yuzde 5-100
    "mod": "gokkusagi",         # "gokkusagi" ya da "sabit"
    "renk": "#00d4ff",          # sabit mod rengi
    "bekleme_acik": False,      # bekleme isigi acik mi
    "bekleme_renk": "#3b1fa3",  # bekleme isigi rengi
    "bekleme_parlaklik": 35,    # bekleme isigi parlakligi, yuzde 1-100
    "omur": 0.45,               # tus birakilinca sonme suresi (sn) [sadece dosyadan degisebilir ama arayuzde de var]
    "fps": 30,                  # kare hizi                       [sadece dosyadan]
}

HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


# ---------------------------- AYARLAR ----------------------------
def ayar_temizle(ayar):
    """Dosyadan gelen bozuk / eski degerleri duzeltir."""
    for k, alt, ust in (
        ("parlaklik", 5, 100),
        ("bekleme_parlaklik", 1, 100),
        ("omur", 0.1, 2.0),
        ("fps", 10, 60),
        ("dalga_hizi", 2.0, 14.0),
        ("dalga_mesafesi", 1.0, 12.0),
        ("disko_hizi", 0.2, 4.0),
    ):
        try:
            v = float(ayar[k])
        except Exception:
            v = VARSAYILAN[k]
        v = max(alt, min(ust, v))
        ayar[k] = int(round(v)) if k.endswith("parlaklik") or k == "fps" else round(v, 2)
    for k in ("renk", "bekleme_renk"):
        if not (isinstance(ayar[k], str) and HEX.match(ayar[k])):
            ayar[k] = VARSAYILAN[k]
    if ayar["mod"] not in ("gokkusagi", "sabit"):
        ayar["mod"] = VARSAYILAN["mod"]
    # Eski adlar: "disko" -> "disko1", "disko_beyaz" -> "disko2"
    if ayar.get("efekt") == "disko":
        ayar["efekt"] = "disko1"
    elif ayar.get("efekt") == "disko_beyaz":
        ayar["efekt"] = "disko2"
    if ayar.get("efekt") not in ("tus", "kara_delik", "matrix", "wpm_atesi", "sivi", "ekolayzer", "bas_ripple", "bolunme", "araba", "rastgele", "dalga", "aurora", "meteor", "nefes", "alev", "ses_tepki", "yildiz", "disko1", "disko2"):
        ayar["efekt"] = VARSAYILAN["efekt"]
    ayar["bekleme_acik"] = bool(ayar["bekleme_acik"])
    return ayar


def ayar_yukle():
    ayar = dict(VARSAYILAN)
    try:
        with open(AYAR_DOSYASI, "r", encoding="utf-8") as f:
            kayitli = json.load(f)
        for k in VARSAYILAN:
            if k in kayitli:
                ayar[k] = kayitli[k]
    except Exception:
        pass
    return ayar_temizle(ayar)


def ayar_kaydet(ayar):
    try:
        with open(AYAR_DOSYASI, "w", encoding="utf-8") as f:
            json.dump(ayar, f, indent=2, ensure_ascii=False)
    except Exception:
        pass


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb_hex(r, g, b):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(v))) for v in (r, g, b))


def lerp(c1, c2, t):
    t = max(0.0, min(1.0, t))
    a, b = hex_rgb(c1), hex_rgb(c2)
    return rgb_hex(*(a[i] + (b[i] - a[i]) * t for i in range(3)))


# ------------------------- TUS KONUMLARI -------------------------
# Aula WIN60 HE'de her tusun LED'i, klavyenin 132 tusluk matrisindeki
# sira numarasiyla (index) cagrilir. Asagidaki tablo, tusun HID kodundan
# (keyValue) bu sira numarasina giden eslemeyi tutar (Aula Hub'dan alindi).
USAGE_TO_INDEX = {
    41: 22,   # Esc
    30: 23, 31: 24, 32: 25, 33: 26, 34: 27, 35: 28, 36: 29, 37: 30, 38: 31, 39: 32,  # 1..0
    45: 33,   # -
    46: 34,   # =
    42: 36,   # Backspace
    43: 44,   # Tab
    20: 45, 26: 46, 8: 47, 21: 48, 23: 49, 28: 50, 24: 51, 12: 52, 18: 53, 19: 54,  # Q W E R T Y U I O P
    47: 55,   # [
    48: 56,   # ]
    49: 58,   # \
    57: 66,   # CapsLock
    4: 68, 22: 69, 7: 70, 9: 71, 10: 72, 11: 73, 13: 74, 14: 75, 15: 76,  # A S D F G H J K L
    51: 77,   # ;
    52: 78,   # '
    40: 80,   # Enter
    225: 88,  # Sol Shift
    29: 90, 27: 91, 6: 92, 25: 93, 5: 94, 17: 95, 16: 96,  # Z X C V B N M
    54: 97,   # ,
    55: 98,   # .
    56: 99,   # /
    229: 100,  # Sag Shift
    224: 110,  # Sol Ctrl
    227: 111,  # Sol Win
    226: 112,  # Sol Alt
    44: 116,  # Space
    230: 119,  # Sag Alt (AltGr)
    101: 120,  # Menu
    228: 121,  # Sag Ctrl
    # 10086 (Fn, index 122) bilgisayara sinyal gondermez, o yuzden eslenemez.
}

# Bilgisayarin (Windows) tuslara verdigi scan code -> HID kodu.
# Scan code tusun fiziksel yerini bildirir; Q/F fark etmez, hep ayni calisir.
SCAN_TO_USAGE = {
    1: 41,  # Esc
    2: 30, 3: 31, 4: 32, 5: 33, 6: 34, 7: 35, 8: 36, 9: 37, 10: 38, 11: 39,  # 1..0
    12: 45, 13: 46, 14: 42,  # - = Backspace
    15: 43,  # Tab
    16: 20, 17: 26, 18: 8, 19: 21, 20: 23, 21: 28, 22: 24, 23: 12, 24: 18, 25: 19,  # Q..
    26: 47, 27: 48, 28: 40,  # [ ] Enter
    43: 49,  # \
    58: 57,  # CapsLock
    30: 4, 31: 22, 32: 7, 33: 9, 34: 10, 35: 11, 36: 13, 37: 14, 38: 15,  # A..
    39: 51, 40: 52,  # ; '
    42: 225,  # Sol Shift
    44: 29, 45: 27, 46: 6, 47: 25, 48: 5, 49: 17, 50: 16,  # Z..
    51: 54, 52: 55, 53: 56,  # , . /
    54: 229,  # Sag Shift
    29: 224,  # Ctrl (sag/sol ayrimini asagidaki VK tablosu yapar)
    56: 226,  # Alt   (sag/sol ayrimini asagidaki VK tablosu yapar)
    57: 44,  # Space
    # WIN68 HE'deki ekstra tuslar (oklar, Insert, Delete, PgUp/PgDn, Home/End)
    71: 74, 72: 82, 73: 75, 75: 80, 77: 79, 79: 104, 80: 81, 81: 78, 82: 73, 83: 76,
    # F satiri (F75 vb.) ve sistem tuslari
    59: 58, 60: 59, 61: 60, 62: 61, 63: 62, 64: 63, 65: 64, 66: 65, 67: 66, 68: 67,
    87: 68, 88: 69, 55: 70, 70: 71, 69: 72,
}

# Sol/sag ayrimli tuslarda Windows'un verdigi VK kodu -> HID kodu.
# (Ctrl/Alt/Shift/Win/Menu tuslari scan code ile tek gorunur, VK ayirir.)
VK_TO_USAGE = {
    0xA0: 225,  # Sol Shift
    0xA1: 229,  # Sag Shift
    0xA2: 224,  # Sol Ctrl
    0xA3: 228,  # Sag Ctrl
    0xA4: 226,  # Sol Alt
    0xA5: 230,  # Sag Alt
    0x5B: 227,  # Sol Win
    0x5C: 231,  # Sag Win (WIN60'ta tus yok; tabloya denk gelmezse isik yanmaz)
    0x5D: 101,  # Menu
}

# Kara delik efekti icin her tusun klavye uzerindeki merkezi (x, y).
# Degerler Aula Hub'daki WIN60 yerlesiminden alindi (birim: piksel).
TUS_KONUM = {
    22: (67.0, 45.0),
    23: (122.0, 45.0),
    24: (177.0, 45.0),
    25: (232.0, 45.0),
    26: (287.0, 45.0),
    27: (342.0, 45.0),
    28: (397.0, 45.0),
    29: (452.0, 45.0),
    30: (507.0, 45.0),
    31: (562.0, 45.0),
    32: (617.0, 45.0),
    33: (672.0, 45.0),
    34: (727.0, 45.0),
    36: (813.5, 45.0),
    44: (81.0, 100.0),
    45: (150.0, 100.0),
    46: (207.0, 100.0),
    47: (260.0, 100.0),
    48: (315.0, 100.0),
    49: (370.0, 100.0),
    50: (425.0, 100.0),
    51: (480.0, 100.0),
    52: (535.0, 100.0),
    53: (590.0, 100.0),
    54: (645.0, 100.0),
    55: (700.0, 100.0),
    56: (755.0, 100.0),
    58: (827.5, 100.0),
    66: (90.5, 155.0),
    68: (169.0, 155.0),
    69: (224.0, 155.0),
    70: (279.0, 155.0),
    71: (334.0, 155.0),
    72: (389.0, 155.0),
    73: (444.0, 155.0),
    74: (499.0, 155.0),
    75: (554.0, 155.0),
    76: (609.0, 155.0),
    77: (664.0, 155.0),
    78: (719.0, 155.0),
    80: (809.5, 155.0),
    88: (102.0, 210.0),
    90: (192.0, 210.0),
    91: (247.0, 210.0),
    92: (302.0, 210.0),
    93: (357.0, 210.0),
    94: (412.0, 210.0),
    95: (467.0, 210.0),
    96: (522.0, 210.0),
    97: (577.0, 210.0),
    98: (632.0, 210.0),
    99: (687.0, 210.0),
    100: (793.5, 210.0),
    110: (76.3, 265.0),
    111: (149.9, 265.0),
    112: (223.4, 265.0),
    116: (419.2, 265.0),
    119: (615.0, 265.0),
    120: (688.6, 265.0),
    121: (762.1, 265.0),
    122: (835.7, 265.0),
}

# Matrix efekti icin her tusun (satir, sutun) konumu. Satir 0..4 (yukaridan asagi).
TUS_SATIR_SUTUN = {
    22: (0, 0), 23: (0, 1), 24: (0, 2), 25: (0, 3), 26: (0, 4), 27: (0, 5),
    28: (0, 6), 29: (0, 7), 30: (0, 8), 31: (0, 9), 32: (0, 10), 33: (0, 11),
    34: (0, 12), 36: (0, 13),
    44: (1, 0), 45: (1, 1), 46: (1, 2), 47: (1, 3), 48: (1, 4), 49: (1, 5),
    50: (1, 6), 51: (1, 7), 52: (1, 8), 53: (1, 9), 54: (1, 10), 55: (1, 11),
    56: (1, 12), 58: (1, 13),
    66: (2, 0), 68: (2, 1), 69: (2, 2), 70: (2, 3), 71: (2, 4), 72: (2, 5),
    73: (2, 6), 74: (2, 7), 75: (2, 8), 76: (2, 9), 77: (2, 10), 78: (2, 11),
    80: (2, 12),
    88: (3, 0), 90: (3, 1), 91: (3, 2), 92: (3, 3), 93: (3, 4), 94: (3, 5),
    95: (3, 6), 96: (3, 7), 97: (3, 8), 98: (3, 9), 99: (3, 10), 100: (3, 11),
    110: (4, 0), 111: (4, 1), 112: (4, 2), 116: (4, 3), 119: (4, 4),
    120: (4, 5), 121: (4, 6), 122: (4, 7),
}

def _yardimci_tablolari_doldur():
    """EQ sutunlari ve Matrix sutunlarini guncel yerlesimden kurar."""
    global EQ_SUTUN_TUS, MATRIX_SUTUN_TUS
    EQ_SUTUN_TUS = {}
    for _idx, (_x, _y) in TUS_KONUM.items():
        _sutun = max(0, min(13, int(round((_x - 67.0) / 55.0))))
        EQ_SUTUN_TUS.setdefault(_sutun, []).append((_idx, TUS_SATIR_SUTUN.get(_idx, (2, 0))[0]))
    for _sutun in EQ_SUTUN_TUS:
        EQ_SUTUN_TUS[_sutun].sort(key=lambda v: -v[1])
    MATRIX_SUTUN_TUS = {}
    for _idx, (_satir, _sutun) in TUS_SATIR_SUTUN.items():
        MATRIX_SUTUN_TUS.setdefault(_sutun, []).append((_idx, _satir))


# Matrix ayarlari
_yardimci_tablolari_doldur()

_VARSAYILAN_YERLESIM = (dict(USAGE_TO_INDEX), dict(TUS_KONUM), dict(TUS_SATIR_SUTUN))


def yerlesim_kur(yerlesim):
    """Klavye modeli degisince tus tablolarini yeniler.
    yerlesim: {index: (HID kodu, satir, sutun, x, y)} ya da None (WIN60)."""
    global USAGE_TO_INDEX, TUS_KONUM, TUS_SATIR_SUTUN
    if yerlesim is None:
        USAGE_TO_INDEX = dict(_VARSAYILAN_YERLESIM[0])
        TUS_KONUM = dict(_VARSAYILAN_YERLESIM[1])
        TUS_SATIR_SUTUN = dict(_VARSAYILAN_YERLESIM[2])
    else:
        USAGE_TO_INDEX = {v[0]: k for k, v in yerlesim.items()}
        TUS_KONUM = {k: (v[3], v[4]) for k, v in yerlesim.items()}
        TUS_SATIR_SUTUN = {k: (v[1], v[2]) for k, v in yerlesim.items()}
    _yardimci_tablolari_doldur()

# Kara delik ayarlari
GRAVITY_RMAX = 4.2    # halkanin basladigi uzaklik (tus genisligi cinsinden)
GRAVITY_PERIYOT = 0.55  # bir halkanin disardan merkeze dusus suresi (sn)
GRAVITY_SIGMA = 0.75  # halkanin kalinligi


def tus_index_bul(vk, scan, extended):
    """Windows tus bilgisinden LED sira numarasini (index) bulur; yoksa None."""
    usage = VK_TO_USAGE.get(vk)
    if usage is None:
        # Jenerik modifier kodlari gelirse extended bayragiyla ayir
        if vk == 0x11:    # VK_CONTROL
            usage = 228 if extended else 224
        elif vk == 0x12:  # VK_MENU (Alt)
            usage = 230 if extended else 226
        elif vk == 0x10:  # VK_SHIFT
            usage = 229 if scan == 54 else 225
        else:
            usage = SCAN_TO_USAGE.get(scan)
    if usage is None:
        return None
    return USAGE_TO_INDEX.get(usage)


def bekleme_rengi(ayar):
    """Bekleme isigi aciksa (R,G,B) float, kapaliysa siyah."""
    if not ayar.get("bekleme_acik"):
        return (0.0, 0.0, 0.0)
    r, g, b = hex_rgb(ayar["bekleme_renk"])
    k = max(0.0, min(1.0, float(ayar["bekleme_parlaklik"]) / 100.0))
    return (r * k, g * k, b * k)


def _taban_arr(ayar):
    """Bekleme isigi rengiyle dolu 396 baytlik bos kare."""
    taban = bekleme_rengi(ayar)
    bas_r, bas_g, bas_b = (min(255, int(c)) for c in taban)
    arr = bytearray(MAX_TUS * 3)
    for i in range(MAX_TUS):
        arr[3 * i] = bas_r
        arr[3 * i + 1] = bas_g
        arr[3 * i + 2] = bas_b
    return arr


def _rand(n):
    """Belirli sayidan her seferinde ayni rastgele degeri uretir (0..1)."""
    x = math.sin(n * 127.1 + 311.7) * 43758.5453
    return x - math.floor(x)


def disko1_karesi(aktif, simdi, ayar, arr):
    """Disko 1: her tus farkli renkte ve surekli renk degistirir."""
    parlaklik = max(0.0, min(1.0, float(ayar["parlaklik"]) / 100.0))
    hiz = max(0.05, float(ayar.get("disko_hizi", 1.0)))
    for i in range(MAX_TUS):
        # Tus indexine gore faz farki -> her tus farkli renk
        # simdi ile hue doner -> surekli renk degisimi
        hue = (i * 0.37 + simdi * 0.30 * hiz) % 1.0
        r, g, b = colorsys.hsv_to_rgb(hue, 1.0, parlaklik)
        arr[3 * i] = int(r * 255)
        arr[3 * i + 1] = int(g * 255)
        arr[3 * i + 2] = int(b * 255)
    return arr


DISKO2_SURE = 5.0  # basilan tusun diskoya devam ettigi sure (sn)


def disko2_karesi(aktif, simdi, ayar, arr):
    """Disko 2: klavye tamamen beyaz; basilan tuslar 5 sn boyunca
    disko gibi hizli renk degistirir, sonra beyaza doner."""
    parlaklik = max(0.0, min(1.0, float(ayar["parlaklik"]) / 100.0))
    hiz = max(0.05, float(ayar.get("disko_hizi", 1.0)))
    beyaz = int(255 * parlaklik)
    for i in range(MAX_TUS):
        arr[3 * i] = beyaz
        arr[3 * i + 1] = beyaz
        arr[3 * i + 2] = beyaz
    for index, (_basla, birak, _renk) in aktif.items():
        if not (0 <= index < MAX_TUS):
            continue
        gecen = 0.0 if birak is None else (simdi - birak)
        if gecen > DISKO2_SURE:
            continue  # 5 sn doldu: beyaz kalir
        hue = (index * 0.37 + simdi * 1.2 * hiz) % 1.0
        r, g, b = colorsys.hsv_to_rgb(hue, 1.0, parlaklik)
        arr[3 * index] = int(r * 255)
        arr[3 * index + 1] = int(g * 255)
        arr[3 * index + 2] = int(b * 255)
    return arr


def matrix_karesi(aktif, simdi, ayar, arr):
    """Matrix yagmuru: her sutunda yukaridan asagi akan yesil damlalar.
    Bir tusa basinca o sutunda beyaz baslikli kirmizi bir dalga yukari seker."""
    omur = max(0.05, float(ayar["omur"]))
    parlaklik = max(0.0, min(1.0, float(ayar["parlaklik"]) / 100.0))
    # --- yesil yagmur (her sutunda 3 damla, farkli hizlarda) ---
    for sutun, tuslar in MATRIX_SUTUN_TUS.items():
        for k in range(3):
            tohum = sutun * 17 + k * 131 + 7
            periyot = 1.9 + _rand(tohum) * 1.6
            baslangic = _rand(tohum + 999)
            tau = ((simdi / periyot) + baslangic) % 1.0
            bas_satir = -1.5 + tau * 8.0  # damla basi: -1.5 (ustte) .. 6.5 (altta)
            iz_uzunlugu = 2.4
            for idx, satir in tuslar:
                arkada = bas_satir - satir
                if 0.0 <= arkada < iz_uzunlugu:
                    siddet = (1.0 - arkada / iz_uzunlugu) ** 1.6
                    beyaz = math.exp(-(arkada * arkada) / (2 * 0.5 ** 2))
                    cr = 0 + (190 - 0) * beyaz
                    cg = 255
                    cb = 70 + (190 - 70) * beyaz
                    v = siddet * parlaklik
                    arr[3 * idx] = min(255, arr[3 * idx] + int(cr * v))
                    arr[3 * idx + 1] = min(255, arr[3 * idx + 1] + int(cg * v))
                    arr[3 * idx + 2] = min(255, arr[3 * idx + 2] + int(cb * v))
    # --- basinca yukari seken kirmizi/beyaz dalga ---
    for index, (basla, birak, _renk) in aktif.items():
        konum = TUS_SATIR_SUTUN.get(index)
        if konum is None:
            continue
        bas_satir_tus, sutun = konum
        if birak is None:
            zarf = 1.0
        else:
            zarf = math.exp(-(simdi - birak) / omur)
        if zarf < 0.01:
            continue
        yas = max(0.0, simdi - basla)
        dalga_satir = bas_satir_tus - yas / 0.11  # satir basina 0.11 sn yukari
        for idx, satir in MATRIX_SUTUN_TUS.get(sutun, []):
            if satir > bas_satir_tus:
                continue  # basilan yerin altindaki tuslar etkilenmez
            arkada = satir - dalga_satir
            if arkada < -0.6:
                continue  # dalga henuz bu tusa ulasmadi
            beyaz = math.exp(-(arkada * arkada) / (2 * 0.45 ** 2))
            if arkada < 0:
                siddet = beyaz  # dalganin basligi bir ust tusu de aydinlatir
            else:
                siddet = math.exp(-arkada / 1.6) if arkada > 0.5 else 1.0
            cr = 255
            cg = 20 + (255 - 20) * beyaz
            cb = 20 + (255 - 20) * beyaz
            v = siddet * zarf * parlaklik
            arr[3 * idx] = min(255, arr[3 * idx] + int(cr * v))
            arr[3 * idx + 1] = min(255, arr[3 * idx + 1] + int(cg * v))
            arr[3 * idx + 2] = min(255, arr[3 * idx + 2] + int(cb * v))
    return arr


def kara_delik_karesi(aktif, simdi, ayar, arr):
    """Kara delik efekti: her aktif tus bir cekim merkezidir.
    Cevredeki tuslarin isigi, daralan halkalar halinde merkeze duser;
    merkezde sicak (beyaza kayan) parlak bir cekirdek olusur.
    Tus basiliyken halka surekli beslenir, birakilinca sonerek kapanir."""
    omur = max(0.05, float(ayar["omur"]))
    parlaklik = max(0.0, min(1.0, float(ayar["parlaklik"]) / 100.0))
    for index, (basla, birak, (r, g, b)) in aktif.items():
        merkez = TUS_KONUM.get(index)
        if merkez is None:
            continue
        if birak is None:
            zarf = 1.0
        else:
            zarf = math.exp(-(simdi - birak) / omur)
        if zarf < 0.01:
            continue
        yas = max(0.0, simdi - basla)
        for tus, (x, y) in TUS_KONUM.items():
            dx = (x - merkez[0]) / 55.0
            dy = (y - merkez[1]) / 55.0
            d = math.hypot(dx, dy)
            siddet = 0.0
            # Iki halka: disaridan merkeze dogru daralarak duserler
            for faz in (0.0, 0.5):
                faz_deger = ((yas / GRAVITY_PERIYOT) + faz) % 1.0
                yaricap = GRAVITY_RMAX * (1.0 - faz_deger)
                fark = d - yaricap
                siddet += math.exp(-(fark * fark) / (2 * GRAVITY_SIGMA ** 2))
            siddet *= 0.75
            # Merkeze yaklastikca artan cekirdek parlakligi
            siddet += 0.85 * math.exp(-d / 1.4)
            # Cekirdek beyaza kayar (sicak merkez izlenimi)
            beyaz = 0.85 * math.exp(-d * 1.4)
            cr = r + (255 - r) * beyaz
            cg = g + (255 - g) * beyaz
            cb = b + (255 - b) * beyaz
            v = siddet * zarf * parlaklik
            arr[3 * tus] = min(255, arr[3 * tus] + int(cr * v))
            arr[3 * tus + 1] = min(255, arr[3 * tus + 1] + int(cg * v))
            arr[3 * tus + 2] = min(255, arr[3 * tus + 2] + int(cb * v))
    return arr


# WPM sayimina dahil edilmeyen tuslar (degistirici tuslar)
WPM_HARIC_INDEX = {66, 88, 100, 110, 111, 112, 119, 120, 121}

# Sicaklik (0..1) -> renk duraklari: buz mavisi -> mor -> turuncu -> kirmizi
SICAKLIK_DURAKLARI = [
    (0.00, (70, 180, 255)),
    (0.30, (150, 90, 255)),
    (0.55, (255, 140, 0)),
    (0.80, (255, 40, 0)),
    (1.00, (255, 90, 40)),
]


def sicaklik_rengi(sicaklik):
    s = max(0.0, min(1.0, float(sicaklik)))
    for i in range(len(SICAKLIK_DURAKLARI) - 1):
        s0, c0 = SICAKLIK_DURAKLARI[i]
        s1, c1 = SICAKLIK_DURAKLARI[i + 1]
        if s <= s1 or i == len(SICAKLIK_DURAKLARI) - 2:
            t = 0.0 if s1 == s0 else max(0.0, min(1.0, (s - s0) / (s1 - s0)))
            return tuple(int(c0[j] + (c1[j] - c0[j]) * t) for j in range(3))
    return SICAKLIK_DURAKLARI[-1][1]


def wpm_karesi(aktif, simdi, ayar, arr):
    """WPM Atesi: tum klavye sicaklik renginde parlar; basilan tus sicak
    beyaza cakar, cevresi hale olarak parlar. Sicaklik yuksekse basilan
    tuslarin altindan beyaz/kirmizi kivicimlar sacilir (nitro)."""
    omur = max(0.05, float(ayar["omur"]))
    parlaklik = max(0.0, min(1.0, float(ayar["parlaklik"]) / 100.0))
    sicaklik = max(0.0, min(1.0, float(ayar.get("_sicaklik", 0.0))))
    taban_renk = sicaklik_rengi(sicaklik)
    taban_siddet = (0.22 + 0.55 * sicaklik) * parlaklik
    for idx in TUS_KONUM:
        arr[3 * idx] = min(255, arr[3 * idx] + int(taban_renk[0] * taban_siddet))
        arr[3 * idx + 1] = min(255, arr[3 * idx + 1] + int(taban_renk[1] * taban_siddet))
        arr[3 * idx + 2] = min(255, arr[3 * idx + 2] + int(taban_renk[2] * taban_siddet))

    merkezler = []
    for index, (_basla, birak, _renk) in aktif.items():
        konum = TUS_KONUM.get(index)
        if konum is None:
            continue
        zarf = 1.0 if birak is None else math.exp(-(simdi - birak) / omur)
        if zarf < 0.01:
            continue
        merkezler.append((konum, birak))
        for idx, (x, y) in TUS_KONUM.items():
            d = math.hypot((x - konum[0]) / 55.0, (y - konum[1]) / 55.0)
            if idx == index:
                beyaz = 0.35 + 0.65 * sicaklik
                cr = taban_renk[0] + (255 - taban_renk[0]) * beyaz
                cg = taban_renk[1] + (255 - taban_renk[1]) * beyaz
                cb = taban_renk[2] + (255 - taban_renk[2]) * beyaz
                v = zarf * parlaklik
                arr[3 * idx] = min(255, arr[3 * idx] + int(cr * v))
                arr[3 * idx + 1] = min(255, arr[3 * idx + 1] + int(cg * v))
                arr[3 * idx + 2] = min(255, arr[3 * idx + 2] + int(cb * v))
            elif d <= 3.2:
                halo = math.exp(-d / 1.2) * 0.45 * (0.35 + 0.65 * sicaklik)
                v = halo * zarf * parlaklik
                arr[3 * idx] = min(255, arr[3 * idx] + int(taban_renk[0] * v))
                arr[3 * idx + 1] = min(255, arr[3 * idx + 1] + int(taban_renk[1] * v))
                arr[3 * idx + 2] = min(255, arr[3 * idx + 2] + int(taban_renk[2] * v))

    # Nitro kivicimlari: sicaklik yuksekse basilan tuslarin cevresi citirlar
    if sicaklik > 0.75 and merkezler:
        nitro = min(1.0, (sicaklik - 0.75) / 0.25)
        kova = int(simdi * 12)
        merkezler_taze = [k for k, birak in merkezler if birak is None or simdi - birak < 0.6]
        if merkezler_taze:
            esik = 0.92 - 0.35 * nitro
            for idx, (x, y) in TUS_KONUM.items():
                dmin = min(
                    math.hypot((x - kx) / 55.0, (y - ky) / 55.0)
                    for (kx, ky) in merkezler_taze
                )
                if dmin > 2.6:
                    continue
                r = _rand(idx * 7919 + kova * 101 + 13)
                if r <= esik:
                    continue
                guc = (r - esik) / max(1e-9, 1.0 - esik)
                beyaz = guc ** 2
                cr = 255
                cg = int(50 + (255 - 50) * beyaz)
                cb = int(255 * beyaz)
                v = guc * nitro * parlaklik * (1.0 - dmin / 3.2)
                arr[3 * idx] = min(255, arr[3 * idx] + int(cr * v))
                arr[3 * idx + 1] = min(255, arr[3 * idx + 1] + int(cg * v))
                arr[3 * idx + 2] = min(255, arr[3 * idx + 2] + int(cb * v))
    return arr


# Sivi yuksekligi (0..1) -> renk: koyu mavi -> neon camgobegi -> nane -> beyaz
SIVI_RENKLERI = [
    (0.00, (0, 10, 45)),
    (0.30, (0, 60, 160)),
    (0.55, (0, 190, 255)),
    (0.80, (60, 255, 190)),
    (1.05, (255, 255, 255)),
]


def sivi_rengi(h):
    h = max(0.0, min(1.05, float(h)))
    for i in range(len(SIVI_RENKLERI) - 1):
        s0, c0 = SIVI_RENKLERI[i]
        s1, c1 = SIVI_RENKLERI[i + 1]
        if h <= s1 or i == len(SIVI_RENKLERI) - 2:
            t = 0.0 if s1 == s0 else max(0.0, min(1.0, (h - s0) / (s1 - s0)))
            return tuple(c0[j] + (c1[j] - c0[j]) * t for j in range(3))
    return SIVI_RENKLERI[-1][1]


def sivi_karesi(aktif, simdi, ayar, arr):
    """Sivi yuzeyi: sakin halde yavasca calkanan neon bir sivi; her tus
    basisi bir damla dusurur, dalga halkalari yayilir ve bir sure sonra
    sivi kendi kendine durulur. Tus basili tutulursa damlalar surer."""
    parlaklik = max(0.0, min(1.0, float(ayar["parlaklik"]) / 100.0))
    # Damla listesi: (merkez_index, dusus_zamani, renk)
    damlalar = []
    for index, (basla, birak, renk) in aktif.items():
        if index not in TUS_KONUM:
            continue
        son = birak if birak is not None else simdi
        k = 0
        while k < 40:
            dz = basla + k * 0.38
            if dz > son + 1e-9:
                break
            if simdi - dz < 3.2:
                damlalar.append((index, dz, renk))
            k += 1
    for idx, (x, y) in TUS_KONUM.items():
        satir = TUS_SATIR_SUTUN.get(idx, (2, 7))[0]
        # Sakin sivi: satir derinligi + yavas calma (tilt)
        h = 0.30 + 0.03 * satir + 0.07 * math.sin(0.8 * simdi + (x - 450) / 250.0 + satir * 0.3)
        dalga = 0.0
        renk_toplam = [0.0, 0.0, 0.0]
        for merkez, dz, renk in damlalar:
            kx, ky = TUS_KONUM[merkez]
            d = math.hypot((x - kx) / 55.0, (y - ky) / 55.0)
            yas = simdi - dz
            if yas < 0:
                continue
            zarf = math.exp(-yas / 0.85)
            yaricap = 3.2 * yas
            katki = zarf * (
                math.exp(-((d - yaricap) ** 2) / (2 * 0.5 ** 2))
                + 0.6 * math.exp(-((d - yaricap * 0.62) ** 2) / (2 * 0.5 ** 2))
                + 0.7 * math.exp(-d / 0.9) * math.exp(-yas / 0.25)
            )
            dalga += katki
            renk_toplam[0] += renk[0] * katki
            renk_toplam[1] += renk[1] * katki
            renk_toplam[2] += renk[2] * katki
        h += dalga * 0.55
        r, g, b = sivi_rengi(h)
        if dalga > 0.01:
            # Dalganin rengi, basinca secilen tus rengiyle harmanlanir
            m = min(0.55, dalga * 0.35)
            r += (renk_toplam[0] / dalga - r) * m
            g += (renk_toplam[1] / dalga - g) * m
            b += (renk_toplam[2] / dalga - b) * m
        arr[3 * idx] = min(255, arr[3 * idx] + int(r * parlaklik))
        arr[3 * idx + 1] = min(255, arr[3 * idx + 1] + int(g * parlaklik))
        arr[3 * idx + 2] = min(255, arr[3 * idx + 2] + int(b * parlaklik))
    return arr


# Ekolayzer sutunlari: tus merkezlerinin x konumuna gore 14 sanal sutun
EQ_SUTUN_TUS = {}
for _idx, (_x, _y) in TUS_KONUM.items():
    _sutun = max(0, min(13, int(round((_x - 67.0) / 55.0))))
    EQ_SUTUN_TUS.setdefault(_sutun, []).append((_idx, TUS_SATIR_SUTUN.get(_idx, (2, 7))[0]))
for _sutun in EQ_SUTUN_TUS:
    EQ_SUTUN_TUS[_sutun].sort(key=lambda v: -v[1])  # en alttaki satirdan yukari

# Ekolayzer sutun renkleri: soldan saga spektrum kusagi
EQ_RENKLERI = [
    (0.00, (255, 60, 0)),
    (0.30, (255, 200, 0)),
    (0.55, (80, 255, 120)),
    (0.80, (0, 200, 255)),
    (1.00, (190, 130, 255)),
]


def _durak_rengi(duraklar, t):
    t = max(0.0, min(1.0, float(t)))
    for i in range(len(duraklar) - 1):
        s0, c0 = duraklar[i]
        s1, c1 = duraklar[i + 1]
        if t <= s1 or i == len(duraklar) - 2:
            k = 0.0 if s1 == s0 else max(0.0, min(1.0, (t - s0) / (s1 - s0)))
            return tuple(c0[j] + (c1[j] - c0[j]) * k for j in range(3))
    return duraklar[-1][1]


def ekolayzer_karesi(aktif, simdi, ayar, arr):
    """Ekolayzer: 14 sutun, her sutun bir frekans bandinin baridir.
    Barlar en alttan yukari dolar; beyaz nokta tepe seviyeyi isaretler."""
    parlaklik = max(0.0, min(1.0, float(ayar["parlaklik"]) / 100.0))
    veriler = ayar.get("_eq") or ([0.0] * 14, [0.0] * 14)
    seviyeler, tepeler = veriler[0], veriler[1]
    for sutun in range(14):
        tuslar = EQ_SUTUN_TUS.get(sutun, [])
        if not tuslar or sutun >= len(seviyeler):
            continue
        renk = _durak_rengi(EQ_RENKLERI, sutun / 13.0)
        n = len(tuslar)
        seviye = max(0.0, min(1.0, float(seviyeler[sutun])))
        yanan = int(round(seviye * n))
        for j, (idx, _satir) in enumerate(tuslar):
            if j < yanan:
                oran = (j / max(1, yanan - 1)) if yanan > 1 else 1.0
                v = (0.45 + 0.55 * oran) * parlaklik
                arr[3 * idx] = min(255, arr[3 * idx] + int(renk[0] * v))
                arr[3 * idx + 1] = min(255, arr[3 * idx + 1] + int(renk[1] * v))
                arr[3 * idx + 2] = min(255, arr[3 * idx + 2] + int(renk[2] * v))
        if sutun < len(tepeler):
            tepe_satir = int(round(max(0.0, min(1.0, float(tepeler[sutun]))) * n))
            if 0 < tepe_satir <= n and tepe_satir - 1 >= yanan:
                idx = tuslar[tepe_satir - 1][0]
                v = 0.75 * parlaklik
                arr[3 * idx] = min(255, arr[3 * idx] + int(255 * v))
                arr[3 * idx + 1] = min(255, arr[3 * idx + 1] + int(255 * v))
                arr[3 * idx + 2] = min(255, arr[3 * idx + 2] + int(255 * v))
    return arr


def bas_ripple_karesi(aktif, simdi, ayar, arr):
    """Bas Sok Dalgasi: her vurusta G/H arasindaki merkezden disari
    yayilan neon halkalar. Halkalar genisledikce sonerek kaybolur."""
    parlaklik = max(0.0, min(1.0, float(ayar["parlaklik"]) / 100.0))
    gx, gy = TUS_KONUM[72]
    hx, hy = TUS_KONUM[73]
    merkez_x, merkez_y = (gx + hx) / 2.0, (gy + hy) / 2.0
    for basla, renk in ayar.get("_ripples", []):
        yas = simdi - basla
        if yas < 0 or yas > 1.4:
            continue
        zarf = math.exp(-yas / 0.65)
        yaricap = 7.5 * yas
        for idx, (x, y) in TUS_KONUM.items():
            d = math.hypot((x - merkez_x) / 55.0, (y - merkez_y) / 55.0)
            halka = (
                math.exp(-((d - yaricap) ** 2) / (2 * 0.55 ** 2))
                + 0.55 * math.exp(-((d - yaricap * 0.68) ** 2) / (2 * 0.5 ** 2))
            )
            if halka < 0.01:
                continue
            beyaz = math.exp(-((d - yaricap) ** 2) / (2 * 0.45 ** 2))
            cr = renk[0] + (255 - renk[0]) * beyaz * 0.7
            cg = renk[1] + (255 - renk[1]) * beyaz * 0.7
            cb = renk[2] + (255 - renk[2]) * beyaz * 0.7
            v = halka * zarf * parlaklik
            arr[3 * idx] = min(255, arr[3 * idx] + int(cr * v))
            arr[3 * idx + 1] = min(255, arr[3 * idx + 1] + int(cg * v))
            arr[3 * idx + 2] = min(255, arr[3 * idx + 2] + int(cb * v))
        if yas < 0.2:  # merkezde (G/H) sicak bir flash
            v = (1.0 - yas / 0.2) * zarf * parlaklik
            for idx in (72, 73):
                arr[3 * idx] = min(255, arr[3 * idx] + int(255 * v))
                arr[3 * idx + 1] = min(255, arr[3 * idx + 1] + int(255 * v))
                arr[3 * idx + 2] = min(255, arr[3 * idx + 2] + int(255 * v))
    return arr


def _varsayilan_bolunme():
    """Baslangicta klavye tek renk (full mavi) yanar; bolunme henuz yok.
    Ilk tus basilinda klavye bastilan noktadan rastgele renklerle bolunur."""
    pal = [(0, 110, 255)] * 4
    return {
        "x": 416.5, "y": 155.0, "satir": -1, "sutun": -1,
        "pal": list(pal), "zaman": 0.0,
        "onceki": {"x": 416.5, "y": 155.0, "satir": -1, "sutun": -1, "pal": list(pal)},
    }


def _bolunme_rengi(bol, idx, x, y):
    satir, sutun = TUS_SATIR_SUTUN.get(idx, (2, 6))
    if satir == bol["satir"] or sutun == bol["sutun"]:
        return (255, 255, 255)  # bolunme cizgisi
    sx = 0 if x < bol["x"] else 1
    sy = 0 if y < bol["y"] else 1
    return bol["pal"][sy * 2 + sx]


def bolunme_karesi(aktif, simdi, ayar, arr):
    """Bolunme: klavye son basilan tusun hizasindan dort renk bolgesine
    bolunur. Yeni bolunmeye gecis 0.3 sn'de yumusakca harmanlanir;
    bolunme cizgileri beyaz yanar, basilan tus beyaz cakar."""
    parlaklik = max(0.0, min(1.0, float(ayar["parlaklik"]) / 100.0))
    bol = ayar.get("_bolunme") or _varsayilan_bolunme()
    f = max(0.0, min(1.0, (simdi - bol.get("zaman", 0.0)) / 0.30))
    f = f * f * (3 - 2 * f)  # smoothstep
    onceki = bol.get("onceki") or bol
    for idx, (x, y) in TUS_KONUM.items():
        r_new, g_new, b_new = _bolunme_rengi(bol, idx, x, y)
        if f < 1.0:
            r_old, g_old, b_old = _bolunme_rengi(onceki, idx, x, y)
            r = r_old + (r_new - r_old) * f
            g = g_old + (g_new - g_old) * f
            b = b_old + (b_new - b_old) * f
        else:
            r, g, b = r_new, g_new, b_new
        arr[3 * idx] = min(255, arr[3 * idx] + int(r * parlaklik))
        arr[3 * idx + 1] = min(255, arr[3 * idx + 1] + int(g * parlaklik))
        arr[3 * idx + 2] = min(255, arr[3 * idx + 2] + int(b * parlaklik))
    # Basilan tusun flasi
    omur = max(0.05, float(ayar["omur"]))
    for index, (_basla, birak, _renk) in aktif.items():
        if index not in TUS_KONUM:
            continue
        zarf = 1.0 if birak is None else math.exp(-(simdi - birak) / omur)
        if zarf < 0.01:
            continue
        v = zarf * parlaklik
        arr[3 * index] = min(255, arr[3 * index] + int(255 * 0.7 * v))
        arr[3 * index + 1] = min(255, arr[3 * index + 1] + int(255 * 0.7 * v))
        arr[3 * index + 2] = min(255, arr[3 * index + 2] + int(255 * 0.7 * v))
    return arr


# Araba pixel arti: her satir klavyenin bir sira tusuna karsilik gelir.
# R=kirmizi govde, K=siyah (kontur/tekerlek), B=mavi cam, G=gri jant, W=beyaz far, .=kapali
ARABA_SATIRLARI = [
    ".....KKBBK....",
    "KK.KRKBBBK....",
    "K.KRKKRRRKKKW",
    ".KRKGKRRRKGK",
    "KKKKKKKKKK",
]
ARABA_RENK = {
    "R": (255, 0, 0),
    "K": (55, 55, 55),
    "B": (130, 200, 255),
    "G": (175, 175, 175),
    "W": (255, 255, 255),
}


def araba_karesi(aktif, simdi, ayar, arr):
    """Araba: pixel art araba tus pikselleriyle cizilir (sabit goruntu)."""
    parlaklik = max(0.0, min(1.0, float(ayar["parlaklik"]) / 100.0))
    for idx, (satir, sutun) in TUS_SATIR_SUTUN.items():
        satir_str = ARABA_SATIRLARI[satir] if satir < len(ARABA_SATIRLARI) else ""
        if sutun >= len(satir_str):
            continue
        renk = ARABA_RENK.get(satir_str[sutun])
        if renk is None:
            continue
        arr[3 * idx] = min(255, arr[3 * idx] + int(renk[0] * parlaklik))
        arr[3 * idx + 1] = min(255, arr[3 * idx + 1] + int(renk[1] * parlaklik))
        arr[3 * idx + 2] = min(255, arr[3 * idx + 2] + int(renk[2] * parlaklik))
    return arr


def rastgele_karesi(aktif, simdi, ayar, arr):
    """Rastgele Renk: klavyenin tamami tek renk yanar (baslangicta mavi).
    Her tus basisi tum klavyeyi rastgele yeni bir renge cevirir;
    gecis 0.35 sn'de yumusakca harmanlanir."""
    parlaklik = max(0.0, min(1.0, float(ayar["parlaklik"]) / 100.0))
    veri = ayar.get("_rastgele") or {"renk": (0, 110, 255), "onceki": (0, 110, 255), "zaman": 0.0}
    f = max(0.0, min(1.0, (simdi - veri.get("zaman", 0.0)) / 0.35))
    f = f * f * (3 - 2 * f)
    eski, yeni = veri.get("onceki", veri["renk"]), veri["renk"]
    r = int(eski[0] + (yeni[0] - eski[0]) * f)
    g = int(eski[1] + (yeni[1] - eski[1]) * f)
    b = int(eski[2] + (yeni[2] - eski[2]) * f)
    for idx in TUS_KONUM:
        arr[3 * idx] = min(255, arr[3 * idx] + int(r * parlaklik))
        arr[3 * idx + 1] = min(255, arr[3 * idx + 1] + int(g * parlaklik))
        arr[3 * idx + 2] = min(255, arr[3 * idx + 2] + int(b * parlaklik))
    return arr


def dalga_karesi(aktif, simdi, ayar, arr):
    """Gelismis Dalga: basilan tustan dairesel halkalar disari yayilir.
    Dalga ilerledikce renk hue kaymasiyla degisir; birden cok basma,
    birden cok dalga demektir. Hiz/mesafe ayarlardan alinir."""
    parlaklik = max(0.0, min(1.0, float(ayar["parlaklik"]) / 100.0))
    hiz = max(0.5, float(ayar.get("dalga_hizi", 6.0)))
    mesafe = max(0.5, float(ayar.get("dalga_mesafesi", 6.0)))
    for index, (basla, _birak, renk) in aktif.items():
        konum = TUS_KONUM.get(index)
        if konum is None:
            continue
        yas = simdi - basla
        if yas < 0:
            continue
        yaricap = hiz * yas
        if yaricap > mesafe * 1.6 + 2.0:
            continue
        h0, s0, v0 = colorsys.rgb_to_hsv(renk[0] / 255.0, renk[1] / 255.0, renk[2] / 255.0)
        for idx, (x, y) in TUS_KONUM.items():
            d = math.hypot((x - konum[0]) / 55.0, (y - konum[1]) / 55.0)
            siddet = 0.0
            for kat, gen in ((1.0, 0.6), (0.62, 0.5)):
                rr = yaricap * kat
                if rr > mesafe + 1.5:
                    continue
                # Mesafe sonuna yaklasinca halka soner
                rz = max(0.0, min(1.0, 1.0 - max(0.0, rr / mesafe - 0.8) / 0.2))
                fark = d - rr
                siddet += kat * rz * math.exp(-(fark * fark) / (2 * gen * gen))
            if idx == index:
                siddet += 1.2 * math.exp(-yas / 0.35)  # basilan tusta flash
            if siddet < 0.01:
                continue
            # Renk ilerledikce hue kaydirarak degisir
            cr, cg, cb = colorsys.hsv_to_rgb((h0 + d * 0.055) % 1.0, s0, v0)
            v = siddet * parlaklik * math.exp(-yas / 2.5)
            arr[3 * idx] = min(255, arr[3 * idx] + int(cr * 255 * v))
            arr[3 * idx + 1] = min(255, arr[3 * idx + 1] + int(cg * 255 * v))
            arr[3 * idx + 2] = min(255, arr[3 * idx + 2] + int(cb * 255 * v))
    return arr


# Aurora renkleri: koyu lacivert -> mavi -> camgobegi -> yesil -> mor -> pembe
AURORA_RENKLERI = [
    (0.00, (25, 0, 70)),
    (0.30, (0, 70, 230)),
    (0.50, (0, 200, 255)),
    (0.70, (50, 255, 150)),
    (0.88, (170, 80, 255)),
    (1.00, (255, 110, 220)),
]


def aurora_karesi(aktif, simdi, ayar, arr):
    """Aurora Flow: yesil/mor/mavi tonlar tuslarin uzerinde perde perde
    akar; surekli ve yumusak renk gecisleri vardir. Basilan tus beyaz
    bir flasla parlar."""
    parlaklik = max(0.0, min(1.0, float(ayar["parlaklik"]) / 100.0))
    for idx, (x, y) in TUS_KONUM.items():
        perde = math.sin(x * 0.011 - simdi * 0.9 + 1.8 * math.sin(y * 0.018 + simdi * 0.45))
        dalga = math.sin((x + y) * 0.006 + simdi * 0.35)
        v = 0.5 + 0.32 * perde + 0.18 * dalga
        v = max(0.0, min(1.0, v))
        r, g, b = _durak_rengi(AURORA_RENKLERI, v)
        siddet = (0.55 + 0.45 * v) * parlaklik
        arr[3 * idx] = min(255, arr[3 * idx] + int(r * siddet))
        arr[3 * idx + 1] = min(255, arr[3 * idx + 1] + int(g * siddet))
        arr[3 * idx + 2] = min(255, arr[3 * idx + 2] + int(b * siddet))
    # Basilan tus flasi
    omur = max(0.05, float(ayar["omur"]))
    for index, (_basla, birak, _renk) in aktif.items():
        if index not in TUS_KONUM:
            continue
        zarf = 1.0 if birak is None else math.exp(-(simdi - birak) / omur)
        if zarf < 0.01:
            continue
        v = zarf * 0.6 * parlaklik
        arr[3 * index] = min(255, arr[3 * index] + int(255 * v))
        arr[3 * index + 1] = min(255, arr[3 * index + 1] + int(255 * v))
        arr[3 * index + 2] = min(255, arr[3 * index + 2] + int(255 * v))
    return arr


METEOR_ARALIK = 0.55  # saniye - meteorlarin dusus sikligi (temel)


def _meteor_uret(k):
    """k. meteorun ozelliklerini deterministik olarak uretir.
    Dondurur: (dogus_zamani, baslangic_x, vx, vy, renk, iz_uzunlugu_px).
    Meteor klavyenin ustunden baslar, asagi dogru capraz ilerler."""
    dogus = k * METEOR_ARALIK + _rand(k * 17 + 1) * 0.35
    x0 = 40.0 + _rand(k * 5 + 2) * 820.0
    aci = math.radians(-35.0 + _rand(k * 7 + 3) * 70.0)
    hiz = (6.5 + _rand(k * 11 + 5) * 5.0) * 55.0  # piksel/sn
    vx = math.sin(aci) * hiz
    vy = math.cos(aci) * hiz
    hue = _rand(k * 3 + 11)
    r, g, b = colorsys.hsv_to_rgb(hue, 1.0, 1.0)
    renk = (int(r * 255), int(g * 255), int(b * 255))
    iz = (3.5 + _rand(k * 13 + 7) * 2.5) * 55.0
    return dogus, x0, vx, vy, renk, iz


def meteor_karesi(aktif, simdi, ayar, arr):
    """Meteor Yagmuru: farkli renklerde meteorlar klavyenin bir ucundan
    digerine gecer; her biri arkasinda sonerek kaybolan isik izi birakir.
    Basilan tus beyaz flasla parlar."""
    parlaklik = max(0.0, min(1.0, float(ayar["parlaklik"]) / 100.0))
    k_son = int(simdi // METEOR_ARALIK) + 1
    k_ilk = max(0, int((simdi - 1.8) // METEOR_ARALIK) - 1)
    for k in range(k_ilk, k_son + 1):
        dogus, x0, vx, vy, renk, iz = _meteor_uret(k)
        yas = simdi - dogus
        if yas < 0 or yas > 1.8:
            continue
        hiz_toplam = math.hypot(vx, vy)
        if hiz_toplam < 1e-6:
            continue
        ux, uy = vx / hiz_toplam, vy / hiz_toplam
        hx, hy = x0 + vx * yas, -30.0 + vy * yas
        tx, ty = hx - ux * iz, hy - uy * iz
        dx, dy = hx - tx, hy - ty
        uzunluk2 = dx * dx + dy * dy
        if uzunluk2 < 1e-9:
            continue
        for idx, (x, y) in TUS_KONUM.items():
            u = ((x - tx) * dx + (y - ty) * dy) / uzunluk2
            if u < -0.15 or u > 1.3:
                continue
            uc = max(0.0, min(1.0, u))
            px = tx + uc * dx
            py = ty + uc * dy
            perp = math.hypot(x - px, y - py) / 55.0
            if perp > 2.2:
                continue
            siddet = math.exp(-(perp * perp) / (2 * 0.55 ** 2)) * (uc ** 1.3)
            if siddet < 0.01:
                continue
            # Baslik beyaza kayar, iz meteorun rengini tasir
            beyaz = (uc ** 3) * 0.7
            cr = renk[0] + (255 - renk[0]) * beyaz
            cg = renk[1] + (255 - renk[1]) * beyaz
            cb = renk[2] + (255 - renk[2]) * beyaz
            v = siddet * parlaklik
            arr[3 * idx] = min(255, arr[3 * idx] + int(cr * v))
            arr[3 * idx + 1] = min(255, arr[3 * idx + 1] + int(cg * v))
            arr[3 * idx + 2] = min(255, arr[3 * idx + 2] + int(cb * v))
    # Basilan tus flasi
    omur = max(0.05, float(ayar["omur"]))
    for index, (_basla, birak, _renk) in aktif.items():
        if index not in TUS_KONUM:
            continue
        zarf = 1.0 if birak is None else math.exp(-(simdi - birak) / omur)
        if zarf < 0.01:
            continue
        v = zarf * 0.6 * parlaklik
        arr[3 * index] = min(255, arr[3 * index] + int(255 * v))
        arr[3 * index + 1] = min(255, arr[3 * index + 1] + int(255 * v))
        arr[3 * index + 2] = min(255, arr[3 * index + 2] + int(255 * v))
    return arr


def _tus_flasi(aktif, simdi, ayar, arr, guc=0.6):
    """Basilan tuslara beyaz flas ekler (ortak yardimci)."""
    parlaklik = max(0.0, min(1.0, float(ayar["parlaklik"]) / 100.0))
    omur = max(0.05, float(ayar["omur"]))
    for index, (_basla, birak, _renk) in aktif.items():
        if index not in TUS_KONUM:
            continue
        zarf = 1.0 if birak is None else math.exp(-(simdi - birak) / omur)
        if zarf < 0.01:
            continue
        v = zarf * guc * parlaklik
        arr[3 * index] = min(255, arr[3 * index] + int(255 * v))
        arr[3 * index + 1] = min(255, arr[3 * index + 1] + int(255 * v))
        arr[3 * index + 2] = min(255, arr[3 * index + 2] + int(255 * v))
    return arr


NEFES_RENKLERI = [
    (0, 200, 255),    # camgobegi
    (60, 255, 150),   # yesil
    (170, 80, 255),   # mor
    (255, 80, 200),   # pembe
]


def nefes_karesi(aktif, simdi, ayar, arr):
    """Renkli Nefes: klavye bolge bolge yavasca parlayip kararir.
    Her bolge farkli renkte ve farkli fazda nefes alir; gecisler sinussel
    oldugu icin kesintisiz ve yumusaktir."""
    parlaklik = max(0.0, min(1.0, float(ayar["parlaklik"]) / 100.0))
    for idx, (x, y) in TUS_KONUM.items():
        sutun = TUS_SATIR_SUTUN.get(idx, (2, 6))[1]
        bolge = min(3, sutun * 4 // 14)
        faz = simdi * (2 * math.pi / 5.0) - bolge * 0.9 - x * 0.0015
        nefes = 0.5 + 0.5 * math.sin(faz)
        siddet = (0.16 + 0.84 * nefes) * parlaklik
        r, g, b = NEFES_RENKLERI[bolge]
        arr[3 * idx] = min(255, arr[3 * idx] + int(r * siddet))
        arr[3 * idx + 1] = min(255, arr[3 * idx + 1] + int(g * siddet))
        arr[3 * idx + 2] = min(255, arr[3 * idx + 2] + int(b * siddet))
    return _tus_flasi(aktif, simdi, ayar, arr)


ALEV_RENKLERI = [
    (0.00, (90, 0, 0)),
    (0.35, (200, 30, 0)),
    (0.65, (255, 110, 0)),
    (0.88, (255, 200, 40)),
    (1.00, (255, 250, 180)),
]


def alev_karesi(aktif, simdi, ayar, arr):
    """Alev: alttan beslenen, yukari dogru titreyen turuncu/kirmizi/sari
    alevler. Yogunluk surekli citirdar; alt satirlar daha sicaktir."""
    parlaklik = max(0.0, min(1.0, float(ayar["parlaklik"]) / 100.0))
    kova = int(simdi * 7)
    kesir = simdi * 7 - kova
    kesir = kesir * kesir * (3 - 2 * kesir)
    for idx, (x, y) in TUS_KONUM.items():
        satir = TUS_SATIR_SUTUN.get(idx, (2, 6))[0]
        n1 = _rand(idx * 37 + kova * 101 + 3)
        n2 = _rand(idx * 37 + (kova + 1) * 101 + 3)
        citirti = n1 + (n2 - n1) * kesir
        yukari_titreme = 0.5 + 0.5 * math.sin(x * 0.02 - simdi * 6.0 + math.sin(y * 0.03 - simdi * 9.0) * 1.5)
        satir_guc = 0.42 + satir * 0.145  # alt satir (4) en sicak, ust (0) en soguk
        yogunluk = satir_guc * (0.35 + 0.45 * citirti + 0.35 * yukari_titreme)
        yogunluk = max(0.0, min(1.15, yogunluk))
        r, g, b = _durak_rengi(ALEV_RENKLERI, max(0.0, min(1.0, yogunluk)))
        v = parlaklik
        arr[3 * idx] = min(255, arr[3 * idx] + int(r * v))
        arr[3 * idx + 1] = min(255, arr[3 * idx + 1] + int(g * v))
        arr[3 * idx + 2] = min(255, arr[3 * idx + 2] + int(b * v))
    return _tus_flasi(aktif, simdi, ayar, arr, guc=0.35)


def ses_tepki_karesi(aktif, simdi, ayar, arr):
    """Ses Tepkisi: bas seviyesi isigi guclendirir, ritim (vuruşlar)
    rengi degistirir. Sol bolge bas, orta mid, sag tiz ile parlar."""
    parlaklik = max(0.0, min(1.0, float(ayar["parlaklik"]) / 100.0))
    veriler = ayar.get("_ses") or (0.0, 0.0, 0.0, 0.55)
    bas, mid, tiz, hue = [float(v) for v in veriler[:4]]
    r0, g0, b0 = colorsys.hsv_to_rgb(hue % 1.0, 1.0, 1.0)
    for idx, (x, y) in TUS_KONUM.items():
        sutun = TUS_SATIR_SUTUN.get(idx, (2, 6))[1]
        if sutun <= 4:
            seviye = bas
        elif sutun <= 9:
            seviye = mid
        else:
            seviye = tiz
        siddet = (0.22 + 0.78 * max(0.0, min(1.0, seviye))) * parlaklik
        arr[3 * idx] = min(255, arr[3 * idx] + int(r0 * 255 * siddet))
        arr[3 * idx + 1] = min(255, arr[3 * idx + 1] + int(g0 * 255 * siddet))
        arr[3 * idx + 2] = min(255, arr[3 * idx + 2] + int(b0 * 255 * siddet))
    return _tus_flasi(aktif, simdi, ayar, arr, guc=0.5)


YILDIZ_RENKLERI = [(205, 225, 255), (175, 145, 255), (130, 205, 255), (255, 240, 255)]


def yildiz_karesi(aktif, simdi, ayar, arr):
    """Yildizli Gece: koyu lacivert cercevede rastgele tuslar aniden
    parlar, sonra yavasca soner. Her parlamanin rengi/dongusu farklidir."""
    parlaklik = max(0.0, min(1.0, float(ayar["parlaklik"]) / 100.0))
    for idx, (x, y) in TUS_KONUM.items():
        # Koyu gece zemini (hafif dalgalanan lacivert/mor)
        zemin = 0.14 + 0.05 * math.sin(simdi * 0.4 + x * 0.01 + y * 0.02)
        r, g, b = 18, 24, 85
        arr[3 * idx] = min(255, arr[3 * idx] + int(r * zemin * parlaklik * 4))
        arr[3 * idx + 1] = min(255, arr[3 * idx + 1] + int(g * zemin * parlaklik * 4))
        arr[3 * idx + 2] = min(255, arr[3 * idx + 2] + int(b * zemin * parlaklik * 4))
        # Her tusun kendi parlam dongusu
        periyot = 2.2 + _rand(idx * 3 + 1) * 3.0
        kayma = _rand(idx * 7 + 2) * periyot
        tau = (simdi + kayma) % periyot
        if tau < 1.5:
            if tau < 0.06:
                zarf = tau / 0.06
            else:
                zarf = math.exp(-(tau - 0.06) / 0.45)
            dongu_no = int((simdi + kayma) // periyot)
            renk = YILDIZ_RENKLERI[int(_rand(idx * 13 + dongu_no * 29) * 4) % 4]
            v = zarf * parlaklik
            arr[3 * idx] = min(255, arr[3 * idx] + int(renk[0] * v))
            arr[3 * idx + 1] = min(255, arr[3 * idx + 1] + int(renk[1] * v))
            arr[3 * idx + 2] = min(255, arr[3 * idx + 2] + int(renk[2] * v))
    return _tus_flasi(aktif, simdi, ayar, arr, guc=0.4)


def kare_hesapla(aktif, simdi, ayar):
    """Aktif tuslar icin 132 tusun (R,G,B) degerlerini hesaplar.
    aktif: {index: (baslangic, birakilma_veya_None, (r,g,b))}"""
    if ayar.get("efekt") == "disko1":
        return bytes(disko1_karesi(aktif, simdi, ayar, _taban_arr(ayar)))
    if ayar.get("efekt") == "disko2":
        return bytes(disko2_karesi(aktif, simdi, ayar, _taban_arr(ayar)))
    if ayar.get("efekt") == "yildiz":
        return bytes(yildiz_karesi(aktif, simdi, ayar, _taban_arr(ayar)))
    if ayar.get("efekt") == "ses_tepki":
        return bytes(ses_tepki_karesi(aktif, simdi, ayar, _taban_arr(ayar)))
    if ayar.get("efekt") == "alev":
        return bytes(alev_karesi(aktif, simdi, ayar, _taban_arr(ayar)))
    if ayar.get("efekt") == "nefes":
        return bytes(nefes_karesi(aktif, simdi, ayar, _taban_arr(ayar)))
    if ayar.get("efekt") == "meteor":
        return bytes(meteor_karesi(aktif, simdi, ayar, _taban_arr(ayar)))
    if ayar.get("efekt") == "aurora":
        return bytes(aurora_karesi(aktif, simdi, ayar, _taban_arr(ayar)))
    if ayar.get("efekt") == "dalga":
        return bytes(dalga_karesi(aktif, simdi, ayar, _taban_arr(ayar)))
    if ayar.get("efekt") == "rastgele":
        return bytes(rastgele_karesi(aktif, simdi, ayar, _taban_arr(ayar)))
    if ayar.get("efekt") == "araba":
        return bytes(araba_karesi(aktif, simdi, ayar, _taban_arr(ayar)))
    if ayar.get("efekt") == "bolunme":
        return bytes(bolunme_karesi(aktif, simdi, ayar, _taban_arr(ayar)))
    if ayar.get("efekt") == "bas_ripple":
        return bytes(bas_ripple_karesi(aktif, simdi, ayar, _taban_arr(ayar)))
    if ayar.get("efekt") == "ekolayzer":
        return bytes(ekolayzer_karesi(aktif, simdi, ayar, _taban_arr(ayar)))
    if ayar.get("efekt") == "sivi":
        return bytes(sivi_karesi(aktif, simdi, ayar, _taban_arr(ayar)))
    if ayar.get("efekt") == "wpm_atesi":
        return bytes(wpm_karesi(aktif, simdi, ayar, _taban_arr(ayar)))
    if ayar.get("efekt") == "matrix":
        return bytes(matrix_karesi(aktif, simdi, ayar, _taban_arr(ayar)))
    if ayar.get("efekt") == "kara_delik":
        return bytes(kara_delik_karesi(aktif, simdi, ayar, _taban_arr(ayar)))
    omur = max(0.05, float(ayar["omur"]))
    parlaklik = max(0.0, min(1.0, float(ayar["parlaklik"]) / 100.0))
    arr = _taban_arr(ayar)
    for index, (_basla, birak, (r, g, b)) in aktif.items():
        if not (0 <= index < MAX_TUS):
            continue
        if birak is None:
            siddet = 1.0
        else:
            siddet = math.exp(-(simdi - birak) / omur)
        v = siddet * parlaklik
        arr[3 * index] = min(255, arr[3 * index] + int(r * v))
        arr[3 * index + 1] = min(255, arr[3 * index + 1] + int(g * v))
        arr[3 * index + 2] = min(255, arr[3 * index + 2] + int(b * v))
    return bytes(arr)


# ------------------------- TUS DINLEYICI -------------------------
LPRESULT = ctypes.c_ssize_t
HOOKPROC = ctypes.WINFUNCTYPE(LPRESULT, ctypes.c_int, wt.WPARAM, wt.LPARAM)

WH_KEYBOARD_LL = 13
WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
WM_SYSKEYDOWN = 0x0104
WM_SYSKEYUP = 0x0105
WM_QUIT = 0x0012
LLKHF_EXTENDED = 0x01
LLKHF_INJECTED = 0x10

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

user32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, ctypes.c_void_p, wt.DWORD]
user32.SetWindowsHookExW.restype = ctypes.c_void_p
user32.UnhookWindowsHookEx.argtypes = [ctypes.c_void_p]
user32.UnhookWindowsHookEx.restype = wt.BOOL
user32.CallNextHookEx.argtypes = [ctypes.c_void_p, ctypes.c_int, wt.WPARAM, wt.LPARAM]
user32.CallNextHookEx.restype = LPRESULT
class _MSG(ctypes.Structure):
    _fields_ = [
        ("hwnd", ctypes.c_void_p),
        ("message", wt.UINT),
        ("wparam", ctypes.c_void_p),
        ("lparam", ctypes.c_void_p),
        ("time", wt.DWORD),
        ("pt_x", ctypes.c_long),
        ("pt_y", ctypes.c_long),
    ]


user32.GetMessageW.argtypes = [ctypes.POINTER(_MSG), ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint]
user32.GetMessageW.restype = ctypes.c_int
user32.PostThreadMessageW.argtypes = [wt.DWORD, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p]
user32.PostThreadMessageW.restype = wt.BOOL
kernel32.GetModuleHandleW.argtypes = [ctypes.c_wchar_p]
kernel32.GetModuleHandleW.restype = ctypes.c_void_p
kernel32.GetCurrentThreadId.restype = wt.DWORD


class KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("vk_code", wt.DWORD),
        ("scan_code", wt.DWORD),
        ("flags", wt.DWORD),
        ("time", wt.DWORD),
        ("dw_extra_info", ctypes.c_size_t),
    ]


class TusDinleyici:
    """Windows'un dusuk seviye klavye kancasiyla tus basma/birakmalari dinler.
    Geri cagri: callback(vk, scan_code, extended, basildi)"""

    def __init__(self, callback):
        self.callback = callback
        self.thread = None
        self._thread_id = 0
        self._hook = None
        # Hook proseduru GC tarafindan toplanmasin diye referansi sakla
        self._proc = HOOKPROC(self._kanca)

    def baslat(self):
        if self.thread is not None and self.thread.is_alive():
            return True
        self.thread = threading.Thread(target=self._dongu, daemon=True)
        self.thread.start()
        # Kancanin kurulmasi icin kisa sure bekle
        for _ in range(50):
            if self._hook:
                return True
            time.sleep(0.02)
        return self._hook is not None

    def durdur(self):
        if self._thread_id:
            user32.PostThreadMessageW(self._thread_id, WM_QUIT, None, None)
        if self.thread is not None:
            self.thread.join(timeout=2)
        self.thread = None
        self._thread_id = 0

    def _dongu(self):
        self._thread_id = kernel32.GetCurrentThreadId()
        hmod = kernel32.GetModuleHandleW(None)
        self._hook = user32.SetWindowsHookExW(WH_KEYBOARD_LL, self._proc, hmod, 0)
        if not self._hook:
            self._hook = None
            return
        try:
            mesaj = _MSG()
            while user32.GetMessageW(ctypes.byref(mesaj), None, 0, 0) > 0:
                pass
        finally:
            user32.UnhookWindowsHookEx(self._hook)
            self._hook = None

    def _kanca(self, ncode, wparam, lparam):
        try:
            if ncode >= 0 and lparam:
                bilgi = ctypes.cast(lparam, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
                if not (bilgi.flags & LLKHF_INJECTED):
                    if wparam in (WM_KEYDOWN, WM_SYSKEYDOWN):
                        basildi = True
                    elif wparam in (WM_KEYUP, WM_SYSKEYUP):
                        basildi = False
                    else:
                        basildi = None
                    if basildi is not None:
                        self.callback(
                            int(bilgi.vk_code),
                            int(bilgi.scan_code),
                            bool(bilgi.flags & LLKHF_EXTENDED),
                            basildi,
                        )
        except Exception:
            pass
        return user32.CallNextHookEx(None, ncode, wparam, lparam)


# ------------------------------ MOTOR ------------------------------
class Motor:
    """Tus dinler, yalniz basilan tusu yakar, klavyeye gonderir (arka planda)."""

    def __init__(self, ayar):
        self.ayar = ayar
        self.kb = klavye_bul()
        self.kilit = threading.Lock()
        self.aktif = {}  # index -> (baslangic, birakilma_veya_None, renk)
        self.hue = 0.0
        self.durdur_ev = threading.Event()
        self.thread = None
        self.dinleyici = TusDinleyici(self._tus)
        self.calisiyor = False
        self.durum = "Durdu"
        self.durum_hata = False
        self._onceki_config = None
        self._onceki_renkler = None
        self._katman = 0
        self._tus_zamanlari = deque()  # son tus basma zamanlari (WPM icin)
        self.sicaklik = 0.0             # yumusatilmis 0..1 sicaklik
        self.ses = SesMotoru()
        self._eq_tepe = [0.0] * 14
        self._son_ses_deneme = 0.0
        self._ses_hue = 0.55
        self.ayar["_ses"] = (0.0, 0.0, 0.0, self._ses_hue)
        self._ripples = []  # (baslangic_zamani, renk) bas sok dalgalari
        self._ripple_hue = 0.0
        self._bolunme = _varsayilan_bolunme()
        self._bolunme_hue = 0.0
        self.ayar["_bolunme"] = self._bolunme
        self._rastgele_hue = 0.59  # mavi tonu
        self._rastgele = {"renk": (0, 110, 255), "onceki": (0, 110, 255), "zaman": 0.0}
        self.ayar["_rastgele"] = self._rastgele

    def _renk_sec(self):
        if self.ayar["mod"] == "sabit":
            return hex_rgb(self.ayar["renk"])
        self.hue = (self.hue + 0.06) % 1.0
        r, g, b = colorsys.hsv_to_rgb(self.hue, 1.0, 1.0)
        return (int(r * 255), int(g * 255), int(b * 255))

    def _tus(self, vk, scan, extended, basildi):
        index = tus_index_bul(vk, scan, extended)
        if index is None:
            return
        simdi = time.time()
        with self.kilit:
            if basildi:
                eski = self.aktif.get(index)
                if eski is not None and eski[1] is None:
                    return  # tus zaten basili (otomatik tekrar) - rengi degistirme
                self.aktif[index] = (simdi, None, self._renk_sec())
                if index not in WPM_HARIC_INDEX:
                    self._tus_zamanlari.append(simdi)
                if self.ayar.get("efekt") == "bas_ripple" and index in (72, 73):
                    self._ripples.append((simdi, self._ripple_renk()))
                if self.ayar.get("efekt") == "bolunme":
                    self._bolunme_yenile(index, simdi)
                if self.ayar.get("efekt") == "rastgele":
                    self._rastgele_yenile(simdi)
            else:
                eski = self.aktif.get(index)
                if eski is not None and eski[1] is None:
                    self.aktif[index] = (eski[0], simdi, eski[2])

    def _sicaklik_guncelle(self, simdi, dt):
        """Son 5 saniyedeki tus basmalarindan WPM hesaplar, sicakligi
        hizli isinacak / yavas soguyacak sekilde yumusatir."""
        with self.kilit:
            while self._tus_zamanlari and self._tus_zamanlari[0] < simdi - 5.0:
                self._tus_zamanlari.popleft()
            sayi = len(self._tus_zamanlari)
        wpm = sayi * 2.4  # (tus/5) kelime; 5 sn -> dakikaya cevir: *12/5
        hedef = max(0.0, min(1.0, (wpm - 10.0) / 75.0))
        hiz = 5.0 if hedef > self.sicaklik else 0.8
        fark = 1.0 - math.exp(-hiz * max(0.0, dt))
        self.sicaklik += (hedef - self.sicaklik) * fark
        self.ayar["_wpm"] = round(wpm, 1)
        self.ayar["_sicaklik"] = round(self.sicaklik, 4)

    def _bolunme_yenile(self, index, simdi):
        """Bolunme noktasini basilan tusa tasir, dort bolgeye yeni renkler atar.
        Kilitli bolgede cagrilmali."""
        konum = TUS_KONUM.get(index)
        if konum is None:
            return
        satir, sutun = TUS_SATIR_SUTUN.get(index, (2, 6))
        # Her bolge icin tamamen rastgele bir neon renk sec
        pal = []
        for k in range(4):
            r, g, b = colorsys.hsv_to_rgb(random.random(), 1.0, 1.0)
            pal.append((int(r * 255), int(g * 255), int(b * 255)))
        eski = self._bolunme
        self._bolunme = {
            "x": konum[0], "y": konum[1], "satir": satir, "sutun": sutun,
            "pal": pal, "zaman": simdi,
            "onceki": {"x": eski["x"], "y": eski["y"], "satir": eski["satir"],
                       "sutun": eski["sutun"], "pal": eski["pal"]},
        }
        self.ayar["_bolunme"] = self._bolunme

    def _rastgele_yenile(self, simdi):
        """Tum klavye icin rastgele yeni rengi secer (kilitli bolgede cagrilmali)."""
        eski = self._rastgele["renk"]
        self._rastgele_hue = (self._rastgele_hue + 0.28 + random.random() * 0.44) % 1.0
        r, g, b = colorsys.hsv_to_rgb(self._rastgele_hue, 1.0, 1.0)
        yeni = (int(r * 255), int(g * 255), int(b * 255))
        self._rastgele = {"renk": yeni, "onceki": eski, "zaman": simdi}
        self.ayar["_rastgele"] = self._rastgele

    def _ripple_renk(self):
        """Her sok dalgasi icin siradaki neon renk (gokkusagi dongusu)."""
        self._ripple_hue = (self._ripple_hue + 0.13) % 1.0
        r, g, b = colorsys.hsv_to_rgb(self._ripple_hue, 1.0, 1.0)
        return (int(r * 255), int(g * 255), int(b * 255))

    def _ses_guncelle(self, simdi, dt):
        """Ekolayzer/bas_ripple/ses_tepki icin sesi baslatir/durdurur, bantlari ayara yazar."""
        efekt = self.ayar.get("efekt")
        ses_gerekli = efekt in ("ekolayzer", "bas_ripple", "ses_tepki")
        if ses_gerekli:
            if not self.ses.calisiyor and simdi - self._son_ses_deneme > 5.0:
                self._son_ses_deneme = simdi
                self.ses.baslat()
            if efekt == "ekolayzer" and self.ses.calisiyor:
                bantlar, _bas, _mid, _tiz = self.ses.bantlar()
                for i in range(14):
                    self._eq_tepe[i] = max(float(bantlar[i]), self._eq_tepe[i] - dt * 0.35, 0.0)
                self.ayar["_eq"] = (list(bantlar), list(self._eq_tepe))
            if efekt == "bas_ripple":
                if self.ses.calisiyor:
                    vuruş = self.ses.vuruş_sayisi()
                else:
                    vuruş = 0
                with self.kilit:
                    for _ in range(vuruş):
                        self._ripples.append((simdi, self._ripple_renk()))
                    self._ripples = [r for r in self._ripples if simdi - r[0] < 1.4]
                    self.ayar["_ripples"] = list(self._ripples)
            if efekt == "ses_tepki" and self.ses.calisiyor:
                _bantlar, bas, mid, tiz = self.ses.bantlar()
                vuruş = self.ses.vuruş_sayisi()
                if vuruş:
                    self._ses_hue = (self._ses_hue + vuruş * 0.11) % 1.0
                self.ayar["_ses"] = (float(bas), float(mid), float(tiz), self._ses_hue)
        elif self.ses.calisiyor:
            self.ses.durdur()

    def _teshis_yaz(self):
        """Klavye bulunamadığında bağlı HID cihazlarını hata günlüğüne yazar.

        Şikayetçinin cihaz kimliğini (VID/PID) bize ulaştırmasını sağlar;
        böylece yeni klavye modeli için profil eklenebilir."""
        try:
            from aula_hid import PROFILLER, _rapor_yonu_uygun
            cihazlar = hid_cihazlarini_listele()
            aula_vidleri = {p["vid"] for p in PROFILLER}
            satirlar = [
                "Klavye bulunamadı - teşhis bilgisi",
                "Bağlı HID arayüzleri (VID/PID/usagePage/usage/rapor/ürün):",
            ]
            for c in cihazlar:
                eslesen = next((p for p in PROFILLER
                                if p["vid"] == c["vid"] and p["pid"] == c["pid"]
                                and p["usage_page"] == c["usage_page"]
                                and p["usage"] == c["usage"]), None)
                if eslesen is not None:
                    if _rapor_yonu_uygun(eslesen, c.get("out_len", 0), c.get("feature_len", 0)):
                        isaret = f"  <== profil: {eslesen['ad']} (eşleşiyor)"
                    else:
                        isaret = (f"  <== AULA CİHAZI: {eslesen['ad']} profili var "
                                  "ama rapor türü uygun değil")
                elif c["vid"] in aula_vidleri:
                    isaret = "  <== AULA CİHAZI (bu arayüz için profil yok)"
                else:
                    isaret = ""
                satirlar.append(
                    f"  VID_{c['vid']:04X}&PID_{c['pid']:04X} | "
                    f"usagePage=0x{c['usage_page']:04X} usage={c['usage']} | "
                    f"out={c.get('out_len', 0)} feature={c.get('feature_len', 0)} | "
                    f"{c['urun']}{isaret}"
                )
            satirlar.append(
                "Bu listeyi geliştiriciye gönderin (yeni klavye modeli tanıtmak için).")
            with open(os.path.join(KLASOR, "hata_gunlugu.txt"), "w", encoding="utf-8") as f:
                f.write("\n".join(satirlar) + "\n")
        except Exception:
            pass

    def baslat(self):
        if self.calisiyor:
            return True
        if not self.kb.baglan():
            self.durum = "Klavye bulunamadı. Kablo bağlı mı? Aula Hub kapalı mı?"
            self.durum_hata = True
            self._teshis_yaz()
            return False
        # Bulunan modele gore tus yerlesimini kur (WIN60 HE / WIN68 HE)
        try:
            yerlesim_kur(self.kb.profil.get("yerlesim") if self.kb.profil else None)
        except Exception:
            pass
        try:
            self._onceki_config = None
            for _ in range(3):
                try:
                    self._onceki_config = self.kb.config_oku(timeout=2.0)
                    break
                except Exception:
                    time.sleep(0.2)
            self._katman = 0
            for _ in range(2):
                try:
                    self._katman = self.kb.katman_no(timeout=2.0)
                    break
                except Exception:
                    time.sleep(0.2)
            self._onceki_renkler = None
            for _ in range(2):
                try:
                    self._onceki_renkler = self.kb.renkleri_oku(self._katman, timeout=3.0)
                    break
                except Exception:
                    time.sleep(0.2)
            if not self.dinleyici.baslat():
                raise ConnectionError("tus dinleyicisi baslatilamadi")
            if not self.kb.ozel_mod_ac():
                raise ConnectionError("isik modu ayarlanamadi")
        except Exception as e:
            self.durum = f"Hata: {e}"
            self.durum_hata = True
            try:
                profil = getattr(self.kb, "profil", {}) or {}
                with open(os.path.join(KLASOR, "hata_gunlugu.txt"), "a", encoding="utf-8") as f:
                    f.write("Başlatma hatası: " + str(e) + "\n")
                    f.write("  model: " + str(profil.get("ad", "?")) + "\n")
                    f.write("  protokol: " + str(profil.get("protokol", "?")) + "\n")
                    f.write("  rapor_id: " + str(getattr(self.kb, "_rapor_id", "?")) + "\n")
                    f.write("  feature_boy: " + str(getattr(self.kb, "_feature_boy", "?")) + "\n")
            except Exception:
                pass
            self.dinleyici.durdur()
            self.kb.kapat()
            return False
        with self.kilit:
            self.aktif.clear()
            self._tus_zamanlari.clear()
        self.sicaklik = 0.0
        self.ayar["_wpm"] = 0.0
        self.ayar["_sicaklik"] = 0.0
        self._eq_tepe = [0.0] * 14
        self.ayar["_eq"] = ([0.0] * 14, [0.0] * 14)
        self._son_ses_deneme = 0.0
        self._ses_hue = 0.55
        self.ayar["_ses"] = (0.0, 0.0, 0.0, self._ses_hue)
        with self.kilit:
            self._ripples = []
            self._bolunme = _varsayilan_bolunme()
            self._bolunme_hue = 0.0
            self._rastgele_hue = 0.59
            self._rastgele = {"renk": (0, 110, 255), "onceki": (0, 110, 255), "zaman": 0.0}
        self.ayar["_ripples"] = []
        self.ayar["_bolunme"] = self._bolunme
        self.ayar["_rastgele"] = self._rastgele
        self.durdur_ev.clear()
        self.thread = threading.Thread(target=self._dongu, daemon=True)
        self.thread.start()
        self.calisiyor = True
        self.durum = f"Çalışıyor ({self.kb.ad})"
        self.durum_hata = False
        return True

    def durdur(self):
        try:
            self.ses.durdur()
        except Exception:
            pass
        if not self.calisiyor:
            self.kb.kapat()
            return
        self.durdur_ev.set()
        self.dinleyici.durdur()
        if self.thread is not None:
            self.thread.join(timeout=2)
            self.thread = None
        # Klavyenin eski isik ayarini geri yukle (dogrula, gerekirse tekrar dene)
        try:
            if self._onceki_renkler is not None:
                self.kb.renkleri_yaz(self._katman, self._onceki_renkler)
                self.kb.kaydet()
            if self._onceki_config is not None:
                time.sleep(0.06)
                if not self.kb.config_yaz(self._onceki_config):
                    if self.kb.baglan():
                        self.kb.config_yaz(self._onceki_config)
                else:
                    # Yazilan ayar gercekten uygulanmis mi diye oku
                    try:
                        geri = self.kb.config_oku(timeout=1.5)
                        if geri is None or geri.get("mode") != self._onceki_config.get("mode"):
                            self.kb.config_yaz(self._onceki_config)
                    except Exception:
                        self.kb.config_yaz(self._onceki_config)
        except Exception:
            pass
        self.kb.kapat()
        self.calisiyor = False
        self.durum = "Durdu"
        self.durum_hata = False

    def _dongu(self):
        son_gonderilen = None
        son_zaman = None
        while not self.durdur_ev.is_set():
            t0 = time.time()
            aralik = 1.0 / max(5, int(self.ayar["fps"]))
            dt = aralik if son_zaman is None else max(0.0, t0 - son_zaman)
            son_zaman = t0
            self._sicaklik_guncelle(t0, dt)
            self._ses_guncelle(t0, dt)
            omur = max(0.05, float(self.ayar["omur"]))
            # Kara delik/matrix/sivida dalga bitene kadar kayit yasamali
            if self.ayar.get("efekt") == "dalga":
                omur_sure = max(omur * 3, float(self.ayar.get("dalga_mesafesi", 6.0)) / max(0.5, float(self.ayar.get("dalga_hizi", 6.0))) + 0.8)
            elif self.ayar.get("efekt") == "sivi":
                omur_sure = max(omur * 3, 3.4)
            elif self.ayar.get("efekt") == "disko2":
                # Basılan tuş bırakıldıktan sonra 5 sn disko: kayıt o süre yaşamalı
                omur_sure = max(omur * 3, DISKO2_SURE + 0.3)
            elif self.ayar.get("efekt") in ("kara_delik", "matrix"):
                omur_sure = max(omur * 3, 1.4)
            else:
                omur_sure = omur * 3
            with self.kilit:
                self.aktif = {
                    i: v for i, v in self.aktif.items()
                    if v[1] is None or t0 - v[1] < omur_sure
                }
                aktif = dict(self.aktif)

            kare = kare_hesapla(aktif, t0, self.ayar)

            if kare != son_gonderilen:  # sadece isiklar degistiyse gonder
                if self.kb.renkleri_yaz(self._katman, kare):
                    son_gonderilen = kare
                    if self.ayar.get("efekt") in ("ekolayzer", "bas_ripple", "ses_tepki") and self.ses.hata:
                        self.durum = f"Ses alınamadı: {self.ses.hata}"
                        self.durum_hata = True
                    else:
                        self.durum = f"Çalışıyor ({self.kb.ad})"
                        self.durum_hata = False
                else:
                    self.durum = "Bağlantı koptu, yeniden deneniyor..."
                    self.durum_hata = True
                    son_gonderilen = None
                    self.kb.kapat()
                    self.durdur_ev.wait(0.5)
                    if not self.durdur_ev.is_set() and self.kb.baglan():
                        try:
                            self.kb.ozel_mod_ac()
                        except Exception:
                            pass

            gecen = time.time() - t0
            if gecen < aralik:
                self.durdur_ev.wait(aralik - gecen)


# ----------------------------- ARAYUZ -----------------------------
# Koyu tema, degrade vurgulu ve kartli tasarim. Her efektin altinda
# "Nasıl çalışır?" baglantisi vardir; tiklaninca aciklama penceresi acar.
import tkinter.font as tkfont

BG = "#0B0E17"
CARD = "#151A2A"
CARD2 = "#1B2133"
KENAR = "#262E47"
FG = "#E8ECF5"
DIM = "#8B94AB"
ACCENT1 = "#22D3EE"
ACCENT2 = "#8B5CF6"
YESIL = "#34D399"
HATA = "#FB7185"
FONT = "Segoe UI"

EFEKTLER = [
    ("tus", "Tuş Işığı", "Sadece basılan tuş"),
    ("kara_delik", "Kara Delik", "Işıkları içine çeker"),
    ("matrix", "Matrix", "Kod yağmuru + sekme"),
    ("wpm_atesi", "WPM Ateşi", "Yazma hızına göre ısınır"),
    ("sivi", "Sıvı", "Neon sıvıda dalgalanma"),
    ("ekolayzer", "EQ", "Canlı ses barı (14 bant)"),
    ("bas_ripple", "Bas Dalgası", "Basta şok dalgası yayılır"),
    ("bolunme", "Bölünme", "Rastgele renk bölmesi"),
    ("araba", "Araba", "Pixel art araba"),
    ("rastgele", "Rastgele Renk", "Her basışta yeni renk"),
    ("dalga", "Gelişmiş Dalga", "Dairesel dalgalar yayılır"),
    ("aurora", "Aurora", "Kuzey ışıkları akışı"),
    ("meteor", "Meteor Yağmuru", "Gökyüzünden akan meteorlar"),
    ("nefes", "Renkli Nefes", "Bölge bölge nefes alır"),
    ("alev", "Alev", "Titreyen turuncu alevler"),
    ("ses_tepki", "Ses Tepkisi", "Müziğe göre güçlenir"),
    ("yildiz", "Yıldızlı Gece", "Parlayıp sönen yıldızlar"),
    ("disko1", "Disko 1", "Her tuş farklı renk, sürekli döner"),
    ("disko2", "Disko 2", "Beyaz zemin, basılan tuş 5 sn disko"),
]
EFEKT_AD = {k: ad for k, ad, _kisa in EFEKTLER}

EFEKT_BILGI = {
    "tus": (
        "Sadece bastığın tuşun LED'i yanar; tuşu bırakınca ışık yumuşakça söner. "
        "Diğer tuşlar kapalıdır, sahne sade ve nettir.",
        ["Efekt kartından 'Tuş Işığı'nı seç.", "BAŞLAT'a bas ve yazmaya başla.",
         "Renk (gökkuşağı/sabit) ve parlaklığı alttan ayarla."],
    ),
    "kara_delik": (
        "Bastığın tuş bir çekim merkezine dönüşür. Çevredeki tuşların ışıkları "
        "daralan halkalar halinde o tuşa doğru kayar ve içine düşer; merkezde "
        "parlak beyaz bir çekirdek oluşur. Tuşu basılı tutarsan halka beslenir, "
        "bırakınca kuyu yavaşça kapanır.",
        ["'Kara Delik' kartını seç ve BAŞLAT'a bas.", "Bir tuşu basılı tut, halkaların merkeze çekildiğini izle."],
    ),
    "matrix": (
        "Her sütunda yukarıdan aşağı yeşil kod yağmuru akar. Bir tuşa bastığında "
        "o sütundaki yağmur beyaz başlıklı kırmızı bir dalgaya dönüşür ve yukarı "
        "doğru geri seker.",
        ["'Matrix' kartını seç ve BAŞLAT'a bas.", "Bir müzik açıp tuşlara basarak sütunların sekmesini izle."],
    ),
    "wpm_atesi": (
        "Yazma hızın (dakikadaki kelime, WPM) ölçülür ve klavye buna göre ısınır: "
        "yavaşken buz mavisi, hızlandıkça mor/turuncu, çok hızlı yazarken beyaz-kırmızı "
        "'nitro' moduna geçer ve tuş altlarından kıvılcımlar saçılır. Bırakınca soğur.",
        ["'WPM Ateşi'ni seç ve BAŞLAT'a bas.", "Hızlı yazmaya başla; ısının yükseldiğini göreceksin."],
    ),
    "sivi": (
        "Klavyenin üzeri yarıya kadar neon sıvıyla dolu bir yüzey gibidir. Her tuş "
        "basışı sıvıda bir damla dalgalanması yaratır; halkalar yayılıp bir süre "
        "sonra sıvı kendi kendine durulur. Yüzeyde yavaş bir çalkantı (tilt) de vardır.",
        ["'Sıvı'yı seç ve BAŞLAT'a bas.", "Tuşlara tek tek basıp dalgaların yayılıp durulmasını izle."],
    ),
    "ekolayzer": (
        "Bilgisayardan çalan ses (müzik, oyun, video) FFT ile analiz edilir; bas, "
        "mid ve tiz bantları ayrılarak klavye soldan sağa 14 sütunlu canlı bir ses "
        "barına dönüşür. Beyaz nokta her sütunun tepe seviyesini gösterir.",
        ["Önce bir müzik/oyun sesi aç.", "'EQ' kartını seç ve BAŞLAT'a bas.",
         "Not: Ses yakalama için 'numpy' ve 'SoundCard' paketleri gerekir."],
    ),
    "bas_ripple": (
        "Şarkıdaki veya oyundaki her bas vuruşu algılanır ve klavyenin tam "
        "ortasından (G/H tuşlarının arasından) dışarı doğru neon bir şok dalgası "
        "yayılır. Müzik yokken G veya H tuşuna basmak da bir dalga tetikler.",
        ["Baslı bir müzik aç ya da 'Bas Dalgası'nı seçip BAŞLAT'a bas.",
         "Vuruşlarda dalganın merkezden dışarı yayıldığını izle.",
         "Ses için 'numpy' ve 'SoundCard' paketleri gerekir."],
    ),
    "bolunme": (
        "Klavyenin tamamı önce tek renk (mavi) yanar. Bir tuşa bastığında klavye "
        "tam o noktadan dört rastgele renk bölgesine bölünür; bölünme çizgileri "
        "beyaz yanar. Her basışta bölünme yeri ve renkler rastgele yenilenir.",
        ["'Bölünme'yi seç ve BAŞLAT'a bas.", "Tuşlara basarak her seferinde yeni bir bölünme gör."],
    ),
    "araba": (
        "Pixel art kırmızı spor araba, klavye tuşları piksel gibi kullanılarak "
        "çizilir: kırmızı gövde, siyah kontur ve tekerlekler, mavi camlar, gri "
        "jantlar ve beyaz far. Sabit bir görseldir, tuşlara basmak görüntüyü değiştirmez.",
        ["'Araba' kartını seç ve BAŞLAT'a bas.", "Klavye bir bütün olarak arabayı gösterir."],
    ),
    "rastgele": (
        "Klavyenin tamamı tek renk yanar ve mavi başlar. Hangi tuşa basarsan bas, "
        "tüm klavye o anda rastgele seçilmiş yeni bir renge geçer. Sonraki basışta "
        "yine başka bir rastgele renk gelir.",
        ["'Rastgele Renk' kartını seç ve BAŞLAT'a bas.", "Tuşlara basarak klavyenin her seferinde yeni renge döndüğünü gör."],
    ),
    "dalga": (
        "Bir tuşa bastığında ışık o tuşta yanar, ardından çevresindeki tuşlara "
        "dairesel dalgalar yayılır. Dalga ilerledikçe rengi değişir; birden çok "
        "tuşa basarsan birden çok dalga oluşur. Dalganın hızı ve yayılma mesafesi "
        "alttaki kaydırıcılardan ayarlanır.",
        ["'Gelişmiş Dalga'yı seç ve BAŞLAT'a bas.", "Tuşlara basarak dalgaların yayıldığını izle.",
         "Hız ve Mesafe kaydırıcılarıyla dalgayı hızlandır ya da kısalt."],
    ),
    "aurora": (
        "Kuzey ışıkları (aurora) gibi yeşil, mor ve mavi tonlar tuşların üzerinde "
        "perde perde akar. Renkler sürekli ve yumuşak geçişlerle birbirine karışır; "
        "basılan tuş beyaz bir flaşla parlar.",
        ["'Aurora' kartını seç ve BAŞLAT'a bas.", "Klavye boyunca akan renkleri izle; yazarken tuşlar flaşlanarak parlar."],
    ),
    "meteor": (
        "Klavyenin bir tarafından diğerine farklı renklerde ışık meteorları geçer. "
        "Her meteorun rengi kendine özgüdür ve arkasında kısa süreli, sönerek "
        "kaybolan bir ışık izi bırakır. Bastığın tuş beyaz flaşla parlar.",
        ["'Meteor Yağmuru' kartını seç ve BAŞLAT'a bas.", "Meteorların çapraz geçişini ve izlerini izle."],
    ),
    "nefes": (
        "Klavyenin tamamı yavaşça parlayıp kararır (nefes alır). Her bölge farklı "
        "renkte nefes alır; geçişler sinüs eğrisiyle kesintisiz ve yumuşaktır.",
        ["'Renkli Nefes'i seç ve BAŞLAT'a bas.", "Bölgelerin sırayla nefes alıp verdiğini izle."],
    ),
    "alev": (
        "Turuncu, kırmızı ve sarı ışıklar rastgele hareket ederek gerçek alevi "
        "taklit eder. Alt satırlar daha sıcak ve parlaktır; yukarı doğru titreyen "
        "alev dilleri sürekli değişir.",
        ["'Alev'i seç ve BAŞLAT'a bas.", "Alevlerin titreyişini ve kor halindeki alt sırayı izle."],
    ),
    "ses_tepki": (
        "Bilgisayar sesi (müzik/oyun) dinlenir: bas yükseldikçe ışıklar güçlenir, "
        "her ritim vuruşunda renk değişir. Sol bölge bası, orta midleri, sağ bölge "
        "tizleri yansıtır.",
        ["Bir müzik veya oyun sesi aç.", "'Ses Tepkisi'ni seç ve BAŞLAT'a bas.",
         "Ses için 'numpy' ve 'SoundCard' paketleri gerekir."],
    ),
    "yildiz": (
        "Koyu mavi/mor bir gecede tuşlar arasında rastgele yıldızlar parlar: bazı "
        "tuşlar aniden parlar, sonra yavaşça söner. Her parlamanın rengi farklıdır.",
        ["'Yıldızlı Gece'yi seç ve BAŞLAT'a bas.", "Yıldızların yanıp sönmesini izle."],
    ),
    "disko1": (
        "Klavyedeki her tuş farklı bir renkte yanar ve tüm renkler sürekli döner: "
        "komşu tuşlar asla aynı renkte değildir, renkler bir disko topu gibi akar.",
        ["'Disko 1' kartını seç ve BAŞLAT'a bas.", "Renklerin dönüşünü izle; parlaklığı alttan ayarla."],
    ),
    "disko2": (
        "Klavye tamamen beyaz yanar. Bir tuşa bastığında o tuş disko gibi hızlıca "
        "renk değiştirmeye başlar ve bıraktıktan sonra 5 saniye boyunca devam eder, "
        "sonra beyaza döner. Birden çok tuş aynı anda diskoda olabilir.",
        ["'Disko 2'ı seç ve BAŞLAT'a bas.", "Tuşlara bas: bastığın tuşlar 5 sn renk döndürür."],
    ),
}


class Baslik(tk.Canvas):
    """Ust kisim: degrade baslik + dalga simgesi."""

    def __init__(self, ebeveyn, bg):
        super().__init__(ebeveyn, height=92, bg=bg, highlightthickness=0, bd=0)
        self.bind("<Configure>", lambda e: self.ciz())

    def ciz(self):
        self.delete("all")
        w = self.winfo_width()
        h = self.winfo_height()
        if w <= 2:
            return
        pad = 22
        b = 52
        cy = 38
        # Rozet
        self.create_oval(pad, cy - b / 2, pad + b, cy + b / 2, fill=CARD, outline=ACCENT1, width=2)
        pts = []
        for i in range(25):
            t = i / 24
            pts += [pad + 8 + (b - 16) * t, cy - 8 * math.sin(2 * math.pi * 1.5 * t)]
        self.create_line(*pts, smooth=True, width=2, fill=ACCENT1, capstyle="round")
        # Degrade baslik
        font = tkfont.Font(family=FONT, size=23, weight="bold")
        x = pad + b + 14
        metin = "AULA RGB CONTROL"
        for i, ch in enumerate(metin):
            t = i / max(1, len(metin) - 1)
            self.create_text(x, cy, text=ch, font=font,
                             fill=lerp(ACCENT1, ACCENT2, t), anchor="w")
            x += font.measure(ch)
        self.create_text(x + 8, cy + 12, text=SURUM, font=(FONT, 10), fill=DIM, anchor="w")
        self.create_text(pad, 80, text=f"Aula klavyeleri için {len(EFEKTLER)} efekt — tek uygulama",
                         font=(FONT, 9), fill=DIM, anchor="w")
        self.create_line(pad, h - 1, w - pad, h - 1, fill=KENAR)


class GradientDugme(tk.Canvas):
    """Cyan -> mor degrade hap dugme."""

    def __init__(self, ebeveyn, metin, komut, bg, c1=ACCENT1, c2=ACCENT2):
        super().__init__(ebeveyn, height=48, bg=bg, highlightthickness=0, bd=0, cursor="hand2")
        self.metin, self.komut = metin, komut
        self.c1, self.c2 = c1, c2
        self.hover = False
        self.bind("<Configure>", lambda e: self.ciz())
        self.bind("<Enter>", self._gir)
        self.bind("<Leave>", self._cik)
        self.bind("<Button-1>", lambda e: self.komut() if self.komut else None)

    def ayarla(self, metin=None, c1=None, c2=None):
        if metin is not None:
            self.metin = metin
        if c1 is not None:
            self.c1 = c1
        if c2 is not None:
            self.c2 = c2
        self.ciz()

    def ciz(self):
        self.delete("all")
        w = self.winfo_width()
        h = self.winfo_height()
        if w <= 2 or h <= 2:
            return
        c1, c2 = self.c1, self.c2
        if self.hover:
            c1, c2 = lerp(c1, "#ffffff", 0.14), lerp(c2, "#ffffff", 0.14)
        self.create_oval(0, 0, h, h, fill=c1, outline="")
        self.create_oval(w - h, 0, w, h, fill=c2, outline="")
        x, xe = int(h / 2), int(w - h / 2)
        span = max(1, xe - x)
        for i in range(x, xe, 2):
            self.create_line(i, 0, i, h, fill=lerp(c1, c2, (i - x) / span), width=3)
        self.create_text(w / 2, h / 2, text=self.metin, font=(FONT, 13, "bold"), fill="#ffffff")

    def _gir(self, e):
        self.hover = True
        self.ciz()

    def _cik(self, e):
        self.hover = False
        self.ciz()


class Uygulama:
    def __init__(self, root):
        self.root = root
        self.ayar = ayar_yukle()
        self.motor = Motor(self.ayar)
        self._kayit_zamanlayici = None
        self._kartlar = {}  # efekt -> (cerceve, ad_etiketi, ozet_etiketi, bilgi_etiketi)

        root.title(f"Aula RGB Control {SURUM}")
        root.configure(bg=BG)
        root.resizable(False, False)

        Baslik(root, BG).pack(fill="x")

        govde = tk.Frame(root, bg=BG)
        govde.pack(fill="both", expand=True, padx=20, pady=(12, 16))

        # --- Baslat dugmesi + durum ---
        self.ana = GradientDugme(govde, "BAŞLAT", self._ac_kapat, BG)
        self.ana.pack(fill="x")
        durum_satiri = tk.Frame(govde, bg=BG)
        durum_satiri.pack(pady=(8, 0))
        self.nokta = tk.Label(durum_satiri, text="●", font=(FONT, 10), fg=DIM, bg=BG)
        self.nokta.pack(side="left")
        self.durum = tk.Label(durum_satiri, text="Durdu", font=(FONT, 10), fg=DIM, bg=BG)
        self.durum.pack(side="left", padx=(6, 0))

        # --- Efekt kartlari ---
        tk.Label(govde, text="EFEKT SEÇ", font=(FONT, 9, "bold"), fg=DIM, bg=BG,
                 anchor="w").pack(fill="x", pady=(14, 6))
        izgara = tk.Frame(govde, bg=BG)
        izgara.pack(fill="x")
        for i in range(6):
            izgara.columnconfigure(i, weight=1, uniform="efekt")
        for sira, (key, ad, kisa) in enumerate(EFEKTLER):
            self._efekt_karti_ekle(izgara, key, ad, kisa, sira // 6, sira % 6)
        self._efekt_gorunum()

        # --- Renk + parlaklik karti ---
        kart = tk.Frame(govde, bg=CARD, highlightbackground=KENAR, highlightcolor=KENAR,
                        highlightthickness=1)
        kart.pack(fill="x", pady=(12, 0))
        satir1 = tk.Frame(kart, bg=CARD)
        satir1.pack(fill="x", padx=14, pady=(10, 0))
        tk.Label(satir1, text="Renk:", font=(FONT, 10, "bold"), fg=FG, bg=CARD).pack(side="left")
        self.mod_var = tk.StringVar(value=self.ayar["mod"])
        for metin, deger in (("Gökkuşağı", "gokkusagi"), ("Sabit renk", "sabit")):
            tk.Radiobutton(satir1, text=metin, variable=self.mod_var, value=deger,
                           command=self._mod_degisti, font=(FONT, 10), fg=FG, bg=CARD,
                           activebackground=CARD, selectcolor="#0B0E17").pack(side="left", padx=(10, 0))
        self.ornek = tk.Label(satir1, width=3, bg=self.ayar["renk"], relief="sunken", bd=2)
        self.ornek.pack(side="left", padx=(10, 0))
        self.renk_dugme = tk.Button(satir1, text="Renk seç", command=self._renk_sec,
                                    font=(FONT, 10), bg="#232A42", fg=FG,
                                    activebackground="#232A42", relief="flat",
                                    padx=10, pady=2, cursor="hand2")
        self.renk_dugme.pack(side="left", padx=(8, 0))

        satir2 = tk.Frame(kart, bg=CARD)
        satir2.pack(fill="x", padx=14, pady=(8, 12))
        tk.Label(satir2, text="Parlaklık:", font=(FONT, 10, "bold"), fg=FG, bg=CARD).pack(side="left")
        self.parlaklik = tk.Scale(satir2, from_=5, to=100, orient="horizontal",
                                  showvalue=False, bg=CARD, fg=FG, troughcolor="#232A42",
                                  highlightthickness=0, length=220,
                                  command=self._parlaklik_degisti)
        self.parlaklik.set(self.ayar["parlaklik"])
        self.parlaklik.pack(side="right")

        satir3 = tk.Frame(kart, bg=CARD)
        satir3.pack(fill="x", padx=14, pady=(0, 2))
        self.dalga_satir3 = satir3
        tk.Label(satir3, text="Dalga hızı:", font=(FONT, 10, "bold"), fg=FG, bg=CARD).pack(side="left")
        self.dalga_hizi = tk.Scale(satir3, from_=2, to=14, resolution=0.5, orient="horizontal",
                                   showvalue=True, bg=CARD, fg=FG, troughcolor="#232A42",
                                   highlightthickness=0, length=220,
                                   command=self._dalga_hizi_degisti)
        self.dalga_hizi.set(self.ayar.get("dalga_hizi", 6.0))
        self.dalga_hizi.pack(side="right")

        satir4 = tk.Frame(kart, bg=CARD)
        satir4.pack(fill="x", padx=14, pady=(0, 12))
        self.dalga_satir4 = satir4
        tk.Label(satir4, text="Dalga mesafesi:", font=(FONT, 10, "bold"), fg=FG, bg=CARD).pack(side="left")
        self.dalga_mesafesi = tk.Scale(satir4, from_=1, to=12, resolution=0.5, orient="horizontal",
                                       showvalue=True, bg=CARD, fg=FG, troughcolor="#232A42",
                                       highlightthickness=0, length=220,
                                       command=self._dalga_mesafesi_degisti)
        self.dalga_mesafesi.set(self.ayar.get("dalga_mesafesi", 6.0))
        self.dalga_mesafesi.pack(side="right")

        satir5 = tk.Frame(kart, bg=CARD)
        self.disko_satiri = satir5
        tk.Label(satir5, text="Disko hızı:", font=(FONT, 10, "bold"), fg=FG, bg=CARD).pack(side="left")
        self.disko_hizi = tk.Scale(satir5, from_=0.2, to=4.0, resolution=0.1, orient="horizontal",
                                   showvalue=True, bg=CARD, fg=FG, troughcolor="#232A42",
                                   highlightthickness=0, length=220,
                                   command=self._disko_hizi_degisti)
        self.disko_hizi.set(self.ayar.get("disko_hizi", 1.0))
        self.disko_hizi.pack(side="right")

        alt_satir = tk.Frame(govde, bg=BG)
        alt_satir.pack(pady=(10, 0))
        tk.Label(alt_satir, text="Aula Hub kapalıyken kullanın • Klavye USB kabloyla bağlı olsun",
                 font=(FONT, 8), fg=DIM, bg=BG).pack()
        self.guncelleme_dugme = tk.Button(
            alt_satir, text="⟳ Güncellemeleri Kontrol Et", command=self._guncelleme_penceresi,
            font=(FONT, 9), bg="#232A42", fg=FG, activebackground="#232A42",
            activeforeground=FG, relief="flat", padx=10, pady=3, cursor="hand2")
        self.guncelleme_dugme.pack(pady=(6, 0))

        self._guncelleme_nesil = 0
        self._guncelleme_win = None
        self._guncelleme_bilgi = None
        self._gorunum_senkron()
        root.protocol("WM_DELETE_WINDOW", self._kapat)
        root.update_idletasks()
        root.geometry(f"{root.winfo_reqwidth()}x{root.winfo_reqheight()}")
        self._durum_guncelle()

    # --- efekt kartlari ---
    def _efekt_karti_ekle(self, ebeveyn, key, ad, kisa, sira, sutun):
        kart = tk.Frame(ebeveyn, bg=CARD, highlightbackground=KENAR, highlightcolor=KENAR,
                        highlightthickness=2, width=112, height=92, cursor="hand2")
        kart.grid(row=sira, column=sutun, sticky="nsew", padx=4, pady=4)
        kart.pack_propagate(False)
        ad_etiket = tk.Label(kart, text=ad, font=(FONT, 10, "bold"), fg=FG, bg=CARD,
                             cursor="hand2")
        ad_etiket.pack(pady=(7, 0))
        ozet_etiket = tk.Label(kart, text=kisa, font=(FONT, 8), fg=DIM, bg=CARD,
                               cursor="hand2", wraplength=104, justify="center")
        ozet_etiket.pack()
        bilgi_etiket = tk.Label(kart, text="ⓘ Nasıl çalışır?", font=(FONT, 8, "underline"),
                                fg=ACCENT1, bg=CARD, cursor="hand2")
        bilgi_etiket.pack(pady=(3, 6))

        self._kartlar[key] = (kart, ad_etiket, ozet_etiket, bilgi_etiket)
        for parca in (kart, ad_etiket, ozet_etiket):
            parca.bind("<Button-1>", lambda e, k=key: self._efekt_sec(k))
            parca.bind("<Enter>", lambda e, k=key: self._kart_hover(k, True))
            parca.bind("<Leave>", lambda e, k=key: self._kart_hover(k, False))
        bilgi_etiket.bind("<Button-1>", lambda e, k=key: self._bilgi_ac(k))

    def _kart_hover(self, key, ustunde):
        kart, ad_etiket, ozet_etiket, bilgi_etiket = self._kartlar[key]
        secili = self.ayar.get("efekt") == key
        renk = CARD2 if (ustunde or secili) else CARD
        for parca in (kart, ad_etiket, ozet_etiket, bilgi_etiket):
            parca.config(bg=renk)

    def _efekt_gorunum(self):
        for key, (kart, ad_etiket, ozet_etiket, bilgi_etiket) in self._kartlar.items():
            secili = self.ayar.get("efekt") == key
            zemin = CARD2 if secili else CARD
            kart.config(highlightcolor=ACCENT1 if secili else KENAR, bg=zemin)
            ad_etiket.config(fg=ACCENT1 if secili else FG, bg=zemin)
            ozet_etiket.config(bg=zemin)
            bilgi_etiket.config(bg=zemin)

    def _efekt_sec(self, key):
        self.ayar["efekt"] = key
        self._efekt_gorunum()
        self._gorunum_senkron()
        self._kart_hover(key, True)
        self._kaydet_planla()

    def _bilgi_ac(self, key):
        self._efekt_sec(key)
        ad = EFEKT_AD.get(key, key)
        kisa = next((k for kk, _a, k in EFEKTLER if kk == key), "")
        aciklama, adimlar = EFEKT_BILGI.get(key, ("", []))
        pencere = tk.Toplevel(self.root)
        pencere.title(f"{ad} — Nasıl çalışır?")
        pencere.configure(bg=BG)
        pencere.resizable(False, False)
        pencere.transient(self.root)
        tk.Label(pencere, text=ad, font=(FONT, 15, "bold"), fg=ACCENT1, bg=BG,
                 anchor="w").pack(fill="x", padx=20, pady=(14, 2))
        tk.Label(pencere, text=kisa, font=(FONT, 10, "italic"), fg=DIM, bg=BG,
                 anchor="w").pack(fill="x", padx=20)
        tk.Frame(pencere, height=1, bg=KENAR).pack(fill="x", padx=20, pady=(10, 4))
        tk.Label(pencere, text=aciklama, font=(FONT, 10), fg=FG, bg=BG,
                 wraplength=440, justify="left", anchor="w").pack(fill="x", padx=20, pady=(6, 8))
        tk.Label(pencere, text="Nasıl kullanılır?", font=(FONT, 10, "bold"), fg=FG, bg=BG,
                 anchor="w").pack(fill="x", padx=20)
        adim_metni = "\n".join("•  " + s for s in adimlar)
        tk.Label(pencere, text=adim_metni, font=(FONT, 10), fg=DIM, bg=BG,
                 wraplength=440, justify="left", anchor="w").pack(fill="x", padx=20, pady=(2, 6))
        tk.Button(pencere, text="Anladım, kapat", command=pencere.destroy,
                  font=(FONT, 10, "bold"), bg=ACCENT2, fg="white",
                  activebackground=ACCENT2, relief="flat", padx=18, pady=6,
                  cursor="hand2").pack(pady=(8, 16))
        pencere.update_idletasks()
        x = self.root.winfo_rootx() + max(0, (self.root.winfo_width() - pencere.winfo_reqwidth()) // 2)
        y = self.root.winfo_rooty() + max(0, (self.root.winfo_height() - pencere.winfo_reqheight()) // 2)
        pencere.geometry(f"+{x}+{y}")

    # --- ayar degisiklikleri ---
    def _kaydet_planla(self):
        if self._kayit_zamanlayici is not None:
            self.root.after_cancel(self._kayit_zamanlayici)
        self._kayit_zamanlayici = self.root.after(400, lambda: ayar_kaydet(self.ayar))

    def _gorunum_senkron(self):
        self.renk_dugme.config(state="normal" if self.ayar["mod"] == "sabit" else "disabled")
        self.ornek.config(bg=self.ayar["renk"])
        # Dalga hiz/mesafe kaydiricilari sadece Dalga efektinde gorunur
        dalga_acik = self.ayar.get("efekt") == "dalga"
        for satir, alt_bosluk in ((self.dalga_satir3, 2), (self.dalga_satir4, 12)):
            if dalga_acik:
                if not satir.winfo_manager():
                    satir.pack(fill="x", padx=14, pady=(0, alt_bosluk))
            else:
                satir.pack_forget()
        # Disko hizi kaydiricisi sadece disko efektlerinde gorunur
        if self.ayar.get("efekt") in ("disko1", "disko2"):
            if not self.disko_satiri.winfo_manager():
                self.disko_satiri.pack(fill="x", padx=14, pady=(0, 12))
        else:
            self.disko_satiri.pack_forget()
        try:
            self.root.update_idletasks()
            self.root.geometry(f"{self.root.winfo_reqwidth()}x{self.root.winfo_reqheight()}")
        except Exception:
            pass

    def _mod_degisti(self):
        self.ayar["mod"] = self.mod_var.get()
        self._gorunum_senkron()
        self._kaydet_planla()

    def _parlaklik_degisti(self, v):
        self.ayar["parlaklik"] = int(float(v))
        self._kaydet_planla()

    def _dalga_hizi_degisti(self, v):
        self.ayar["dalga_hizi"] = round(float(v), 2)
        self._kaydet_planla()

    def _dalga_mesafesi_degisti(self, v):
        self.ayar["dalga_mesafesi"] = round(float(v), 2)
        self._kaydet_planla()

    def _disko_hizi_degisti(self, v):
        self.ayar["disko_hizi"] = round(float(v), 2)
        self._kaydet_planla()

    def _renk_sec(self):
        sonuc = colorchooser.askcolor(color=self.ayar["renk"], title="Tuş rengi")
        if sonuc and sonuc[1]:
            self.ayar["renk"] = sonuc[1]
            self._gorunum_senkron()
            self._kaydet_planla()

    # --- baslat / durdur ---
    def _ac_kapat(self):
        if self.motor.calisiyor:
            self.motor.durdur()
        else:
            self.motor.baslat()
        if self.motor.calisiyor:
            self.ana.ayarla(metin="DURDUR", c1="#FB7185", c2="#F43F5E")
        else:
            self.ana.ayarla(metin="BAŞLAT", c1=ACCENT1, c2=ACCENT2)

    def _durum_guncelle(self):
        if self.motor.durum_hata:
            renk = HATA
        elif self.motor.calisiyor:
            renk = YESIL
        else:
            renk = DIM
        self.nokta.config(fg=renk)
        self.durum.config(text=self.motor.durum, fg=renk)
        self.root.after(500, self._durum_guncelle)

    # --- otomatik guncelleme ---
    def _guncelleme_penceresi(self):
        if self._guncelleme_win is not None:
            try:
                if self._guncelleme_win.winfo_exists():
                    self._guncelleme_win.lift()
                    self._guncelleme_win.focus_set()
                    return
            except tk.TclError:
                pass
        self._guncelleme_nesil += 1
        nesil = self._guncelleme_nesil
        self._guncelleme_bilgi = None
        self._guncelleme_mesgul = False
        win = tk.Toplevel(self.root)
        win.title("Güncellemeler")
        win.configure(bg=BG)
        win.resizable(False, False)
        win.transient(self.root)
        win.protocol("WM_DELETE_WINDOW", lambda: self._guncelleme_kapat(win))
        self._guncelleme_win = win

        govde = tk.Frame(win, bg=BG)
        govde.pack(fill="both", expand=True, padx=20, pady=16)
        tk.Label(govde, text="Güncelleme Merkezi", font=(FONT, 15, "bold"),
                 fg=ACCENT1, bg=BG, anchor="w").pack(fill="x")
        tk.Label(govde, text=f"Mevcut sürüm: {SURUM}", font=(FONT, 10),
                 fg=DIM, bg=BG, anchor="w").pack(fill="x", pady=(2, 8))
        self._guncelleme_mesaj = tk.Label(
            govde, text="Kontrol ediliyor...", font=(FONT, 10), fg=FG, bg=BG,
            wraplength=420, justify="left", anchor="w")
        self._guncelleme_mesaj.pack(fill="x")
        self._guncelleme_notlar = tk.Text(
            govde, height=9, width=56, font=(FONT, 9), bg=CARD, fg=FG,
            relief="flat", wrap="word", padx=10, pady=8,
            insertbackground=FG, highlightthickness=1,
            highlightbackground=KENAR, highlightcolor=KENAR)
        self._guncelleme_notlar.pack(fill="x", pady=(8, 0))
        self._guncelleme_notlar.config(state="disabled")
        self._guncelleme_bar = tk.Canvas(govde, height=8, bg="#232A42",
                                         highlightthickness=0, bd=0)
        self._guncelleme_bar.pack(fill="x", pady=(10, 0))
        self._guncelleme_bar_dolgu = self._guncelleme_bar.create_rectangle(
            0, 0, 0, 8, fill=ACCENT1, width=0)
        dugmeler = tk.Frame(govde, bg=BG)
        dugmeler.pack(fill="x", pady=(14, 0))
        self._guncelleme_indir_btn = tk.Button(
            dugmeler, text="İndir ve Güncelle",
            command=lambda: self._guncelleme_indir(win, nesil),
            font=(FONT, 10, "bold"), bg=ACCENT2, fg="white",
            activebackground=ACCENT2, activeforeground="white", relief="flat",
            padx=16, pady=6, cursor="hand2", state="disabled")
        self._guncelleme_indir_btn.pack(side="left")
        self._guncelleme_kontrol_btn = tk.Button(
            dugmeler, text="Yeniden Kontrol Et",
            command=lambda: self._guncelleme_kontrol_baslat(win, nesil),
            font=(FONT, 10), bg="#232A42", fg=FG, activebackground="#232A42",
            activeforeground=FG, relief="flat", padx=12, pady=6,
            cursor="hand2", state="disabled")
        self._guncelleme_kontrol_btn.pack(side="left", padx=(8, 0))
        tk.Button(dugmeler, text="Kapat", command=lambda: self._guncelleme_kapat(win),
                  font=(FONT, 10), bg="#232A42", fg=FG, activebackground="#232A42",
                  activeforeground=FG, relief="flat", padx=12, pady=6,
                  cursor="hand2").pack(side="right")
        win.update_idletasks()
        x = self.root.winfo_rootx() + max(0, (self.root.winfo_width() - win.winfo_reqwidth()) // 2)
        y = self.root.winfo_rooty() + max(0, (self.root.winfo_height() - win.winfo_reqheight()) // 2)
        win.geometry(f"+{x}+{y}")
        self._guncelleme_kontrol_baslat(win, nesil)

    def _guncelleme_mesaj_yaz(self, metin, renk=None):
        try:
            if self._guncelleme_win is not None and self._guncelleme_win.winfo_exists():
                self._guncelleme_mesaj.config(text=metin, fg=renk or FG)
        except tk.TclError:
            pass

    def _guncelleme_bar_ayarla(self, oran):
        try:
            if self._guncelleme_win is None or not self._guncelleme_win.winfo_exists():
                return
            genislik = max(0, self._guncelleme_bar.winfo_width())
            oran = max(0.0, min(1.0, float(oran)))
            self._guncelleme_bar.coords(self._guncelleme_bar_dolgu, 0, 0,
                                        int(genislik * oran), 8)
        except (tk.TclError, ValueError):
            pass

    def _guncelleme_kapat(self, win):
        self._guncelleme_nesil += 1
        self._guncelleme_win = None
        try:
            win.destroy()
        except tk.TclError:
            pass

    def _guncelleme_kontrol_baslat(self, win, nesil):
        if nesil != self._guncelleme_nesil or self._guncelleme_mesgul:
            return
        try:
            if not win.winfo_exists():
                return
        except tk.TclError:
            return
        self._guncelleme_mesgul = True
        self._guncelleme_bilgi = None
        self._guncelleme_indir_btn.config(state="disabled")
        self._guncelleme_kontrol_btn.config(state="disabled")
        self._guncelleme_notlar.config(state="normal")
        self._guncelleme_notlar.delete("1.0", "end")
        self._guncelleme_notlar.config(state="disabled")
        self._guncelleme_bar_ayarla(0.0)
        self._guncelleme_mesaj_yaz("GitHub'daki en son sürüm kontrol ediliyor...", DIM)
        kuyruk = queue.Queue()

        def isci():
            try:
                sonuc = guncelleme_kontrol(SURUM)
            except GuncellemeHatasi as h:
                sonuc = {"hata": str(h)}
            except Exception as e:  # beklenmeyen hata pencereyi kilitlemesin
                sonuc = {"hata": f"Beklenmeyen hata: {e}"}
            kuyruk.put(sonuc)

        threading.Thread(target=isci, daemon=True).start()
        self._guncelleme_bekle(win, nesil, kuyruk, "kontrol", None)

    def _guncelleme_bekle(self, win, nesil, kuyruk, asama, durum):
        if nesil != self._guncelleme_nesil:
            return
        try:
            if not win.winfo_exists():
                return
        except tk.TclError:
            return
        try:
            sonuc = kuyruk.get_nowait()
        except queue.Empty:
            if asama == "indirme" and durum is not None:
                okunan_mb = durum.get("okunan", 0) / (1024 * 1024)
                toplam = durum.get("toplam", 0)
                if toplam:
                    self._guncelleme_bar_ayarla(durum.get("okunan", 0) / toplam)
                    self._guncelleme_mesaj_yaz(
                        f"Güncelleme indiriliyor... {okunan_mb:.1f} / "
                        f"{toplam / (1024 * 1024):.1f} MB", FG)
                else:
                    self._guncelleme_mesaj_yaz(
                        f"Güncelleme indiriliyor... {okunan_mb:.1f} MB", FG)
            self.root.after(100, lambda: self._guncelleme_bekle(
                win, nesil, kuyruk, asama, durum))
            return
        if asama == "kontrol":
            self._guncelleme_kontrol_sonucu(win, nesil, sonuc)
        else:
            self._guncelleme_indirme_sonucu(win, nesil, sonuc)

    def _guncelleme_kontrol_sonucu(self, win, nesil, sonuc):
        self._guncelleme_mesgul = False
        if nesil != self._guncelleme_nesil:
            return
        if "hata" in sonuc:
            self._guncelleme_mesaj_yaz("Kontrol edilemedi: " + sonuc["hata"], HATA)
            self._guncelleme_kontrol_btn.config(state="normal")
            return
        self._guncelleme_bilgi = sonuc
        yeni = sonuc.get("surum", "?")
        if not sonuc.get("guncelleme_var"):
            self._guncelleme_mesaj_yaz(
                f"Uygulaman güncel! (Mevcut: {SURUM}, en son sürüm: {yeni})", YESIL)
            self._guncelleme_bar_ayarla(1.0)
            self._guncelleme_kontrol_btn.config(state="normal")
            return
        notlar = sonuc.get("notlar") or "(Sürüm notu yok.)"
        self._guncelleme_notlar.config(state="normal")
        self._guncelleme_notlar.delete("1.0", "end")
        self._guncelleme_notlar.insert("1.0", notlar)
        self._guncelleme_notlar.config(state="disabled")
        varlik = sonuc.get("varlik")
        if not varlik:
            self._guncelleme_mesaj_yaz(
                f"Yeni sürüm {yeni} yayında ama indirilebilir paket bulunamadı.\n"
                f"Elle indirmek için: {sonuc.get('sayfa', '')}", HATA)
            self._guncelleme_kontrol_btn.config(state="normal")
            return
        # Klasore gercekten yazilabiliyor mu? (Program Files vb. icin)
        try:
            deneme = os.path.join(KLASOR, ".guncelleme_yazma_testi")
            with open(deneme, "wb") as f:
                f.write(b"")
            os.remove(deneme)
            yazilabilir = True
        except OSError:
            yazilabilir = False
        if not yazilabilir:
            self._guncelleme_mesaj_yaz(
                f"Yeni sürüm {yeni} hazır! Ancak uygulama klasörüne yazma izni yok:\n"
                f"{KLASOR}\nUygulamayı yönetici olarak çalıştır ya da paketi elle indir:\n"
                f"{sonuc.get('sayfa', '')}", HATA)
            self._guncelleme_kontrol_btn.config(state="normal")
            return
        self._guncelleme_mesaj_yaz(
            f"Yeni sürüm hazır: {yeni} (mevcut: {SURUM})\n"
            "İndir ve Güncelle'ye bas; uygulama kendini güncelleyip yeniden başlayacak.",
            YESIL)
        self._guncelleme_indir_btn.config(state="normal")
        self._guncelleme_kontrol_btn.config(state="normal")

    def _guncelleme_indir(self, win, nesil):
        bilgi = self._guncelleme_bilgi or {}
        varlik = bilgi.get("varlik")
        if not varlik or self._guncelleme_mesgul or nesil != self._guncelleme_nesil:
            return
        self._guncelleme_mesgul = True
        self._guncelleme_indir_btn.config(state="disabled")
        self._guncelleme_kontrol_btn.config(state="disabled")
        self._guncelleme_bar_ayarla(0.0)
        self._guncelleme_mesaj_yaz("Güncelleme indiriliyor...", FG)
        durum = {"okunan": 0, "toplam": 0}
        kuyruk = queue.Queue()

        def ilerleme(_oran, okunan, toplam):
            durum["okunan"] = okunan
            durum["toplam"] = toplam

        def isci():
            try:
                hazirlik = indir_ve_hazirla(varlik, KLASOR, ilerleme=ilerleme)
                sonuc = {"hazirlik": hazirlik}
            except GuncellemeHatasi as h:
                sonuc = {"hata": str(h)}
            except Exception as e:
                sonuc = {"hata": f"Beklenmeyen hata: {e}"}
            kuyruk.put(sonuc)

        threading.Thread(target=isci, daemon=True).start()
        self._guncelleme_bekle(win, nesil, kuyruk, "indirme", durum)

    def _guncelleme_indirme_sonucu(self, win, nesil, sonuc):
        if nesil != self._guncelleme_nesil:
            return
        if "hata" in sonuc:
            self._guncelleme_mesgul = False
            self._guncelleme_mesaj_yaz("Güncelleme yapılamadı: " + sonuc["hata"], HATA)
            self._guncelleme_indir_btn.config(state="normal")
            self._guncelleme_kontrol_btn.config(state="normal")
            return
        hazirlik = sonuc["hazirlik"]
        self._guncelleme_bar_ayarla(1.0)
        self._guncelleme_mesaj_yaz(
            "Güncelleme indirildi. Uygulama kapanıp yeni sürümle açılacak...", YESIL)
        self._guncelleme_indir_btn.config(state="disabled")
        self._guncelleme_kontrol_btn.config(state="disabled")
        self.root.after(900, lambda: self._guncelleme_uygula(win, nesil, hazirlik))

    def _guncelleme_uygula(self, win, nesil, hazirlik):
        if nesil != self._guncelleme_nesil:
            return
        try:
            guncelleme_baslat(hazirlik)
        except GuncellemeHatasi as h:
            self._guncelleme_mesgul = False
            self._guncelleme_mesaj_yaz("Güncelleme başlatılamadı: " + str(h), HATA)
            self._guncelleme_indir_btn.config(state="normal")
            self._guncelleme_kontrol_btn.config(state="normal")
            return
        # Uygulamayi kapat; .bat birkac saniye bekleyip dosyalari degistirecek
        # ve yeni surumu baslatacak.
        self._kapat()

    def _kapat(self):
        self._guncelleme_nesil += 1
        try:
            self.motor.durdur()
        finally:
            ayar_kaydet(self.ayar)
            self.root.destroy()


def main():
    try:  # net (bulanik olmayan) yazi icin Windows DPI farkindaliti
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    try:
        root = tk.Tk()
        Uygulama(root)
        root.mainloop()
    except Exception:
        # Hata sessizce kaybolmasin: gunluge yaz + konsolda goster
        import traceback
        metin = traceback.format_exc()
        print(metin)
        try:
            with open(os.path.join(KLASOR, "hata_gunlugu.txt"), "w", encoding="utf-8") as f:
                f.write(metin)
        except Exception:
            pass
        raise


if __name__ == "__main__":
    main()
