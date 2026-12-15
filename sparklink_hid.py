"""
sparklink_hid.py - SparkLinkV1 ailesi (WIN60/68 HE PRO/MAX, HERO 68 HE)
ile dogrudan USB (HID) iletisim katmani. Aula Hub'daki SparkLinkV1
protokolunden birebir alindi:

  - Arayuz: usagePage=0xFFA0, usage=1, reportId=0, paket 64 bayt
  - Cerceve: [0x5C, uzunluk, komut, checksum, veri..., kalanlar 0]
    checksum = (53 + 92 + uzunluk + komut + son_veri_bayti) & 0xFF
  - Komut 24 (PRGB): ana isik ayari. Veri:
    [get/set, 0,0,0,0, (B,G,R,255)xN, 0,0,0,0, bayraklar, parlaklik,
     mod, hiz, uyku, sabit_renk_idx, dinamik_id]
    mod 21 = tusa ozel renk (custom), mod 22 = sabit renk
  - Komut 42 (KRGB): tusa ozel renkler.
    Get: [0, tus] -> yanit [durum, tus, R, G, B]
    Set (tek): [1, tus, R, G, B]
    Set (toplu): [1, (tus,R,G,B)xN] N<=14, kalan baytlar 0xFF
    Kaydet: [1, 254, 254, 254, 254]

Dikkat: Bu backend gercek PRO cihaziyla henuz dogrulanmadi
(elimizde PRO klavye yok); paket bicimi Aula Hub koduyla ayni.
"""

import ctypes
import queue
import threading
import time

from aula_hid import _ac, byref, cihazlari_bul, kernel32

CMD_PRGB = 24
CMD_KRGB = 42
MOD_OZEL = 21
GENERIC_R = 0x80000000
GENERIC_W = 0x40000000


def _checksum(uzunluk, komut, veri):
    s = 53 + 92 + uzunluk + komut
    if 0 < uzunluk <= 252 and veri:
        s += veri[-1]
    return s & 0xFF


def paket_kur(komut, veri):
    """64 baytlik SparkLink paketi kurar."""
    veri = bytes(veri)
    pkt = bytearray(64)
    pkt[0] = 92
    pkt[1] = len(veri)
    pkt[2] = komut
    pkt[3] = _checksum(len(veri), komut, veri)
    pkt[4:4 + len(veri)] = veri
    return bytes(pkt)


def config_ayristir(payload):
    """PRGB yanit verisini (basliksiz payload) sozluge cevirir."""
    def b(i):
        return payload[i] if 0 <= i < len(payload) else 0

    colors = []
    s = 5
    for _ in range(7):
        bb, gg, rr = b(s), b(s + 1), b(s + 2)
        colors.append((rr, gg, bb))
        s += 4
    flags = b(37)
    return {
        "open": bool(flags & 1),
        "direction": bool(flags & 2),
        "superResponse": bool(flags & 16),
        "luminance": b(38),
        "mode": b(39),
        "speed": b(40),
        "sleepDelay": b(41),
        "staticColor": b(42),
        "dynamicColorId": b(43),
        "colors": colors,
    }


