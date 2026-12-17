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

"""Otomatik güncelleme modülünün testleri (internet gerektirmez)."""

import io
import json
import os
import shutil
import sys
import tempfile
import unittest
import urllib.error
import zipfile
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import guncelleme as g


class _Yanit:
    """urllib.request.urlopen'in sahte yaniti."""

    def __init__(self, veri=b"", basliklar=None):
        self._akis = io.BytesIO(veri)
        self.headers = basliklar or {}

    def read(self, n=-1):
        return self._akis.read(n)

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _zip_yap(yol, dosyalar):
    with zipfile.ZipFile(yol, "w") as z:
        for ad, icerik in dosyalar.items():
            z.writestr(ad, icerik)
    return yol


def _surum_jsonu(etiket="v9.9", varliklar=None, govde="Notlar"):
    return json.dumps({
        "tag_name": etiket,
        "name": etiket,
        "body": govde,
        "html_url": "https://github.com/x/y/releases/tag/" + etiket,
        "assets": varliklar if varliklar is not None else [
            {"name": "Aula.RGB.Control.EXE.zip", "size": 10,
             "browser_download_url": "https://example.test/a.zip"},
        ],
    }).encode("utf-8")


class TestSurum(unittest.TestCase):

    def test_parcala(self):
        self.assertEqual(g.surum_parcala("v3.1"), (3, 1))
        self.assertEqual(g.surum_parcala("3.1.2"), (3, 1, 2))
        self.assertEqual(g.surum_parcala("v2.10"), (2, 10))
        self.assertEqual(g.surum_parcala(None), ())
        self.assertEqual(g.surum_parcala("abc"), ())

    def test_karsilastir(self):
        self.assertTrue(g.guncelleme_var_mi("v3.1", "v3.2"))
        self.assertTrue(g.guncelleme_var_mi("v3.1", "v3.1.1"))
        self.assertTrue(g.guncelleme_var_mi("v3.1", "v4.0"))
        self.assertFalse(g.guncelleme_var_mi("v3.1", "v3.1"))
        self.assertFalse(g.guncelleme_var_mi("v3.1", "v3.0"))
        self.assertFalse(g.guncelleme_var_mi("v3.10", "v3.9"))
        self.assertFalse(g.guncelleme_var_mi("bozuk", "v3.2"))
        self.assertFalse(g.guncelleme_var_mi("v3.1", "bozuk"))

    def test_varlik_zip_tercih_edilir(self):
        varliklar = [
            {"name": "Aula.RGB.Control.EXE.rar", "size": 20,
             "browser_download_url": "https://example.test/a.rar"},
            {"name": "baska.zip", "size": 5,
             "browser_download_url": "https://example.test/b.zip"},
            {"name": "Aula.RGB.Control.EXE.zip", "size": 10,
             "browser_download_url": "https://example.test/a.zip"},
        ]
        v = g.varlik_sec(varliklar)
        self.assertEqual(v["tur"], "zip")
        self.assertEqual(v["ad"], "Aula.RGB.Control.EXE.zip")
        self.assertEqual(v["url"], "https://example.test/a.zip")
        self.assertEqual(v["boyut"], 10)

    def test_varlik_rar_yedek(self):
        v = g.varlik_sec([{"name": "Aula.RGB.Control.EXE.rar", "size": 20,
                           "browser_download_url": "https://example.test/a.rar"}])
        self.assertEqual(v["tur"], "rar")

    def test_varlik_yok(self):
        self.assertIsNone(g.varlik_sec([]))
        self.assertIsNone(g.varlik_sec(None))
        self.assertIsNone(g.varlik_sec([{"name": "notlar.txt"}]))


