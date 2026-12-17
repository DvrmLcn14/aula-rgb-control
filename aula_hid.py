"""
aula_hid.py - Aula WIN60 HE ile dogrudan USB (HID) iletisim katmani.

Dalga'daki apex_hid.py'nin ayni yontemi (Windows DLL'leri, ctypes)
kullanildi; tek fark klavyenin kimligi ve gonderilen paketlerin bicimi.
Paket bicimi, Aula Hub yazilimindaki RLW protokolunden alindi:

  - Arayuz: VID=0x2E3C PID=0xC365, usagePage=0xFF1B, usage=145
  - Rapor: reportId=1 + 63 bayt veri (toplam 64 bayt)
  - Ana isik ayari komutu: 7  (get: [7,1] / set: [7,0,0,0,14, ...])
  - Tusa ozel renk komutu: 9  (katman no: [9,32],
                              katmani oku: [9,128|129],
                              katmani yaz: [9,katman,sayfa_hi,sayfa_lo,54,...])
  - Katman 132 tus x 3 bayt (RGB) tutar; yazma 8 sayfa halinde yapilir,
    her sayfada 18 tus (54 bayt) vardir. 8 sayfanin tamami gonderilmelidir.

Sadece Windows'un kendi DLL'lerini kullanir (ctypes). pip install GEREKMEZ.
"""

import ctypes
import queue
import threading
import time

from cihazlar import PROFILLER as _TEMEL_PROFILLER

try:
    from hfd_cihazlar import HFD_PROFILLER
    PROFILLER = _TEMEL_PROFILLER + HFD_PROFILLER
except Exception:
    PROFILLER = _TEMEL_PROFILLER

try:
    from bytech_cihazlar import BYTECH_PROFILLER
    PROFILLER = PROFILLER + BYTECH_PROFILLER
except Exception:
    pass

try:
    from v2_cihazlar import V2_PROFILLER
    PROFILLER = PROFILLER + V2_PROFILLER
except Exception:
    pass

VID = 0x2E3C   # Aula
PID = 0xC365   # WIN60 HE / WIN68 HE
USAGE_PAGE = 0xFF1B
USAGE = 145

REPORT_ID = 1
PAYLOAD_BAYT = 63
MAX_TUS = 132
SAYFA_SAYISI = 8
SAYFA_BAYT = 54  # 18 tus * 3 bayt

CMD_ISIK = 7     # ana isik ayari (mod, parlaklik, hiz, renkler...)
CMD_OZEL = 9     # tusa ozel renkler (katmanlar)
CMD_ISIK_SET_ALT = 14
MOD_OZEL = 10    # "custom" modu: her tusun rengi ayri ayri atanir

setupapi = ctypes.WinDLL("setupapi", use_last_error=True)
hid = ctypes.WinDLL("hid", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

c_void_p = ctypes.c_void_p
byref = ctypes.byref


class GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", ctypes.c_uint32),
        ("Data2", ctypes.c_uint16),
        ("Data3", ctypes.c_uint16),
        ("Data4", ctypes.c_ubyte * 8),
    ]


class SP_DEVICE_INTERFACE_DATA(ctypes.Structure):
    _fields_ = [
        ("cbSize", ctypes.c_uint32),
        ("InterfaceClassGuid", GUID),
        ("Flags", ctypes.c_uint32),
        ("Reserved", c_void_p),
    ]


class HIDD_ATTRIBUTES(ctypes.Structure):
    _fields_ = [
        ("Size", ctypes.c_uint32),
        ("VendorID", ctypes.c_uint16),
        ("ProductID", ctypes.c_uint16),
        ("VersionNumber", ctypes.c_uint16),
    ]


