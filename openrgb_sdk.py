# MIT License
#
# Copyright (c) [2026] [Pits n' Giggles contributors]
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

"""openrgb_sdk.py - OpenRGB SDK köprüsü.

Aula klavyeyi bir OpenRGB cihazı gibi gösterir: OpenRGB (ve SDK'ya bağlanan
programlar) gönderdiği per-key renkleri klavyeye aktarır.

Kullanım:
    python openrgb_sdk.py               # 127.0.0.1:6742 dinler
    python openrgb_sdk.py --port 6743

OpenRGB'de: Settings -> SDK Server -> istemci adresi 127.0.0.1, port 6742.
Not: Aula Hub kapalı olmalı; tus_isigi.py ile aynı anda çalıştırmayın.
"""

import argparse
import socketserver
import struct
import sys
import threading
import time
from typing import Dict, List, Optional, Tuple

from aula_hid import MAX_TUS, klavye_bul

# -------------------------------------- SABITLER ----------------------------------------------------------------------

PROTOKOL_SURUMU = 4           # OpenRGB 0.9 / openrgb-python ile uyumlu
VARSAYILAN_PORT = 6743        # OpenRGB'nin kendi SDK sunucusu 6742'yi kullanir
MAGIC = b"ORGB"
BASLIK_BOYU = struct.calcsize("<4sIII")

# Paket kimlikleri (OpenRGB NetworkProtocol.h)
PKT_CONTROLLER_SAYISI = 0
PKT_CONTROLLER_VERISI = 1
PKT_PROTOKOL_SURUMU = 40
PKT_ISTEMCI_ADI = 50
PKT_LED_GUNCELLE = 1050
PKT_BOLGE_LED_GUNCELLE = 1051
PKT_TEK_LED_GUNCELLE = 1052
PKT_OZEL_MOD = 1100
PKT_PROFIL_LISTESI = 150
PKT_EFEKT_LISTESI = 200

CIHAZ_TIPI_KLAVYE = 5
BOLGE_TIPI_MATRIS = 2
RENK_MODU_LED_BASINA = 1

# -------------------------------------- YARDIMCILAR ------------------------------------------------------------------

def string_paket(metin: str) -> bytes:
    """OpenRGB string formatı: u16 uzunluk + UTF-8."""
    veri = metin.encode("utf-8")
    return struct.pack("<H", len(veri)) + veri


def paket_olustur(pkt_id: int, yuk: bytes = b"", cihaz_id: int = 0) -> bytes:
    """ORGB başlığı + yük."""
    return struct.pack("<4sIII", MAGIC, cihaz_id, pkt_id, len(yuk)) + yuk


def baslik_coz(baslik: bytes) -> Optional[Tuple[int, int, int]]:
    """16 baytlık başlığı çözer: (cihaz_id, pkt_id, boyut). Geçersizse None."""
    if len(baslik) < BASLIK_BOYU:
        return None
    magic, cihaz_id, pkt_id, boyut = struct.unpack("<4sIII", baslik)
    if magic != MAGIC or boyut > 8 * 1024 * 1024:
        return None
    return cihaz_id, pkt_id, boyut


def led_gunceleme_coz(yuk: bytes) -> List[Tuple[int, int, int]]:
    """UPDATELEDS yükünü çözer: u32 boyut, u16 adet, adet x RGBx."""
    if len(yuk) < 6:
        return []
    _boyut, adet = struct.unpack("<IH", yuk[:6])
    renkler = []
    ofs = 6
    for _ in range(adet):
        if ofs + 3 > len(yuk):
            break
        renkler.append((yuk[ofs], yuk[ofs + 1], yuk[ofs + 2]))
        ofs += 4  # RGB + dolgu baytı
    return renkler


def bolge_led_gunceleme_coz(yuk: bytes) -> Tuple[int, List[Tuple[int, int, int]]]:
    """UPDATEZONELEDS yükünü çözer: u32 boyut, i32 bölge, u16 adet, renkler."""
    if len(yuk) < 10:
        return -1, []
    _boyut, bolge, adet = struct.unpack("<IiH", yuk[:10])
    renkler = []
    ofs = 10
    for _ in range(adet):
        if ofs + 3 > len(yuk):
            break
        renkler.append((yuk[ofs], yuk[ofs + 1], yuk[ofs + 2]))
        ofs += 4
    return bolge, renkler


