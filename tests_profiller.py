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

"""Klavye profil listesi regresyon testleri.

VID/PID degerleri Aula Hub cihaz tablosundan dogrulanmistir; yanlis bir
hanede kimlik kaymasi (orn. 0x2582 vs 0x258A) klavyenin hic bulunamamasina
yol acar - bu testler onu engeller.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from aula_hid import PROFILLER, _rapor_yonu_uygun  # pylint: disable=protected-access


def profil_var(profiller, vid, pid):
    return any(p["vid"] == vid and p["pid"] == pid for p in profiller)


class TestProfilListesi(unittest.TestCase):

    def test_win60_he_kablolu(self):
        self.assertTrue(profil_var(PROFILLER, 0x2E3C, 0xC365))

    def test_f75_mekanik_kablolu(self):
        """Aula Hub: F75 kablolu VID=0x258A PID=0x010C (0x2582 DEGIL)."""
        self.assertTrue(profil_var(PROFILLER, 0x258A, 0x010C))
        self.assertFalse(profil_var(PROFILLER, 0x2582, 0x010C))

    def test_f75_mekanik_24g_alici(self):
        """Aula Hub: '2.4G Wireless Receiver' VID=0x3554 PID=0xFA09."""
        self.assertTrue(profil_var(PROFILLER, 0x3554, 0xFA09))

    def test_f75_he_dongle(self):
        """Aula Hub: 'AULA F75 HE Dongle' VID=0xC549 PID=0xFEFE."""
        self.assertTrue(profil_var(PROFILLER, 0xC549, 0xFEFE))

    def test_f75_he_kablolu(self):
        self.assertTrue(profil_var(PROFILLER, 0x38A6, 0x2729))
        self.assertTrue(profil_var(PROFILLER, 0x38A6, 0x2742))

    def test_vid_pid_ciftleri_benzersiz(self):
        """Ayni VID/PID/usage/urun-ipucu iki kez tanimlanamaz.

        Ayni VID/PID'nin farkli urun ipucuyla tanimlanmasi mesrudur
        (orn. WIN60 ve WIN68 ayni fiziksel cihaz ailesi, isimle ayrilir)."""
        anahtarlar = [(p["vid"], p["pid"], p["usage_page"], p["usage"], p.get("urun", ""))
                      for p in PROFILLER]
        self.assertEqual(len(anahtarlar), len(set(anahtarlar)), "Ayni profil iki kez tanimli")


class TestF75RaporUyumu(unittest.TestCase):
    """F75 (ByteTech) Feature Report ile calisir; OutputReportByteLength 0
    olan arayuz de eslesmelidir (saha: 'F75 profil var ama taninmiyor')."""

    def test_bytech_output_sifir_feature_var_eslesir(self):
        profil = {"protokol": "bytech"}
        self.assertTrue(_rapor_yonu_uygun(profil, out_len=0, feature_len=519))

    def test_bytech_iki_rapor_da_yoksa_eslesmez(self):
        profil = {"protokol": "bytech"}
        self.assertFalse(_rapor_yonu_uygun(profil, out_len=0, feature_len=0))

    def test_bytech_feature_yoksa_output_yeterli_degil(self):
        """ByteTech yalnizca Feature Report kullanir; output raporu ise yaramaz."""
        profil = {"protokol": "bytech"}
        self.assertFalse(_rapor_yonu_uygun(profil, out_len=64, feature_len=0))

    def test_rlw_output_sifirsa_eslesmez(self):
        profil = {"protokol": "rlw"}
        self.assertFalse(_rapor_yonu_uygun(profil, out_len=0, feature_len=519))
        self.assertTrue(_rapor_yonu_uygun(profil, out_len=64, feature_len=0))

    def test_f75_profili_bytech_ve_feature_uyumlu(self):
        f75 = [p for p in PROFILLER if p["vid"] == 0x258A and p["pid"] == 0x010C]
        self.assertEqual(len(f75), 1)
        p = f75[0]
        self.assertEqual(p["protokol"], "bytech")
        self.assertEqual(p["usage_page"], 0xFF00)
        self.assertEqual(p["usage"], 1)
        self.assertTrue(_rapor_yonu_uygun(p, 0, 519))


if __name__ == "__main__":
    unittest.main()