class HIDP_CAPS(ctypes.Structure):
    _fields_ = [
        ("Usage", ctypes.c_uint16),
        ("UsagePage", ctypes.c_uint16),
        ("InputReportByteLength", ctypes.c_uint16),
        ("OutputReportByteLength", ctypes.c_uint16),
        ("FeatureReportByteLength", ctypes.c_uint16),
        ("Reserved", ctypes.c_uint16 * 17),
        ("NumberLinkCollectionNodes", ctypes.c_uint16),
        ("NumberInputButtonCaps", ctypes.c_uint16),
        ("NumberInputValueCaps", ctypes.c_uint16),
        ("NumberInputDataIndices", ctypes.c_uint16),
        ("NumberOutputButtonCaps", ctypes.c_uint16),
        ("NumberOutputValueCaps", ctypes.c_uint16),
        ("NumberOutputDataIndices", ctypes.c_uint16),
        ("NumberFeatureButtonCaps", ctypes.c_uint16),
        ("NumberFeatureValueCaps", ctypes.c_uint16),
        ("NumberFeatureDataIndices", ctypes.c_uint16),
    ]


hid.HidD_GetHidGuid.argtypes = [ctypes.POINTER(GUID)]
hid.HidD_GetHidGuid.restype = None
hid.HidD_GetAttributes.argtypes = [c_void_p, ctypes.POINTER(HIDD_ATTRIBUTES)]
hid.HidD_GetAttributes.restype = ctypes.c_ubyte
hid.HidD_GetProductString.argtypes = [c_void_p, ctypes.c_wchar_p, ctypes.c_ulong]
hid.HidD_GetProductString.restype = ctypes.c_ubyte
hid.HidD_GetPreparsedData.argtypes = [c_void_p, ctypes.POINTER(c_void_p)]
hid.HidD_GetPreparsedData.restype = ctypes.c_ubyte
hid.HidD_FreePreparsedData.argtypes = [c_void_p]
hid.HidD_FreePreparsedData.restype = ctypes.c_ubyte
hid.HidP_GetCaps.argtypes = [c_void_p, ctypes.POINTER(HIDP_CAPS)]
hid.HidP_GetCaps.restype = ctypes.c_int32

setupapi.SetupDiGetClassDevsW.argtypes = [
    ctypes.POINTER(GUID), ctypes.c_wchar_p, c_void_p, ctypes.c_uint32,
]
setupapi.SetupDiGetClassDevsW.restype = c_void_p
setupapi.SetupDiEnumDeviceInterfaces.argtypes = [
    c_void_p, c_void_p, ctypes.POINTER(GUID), ctypes.c_uint32,
    ctypes.POINTER(SP_DEVICE_INTERFACE_DATA),
]
setupapi.SetupDiEnumDeviceInterfaces.restype = ctypes.c_int
setupapi.SetupDiGetDeviceInterfaceDetailW.argtypes = [
    c_void_p, ctypes.POINTER(SP_DEVICE_INTERFACE_DATA), c_void_p,
    ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint32), c_void_p,
]
setupapi.SetupDiGetDeviceInterfaceDetailW.restype = ctypes.c_int
setupapi.SetupDiDestroyDeviceInfoList.argtypes = [c_void_p]
setupapi.SetupDiDestroyDeviceInfoList.restype = ctypes.c_int

kernel32.CreateFileW.argtypes = [
    ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32, c_void_p,
    ctypes.c_uint32, ctypes.c_uint32, c_void_p,
]
kernel32.CreateFileW.restype = c_void_p
kernel32.WriteFile.argtypes = [
    c_void_p, c_void_p, ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint32), c_void_p,
]
kernel32.WriteFile.restype = ctypes.c_int
kernel32.ReadFile.argtypes = [
    c_void_p, c_void_p, ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint32), c_void_p,
]
kernel32.ReadFile.restype = ctypes.c_int
kernel32.CloseHandle.argtypes = [c_void_p]
kernel32.CloseHandle.restype = ctypes.c_int

INVALID = c_void_p(-1).value
OPEN_EXISTING = 3
SHARE_RW = 3
GENERIC_R = 0x80000000
GENERIC_W = 0x40000000


