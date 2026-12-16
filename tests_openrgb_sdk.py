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

"""OpenRGB SDK köprüsünün protokol testleri (soket gerektirmez)."""

import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from openrgb_sdk import (MAGIC, KlavyeModeli, baslik_coz, bolge_led_gunceleme_coz,
                         led_gunceleme_coz, paket_olustur, string_paket,
                         tek_led_gunceleme_coz)

# Küçük örnek yerleşim: {tuş indexi: (hid, satır, sütun, x, y)}
ORNEK_YERLESIM = {
    0: (41, 0, 0, 0.0, 0.0),
    1: (30, 0, 1, 55.0, 0.0),
    2: (31, 0, 2, 110.0, 0.0),
    3: (20, 1, 0, 0.0, 55.0),
    4: (26, 1, 1, 55.0, 55.0),
}


class TestPaketler(unittest.TestCase):

    def test_string_paket(self):
        veri = string_paket("Aula")
        self.assertEqual(struct.unpack("<H", veri[:2])[0], 4)
        self.assertEqual(veri[2:], b"Aula")

    def test_paket_basligi_roundtrip(self):
        paket = paket_olustur(1050, b"abc", cihaz_id=7)
        self.assertEqual(paket[:4], MAGIC)
        cozulen = baslik_coz(paket[:16])
        self.assertEqual(cozulen, (7, 1050, 3))

    def test_gecersiz_magic(self):
        self.assertIsNone(baslik_coz(b"XXXX" + b"\x00" * 12))

    def test_asiri_buyuk_paket_reddedilir(self):
        baslik = struct.pack("<4sIII", MAGIC, 0, 1, 100 * 1024 * 1024)
        self.assertIsNone(baslik_coz(baslik))

    def test_led_gunceleme_coz(self):
        renkler = [(255, 0, 0), (0, 255, 0)]
        yuk = struct.pack("<IH", 6 + 8, len(renkler))
        yuk += b"".join(bytes(r) + b"\x00" for r in renkler)
        self.assertEqual(led_gunceleme_coz(yuk), renkler)

    def test_bolge_led_gunceleme_coz(self):
        yuk = struct.pack("<IiH", 10 + 4, 0, 1) + bytes((1, 2, 3, 0))
        bolge, renkler = bolge_led_gunceleme_coz(yuk)
        self.assertEqual(bolge, 0)
        self.assertEqual(renkler, [(1, 2, 3)])

    def test_tek_led_gunceleme_coz(self):
        yuk = struct.pack("<Ii", 8 + 4, 5) + bytes((9, 8, 7, 0))
        led, renk = tek_led_gunceleme_coz(yuk)
        self.assertEqual(led, 5)
        self.assertEqual(renk, (9, 8, 7))

    def test_kisa_yuk_guvenli(self):
        self.assertEqual(led_gunceleme_coz(b""), [])
        self.assertEqual(bolge_led_gunceleme_coz(b""), (-1, []))
        self.assertEqual(tek_led_gunceleme_coz(b""), (-1, None))


class TestKlavyeModeli(unittest.TestCase):

    def setUp(self):
        self.model = KlavyeModeli(ORNEK_YERLESIM, ad="Test Klavye")

    def test_led_sayisi_ve_adlar(self):
        self.assertEqual(self.model.led_sayisi, 5)
        self.assertEqual(self.model.led_adlari[0], "R0C0")
        self.assertEqual(self.model.led_adlari[3], "R1C0")

    def test_matris_boyutlari(self):
        self.assertEqual(self.model.yukseklik, 2)
        self.assertEqual(self.model.genislik, 3)
        self.assertIsNone(self.model.matris[1][2])
        self.assertEqual(self.model.matris[1][1], 4)

    def test_controller_data_openrgb_python_ile_parse_edilebilir(self):
        """Ürettiğimiz ControllerData, istemci kütüphanesiyle ayrıştırılabilmeli."""
        try:
            from openrgb.utils import ControllerData
        except ImportError:
            self.skipTest("openrgb-python kurulu değil")
        veri = self.model.controller_data_paketi(4)
        cd = ControllerData.unpack(veri, 4)
        self.assertEqual(cd.name, "Test Klavye")
        self.assertEqual(len(cd.leds), 5)
        self.assertEqual(len(cd.zones), 1)
        self.assertEqual(cd.zones[0].num_leds, 5)
        self.assertEqual(cd.modes[0].name, "Direct")


class TestKareOlusturma(unittest.TestCase):
    """Köprünün OpenRGB renklerini klavye tuş dizisine eşleme mantığı."""

    def _kopru(self):
        import threading

        from openrgb_sdk import KlavyeKopru

        model = KlavyeModeli(ORNEK_YERLESIM, ad="Test")
        kopru = KlavyeKopru.__new__(KlavyeKopru)  # __init__ HID ister, atla
        kopru.model = model
        kopru._kilit = threading.Lock()      # pylint: disable=protected-access
        kopru._kirli = threading.Event()     # pylint: disable=protected-access
        kopru._renkler = {}                 # pylint: disable=protected-access
        return kopru

    def test_renkler_tus_konumlarina_eslenir(self):
        from aula_hid import MAX_TUS
        kopru = self._kopru()
        kopru.tum_renkler([(255, 0, 0), (0, 255, 0)])  # LED 0 ve 1
        kare = kopru._kare_olustur()  # pylint: disable=protected-access
        self.assertEqual(len(kare), MAX_TUS * 3)
        # LED 0 -> tuş indexi 0, LED 1 -> tuş indexi 1
        self.assertEqual(tuple(kare[0:3]), (255, 0, 0))
        self.assertEqual(tuple(kare[3:6]), (0, 255, 0))
        # Diğer tuşlar siyah
        self.assertEqual(tuple(kare[6:9]), (0, 0, 0))

    def test_fazla_renk_yoksayilir(self):
        kopru = self._kopru()
        kopru.tum_renkler([(1, 2, 3)] * 10)  # 5 LED'den fazlası
        kare = kopru._kare_olustur()  # pylint: disable=protected-access
        self.assertEqual(tuple(kare[12:15]), (1, 2, 3))  # LED 4 -> tuş 4


if __name__ == "__main__":
    unittest.main()
