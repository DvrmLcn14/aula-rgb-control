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

"""GitHub Releases tabanli otomatik guncelleme.

Akis:
  1. guncelleme_kontrol(surum) -> GitHub'daki en son surumu okur, karsilastirir.
  2. indir_ve_hazirla(varlik, hedef_klasor) -> paketi indirir, gecici klasore
     cikarir, kendini guncelleyip yeniden baslatacak .bat dosyasini hazirlar.
  3. guncelleme_baslat(hazirlik) -> .bat'i ayri bir pencerede baslatir;
     uygulama kapaninca dosyalari degistirir ve yeniden acar.

Hicbir harici paket gerekmez (yalnizca Python standart kutuphanesi).
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile

REPO = "DvrmLcn14/aula-rgb-control"
API_URL = f"https://api.github.com/repos/{REPO}/releases/latest"
SURUM_URL = f"https://github.com/{REPO}/releases/latest"
INDIRME_ONEKI = "Aula.RGB.Control"
UYGULAMA_EXE = "AulaRGBControl.exe"
ZAMAN_ASIMI = 15
PARCA_BOYU = 64 * 1024

_SURUM_RE = re.compile(r"^\s*v?(\d+)(?:\.(\d+))?(?:\.(\d+))?")
_YASAK_DOSYA_ADI = ("ayarlar.json", "hata_gunlugu.txt")


class GuncellemeHatasi(Exception):
    """Kullaniciya gosterilebilecek guncelleme hatasi."""


# ------------------------------- SURUM KARSILASTIRMA -------------------------------

def surum_parcala(metin):
    """'v3.1' / '3.1.2' -> (3, 1) / (3, 1, 2). Gecersizse bos tuple."""
    if metin is None:
        return ()
    m = _SURUM_RE.match(str(metin))
    if not m:
        return ()
    return tuple(int(g) for g in m.groups() if g is not None)


def guncelleme_var_mi(mevcut, yeni):
    """GitHub'daki surum mevcut surumden daha yeni mi?"""
    a = surum_parcala(mevcut)
    b = surum_parcala(yeni)
    if not a or not b:
        return False
    n = max(len(a), len(b))
    a = a + (0,) * (n - len(a))
    b = b + (0,) * (n - len(b))
    return b > a


# ------------------------------- VARLIK SECIMI -------------------------------

def varlik_sec(varliklar):
    """Release varliklari arasindan indirme paketini secer.

    Oncelik: ZIP (acilir, harici program gerekmez). ZIP yoksa RAR.
    Donus: {"ad", "url", "boyut", "tur"} ya da None.
    """
    varliklar = varliklar or []
    zipler = [v for v in varliklar
              if isinstance(v, dict) and str(v.get("name", "")).lower().endswith(".zip")]
    if zipler:
        # Aula RGB Control paketini tercih et; yoksa ilk zip.
        tercih = [v for v in zipler
                  if "aula" in str(v["name"]).lower() or "exe" in str(v["name"]).lower()]
        v = (tercih or zipler)[0]
        return {"ad": str(v.get("name", "")),
                "url": str(v.get("browser_download_url", "")),
                "boyut": int(v.get("size") or 0),
                "tur": "zip"}
    rarlar = [v for v in varliklar
              if isinstance(v, dict) and str(v.get("name", "")).lower().endswith(".rar")]
    if rarlar:
        v = rarlar[0]
        return {"ad": str(v.get("name", "")),
                "url": str(v.get("browser_download_url", "")),
                "boyut": int(v.get("size") or 0),
                "tur": "rar"}
    return None


# ------------------------------- GITHUB KONTROL -------------------------------

