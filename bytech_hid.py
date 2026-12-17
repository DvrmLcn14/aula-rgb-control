"""
bytech_hid.py - ByteTech ailesi (duz Aula F75/F87 mekanik) ile dogrudan
USB (HID) iletisim katmani. Aula Hub'daki ByteTech SDK'sindan alindi:

  - Tasima: Feature Report (519 bayt arabellek), reportId genelde 0
  - LED ayarlari: [132,0,0,1,0,128] oku / [4,0,0,1,0,128,0,...] yaz;
    mod 277 = tusa ozel renk (custom), 1 = sabit, digerleri dinamik
  - Ozel renkler: oku [134,0,0,1,0,122,1] -> 126 tus x (R,G,B) duzlemsel;
    yaz [6,0,0,1,0,122,1,...378 bayt]
  - Model kimligi: [130,1,0,1,0,10,0] sorgusu UUID dondurur
    (F75/F87 ayrimi buradan yapilir)

Dikkat: Bu backend gercek F75 mekanik cihaziyla henuz dogrulanmadi
(elimizde yok); paket bicimi Aula Hub koduyla ayni.
"""

import ctypes
import threading

from aula_hid import _ac, byref, cihazlari_bul, hid, kernel32
from bytech_cihazlar import BYTECH_MODELLER

GENERIC_R = 0x80000000
GENERIC_W = 0x40000000

hid.HidD_SetFeature.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong]
hid.HidD_SetFeature.restype = ctypes.c_ubyte
hid.HidD_GetFeature.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong]
hid.HidD_GetFeature.restype = ctypes.c_ubyte

MOD_OZEL = 277


def findSecond255Index(t):
    """Ikinci ardisik 255,255 ciftinden sonraki konumu dondurur (JS ile ayni)."""
    a = 0
    r = 0
    while r < len(t) - 1:
        if t[r] == 255 and t[r + 1] == 255:
            a += 1
            if a == 2:
                return r + 2
            r += 1
        r += 1
    return -1


