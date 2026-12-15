"""
sparklinkv2_hid.py - SparkLinkV2 ailesi (AG60/75, BOX63, WIN EVO,
AULA60/66, GALAXY 600, AG63, F68RX) ile dogrudan USB iletisim katmani.
Aula Hub'daki SparkLinkV2 protokolunden alindi:

  - Paket: 64 bayt, reportId=0, basliksiz ham komut dizisi
  - Komut sinifi 3 (Lighting): [3, alt_komut, alan, ...]
  - Alt komutlar: Read=1, Write=2, ReadBack=3, Custom=4
  - Alanlar (ei): Keyboard=0 ...; yapilandirma: Base=0
  - Base oku: [3,1,0,0] -> yanit [3,1,alan,config,acik,mod,parlaklik,hiz,yon,sabit]
  - Base yaz: [3,2,0,0,acik,mod,parlaklik,hiz,yon,sabit]
  - Ozel renkler: sayfa basina 15 tus, toplam 9 sayfa (126 tus):
    oku [3,3,0,sayfa] -> [B,G,R,255flag] girisleri (4 baytlik)
    yaz [3,4,0,sayfa] + 15 x [B,G,R,flag]

Dikkat: Bu backend gercek V2 cihaziyla henuz dogrulanmadi
(elimizde yok); paket bicimi Aula Hub koduyla ayni.
"""

import ctypes
import queue
import threading
import time

from aula_hid import _ac, byref, cihazlari_bul, kernel32

CMD_LIGHTING = 3
ALT_READ = 1
ALT_WRITE = 2
ALT_READBACK = 3
ALT_CUSTOM = 4
ALAN_KLAVYE = 0
YAPILANDIRMA_BASE = 0
GENERIC_R = 0x80000000
GENERIC_W = 0x40000000


def paket_kur(veri):
    """Komut dizisini 64 baytlik pakete koyar (JS'deki k() ile ayni)."""
    pkt = bytearray(64)
    v = bytes(veri)[:64]
    pkt[:len(v)] = v
    return bytes(pkt)


