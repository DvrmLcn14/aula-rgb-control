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

"""Disko efektlerinin birim testleri (GUI gerektirmez)."""

import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from aula_hid import MAX_TUS
from tus_isigi import (DISKO2_SURE, _taban_arr,  # pylint: disable=protected-access
                       ayar_temizle, disko2_karesi, disko1_karesi,
                       kare_hesapla)

AYAR = {"parlaklik": 100, "omur": 0.5, "bekleme_parlaklik": 0,
       "mod": "gokkusagi", "renk": "#FF0000", "efekt": "disko1"}

BASE_AYAR = {"parlaklik": 100, "omur": 0.5, "fps": 30, "dalga_hizi": 6.0,
              "dalga_mesafesi": 6.0, "disko_hizi": 1.0, "renk": "#FF0000",
              "bekleme_renk": "#3b1fa3", "mod": "gokkusagi", "efekt": "tus",
              "bekleme_acik": False, "bekleme_parlaklik": 35}


def renk(arr, i):
    return tuple(arr[3 * i: 3 * i + 3])


class TestDisko1(unittest.TestCase):

    def test_tum_tuslar_yanar(self):
        arr = disko1_karesi({}, 0.0, AYAR, _taban_arr(AYAR))
        for i in range(MAX_TUS):
            self.assertNotEqual(renk(arr, i), (0, 0, 0), f"tus {i} sonuk")

    def test_komsu_tuslar_farkli_renk(self):
        arr = disko1_karesi({}, 0.0, AYAR, _taban_arr(AYAR))
        self.assertNotEqual(renk(arr, 0), renk(arr, 1))
        self.assertNotEqual(renk(arr, 10), renk(arr, 11))

    def test_renkler_zamanla_degisir(self):
        a1 = disko1_karesi({}, 0.0, AYAR, _taban_arr(AYAR))
        a2 = disko1_karesi({}, 1.0, AYAR, _taban_arr(AYAR))
        self.assertNotEqual(renk(a1, 0), renk(a2, 0))

    def test_parlaklik_olcekler(self):
        karanlik = dict(AYAR, parlaklik=20)
        arr = disko1_karesi({}, 0.0, karanlik, _taban_arr(karanlik))
        self.assertLessEqual(max(renk(arr, i) for i in range(MAX_TUS)), (51, 51, 51))

    def test_disko1_hizi_renge_yansir(self):
        """Ayni anda farkli hiz -> farkli renk (hiz carpani uygulaniyor)."""
        yavas = dict(AYAR, disko_hizi=0.5)
        hizli = dict(AYAR, disko_hizi=2.0)
        a = renk(disko1_karesi({}, 0.5, yavas, _taban_arr(yavas)), 0)
        b = renk(disko1_karesi({}, 0.5, hizli, _taban_arr(hizli)), 0)
        self.assertNotEqual(a, b)


class TestDisko2(unittest.TestCase):

    def _kare(self, aktif, simdi):
        return disko2_karesi(aktif, simdi, AYAR, _taban_arr(AYAR))

    def test_bos_klavke_beyaz(self):
        arr = self._kare({}, 0.0)
        for i in range(MAX_TUS):
            self.assertEqual(renk(arr, i), (255, 255, 255), f"tus {i} beyaz degil")

    def test_basilan_tus_diskoda(self):
        aktif = {5: (0.0, None, (255, 0, 0))}
        arr = self._kare(aktif, 0.3)
        self.assertNotEqual(renk(arr, 5), (255, 255, 255))
        self.assertEqual(renk(arr, 4), (255, 255, 255))

    def test_basilan_tus_5_sn_sonra_beyaza_doner(self):
        aktif = {5: (0.0, 0.0, (255, 0, 0))}  # birakilma: 0.0
        hala = self._kare(aktif, DISKO2_SURE - 0.5)
        sonra = self._kare(aktif, DISKO2_SURE + 0.5)
        self.assertNotEqual(renk(hala, 5), (255, 255, 255))  # 5 sn dolmadı
        self.assertEqual(renk(sonra, 5), (255, 255, 255))    # 5 sn doldu

    def test_disko2_rengi_zamana_gore_degisir(self):
        aktif = {5: (0.0, None, (255, 0, 0))}
        self.assertNotEqual(renk(self._kare(aktif, 0.2), 5), renk(self._kare(aktif, 0.4), 5))

    def test_disko2_hizi_renge_yansir(self):
        aktif = {5: (0.0, None, (255, 0, 0))}
        yavas = dict(AYAR, disko_hizi=0.5)
        hizli = dict(AYAR, disko_hizi=2.0)
        a = renk(disko2_karesi(aktif, 0.5, yavas, _taban_arr(yavas)), 5)
        b = renk(disko2_karesi(aktif, 0.5, hizli, _taban_arr(hizli)), 5)
        self.assertNotEqual(a, b)

    def test_kare_hesapla_yonlendirir(self):
        arr = kare_hesapla({}, 0.0, dict(AYAR, efekt="disko1"))
        self.assertEqual(len(arr), MAX_TUS * 3)
        arr2 = kare_hesapla({}, 0.0, dict(AYAR, efekt="disko2"))
        self.assertEqual(renk(arr2, 0), (255, 255, 255))


class TestEfektListesiTutarliligi(unittest.TestCase):
    """Arayüzdeki efekt listesi ile bilgi metinleri tutarlı olmalı."""

    def test_her_efektin_bilgi_metni_var(self):
        from tus_isigi import EFEKT_BILGI, EFEKTLER

        eksik = [k for k, _a, _s in EFEKTLER if k not in EFEKT_BILGI]
        self.assertEqual(eksik, [], f"Bilgi metni eksik efektler: {eksik}")

    def test_disko_efektleri_listede(self):
        from tus_isigi import EFEKTLER

        anahtarlar = [k for k, _a, _s in EFEKTLER]
        self.assertIn("disko1", anahtarlar)
        self.assertIn("disko2", anahtarlar)

    def test_efekt_anahtarlari_benzersiz(self):
        from tus_isigi import EFEKTLER

        anahtarlar = [k for k, _a, _s in EFEKTLER]
        self.assertEqual(len(anahtarlar), len(set(anahtarlar)))


class TestAyarTemizleme(unittest.TestCase):
    """Eski efekt adları disko/disko_beyaz ise disko1/disko2'ye çevrilmeli."""

    def test_ayar_temizle_disko1_ayrilmis(self):
        ayar = dict(BASE_AYAR, efekt="disko1")
        self.assertEqual(ayar_temizle(ayar)["efekt"], "disko1")

    def test_ayar_temizle_disko2_ayrilmis(self):
        ayar = dict(BASE_AYAR, efekt="disko2")
        self.assertEqual(ayar_temizle(ayar)["efekt"], "disko2")

    def test_ayar_temizle_eskir_disko_adi(self):
        ayar = dict(BASE_AYAR, efekt="disko")
        self.assertEqual(ayar_temizle(ayar)["efekt"], "disko1")

    def test_ayar_temizle_eskir_disko_beyaz_adi(self):
        ayar = dict(BASE_AYAR, efekt="disko_beyaz")
        self.assertEqual(ayar_temizle(ayar)["efekt"], "disko2")


if __name__ == "__main__":
    unittest.main()
