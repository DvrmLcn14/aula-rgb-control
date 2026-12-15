"""
hfd_hid.py - HFD ailesi Aula klavyeleri (F75 HE, MINI 60/68 HE)
ile dogrudan USB (HID) iletisim katmani. Aula Hub'daki HFD SDK
protokolunden birebir alindi:

  - Paket (istek): [170, komut, uzunluk, adres_lo, adres_hi,
                     0, son_paket_bayragi, 0, veri...]  (boyut = rapor boyu)
  - Paket (yanit): [85, komut, uzunluk, adres_lo, adres_hi, ..., veri...]
  - Komut 19/35: LED efekti oku/yaz (16 bayt)
  - Komut 20/36: ozel LED verisi oku/yaz (128 LED x [id,R,G,B] = 512 bayt)
  - LED efekti modu 20 = tusa ozel renk (custom), 1 = sabit renk

Dikkat: Bu backend gercek F75 HE cihaziyla henuz dogrulanmadi
(elimizde yok); paket bicimi Aula Hub koduyla ayni.
"""

import ctypes
import queue
import threading
import time

from aula_hid import _ac, byref, cihazlari_bul, kernel32

CMD_GET_LED_EFFECT = 19
CMD_GET_CUSTOM_LED = 20
CMD_SET_LED_EFFECT = 35
CMD_SET_CUSTOM_LED = 36
MOD_OZEL = 20
GENERIC_R = 0x80000000
GENERIC_W = 0x40000000


def paket_kur(komut, adres, veri, paket_boyu=32, son_paket=False):
    """JS'deki U() paket kurucusunun birebir karsiligi."""
    pkt = bytearray(paket_boyu)
    pkt[0] = 170
    pkt[1] = komut
    pkt[2] = len(veri)
    pkt[3] = adres & 255
    pkt[4] = (adres >> 8) & 255
    pkt[6] = 1 if son_paket else 0
    pkt[8:8 + len(veri)] = veri
    return bytes(pkt)


def config_ayristir(veri16):
    """GET_LED_EFFECT yanitini (16 bayt) sozluge cevirir."""
    def b(i):
        return veri16[i] if 0 <= i < len(veri16) else 0

    return {
        "mode": b(0),
        "red": b(1), "green": b(2), "blue": b(3),
        "secondaryRed": b(5), "secondaryGreen": b(6), "secondaryBlue": b(7),
        "colorMode": b(8), "brightness": b(9), "speed": b(10),
        "direction": b(11), "effectModeType": b(12),
    }