def tek_led_gunceleme_coz(yuk: bytes) -> Tuple[int, Optional[Tuple[int, int, int]]]:
    """UPDATESINGLELED yükünü çözer: u32 boyut, i32 led, RGBx."""
    if len(yuk) < 11:
        return -1, None
    _boyut, led = struct.unpack("<Ii", yuk[:8])
    return led, (yuk[8], yuk[9], yuk[10])


# -------------------------------------- CIHAZ MODELI ------------------------------------------------------------------

class KlavyeModeli:
    """OpenRGB'ye tanıtılacak Aula klavye modeli (LED listesi + matrix haritası)."""

    def __init__(self, yerlesim: Dict[int, Tuple[int, int, int, float, float]], ad: str):
        self.ad = ad
        # Yerleşimde tanımlı tuş indeksleri = LED'ler (sıralı ve tekrarsız)
        self.led_indexleri: List[int] = sorted(yerlesim.keys())
        self.led_adlari: List[str] = []
        satirlar = [v[1] for v in yerlesim.values()]
        sutunlar = [v[2] for v in yerlesim.values()]
        self.yukseklik = (max(satirlar) + 1) if satirlar else 1
        self.genislik = (max(sutunlar) + 1) if sutunlar else 1
        # Matrix haritası: [satır][sütun] -> LED sırası (yoksa None)
        self.matris: List[List[Optional[int]]] = [
            [None] * self.genislik for _ in range(self.yukseklik)
        ]
        for led_no, tus_idx in enumerate(self.led_indexleri):
            _hid, satir, sutun, _x, _y = yerlesim[tus_idx]
            self.led_adlari.append(f"R{satir}C{sutun}")
            if 0 <= satir < self.yukseklik and 0 <= sutun < self.genislik:
                self.matris[satir][sutun] = led_no

    @property
    def led_sayisi(self) -> int:
        return len(self.led_indexleri)

    def controller_data_paketi(self, protokol_surumu: int = PROTOKOL_SURUMU) -> bytes:
        """OpenRGB ControllerData paketini üretir (protokol sürümüne göre)."""
        surum = protokol_surumu

        # ---- mod: Direct (LED başına renk) ----
        # Not: SDK'da mod gövdesinde boyut/id alanı YOKTUR (istemci de okumaz);
        # sıra: isim, değer, bayraklar, hız/parlaklık sınırları, renk modu...
        mod = string_paket("Direct") + struct.pack("<i", 0)   # isim + value
        mod += struct.pack("<I", 0)                    # flags
        mod += struct.pack("<I", 0)                    # speed_min
        mod += struct.pack("<I", 0)                    # speed_max
        if surum >= 3:
            mod += struct.pack("<I", 0)                # brightness_min
            mod += struct.pack("<I", 0)                # brightness_max
        mod += struct.pack("<I", 0)                    # colors_min
        mod += struct.pack("<I", 0)                    # colors_max
        mod += struct.pack("<I", 0)                    # speed
        if surum >= 3:
            mod += struct.pack("<I", 0)                # brightness
        mod += struct.pack("<I", 0)                    # direction
        mod += struct.pack("<I", RENK_MODU_LED_BASINA) # color_mode
        mod += struct.pack("<H", 0)                    # mode-specific renk sayısı

        # ---- bölge: matrix ----
        duz_harita = [i if i is not None else 0xFFFFFFFF
                      for satir in self.matris for i in satir]
        bolge = string_paket("Klavye")
        bolge += struct.pack("<i", BOLGE_TIPI_MATRIS)
        bolge += struct.pack("<III", self.led_sayisi, self.led_sayisi, self.led_sayisi)
        bolge += struct.pack("<HII", len(duz_harita), self.yukseklik, self.genislik)
        bolge += struct.pack(f"<{len(duz_harita)}I", *duz_harita)
        if surum >= 4:
            bolge += struct.pack("<H", 0)              # segment yok
        bolgeler = struct.pack("<H", 1) + bolge

        # ---- LED listesi ----
        ledler = struct.pack("<H", self.led_sayisi)
        for no, led_adi in enumerate(self.led_adlari):
            ledler += string_paket(led_adi) + struct.pack("<I", no)

        # ---- renkler (başlangıç: siyah) ----
        renkler = struct.pack("<H", self.led_sayisi) + b"\x00\x00\x00\x00" * self.led_sayisi

        # ---- gövde ----
        govde = struct.pack("<i", CIHAZ_TIPI_KLAVYE)
        govde += string_paket(self.ad)
        if surum >= 1:
            govde += string_paket("Aula")            # vendor
        govde += string_paket("Aula RGB Control")     # açıklama
        govde += string_paket("1.0")                  # sürüm
        govde += string_paket("AULA-OPENRGB")         # seri
        govde += string_paket("HID")                  # konum
        govde += struct.pack("<H", 1)                 # mod sayısı
        govde += struct.pack("<i", 0)                 # aktif mod
        govde += mod
        govde += bolgeler
        govde += ledler
        govde += renkler
        govde = struct.pack("<I", len(govde) + 4) + govde
        return govde