def _ac(yol, erisim):
    h = kernel32.CreateFileW(yol, erisim, SHARE_RW, None, OPEN_EXISTING, 0, None)
    if h is None or h == INVALID:
        return None
    return h


def _urun_adi(h):
    buf = ctypes.create_unicode_buffer(256)
    if hid.HidD_GetProductString(h, buf, ctypes.sizeof(buf)):
        return buf.value
    return ""


def _rapor_yonu_uygun(profil, out_len, feature_len):
    """Profilin kullandigi tasima icin gerekli rapor yonu var mi?

    ByteTech (duz F75/F87) protokolu yalnizca Feature Report
    (HidD_SetFeature/GetFeature) kullanir; bu cihazlarda
    OutputReportByteLength 0 olabilir. Bu yuzden bytech profilleri icin
    mutlaka feature_len > 0 aranir (output raporu olsa bile ise yaramaz).
    RLW/SparkLink/HFD gibi yazma raporu kullanan ailelerde out_len > 0 sart.
    """
    if profil.get("protokol") == "bytech":
        return feature_len > 0
    return out_len > 0


def cihazlari_bul(profiller=None):
    """Bagli tum desteklenen Aula klavyelerinin renk arayuzlerini bulur.
    Donus: [(profil, yol, out_len, in_len), ...]"""
    if profiller is None:
        profiller = PROFILLER
    guid = GUID()
    hid.HidD_GetHidGuid(byref(guid))
    info = setupapi.SetupDiGetClassDevsW(byref(guid), None, None, 0x12)
    sonuc = []
    i = 0
    try:
        while True:
            d = SP_DEVICE_INTERFACE_DATA()
            d.cbSize = ctypes.sizeof(d)
            if not setupapi.SetupDiEnumDeviceInterfaces(info, None, byref(guid), i, byref(d)):
                break
            i += 1
            gerekli = ctypes.c_uint32(0)
            setupapi.SetupDiGetDeviceInterfaceDetailW(info, byref(d), None, 0, byref(gerekli), None)
            if not gerekli.value:
                continue
            buf = ctypes.create_string_buffer(gerekli.value)
            ctypes.c_uint32.from_buffer(buf).value = 8 if ctypes.sizeof(c_void_p) == 8 else 6
            if not setupapi.SetupDiGetDeviceInterfaceDetailW(info, byref(d), buf, gerekli, None, None):
                continue
            yol = ctypes.wstring_at(ctypes.addressof(buf) + 4)

            h = _ac(yol, 0)
            if h is None:
                continue
            try:
                att = HIDD_ATTRIBUTES()
                att.Size = ctypes.sizeof(att)
                if not hid.HidD_GetAttributes(h, byref(att)):
                    continue
                adaylar = [p for p in profiller
                           if att.VendorID == p["vid"] and att.ProductID == p["pid"]]
                if not adaylar:
                    continue
                urun = _urun_adi(h)
                pre = c_void_p()
                if not hid.HidD_GetPreparsedData(h, byref(pre)):
                    continue
                try:
                    caps = HIDP_CAPS()
                    hid.HidP_GetCaps(pre, byref(caps))
                finally:
                    hid.HidD_FreePreparsedData(pre)
                for profil in adaylar:
                    if caps.UsagePage != profil["usage_page"] or caps.Usage != profil["usage"]:
                        continue
                    if not _rapor_yonu_uygun(profil, caps.OutputReportByteLength,
                                             caps.FeatureReportByteLength):
                        continue
                    ipucu = profil.get("urun") or ""
                    if ipucu and ipucu.lower() not in urun.lower():
                        continue
                    sonuc.append((profil, yol, caps.OutputReportByteLength, caps.InputReportByteLength))
                    break
            finally:
                kernel32.CloseHandle(h)
    finally:
        setupapi.SetupDiDestroyDeviceInfoList(info)
    return sonuc