class HfdKlavye:
    """HFD protokollu klavyelere renk gonderir, ayarlarini okur."""

    def __init__(self, profil):
        self.profil = profil
        self.ad = profil["ad"]
        self._wh = None
        self._rh = None
        self.out_len = 33
        self.in_len = 33
        self._kuyruk = None
        self.bagli = False
        self._son_config = None

    @property
    def _paket_boyu(self):
        # Rapor boyu: rapor kimligi bayti haric veri kismi
        return self.out_len - 1 if self.out_len >= 16 else 32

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
    def _gonder_paket(self, pkt):
        if not self.bagli or self._wh is None:
            return False
        veri = (bytes([0]) + bytes(pkt)).ljust(self.out_len, b"\x00")[:self.out_len]
        buf = ctypes.create_string_buffer(veri, self.out_len)
        yazilan = ctypes.c_uint32(0)
        ok = kernel32.WriteFile(self._wh, buf, self.out_len, byref(yazilan), None)
        if not ok:
            self.bagli = False
        return bool(ok)

    def _bekle(self, komut, adres, timeout=0.5):
        """Komut+adrese uyan yaniti bekler; telin ham halini dondurur."""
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
            # Wire: [reportId=0, 85, komut, uzunluk, adr_lo, adr_hi, ...]
            if len(d) >= 6 and d[0] == 0 and d[1] == 85 and d[2] == komut:
                if (d[4] | (d[5] << 8)) == adres:
                    return d

    def _sorgu(self, komut, icerik_boyu, veri=None, timeout=0.5, tekrar=3):
        """Icerigi parcalara bolerek gonderir, yanit verisini birlestirir."""
        paket_boyu = self._paket_boyu
        parca_boyu = max(1, paket_boyu - 8)
        parca_sayisi = (icerik_boyu + parca_boyu - 1) // parca_boyu
        sonuc = bytearray()
        for w in range(parca_sayisi):
            adres = w * parca_boyu
            kalan = icerik_boyu - w * parca_boyu
            uzunluk = kalan if w == parca_sayisi - 1 else parca_boyu
            parca = bytes(veri[adres:adres + uzunluk]) if veri is not None else bytes(uzunluk)
            pkt = paket_kur(komut, adres, parca, paket_boyu, son_paket=(w == parca_sayisi - 1))
            yanit = None
            for _deneme in range(tekrar + 1):
                if not self._gonder_paket(pkt):
                    raise ConnectionError("klavyeye yazilamadi")
                yanit = self._bekle(komut, adres, timeout)
                if yanit is not None:
                    break
            if yanit is None:
                raise TimeoutError(f"komut 0x{komut:x} icin yanit gelmedi")
            sonuc += yanit[9:9 + uzunluk]
        return bytes(sonuc[:icerik_boyu])

    # ---------------- LED efekti (komut 19/35) ----------------
    def config_oku(self, timeout=2.0):
        veri = self._sorgu(CMD_GET_LED_EFFECT, 16, timeout=0.5)
        cfg = config_ayristir(veri)
        self._son_config = cfg
        return cfg

    def _config_verisi(self, cfg):
        e = bytearray(16)
        e[0] = cfg.get("mode", 0)
        e[1] = cfg.get("red", 0)
        e[2] = cfg.get("green", 0)
        e[3] = cfg.get("blue", 0)
        e[4] = 255
        e[5] = cfg.get("secondaryRed", 0)
        e[6] = cfg.get("secondaryGreen", 0)
        e[7] = cfg.get("secondaryBlue", 0)
        e[8] = cfg.get("colorMode", 0)
        e[9] = cfg.get("brightness", 4)
        e[10] = cfg.get("speed", 0)
        e[11] = cfg.get("direction", 0)
        e[12] = cfg.get("effectModeType", 0)
        e[14] = 170
        e[15] = 85
        return bytes(e)

    def config_yaz(self, cfg):
        if cfg is None:
            return False
        try:
            self._sorgu(CMD_SET_LED_EFFECT, 16, self._config_verisi(cfg))
            return True
        except Exception:
            return False

    def ozel_mod_ac(self):
        prev = self._son_config or {}
        cfg = {
            "mode": MOD_OZEL,
            "red": prev.get("red", 255), "green": prev.get("green", 0), "blue": prev.get("blue", 0),
            "secondaryRed": prev.get("secondaryRed", 0),
            "secondaryGreen": prev.get("secondaryGreen", 0),
            "secondaryBlue": prev.get("secondaryBlue", 0),
            "colorMode": prev.get("colorMode", 0),
            "brightness": prev.get("brightness", 4),
            "speed": prev.get("speed", 0),
            "direction": prev.get("direction", 0),
            "effectModeType": prev.get("effectModeType", 0),
        }
        return self.config_yaz(cfg)

    # ---------------- ozel LED verisi (komut 20/36) ----------------
    def katman_no(self, timeout=2.0):
        return 0

    def renkleri_oku(self, katman=0, timeout=3.0):
        veri = self._sorgu(CMD_GET_CUSTOM_LED, 512, timeout=0.5)
        arr = bytearray(396)
        yerlesim = self.profil.get("yerlesim") or {}
        for led_id in yerlesim:
            if led_id < 128:
                bas = led_id * 4
                arr[3 * led_id:3 * led_id + 3] = veri[bas + 1:bas + 4]
        return arr

    def renkleri_yaz(self, katman, arr):
        veri = bytearray(512)
        yerlesim = self.profil.get("yerlesim") or {}
        for a in range(128):
            veri[a * 4] = a
            if a in yerlesim:
                veri[a * 4 + 1:a * 4 + 4] = arr[3 * a:3 * a + 3]
        try:
            self._sorgu(CMD_SET_CUSTOM_LED, 512, bytes(veri))
            return True
        except Exception:
            return False

    def kaydet(self):
        return True  # SET_CUSTOM_LED_DATA zaten kalici yazar

    # Geriye uyumluluk takma adlari
    get_config = config_oku
    set_custom_colors = renkleri_yaz
    get_custom_colors = renkleri_oku