def guncelleme_kontrol(surum, zaman_asimi=ZAMAN_ASIMI, api_url=API_URL):
    """GitHub'daki en son release'i okur ve mevcut surumle karsilastirir.

    Donus: {"guncelleme_var", "surum", "ad", "notlar", "varlik", "sayfa"}
    Hata: GuncellemeHatasi (kullaniciya gosterilecek Turkce mesajla).
    """
    # Onbellek kirici parametre: GitHub API yanitlari kisa sure onbellekte
    # kalabiliyor; yeni cikan surumun hemen gorunmesi icin.
    ayirac = "&" if "?" in api_url else "?"
    istek = urllib.request.Request(
        f"{api_url}{ayirac}_={int(time.time())}",
        headers={"User-Agent": f"AulaRGBControl/{surum}",
                 "Accept": "application/vnd.github+json",
                 "Cache-Control": "no-cache"},
    )
    try:
        with urllib.request.urlopen(istek, timeout=zaman_asimi) as yanit:
            veri = json.loads(yanit.read().decode("utf-8"))
    except urllib.error.HTTPError as h:
        if h.code == 404:
            raise GuncellemeHatasi("Yayınlanmış bir sürüm bulunamadı.") from h
        if h.code in (403, 429):
            raise GuncellemeHatasi(
                "GitHub istek sınırı aşıldı. Birkaç dakika sonra tekrar dene.") from h
        raise GuncellemeHatasi(
            f"GitHub'a ulaşılamadı (HTTP {h.code}).") from h
    except urllib.error.URLError as u:
        raise GuncellemeHatasi(
            "İnternet bağlantısı yok ya da GitHub'a ulaşılamıyor.") from u
    except TimeoutError as t:
        raise GuncellemeHatasi("Bağlantı zaman aşımına uğradı.") from t
    except (ValueError, UnicodeDecodeError) as v:
        raise GuncellemeHatasi("GitHub'dan geçersiz yanıt geldi.") from v

    if not isinstance(veri, dict):
        raise GuncellemeHatasi("GitHub'dan geçersiz yanıt geldi.")
    yeni = str(veri.get("tag_name") or "").strip()
    if not surum_parcala(yeni):
        raise GuncellemeHatasi("Yeni sürüm numarası okunamadı.")
    varlik = varlik_sec(veri.get("assets"))
    return {
        "guncelleme_var": guncelleme_var_mi(surum, yeni),
        "surum": yeni,
        "ad": str(veri.get("name") or yeni),
        "notlar": str(veri.get("body") or "").strip(),
        "varlik": varlik,
        "sayfa": str(veri.get("html_url") or SURUM_URL),
    }


# ------------------------------- INDIRME / CIKARMA -------------------------------

def dosya_indir(url, hedef_yol, ilerleme=None, zaman_asimi=60):
    """url'den hedef_yol'a indirir. ilerleme(yuzde_veya_None, okunan, toplam)."""
    if not str(url).lower().startswith("https://"):
        raise GuncellemeHatasi("Güvenli olmayan indirme adresi.")
    istek = urllib.request.Request(url, headers={"User-Agent": "AulaRGBControl"})
    try:
        with urllib.request.urlopen(istek, timeout=zaman_asimi) as yanit, \
                open(hedef_yol, "wb") as dosya:
            toplam = int(yanit.headers.get("Content-Length") or 0)
            okunan = 0
            while True:
                parca = yanit.read(PARCA_BOYU)
                if not parca:
                    break
                dosya.write(parca)
                okunan += len(parca)
                if ilerleme is not None:
                    oran = (okunan / toplam) if toplam else None
                    ilerleme(oran, okunan, toplam)
    except urllib.error.HTTPError as h:
        raise GuncellemeHatasi(
            f"Güncelleme indirilemedi (HTTP {h.code}).") from h
    except urllib.error.URLError as u:
        raise GuncellemeHatasi(
            "İndirme sırasında bağlantı kesildi.") from u
    except TimeoutError as t:
        raise GuncellemeHatasi("İndirme zaman aşımına uğradı.") from t
    except OSError as o:
        raise GuncellemeHatasi(f"Dosya yazılamadı: {o}") from o
    return hedef_yol


def zip_cikar(zip_yolu, hedef_klasor):
    """ZIP'i guvenli sekilde cikarir (yol kacisi / mutlak yol engellenir)."""
    try:
        with zipfile.ZipFile(zip_yolu) as z:
            for bilgi in z.infolist():
                ad = bilgi.filename.replace("\\", "/")
                parcalar = ad.split("/")
                if ad.startswith("/") or ":" in ad or ".." in parcalar:
                    raise GuncellemeHatasi("Güncelleme paketi güvenli değil (geçersiz yol).")
            z.extractall(hedef_klasor)
    except zipfile.BadZipFile as z:
        raise GuncellemeHatasi("İndirilen güncelleme paketi bozuk.") from z
    except OSError as o:
        raise GuncellemeHatasi(f"Güncelleme paketi açılamadı: {o}") from o
    return hedef_klasor