class SparkLinkKlavye:
    """SparkLinkV1 klavyelerine renk gonderir, ayarlarini okur."""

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
    def _gonder_paket(self, pkt64):
        if not self.bagli or self._wh is None:
            return False
        veri = (bytes([0]) + bytes(pkt64)).ljust(self.out_len, b"\x00")[:self.out_len]
        buf = ctypes.create_string_buffer(veri, self.out_len)
        yazilan = ctypes.c_uint32(0)
        ok = kernel32.WriteFile(self._wh, buf, self.out_len, byref(yazilan), None)
        if not ok:
            self.bagli = False
        return bool(ok)

    def _bekle(self, komut, timeout=2.0):
        """Komuta uyan yaniti bekler; basliksiz payload dondurur."""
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
            # Wire: [reportId=0, 92, len, cmd, checksum, veri...]
            if len(d) >= 5 and d[0] == 0 and d[1] == 92 and d[3] == komut:
                return d[5:5 + d[2]]

    def _sorgu(self, komut, veri, timeout=2.0):
        if not self._gonder_paket(paket_kur(komut, veri)):
            raise ConnectionError("klavyeye yazilamadi")
        yanit = self._bekle(komut, timeout)
        if yanit is None:
            raise TimeoutError("klavyeden yanit gelmedi")
        return yanit

    # ---------------- ana isik ayari (komut 24, PRGB) ----------------
    def _config_verisi(self, cfg, get=False):
        veri = bytearray()
        veri.append(0 if get else 1)
        veri += b"\x00\x00\x00\x00"
        for (r, g, b) in (cfg.get("colors") or [])[:7]:
            veri += bytes((b, g, r, 255))
        veri += b"\x00\x00\x00\x00"
        flags = 0
        if cfg.get("open"):
            flags |= 1
        if cfg.get("direction"):
            flags |= 2
        if cfg.get("superResponse"):
            flags |= 16
        veri += bytes((flags, cfg.get("luminance", 4), cfg.get("mode", 0),
                       cfg.get("speed", 0), cfg.get("sleepDelay", 0),
                       cfg.get("staticColor", 0), cfg.get("dynamicColorId", 0)))
        return bytes(veri)

    def config_oku(self, timeout=2.0):
        veri = self._config_verisi({
            "colors": [(0, 0, 0)] * 7, "open": False, "direction": False,
            "superResponse": False, "luminance": 0, "mode": 0, "speed": 0,
            "sleepDelay": 0, "staticColor": 0, "dynamicColorId": 0,
        }, get=True)
        yanit = self._sorgu(CMD_PRGB, veri, timeout)
        cfg = config_ayristir(yanit)
        self._son_config = cfg
        return cfg

    def config_yaz(self, cfg):
        if cfg is None:
            return False
        return self._gonder_paket(paket_kur(CMD_PRGB, self._config_verisi(cfg)))

    def ozel_mod_ac(self):
        prev = self._son_config or {}
        cfg = {
            "open": True,
            "direction": prev.get("direction", False),
            "superResponse": prev.get("superResponse", False),
            "luminance": prev.get("luminance", 4),
            "mode": MOD_OZEL,
            "speed": 0,
            "sleepDelay": prev.get("sleepDelay", 0),
            "staticColor": prev.get("staticColor", 0),
            "dynamicColorId": prev.get("dynamicColorId", 0),
            "colors": prev.get("colors") or [(255, 0, 0)],
        }
        return self._gonder_paket(paket_kur(CMD_PRGB, self._config_verisi(cfg)))

    # ---------------- tusa ozel renkler (komut 42, KRGB) ----------------
    def katman_no(self):
        return 0

    def _tus_hidKod(self, index):
        yerlesim = self.profil.get("yerlesim") or {}
        v = yerlesim.get(index)
        return v[0] if v else None

    def renkleri_oku(self, katman=0, timeout=2.0):
        arr = bytearray(396)
        ok = 0
        yerlesim = self.profil.get("yerlesim") or {}
        for index in sorted(yerlesim):
            kod = yerlesim[index][0]
            if kod > 255:
                continue  # Fn gibi ozel tuslar tek bayta sigmaz, atla
            try:
                yanit = self._sorgu(CMD_KRGB, bytes((0, kod)), timeout=1.0)
            except Exception:
                continue
            if len(yanit) >= 5 and yanit[1] == kod:
                arr[3 * index:3 * index + 3] = yanit[2:5]
                ok += 1
        if ok == 0:
            raise TimeoutError("klavyeden ozel renk yaniti gelmedi")
        return arr

    def renkleri_yaz(self, katman, arr):
        yerlesim = self.profil.get("yerlesim") or {}
        girisler = []
        for index in sorted(yerlesim):
            kod = yerlesim[index][0]
            if kod > 255:
                continue  # Fn gibi ozel tuslar tek bayta sigmaz, atla
            girisler.append((kod, arr[3 * index], arr[3 * index + 1], arr[3 * index + 2]))
        for i in range(0, len(girisler), 14):
            grup = girisler[i:i + 14]
            veri = bytearray([1])
            for (kod, r, g, b) in grup:
                veri += bytes((kod, r, g, b))
            pkt = bytearray(paket_kur(CMD_KRGB, bytes(veri)))
            for j in range(4 + len(veri), 64):
                pkt[j] = 255
            if not self._gonder_paket(bytes(pkt)):
                return False
        return True

    def kaydet(self):
        """Ozel renkleri flash'a kaydeder (tek tus kimligi 254)."""
        return self._gonder_paket(paket_kur(CMD_KRGB, bytes((1, 254, 254, 254, 254))))

    # Geriye uyumluluk takma adlari
    get_config = config_oku
    set_custom_colors = renkleri_yaz
    get_custom_colors = renkleri_oku