# -------------------------------------- KLAVYE KOPRUSU ----------------------------------------------------------------

class KlavyeKopru:
    """OpenRGB'den gelen renkleri tamponlar, ayrı iş parçacığında klavyeye yazar."""

    YAZMA_ARALIGI = 1.0 / 30  # saniyede 30 kare yeterli (HID yazma maliyetli)

    def __init__(self, model: KlavyeModeli):
        self.model = model
        self.kb = klavye_bul()
        self._kilit = threading.Lock()
        self._renkler: Dict[int, Tuple[int, int, int]] = {}
        self._kirli = threading.Event()
        self._durdur = threading.Event()
        self._thread = threading.Thread(target=self._yaz_dongusu, daemon=True)
        self.bagli = False

    def baslat(self) -> bool:
        if not self.kb.baglan():
            return False
        try:
            self.kb.ozel_mod_ac()
        except Exception:
            pass
        self.bagli = True
        self._thread.start()
        return True

    # ---- OpenRGB renk girişleri ----
    def tum_renkler(self, renkler: List[Tuple[int, int, int]]) -> None:
        with self._kilit:
            for no, renk in enumerate(renkler):
                if no < self.model.led_sayisi:
                    self._renkler[no] = renk
        self._kirli.set()

    def bolge_renkleri(self, renkler: List[Tuple[int, int, int]]) -> None:
        # tek bölgemiz var; bölge renkleri LED sırasıyla aynı
        self.tum_renkler(renkler)

    def tek_renk(self, led: int, renk: Tuple[int, int, int]) -> None:
        with self._kilit:
            if 0 <= led < self.model.led_sayisi:
                self._renkler[led] = renk
        self._kirli.set()

    # ---- yazma ----
    def _kare_olustur(self) -> bytes:
        arr = bytearray(MAX_TUS * 3)
        with self._kilit:
            for led_no, renk in self._renkler.items():
                tus = self.model.led_indexleri[led_no]
                arr[tus * 3: tus * 3 + 3] = bytes(renk)
        return bytes(arr)

    def _yaz_dongusu(self) -> None:
        while not self._durdur.is_set():
            self._kirli.wait(timeout=0.5)
            if self._durdur.is_set():
                break
            self._kirli.clear()
            try:
                if not self.kb.renkleri_yaz(0, self._kare_olustur()):
                    # bağlantı koptu: yeniden bağlanmayı dene
                    self.kb.kapat()
                    if self.kb.baglan():
                        try:
                            self.kb.ozel_mod_ac()
                        except Exception:
                            pass
            except Exception:
                pass
            time.sleep(self.YAZMA_ARALIGI)

    def durdur(self) -> None:
        self._durdur.set()
        try:
            self.kb.kapat()
        except Exception:
            pass

# -------------------------------------- SUNUCU ------------------------------------------------------------------------

class OpenRgbSunucu(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, adres: Tuple[str, int], model: KlavyeModeli, kopru: KlavyeKopru):
        super().__init__(adres, OpenRgbHandler)
        self.model = model
        self.kopru = kopru