def _rar_araci_bul():
    for ad in ("rar", "unrar", "UnRAR"):
        yol = shutil.which(ad)
        if yol:
            return yol
    for kok in (os.environ.get("ProgramFiles", r"C:\Program Files"),
                os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")):
        for ad in ("rar.exe", "UnRAR.exe"):
            yol = os.path.join(kok, "WinRAR", ad)
            if os.path.isfile(yol):
                return yol
    return None


def rar_cikar(rar_yolu, hedef_klasor):
    arac = _rar_araci_bul()
    if not arac:
        raise GuncellemeHatasi(
            "RAR paketini açmak için WinRAR bulunamadı. "
            "Lütfen güncellemeyi GitHub sayfasından elle indir.")
    try:
        subprocess.run([arac, "x", "-y", "-inul", rar_yolu, hedef_klasor + os.sep],
                       check=True, timeout=300,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError) as e:
        raise GuncellemeHatasi(f"RAR paketi açılamadı: {e}") from e
    return hedef_klasor


def uygulama_klasoru_bul(kok):
    """Cikarilan klasorde AulaRGBControl.exe'nin oldugu klasoru bulur."""
    for derinlik_kok, klasorler, dosyalar in os.walk(kok):
        rel = os.path.relpath(derinlik_kok, kok)
        derinlik = 0 if rel == "." else rel.count(os.sep) + 1
        if derinlik > 3:
            klasorler[:] = []
            continue
        for d in dosyalar:
            if d.lower() == UYGULAMA_EXE.lower():
                return derinlik_kok
        klasorler.sort()
    return None


# ------------------------------- UYGULAMA (BAT) -------------------------------

def guncelleme_bat_metni(kaynak, hedef, gecici):
    """Uygulama kapaninca dosyalari degistirip yeniden baslatan .bat icerigi."""
    return "\r\n".join([
        "@echo off",
        "chcp 65001 >nul",
        "setlocal enabledelayedexpansion",
        # 'timeout' komutu gizli/yonlendirilmis konsolda hata verir; 'ping' her yerde calisir.
        "ping -n 3 127.0.0.1 >nul",
        "set tries=0",
        ":tekrar",
        f'robocopy "{kaynak}" "{hedef}" /E /IS /IT /NFL /NDL /NJH /NJS /NC /NS /NP '
        f'/XF {" ".join(_YASAK_DOSYA_ADI)} >nul',
        "if errorlevel 8 (",
        "  set /a tries+=1",
        "  if !tries! lss 15 (",
        "    ping -n 2 127.0.0.1 >nul",
        "    goto tekrar",
        "  )",
        ")",
        f'start "" "{os.path.join(hedef, UYGULAMA_EXE)}"',
        "ping -n 3 127.0.0.1 >nul",
        f'rmdir /s /q "{gecici}" >nul 2>&1',
        'del "%~f0"',
        "",
    ])


def bat_hazirla(kaynak, hedef, gecici):
    bat_yolu = os.path.join(gecici, "guncelle.bat")
    with open(bat_yolu, "w", encoding="utf-8", newline="") as f:
        f.write(guncelleme_bat_metni(kaynak, hedef, gecici))
    return bat_yolu


def indir_ve_hazirla(varlik, hedef_klasor, ilerleme=None, gecici_kok=None):
    """Paketi indirir, cikarir ve .bat hazirlar.

    ilerleme(oran, okunan, toplam): 0..1 arasi ya da None.
    Donus: {"bat", "kaynak", "hedef", "gecici", "paket"}.
    """
    if not varlik or not varlik.get("url"):
        raise GuncellemeHatasi("İndirilecek güncelleme paketi bulunamadı.")
    gecici = tempfile.mkdtemp(prefix="aula_guncelleme_", dir=gecici_kok)
    try:
        paket = os.path.join(gecici, "paket." + str(varlik.get("tur") or "zip"))
        dosya_indir(varlik["url"], paket, ilerleme=ilerleme)
        pkg_klasor = os.path.join(gecici, "pkg")
        os.makedirs(pkg_klasor, exist_ok=True)
        if (varlik.get("tur") or "").lower() == "rar":
            rar_cikar(paket, pkg_klasor)
        else:
            zip_cikar(paket, pkg_klasor)
        kaynak = uygulama_klasoru_bul(pkg_klasor)
        if not kaynak:
            raise GuncellemeHatasi(
                "Güncelleme paketinde AulaRGBControl.exe bulunamadı.")
        bat_yolu = bat_hazirla(kaynak, hedef_klasor, gecici)
        return {"bat": bat_yolu, "kaynak": kaynak, "hedef": hedef_klasor,
                "gecici": gecici, "paket": paket}
    except Exception:
        shutil.rmtree(gecici, ignore_errors=True)
        raise


def guncelleme_baslat(hazirlik):
    """Hazirlanan .bat'i gizli pencerede calistirir."""
    bat_yolu = hazirlik.get("bat")
    if not bat_yolu or not os.path.isfile(bat_yolu):
        raise GuncellemeHatasi("Güncelleme başlatılamadı (betik bulunamadı).")
    try:
        subprocess.Popen(["cmd", "/c", bat_yolu],
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                         close_fds=True)
    except OSError as o:
        raise GuncellemeHatasi(f"Güncelleme başlatılamadı: {o}") from o


if __name__ == "__main__":  # hizli deneme: python guncelleme.py
    try:
        bilgi = guncelleme_kontrol("v0.1")
        print(json.dumps(bilgi, indent=2, ensure_ascii=False))
    except GuncellemeHatasi as hata:
        print("HATA:", hata)
        sys.exit(1)