class TestKontrol(unittest.TestCase):

    def test_guncelleme_var(self):
        with mock.patch.object(g.urllib.request, "urlopen",
                               return_value=_Yanit(_surum_jsonu("v9.9"))):
            bilgi = g.guncelleme_kontrol("v3.2")
        self.assertTrue(bilgi["guncelleme_var"])
        self.assertEqual(bilgi["surum"], "v9.9")
        self.assertEqual(bilgi["notlar"], "Notlar")
        self.assertEqual(bilgi["varlik"]["tur"], "zip")
        self.assertIn("releases/tag/v9.9", bilgi["sayfa"])

    def test_guncel(self):
        with mock.patch.object(g.urllib.request, "urlopen",
                               return_value=_Yanit(_surum_jsonu("v3.2"))):
            bilgi = g.guncelleme_kontrol("v3.2")
        self.assertFalse(bilgi["guncelleme_var"])

    def test_404(self):
        hata = urllib.error.HTTPError("u", 404, "yok", {}, None)
        with mock.patch.object(g.urllib.request, "urlopen", side_effect=hata):
            with self.assertRaises(g.GuncellemeHatasi) as c:
                g.guncelleme_kontrol("v3.2")
        self.assertIn("bulunamadı", str(c.exception))

    def test_403(self):
        hata = urllib.error.HTTPError("u", 403, "limit", {}, None)
        with mock.patch.object(g.urllib.request, "urlopen", side_effect=hata):
            with self.assertRaises(g.GuncellemeHatasi) as c:
                g.guncelleme_kontrol("v3.2")
        self.assertIn("sınırı", str(c.exception))

    def test_internet_yok(self):
        hata = urllib.error.URLError("dns")
        with mock.patch.object(g.urllib.request, "urlopen", side_effect=hata):
            with self.assertRaises(g.GuncellemeHatasi) as c:
                g.guncelleme_kontrol("v3.2")
        self.assertIn("İnternet", str(c.exception))

    def test_zaman_asimi(self):
        with mock.patch.object(g.urllib.request, "urlopen", side_effect=TimeoutError()):
            with self.assertRaises(g.GuncellemeHatasi) as c:
                g.guncelleme_kontrol("v3.2")
        self.assertIn("zaman aşımı", str(c.exception))

    def test_bozuk_json(self):
        with mock.patch.object(g.urllib.request, "urlopen",
                               return_value=_Yanit(b"<html>")):
            with self.assertRaises(g.GuncellemeHatasi):
                g.guncelleme_kontrol("v3.2")

    def test_gecersiz_etiket(self):
        with mock.patch.object(g.urllib.request, "urlopen",
                               return_value=_Yanit(_surum_jsonu("gece-surumu"))):
            with self.assertRaises(g.GuncellemeHatasi) as c:
                g.guncelleme_kontrol("v3.2")
        self.assertIn("sürüm numarası", str(c.exception))