class SparkLinkV2Klavye:
    """SparkLinkV2 klavyelerine renk gonderir, ayarlarini okur."""

    def __init__(self, profil):
        self.profil = profil
        self.ad = profil["ad"]
        self._wh = None
        self._rh = None
        self.out_len = 65
        self.in_len = 65
        self._kuyruk = None
        self.bagli = False
        self._son_config = None

    # ---------------- baglanti ----------------
    def baglan(self):
        if self.bagli:
            return True
        liste = cihazlari_bul([self.profil])
        if not liste:
            return False
        _p, yol, self.out_len, self.in_len = liste[0]
        wh = _ac(yol, GENERIC_W)
        rh = _ac(yol, GENERIC_R) if wh is not None else None
        if wh is None or rh is None:
            if wh is not None:
                kernel32.CloseHandle(wh)
            if rh is not None:
                kernel32.CloseHandle(rh)
            return False
        self._wh = wh
        self._rh = rh
        self._kuyruk = queue.Queue()
        self.bagli = True
        threading.Thread(target=self._okuyucu, args=(rh, self._kuyruk), daemon=True).start()
        return True

    def kapat(self):
        self.bagli = False
        for h in (self._wh, self._rh):
            if h is not None:
                kernel32.CloseHandle(h)
        self._wh = None
        self._rh = None
        self._kuyruk = None

    def _okuyucu(self, rh, kuyruk):
        while True:
            buf = ctypes.create_string_buffer(self.in_len)
            okunan = ctypes.c_uint32(0)
            if not kernel32.ReadFile(rh, buf, self.in_len, byref(okunan), None):
                return
            kuyruk.put(buf.raw[:okunan.value])

    # ---------------- gonder / al ----------------
    def _gonder(self, pkt64):
        if not self.bagli or self._wh is None:
            return False
        veri = (bytes([0]) + bytes(pkt64)).ljust(self.out_len, b"\x00")[:self.out_len]
        buf = ctypes.create_string_buffer(veri, self.out_len)
        yazilan = ctypes.c_uint32(0)
        ok = kernel32.WriteFile(self._wh, buf, self.out_len, byref(yazilan), None)
        if not ok:
            self.bagli = False
        return bool(ok)

    def _bekle(self, alt_komut, sayfa=None, timeout=2.0):
        """[3, alt, alan, sayfa/config, ...] bicimli yaniti bekler."""
        q = self._kuyruk
        if q is None:
            return None
        son = time.monotonic() + timeout
        while True:
            kalan = son - time.monotonic()
            if kalan <= 0:
                return None
            try:
                d = q.get(timeout=kalan)
            except queue.Empty:
                return None
            p = d[1:] if d and d[0] == 0 else d  # reportId'yi at
            if len(p) >= 4 and p[0] == CMD_LIGHTING and p[1] == alt_komut:
                if sayfa is None or p[3] == sayfa:
                    return p

    def _sorgu(self, veri, alt_komut, sayfa=None, timeout=2.0):
        if not self._gonder(paket_kur(veri)):
            raise ConnectionError("klavyeye yazilamadi")
        yanit = self._bekle(alt_komut, sayfa, timeout)
        if yanit is None:
            raise TimeoutError("klavyeden yanit gelmedi")
        return yanit

    # ---------------- ana isik ayari (Base) ----------------
    def config_oku(self, timeout=2.0):
        p = self._sorgu(bytes((CMD_LIGHTING, ALT_READ, ALAN_KLAVYE, YAPILANDIRMA_BASE)),
                        ALT_READ, timeout=timeout)

        def b(i):
            return p[i] if 0 <= i < len(p) else 0

        cfg = {
            "mode": b(5),
            "luminance": b(6),
            "speed": b(7),
            "direction": b(8),
            "selectStaticColor": b(9),
            "open": b(4) != 0,
        }
        self._son_config = cfg
        return cfg

    def config_yaz(self, cfg):
        if cfg is None:
            return False
        veri = bytes((CMD_LIGHTING, ALT_WRITE, ALAN_KLAVYE, YAPILANDIRMA_BASE,
                      1 if cfg.get("open", True) else 0,
                      cfg.get("mode", 0), cfg.get("luminance", 4),
                      cfg.get("speed", 0), cfg.get("direction", 0),
                      cfg.get("selectStaticColor", 0)))
        if not self._gonder(paket_kur(veri)):
            return False
        # Cihaz yaniti genelde ayni bicimde doner; kisa sure bekle ama sart kosma
        try:
            self._bekle(ALT_WRITE, timeout=0.5)
        except Exception:
            pass
        return True

    def ozel_mod_ac(self):
        # V2'de ozel renkler base modun ustune yaziliyor; sadece acik olmasini sagla
        prev = self._son_config
        if prev is None:
            try:
                prev = self.config_oku(timeout=1.0)
            except Exception:
                prev = {"mode": 1, "luminance": 4, "speed": 2, "direction": 0,
                        "selectStaticColor": 0, "open": True}
        cfg = dict(prev)
        cfg["open"] = True
        return self.config_yaz(cfg)

    # ---------------- ozel renkler (sayfali, 15 tus/sayfa) ----------------
    def katman_no(self, timeout=2.0):
        return 0

    def renkleri_oku(self, katman=0, timeout=3.0):
        arr = bytearray(396)
        yerlesim = self.profil.get("yerlesim") or {}
        ok_sayfa = 0
        for sayfa in range(9):
            try:
                p = self._sorgu(bytes((CMD_LIGHTING, ALT_READBACK, ALAN_KLAVYE, sayfa)),
                                ALT_READBACK, sayfa=sayfa, timeout=1.0)
            except Exception:
                continue
            ok_sayfa += 1
            veri = p[4:64]
            for j in range(15):
                flat = sayfa * 15 + j
                if flat in yerlesim and flat < 132:
                    b_, g_, r_ = veri[4 * j], veri[4 * j + 1], veri[4 * j + 2]
                    arr[3 * flat] = r_
                    arr[3 * flat + 1] = g_
                    arr[3 * flat + 2] = b_
        if ok_sayfa == 0:
            raise TimeoutError("klavyeden ozel renk yaniti gelmedi")
        return arr

    def renkleri_yaz(self, katman, arr):
        yerlesim = self.profil.get("yerlesim") or {}
        for sayfa in range(9):
            veri = bytearray((CMD_LIGHTING, ALT_CUSTOM, ALAN_KLAVYE, sayfa))
            for j in range(15):
                flat = sayfa * 15 + j
                if flat in yerlesim and flat < 132:
                    veri += bytes((arr[3 * flat + 2], arr[3 * flat + 1], arr[3 * flat], 255))
                else:
                    veri += bytes((0, 0, 0, 0))
            if not self._gonder(paket_kur(bytes(veri))):
                return False
        return True

    def kaydet(self):
        return True  # V2'de ayri kaydetme adimi yok

    # Geriye uyumluluk takma adlari
    get_config = config_oku
    set_custom_colors = renkleri_yaz
    get_custom_colors = renkleri_oku