def cihaz_yolu_bul(profil=None):
    """Geriye uyumluluk: ilk bulunan (ya da istenen profildeki) arayuz."""
    liste = cihazlari_bul([profil] if profil else None)
    if not liste:
        return None
    _p, yol, out_len, in_len = liste[0]
    return (yol, out_len, in_len)


def hid_cihazlarini_listele():
    """Bagli tum HID arayuzlerini listeler: teshis amacli.

    Donus: [{"vid", "pid", "urun", "usage_page", "usage",
             "out_len", "feature_len"}, ...]
    "Klavye bulunamadi" sikayetlerinde kullanicinin cihaz kimligini
    (VID/PID) ve rapor uzunluklarini ogrenmek icin kullanilir.
    """
    sonuc = []
    guid = GUID()
    hid.HidD_GetHidGuid(byref(guid))
    info = setupapi.SetupDiGetClassDevsW(byref(guid), None, None, 0x12)
    i = 0
    try:
        while True:
            d = SP_DEVICE_INTERFACE_DATA()
            d.cbSize = ctypes.sizeof(d)
            if not setupapi.SetupDiEnumDeviceInterfaces(info, None, byref(guid), i, byref(d)):
                break
            i += 1
            gerekli = ctypes.c_uint32(0)
            setupapi.SetupDiGetDeviceInterfaceDetailW(info, byref(d), None, 0, byref(gerekli), None)
            if not gerekli.value:
                continue
            buf = ctypes.create_string_buffer(gerekli.value)
            ctypes.c_uint32.from_buffer(buf).value = 8 if ctypes.sizeof(c_void_p) == 8 else 6
            if not setupapi.SetupDiGetDeviceInterfaceDetailW(info, byref(d), buf, gerekli, None, None):
                continue
            yol = ctypes.wstring_at(ctypes.addressof(buf) + 4)

            h = _ac(yol, 0)
            if h is None:
                continue
            try:
                att = HIDD_ATTRIBUTES()
                att.Size = ctypes.sizeof(att)
                if not hid.HidD_GetAttributes(h, byref(att)):
                    continue
                urun = _urun_adi(h)
                pre = c_void_p()
                if not hid.HidD_GetPreparsedData(h, byref(pre)):
                    continue
                try:
                    caps = HIDP_CAPS()
                    hid.HidP_GetCaps(pre, byref(caps))
                finally:
                    hid.HidD_FreePreparsedData(pre)
                sonuc.append({
                    "vid": att.VendorID,
                    "pid": att.ProductID,
                    "urun": urun,
                    "usage_page": caps.UsagePage,
                    "usage": caps.Usage,
                    "out_len": caps.OutputReportByteLength,
                    "feature_len": caps.FeatureReportByteLength,
                })
            finally:
                kernel32.CloseHandle(h)
    finally:
        setupapi.SetupDiDestroyDeviceInfoList(info)
    return sonuc