class TestIndirmeCikarma(unittest.TestCase):

    def setUp(self):
        self.klasor = tempfile.mkdtemp(prefix="aula_test_")

    def tearDown(self):
        shutil.rmtree(self.klasor, ignore_errors=True)

    def test_dosya_indir_ve_ilerleme(self):
        hedef = os.path.join(self.klasor, "a.bin")
        adimlar = []
        yanit = _Yanit(b"x" * 100, {"Content-Length": "100"})
        with mock.patch.object(g.urllib.request, "urlopen", return_value=yanit):
            g.dosya_indir("https://example.test/a.bin", hedef,
                          ilerleme=lambda o, a, t: adimlar.append((o, a, t)))
        with open(hedef, "rb") as f:
            self.assertEqual(f.read(), b"x" * 100)
        self.assertEqual(adimlar[-1], (1.0, 100, 100))

    def test_guvensiz_adres_reddedilir(self):
        hedef = os.path.join(self.klasor, "a.bin")
        with self.assertRaises(g.GuncellemeHatasi):
            g.dosya_indir("http://example.test/a.bin", hedef)
        self.assertFalse(os.path.exists(hedef))

    def test_indirme_hatasi(self):
        hedef = os.path.join(self.klasor, "a.bin")
        hata = urllib.error.HTTPError("u", 500, "x", {}, None)
        with mock.patch.object(g.urllib.request, "urlopen", side_effect=hata):
            with self.assertRaises(g.GuncellemeHatasi) as c:
                g.dosya_indir("https://example.test/a.bin", hedef)
        self.assertIn("500", str(c.exception))

    def test_zip_cikar(self):
        zp = _zip_yap(os.path.join(self.klasor, "p.zip"),
                      {"Aula RGB Control Program/AulaRGBControl.exe": "exe",
                       "Aula RGB Control Program/_internal/a.txt": "veri"})
        hedef = os.path.join(self.klasor, "cikti")
        g.zip_cikar(zp, hedef)
        with open(os.path.join(
                hedef, "Aula RGB Control Program", "AulaRGBControl.exe"), "rb") as f:
            self.assertEqual(f.read(), b"exe")

    def test_zip_yol_kacisi_engellenir(self):
        zp = _zip_yap(os.path.join(self.klasor, "kotu.zip"),
                      {"../kacak.txt": "kotu"})
        hedef = os.path.join(self.klasor, "cikti2")
        with self.assertRaises(g.GuncellemeHatasi) as c:
            g.zip_cikar(zp, hedef)
        self.assertIn("güvenli değil", str(c.exception))
        self.assertFalse(os.path.exists(os.path.join(self.klasor, "kacak.txt")))

    def test_zip_mutlak_yol_engellenir(self):
        zp = _zip_yap(os.path.join(self.klasor, "kotu2.zip"),
                      {"/abs.txt": "kotu"})
        with self.assertRaises(g.GuncellemeHatasi):
            g.zip_cikar(zp, os.path.join(self.klasor, "cikti3"))

    def test_bozuk_zip(self):
        zp = os.path.join(self.klasor, "bozuk.zip")
        with open(zp, "wb") as f:
            f.write(b"bu bir zip degil")
        with self.assertRaises(g.GuncellemeHatasi) as c:
            g.zip_cikar(zp, os.path.join(self.klasor, "cikti4"))
        self.assertIn("bozuk", str(c.exception))

    def test_rar_araci_yoksa_acik_mesaj(self):
        with mock.patch.object(g, "_rar_araci_bul", return_value=None):
            with self.assertRaises(g.GuncellemeHatasi) as c:
                g.rar_cikar("yok.rar", self.klasor)
        self.assertIn("WinRAR", str(c.exception))

    def test_uygulama_klasoru_bul(self):
        kok = os.path.join(self.klasor, "pkg")
        os.makedirs(os.path.join(kok, "Aula RGB Control Program", "_internal"))
        with open(os.path.join(kok, "Aula RGB Control Program", "AulaRGBControl.exe"), "wb") as f:
            f.write(b"exe")
        self.assertEqual(g.uygulama_klasoru_bul(kok),
                         os.path.join(kok, "Aula RGB Control Program"))
        bos = os.path.join(self.klasor, "bos")
        os.makedirs(bos)
        self.assertIsNone(g.uygulama_klasoru_bul(bos))

    def test_bat_metni(self):
        metin = g.guncelleme_bat_metni(r"C:\kaynak", r"C:\hedef", r"C:\gecici")
        self.assertIn('robocopy "C:\\kaynak" "C:\\hedef"', metin)
        self.assertIn("ayarlar.json", metin)
        self.assertIn("hata_gunlugu.txt", metin)
        self.assertIn('start "" "C:\\hedef\\AulaRGBControl.exe"', metin)
        self.assertIn("rmdir /s /q", metin)
        self.assertNotIn("timeout /t", metin)  # gizli konsolda calismaz

    def test_indir_ve_hazirla_uclu_akis(self):
        icerik = io.BytesIO()
        with zipfile.ZipFile(icerik, "w") as z:
            z.writestr("Aula RGB Control Program/AulaRGBControl.exe", "yeni exe")
            z.writestr("Aula RGB Control Program/_internal/x.txt", "veri")
            z.writestr("Aula RGB Control Program/ayarlar.json", "{}")
        paket = icerik.getvalue()
        yanit = _Yanit(paket, {"Content-Length": str(len(paket))})
        hedef = os.path.join(self.klasor, "kurulu")
        os.makedirs(hedef)
        varlik = {"ad": "Aula.RGB.Control.EXE.zip", "tur": "zip", "boyut": len(paket),
                  "url": "https://example.test/a.zip"}
        with mock.patch.object(g.urllib.request, "urlopen", return_value=yanit):
            h = g.indir_ve_hazirla(varlik, hedef, ilerleme=lambda *a: None,
                                   gecici_kok=self.klasor)
        try:
            self.assertTrue(os.path.isfile(h["bat"]))
            self.assertTrue(os.path.isfile(os.path.join(h["kaynak"], "AulaRGBControl.exe")))
            with open(os.path.join(h["kaynak"], "AulaRGBControl.exe"), "rb") as f:
                self.assertEqual(f.read(), b"yeni exe")
            self.assertFalse(os.path.exists(os.path.join(hedef, "AulaRGBControl.exe")))
            with open(h["bat"], "r", encoding="utf-8") as f:
                bat = f.read()
            self.assertIn(h["kaynak"], bat)
            self.assertIn(hedef, bat)
        finally:
            shutil.rmtree(h["gecici"], ignore_errors=True)

    def test_pakette_exe_yoksa_hata(self):
        icerik = io.BytesIO()
        with zipfile.ZipFile(icerik, "w") as z:
            z.writestr("bos/okuma.txt", "x")
        paket = icerik.getvalue()
        yanit = _Yanit(paket, {"Content-Length": str(len(paket))})
        varlik = {"ad": "a.zip", "tur": "zip", "boyut": len(paket),
                  "url": "https://example.test/a.zip"}
        with mock.patch.object(g.urllib.request, "urlopen", return_value=yanit):
            with self.assertRaises(g.GuncellemeHatasi) as c:
                g.indir_ve_hazirla(varlik, self.klasor, gecici_kok=self.klasor)
        self.assertIn("AulaRGBControl.exe bulunamadı", str(c.exception))
        # gecici klasor temizlenmis olmali
        kalan = [d for d in os.listdir(self.klasor) if d.startswith("aula_guncelleme_")]
        self.assertEqual(kalan, [])

    def test_varlik_yoksa_hata(self):
        with self.assertRaises(g.GuncellemeHatasi):
            g.indir_ve_hazirla(None, self.klasor)

    def test_baslat_betik_yoksa_hata(self):
        with self.assertRaises(g.GuncellemeHatasi):
            g.guncelleme_baslat({"bat": os.path.join(self.klasor, "yok.bat")})


if __name__ == "__main__":
    unittest.main(verbosity=2)