class BytechKlavye:
    """ByteTech protokollu klavyelere (F75/F87 mekanik) renk gonderir."""

    def __init__(self, profil):
        self.profil = profil
        self.ad = profil["ad"]
        self._h = None
        self.bagli = False
        self._son_config = None
        self._planar = None
        self._feature_boy = 519
        self._rapor_id = profil.get("report_id", 0)

    # ---------------- baglanti ----------------
    def _feature_boyu_bul(self, yol):
        """Arayuzun FeatureReportByteLength degerini okur."""
        h = _ac(yol, 0)
        if h is None:
            return 519
        try:
            from aula_hid import HIDP_CAPS
            pre = ctypes.c_void_p()
            if not hid.HidD_GetPreparsedData(h, byref(pre)):
                return 519
            try:
                caps = HIDP_CAPS()
                hid.HidP_GetCaps(pre, byref(caps))
                if caps.FeatureReportByteLength > 16:
                    return caps.FeatureReportByteLength
            finally:
                hid.HidD_FreePreparsedData(pre)
        finally:
            kernel32.CloseHandle(h)
        return 519

    def _yol_ac(self, yol):
        """Arayuzu once okuma+yazma, sonra yalniz yazma/okuma ile acmayi dener."""
        for erisim in (GENERIC_R | GENERIC_W, GENERIC_W, GENERIC_R):
            h = _ac(yol, erisim)
            if h is not None:
                return h
        return None

    def _model_bul(self):
        """Modeli UUID sorgusuyla belirle (F75 / F87 ayrimi)."""
        try:
            uuid = self._uuid_oku(timeout=2.0)
            bilgi = BYTECH_MODELLER.get(uuid)
            if bilgi:
                ad, yerlesim = bilgi
                self.profil = {**self.profil, "ad": ad, "yerlesim": yerlesim}
                self.ad = ad
        except Exception:
            pass

    def baglan(self):
        if self.bagli:
            return True
        liste = cihazlari_bul([self.profil])
        if not liste:
            return False
        # Aula Hub'in ByteTech sinifi gibi: sabit 519 bayt feature tamponu
        # kullanilir. Dogru arayuz ve reportId'yi HID tanimlayicisindan
        # okumak yerine aday arayuzleri ve 0..8 reportId'lerini deneyip
        # config tablosuna gecerli yanit vereni seciyoruz. (Saha hatasi:
        # cihaz bulunuyor ama 'isik modu ayarlanamadi'.)
        for _p, yol, _out_len, _in_len in liste:
            h = self._yol_ac(yol)
            if h is None:
                continue
            self._h = h
            self._feature_boy = 519
            for rid in range(0, 9):
                self._rapor_id = rid
                self.bagli = True
                try:
                    a = self._config_ham(timeout=1.0)
                except Exception:
                    continue
                if findSecond255Index(a) == -1:
                    continue
                # Bu arayuz + reportId calisiyor: kalici olarak kullan.
                self._rapor_id = rid
                self.bagli = True
                self._model_bul()
                return True
            self.bagli = False
            self._h = None
            kernel32.CloseHandle(h)
        # Hicbir reportId yanit vermediyse eski davranisa don: ilk arayuz,
        # profil report_id'si. Boylece hata mesaji 'Klavye bulunamadi' degil
        # 'isik modu ayarlanamadi' olarak kalir ve teshis zorlasmaz.
        h = self._yol_ac(liste[0][1])
        if h is None:
            return False
        self._h = h
        self.bagli = True
        self._feature_boy = 519
        self._rapor_id = self.profil.get("report_id", 0)
        self._model_bul()
        return True

    def kapat(self):
        self.bagli = False
        if self._h is not None:
            kernel32.CloseHandle(self._h)
            self._h = None

    # ---------------- gonder / al ----------------
    def _feature_gonder(self, komut):
        if not self.bagli or self._h is None:
            return False
        buf = ctypes.create_string_buffer(self._feature_boy)
        buf[0] = bytes((self._rapor_id,))
        veri = bytes(komut)[:self._feature_boy - 1]
        ctypes.memmove(ctypes.addressof(buf) + 1, veri, len(veri))
        ok = hid.HidD_SetFeature(self._h, buf, self._feature_boy)
        if not ok:
            self.bagli = False
        return bool(ok)

    def _feature_oku(self, timeout=3.0):
        """Rapor kimligi haric veriyi dondurur (JS receiveFeatureReport gibi)."""
        sonuc = {}

        def oku():
            buf = ctypes.create_string_buffer(self._feature_boy)
            sonuc["ok"] = hid.HidD_GetFeature(self._h, buf, self._feature_boy)
            sonuc["veri"] = buf.raw[1:]

        th = threading.Thread(target=oku, daemon=True)
        th.start()
        th.join(timeout)
        if th.is_alive() or not sonuc.get("ok"):
            raise TimeoutError("feature yaniti gelmedi")
        return sonuc["veri"]

    def _sorgu(self, komut, timeout=3.0):
        if not self._feature_gonder(komut):
            raise ConnectionError("klavyeye yazilamadi")
        return self._feature_oku(timeout)

    def _uuid_oku(self, timeout=2.0):
        veri = self._sorgu(bytes((130, 1, 0, 1, 0, 10, 0)), timeout)
        if len(veri) < 13:
            raise TimeoutError("uuid yaniti eksik")
        return int.from_bytes(veri[7:13], "big")

    # ---------------- LED ayari (config tablosu) ----------------
    def _config_ham(self, timeout=3.0):
        veri = self._sorgu(bytes((132, 0, 0, 1, 0, 128)), timeout)
        if len(veri) < 7:
            raise TimeoutError("config yaniti eksik")
        return bytearray(veri[7:])

    def config_oku(self, timeout=2.0):
        a = self._config_ham(timeout)
        l = findSecond255Index(a)
        if l == -1 or len(a) < 11:
            raise TimeoutError("Configuration table is incorrect")
        mode = ((a[9] << 8) | a[10]) if a[9] != 0 else a[10]
        ozel = mode in (0, 277, 275, 19)
        n = l + mode * 2 - 1
        r = l + mode * 2 - 2
        bright = (a[n] >> 4) & 15 if 0 <= n < len(a) else 0
        speed = a[r] if 0 <= r < len(a) else 0
        typenib = a[n] & 15 if 0 <= n < len(a) else 0
        cfg = {
            "mode": mode,
            "speed": 0 if (ozel or mode == 1) else speed,
            "bright": 0 if ozel else bright,
            "type": 1 if ozel else (2 if typenib == 7 else 1),
        }
        self._son_config = cfg
        return cfg

    def config_yaz(self, cfg):
        if cfg is None:
            return False
        try:
            a = self._config_ham()
            mode = cfg.get("mode", 0)
            a[9] = (mode >> 8) & 255
            a[10] = mode & 255
            if mode not in (277, 0, 19, 275):
                l = findSecond255Index(a)
                if l == -1:
                    return False
                i = l + mode * 2 - 2
                h = l + mode * 2 - 1
                if not (0 <= i < len(a) and 0 <= h < len(a)):
                    return False
                a[i] = cfg.get("speed", 0) & 255
                a[h] = ((cfg.get("bright", 0) & 15) << 4) | (0 if cfg.get("type", 1) == 1 else 7)
            pkt = bytes((4, 0, 0, 1, 0, 128, 0)) + bytes(a)
            return self._feature_gonder(pkt)
        except Exception:
            return False

    def ozel_mod_ac(self):
        prev = self._son_config or {}
        return self.config_yaz({
            "mode": MOD_OZEL,
            "bright": prev.get("bright", 4),
            "speed": 0,
            "type": 1,
        })

    # ---------------- ozel renkler (planar 126) ----------------
    def katman_no(self, timeout=2.0):
        return 0

    def renkleri_oku(self, katman=0, timeout=3.0):
        veri = self._sorgu(bytes((134, 0, 0, 1, 0, 122, 1)), timeout)
        if len(veri) < 7 + 378:
            raise TimeoutError("ozel renk yaniti eksik")
        planar = bytearray(veri[7:7 + 378])
        self._planar = planar
        arr = bytearray(396)
        yerlesim = self.profil.get("yerlesim") or {}
        for index in yerlesim:
            if index < 126:
                arr[3 * index] = planar[index]
                arr[3 * index + 1] = planar[index + 126]
                arr[3 * index + 2] = planar[index + 252]
        return arr

    def renkleri_yaz(self, katman, arr):
        if self._planar is None:
            try:
                self.renkleri_oku(katman)
            except Exception:
                self._planar = bytearray(378)
        yerlesim = self.profil.get("yerlesim") or {}
        for index in yerlesim:
            if index < 126:
                self._planar[index] = arr[3 * index]
                self._planar[index + 126] = arr[3 * index + 1]
                self._planar[index + 252] = arr[3 * index + 2]
        pkt = bytes((6, 0, 0, 1, 0, 122, 1)) + bytes(self._planar)
        return self._feature_gonder(pkt)

    def kaydet(self):
        return True

    # Geriye uyumluluk takma adlari
    get_config = config_oku
    set_custom_colors = renkleri_yaz
    get_custom_colors = renkleri_oku