class AulaWin60:
    """RLW protokollu Aula klavyelerine (WIN60 HE / WIN68 HE) renk gonderir,
    ayarlarini okur. Profil verilmezse bagli klavyeyi otomatik bulur.
    Baglanti koparsa baglan() tekrar cagrilabilir."""

    def __init__(self, profil=None):
        self._wh = None
        self._rh = None
        self.out_len = 64
        self.in_len = 64
        self._kuyruk = None
        self.bagli = False
        self.profil = profil
        self.ad = profil["ad"] if profil else "Aula WIN60 HE"
        self._son_config = None

    # ---------------- baglanti ----------------
    def baglan(self):
        if self.bagli:
            return True
        if self.profil is not None:
            liste = cihazlari_bul([self.profil])
        else:
            liste = cihazlari_bul()
        if not liste:
            return False
        self.profil, yol, self.out_len, self.in_len = liste[0]
        self.ad = self.profil["ad"]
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
        """Gelen raporlari kuyruga atar (arka planda calisir)."""
        while True:
            buf = ctypes.create_string_buffer(self.in_len)
            okunan = ctypes.c_uint32(0)
            if not kernel32.ReadFile(rh, buf, self.in_len, byref(okunan), None):
                return
            kuyruk.put(buf.raw[:okunan.value])

    # ---------------- gonder / al ----------------
    def _gonder(self, payload63):
        """63 baytlik veriyi reportId=1 ile gonderir."""
        if not self.bagli or self._wh is None:
            return False
        veri = (bytes([REPORT_ID]) + bytes(payload63)).ljust(self.out_len, b"\x00")[:self.out_len]
        buf = ctypes.create_string_buffer(veri, self.out_len)
        yazilan = ctypes.c_uint32(0)
        ok = kernel32.WriteFile(self._wh, buf, self.out_len, byref(yazilan), None)
        if not ok:
            self.bagli = False
        return bool(ok)

    def _bekle(self, matcher, timeout=2.0, kuyruk=None):
        """Kuyruktan matcher'a uyan ilk raporu bekler, payload'i (reportId haric) dondurur."""
        q = kuyruk if kuyruk is not None else self._kuyruk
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
            p = d[1:] if d and d[0] == REPORT_ID else d
            if len(p) >= 1 and matcher(p):
                return p

    # ---------------- ana isik ayari (komut 7) ----------------
    def get_config(self, timeout=2.0):
        """Klavyenin su anki isik ayarini okur. Okuyamazsa TimeoutError firlatir."""
        p = bytearray(PAYLOAD_BAYT)
        p[0] = CMD_ISIK
        p[1] = 1
        if not self._gonder(p):
            raise ConnectionError("klavyeye yazilamadi")
        r = self._bekle(lambda x: x[0] == CMD_ISIK, timeout)
        if r is None or len(r) < 17:
            raise TimeoutError("klavyeden ayar yaniti gelmedi")
        n = r[4]
        d = r[5:5 + n]
        if len(d) < 12:
            raise TimeoutError("klavyeden gelen ayar eksik")
        cfg = {
            "mode": d[0], "brightness": d[1], "speed": d[2],
            "fg": (d[3], d[4], d[5]), "bg": (d[6], d[7], d[8]),
            "direction": d[9], "fullColor": d[10], "power": d[11], "timer": 0,
        }
        self._son_config = cfg
        return cfg

    def set_config(self, cfg):
        """cfg: mode, brightness, speed, fg, bg, direction, fullColor, power, timer"""
        p = bytearray(PAYLOAD_BAYT)
        p[0] = CMD_ISIK
        p[4] = CMD_ISIK_SET_ALT
        p[5] = cfg["mode"]
        p[6] = cfg["brightness"]
        p[7] = cfg["speed"]
        p[8], p[9], p[10] = cfg["fg"]
        p[11], p[12], p[13] = cfg["bg"]
        p[14] = cfg["direction"]
        p[15] = cfg["fullColor"]
        p[16] = cfg["power"]
        p[17] = cfg.get("timer", 0)
        return self._gonder(p)

    # ---------------- birlesik arayuz (Motor kullanir) ----------------
    def config_oku(self, timeout=2.0):
        return self.get_config(timeout)

    def config_yaz(self, cfg):
        if cfg is None:
            return False
        return self.set_config(cfg)

    def ozel_mod_ac(self):
        prev = self._son_config or {}
        cfg = {
            "mode": MOD_OZEL, "brightness": 4,
            "speed": prev.get("speed", 4),
            "fg": prev.get("fg", (255, 255, 255)),
            "bg": prev.get("bg", (0, 0, 0)),
            "direction": 0, "fullColor": 0, "power": 0, "timer": 0,
        }
        return self.set_config(cfg)

    def katman_no(self, timeout=2.0):
        return self.get_custom_number(timeout)

    def renkleri_oku(self, katman=0, timeout=3.0):
        return self.get_custom_colors(katman, timeout)

    def renkleri_yaz(self, katman, arr):
        return self.set_custom_colors(katman, arr)

    def kaydet(self):
        return True  # RLW'de ayri kaydetme adimi yok

    # ---------------- tusa ozel renkler (komut 9) ----------------
    def get_custom_number(self, timeout=2.0):
        """Su an aktif olan ozel renk katmaninin numarasini (0/1) dondurur."""
        p = bytearray(PAYLOAD_BAYT)
        p[0] = CMD_OZEL
        p[1] = 32
        if not self._gonder(p):
            raise ConnectionError("klavyeye yazilamadi")
        r = self._bekle(lambda x: x[0] == CMD_OZEL and x[1] not in (128, 129), timeout)
        if r is None or len(r) < 2:
            raise TimeoutError("klavyeden katman yaniti gelmedi")
        return r[1] if r[1] in (0, 1) else 0

    def get_custom_colors(self, layer=0, timeout=3.0):
        """Katmandaki 132 tusun rengini okur (396 bayt: tus basi R,G,B).
        Okuyamazsa TimeoutError firlatir."""
        p = bytearray(PAYLOAD_BAYT)
        p[0] = CMD_OZEL
        p[1] = 128 if layer == 0 else 129
        if not self._gonder(p):
            raise ConnectionError("klavyeye yazilamadi")
        arr = bytearray(MAX_TUS * 3)
        son = time.monotonic() + timeout
        sayfa_geldi = False
        while True:
            kalan = son - time.monotonic()
            if kalan <= 0:
                break
            try:
                d = self._kuyruk.get(timeout=min(kalan, 0.8))
            except queue.Empty:
                if sayfa_geldi:
                    break
                continue
            rp = d[1:] if d and d[0] == REPORT_ID else d
            if len(rp) < 5 or rp[0] != CMD_OZEL:
                continue
            sayfa = (rp[2] << 8) | rp[3]
            n = rp[4]
            for c in range(n // 3):
                h = 18 * sayfa + c
                if h < MAX_TUS:
                    arr[3 * h:3 * h + 3] = rp[5 + 3 * c:8 + 3 * c]
            sayfa_geldi = True
            if sayfa >= SAYFA_SAYISI - 1:
                break
        if not sayfa_geldi:
            raise TimeoutError("klavyeden ozel renk yaniti gelmedi")
        return arr

    def set_custom_colors(self, layer, arr):
        """396 baytlik katmani klavyeye gonderir (8 sayfanin tamami).
        Basarili ise True."""
        if len(arr) < MAX_TUS * 3:
            arr = bytes(arr).ljust(MAX_TUS * 3, b"\x00")
        for sayfa in range(SAYFA_SAYISI):
            p = bytearray(PAYLOAD_BAYT)
            p[0] = CMD_OZEL
            p[1] = layer
            p[2] = (sayfa >> 8) & 255
            p[3] = sayfa & 255
            p[4] = SAYFA_BAYT
            bas = SAYFA_BAYT * sayfa
            p[5:5 + SAYFA_BAYT] = arr[bas:bas + SAYFA_BAYT]
            if not self._gonder(p):
                return False
        return True


def klavye_bul():
    """Bagli desteklenen klavyeyi profiline gore dogru backend ile acar.
    Hicbiri bagli degilse varsayilan RLW backend'i (baglantisiz) dondurur."""
    liste = cihazlari_bul()
    if not liste:
        return AulaWin60()
    profil = liste[0][0]
    if profil.get("protokol") == "sparklink":
        from sparklink_hid import SparkLinkKlavye
        return SparkLinkKlavye(profil)
    if profil.get("protokol") == "hfd":
        from hfd_hid import HfdKlavye
        return HfdKlavye(profil)
    if profil.get("protokol") == "bytech":
        from bytech_hid import BytechKlavye
        return BytechKlavye(profil)
    if profil.get("protokol") == "v2":
        from sparklinkv2_hid import SparkLinkV2Klavye
        return SparkLinkV2Klavye(profil)
    return AulaWin60(profil)