class OpenRgbHandler(socketserver.BaseRequestHandler):
    """Tek bir OpenRGB istemcisinin bağlantısını işler."""

    def handle(self) -> None:
        self.request.settimeout(60.0)
        while True:
            baslik = self._oku(BASLIK_BOYU)
            if not baslik:
                return
            cozulen = baslik_coz(baslik)
            if cozulen is None:
                return
            _cihaz_id, pkt_id, boyut = cozulen
            yuk = self._oku(boyut) if boyut else b""
            if yuk is None:
                return
            if not self._isle(pkt_id, yuk):
                return

    def _oku(self, boyut: int) -> Optional[bytes]:
        veri = b""
        while len(veri) < boyut:
            parca = self.request.recv(boyut - len(veri))
            if not parca:
                return None
            veri += parca
        return veri

    def _gonder(self, pkt_id: int, yuk: bytes = b"") -> None:
        try:
            self.request.sendall(paket_olustur(pkt_id, yuk))
        except OSError:
            pass

    def _isle(self, pkt_id: int, yuk: bytes) -> bool:
        sunucu: OpenRgbSunucu = self.server  # type: ignore[assignment]
        if pkt_id == PKT_PROTOKOL_SURUMU:
            istek = struct.unpack("<I", yuk[:4])[0] if len(yuk) >= 4 else 0
            self._gonder(PKT_PROTOKOL_SURUMU, struct.pack("<I", min(PROTOKOL_SURUMU, istek or PROTOKOL_SURUMU)))
        elif pkt_id == PKT_ISTEMCI_ADI:
            pass  # istemci adı - yoksay
        elif pkt_id == PKT_CONTROLLER_SAYISI:
            self._gonder(PKT_CONTROLLER_SAYISI, struct.pack("<I", 1))
        elif pkt_id == PKT_CONTROLLER_VERISI:
            istek = struct.unpack("<I", yuk[:4])[0] if len(yuk) >= 4 else PROTOKOL_SURUMU
            self._gonder(PKT_CONTROLLER_VERISI, sunucu.model.controller_data_paketi(min(PROTOKOL_SURUMU, istek)))
        elif pkt_id == PKT_LED_GUNCELLE:
            sunucu.kopru.tum_renkler(led_gunceleme_coz(yuk))
        elif pkt_id == PKT_BOLGE_LED_GUNCELLE:
            _bolge, renkler = bolge_led_gunceleme_coz(yuk)
            sunucu.kopru.bolge_renkleri(renkler)
        elif pkt_id == PKT_TEK_LED_GUNCELLE:
            led, renk = tek_led_gunceleme_coz(yuk)
            if renk is not None:
                sunucu.kopru.tek_renk(led, renk)
        elif pkt_id == PKT_OZEL_MOD:
            pass  # özel mod zaten aktif
        elif pkt_id == PKT_PROFIL_LISTESI:
            # bos profil listesi: u32 (ayrilmis alan) + u16 adet
            self._gonder(PKT_PROFIL_LISTESI, struct.pack("<IH", 0, 0))
        elif pkt_id == PKT_EFEKT_LISTESI:
            # bos eklenti listesi: u32 (ayrilmis alan) + u16 adet
            self._gonder(PKT_EFEKT_LISTESI, struct.pack("<IH", 0, 0))
        return True

# -------------------------------------- GİRİŞ NOKTASI -----------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="OpenRGB SDK -> Aula klavye köprüsü")
    parser.add_argument("--port", type=int, default=VARSAYILAN_PORT, help="SDK sunucu portu")
    parser.add_argument("--adres", default="127.0.0.1", help="Dinlenecek adres")
    args = parser.parse_args()

    kb = klavye_bul()
    if not kb.baglan():
        print("Klavye bulunamadı. Kablo bağlı mı? Aula Hub kapalı mı?")
        sys.exit(1)
    kb.kapat()  # profil bilgisini almak için kısa bağlantı

    profil = getattr(kb, "profil", None) or {}
    yerlesim = profil.get("yerlesim") or {}
    if not yerlesim:
        print("Klavye yerleşimi okunamadı.")
        sys.exit(1)

    model = KlavyeModeli(yerlesim, ad=f"Aula {profil.get('ad', 'Klavye')}")
    kopru = KlavyeKopru(model)
    if not kopru.baslat():
        print("Klavyeye bağlanılamadı.")
        sys.exit(1)

    sunucu = OpenRgbSunucu((args.adres, args.port), model, kopru)
    print(f"OpenRGB SDK sunucusu hazır: {args.adres}:{args.port}")
    print(f"Cihaz: {model.ad} | {model.led_sayisi} LED | {model.yukseklik}x{model.genislik} matris")
    print("OpenRGB'de Settings -> SDK Server -> istemci ekle: 127.0.0.1 " + str(args.port))
    print("Durdurmak için Ctrl+C")
    try:
        sunucu.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        sunucu.shutdown()
        kopru.durdur()
        print("Kapandı.")


if __name__ == "__main__":
    main()
