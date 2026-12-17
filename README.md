# Aula RGB Control — Aula WIN60 HE / WIN68 HE / PRO

[![Release](https://img.shields.io/github/v/release/DvrmLcn14/aula-rgb-control)](https://github.com/DvrmLcn14/aula-rgb-control/releases)
[![İndirmeler](https://img.shields.io/github/downloads/DvrmLcn14/aula-rgb-control/total)](https://github.com/DvrmLcn14/aula-rgb-control/releases)
[![Lisans: MIT](https://img.shields.io/badge/Lisans-MIT-yellow.svg)](LICENSE)

Aula klavyeleri için Windows RGB kontrol uygulaması. On dokuz canlı efekt:

## İndir (exe, Python gerekmez)

Releases bölümünden `Aula.RGB.Control.EXE.zip` (veya WinRAR ile
`Aula.RGB.Control.EXE.rar`) dosyasını indir, aç ve içindeki
`AulaRGBControl.exe` dosyasını çalıştır.

## Güncellemeler (tek tuşla)

Alt kısımdaki **"⟳ Güncellemeleri Kontrol Et"** düğmesine bas: uygulama
GitHub Releases'e bakar ve yeni sürüm varsa sürüm notlarını gösterir.
**"İndir ve Güncelle"** deyince güncelleme indirilir, çıkarılır, uygulama
kapanır, dosyalar değiştirilir ve yeni sürüm otomatik açılır.

- Ayarların (`ayarlar.json`) ve hata günlüğün (`hata_gunlugu.txt`) korunur.
- ZIP paketi tercih edilir (WinRAR gerekmez); yalnızca RAR varsa WinRAR
  kurulu olmalıdır.
- İnternet yoksa ya da GitHub'a ulaşılamazsa pencere bunu açıkça söyler,
  uygulama çalışmaya devam eder.

## Kaynaktan çalıştırma

Python 3.10+ gerekir (kurulumda "Add python.exe to PATH" işaretleyin):

```
baslat.bat
```

Ses efektleri (EQ, Bas Dalgası, Ses Tepkisi) için ayrıca:

```
pip install numpy SoundCard
```

- **Tuş Işığı:** Sadece bastığın tuşun LED'i yanar, bırakınca söner.
- **Kara Delik:** Bastığın tuş bir çekim merkezi olur; çevredeki ışıklar
  halkalar halinde o tuşa doğru daralır ve içine düşer, merkezde parlak
  bir çekirdek oluşur. Tuşu basılı tutarsan halka sürekli beslenir,
  bırakınca kuyu yavaşça kapanır.
- **Matrix:** Yukarıdan aşağı yeşil kod yağmuru akar. Bir tuşa basınca
  o sütundaki yağmur, beyaz başlıklı kırmızı bir dalgaya dönüşüp yukarı
  doğru geri seker.
- **WPM Ateşi:** Yazma hızına göre klavye ısınır. Yavaş yazarken sakin
  buz mavisi, hızlandıkça turuncu, çok yüksek hızlarda beyaz/kırmızı
  "nitro" modu devreye girer ve basılan tuşların altından kıvılcımlar
  saçılır. Yazmayı bırakınca klavye yavaşça soğur.
- **Sıvı:** Klavye, yarıya kadar neon sıvıyla dolu bir yüzey gibidir.
  Her tuş basışı bir damla dalgalanması yaratır; halkalar yayılır ve
  sivi bir süre sonra kendi kendine durulur. Üzerinde yavaş bir
  çalkantı (tilt) hissi de vardır.
- **EQ (Ekolayzer):** Bilgisayardan çalan ses (müzik/oyun) canlı
  ekolayzere dönüşür; klavye soldan sağa 14 sütunlu ses barına döner,
  baslar solda kırmızı, tizler sağda mor/mavi yanar. Çalışması için
  `pip install numpy SoundCard` gerekir (sistem sesini yakalar).
- **Bas Şok Dalgası:** Şarkıdaki/oyundaki her bas vuruşunda klavyenin
  tam ortasından (G/H tuşlarının arasından) dışarı doğru neon bir şok
  dalgası yayılır. Müzik yokken denemek için G ya da H tuşuna basman
  yeterli (bir dalga da o tetikler).
- **Bölünme:** Klavye önce tek renk (full mavi) yanar. Bir tuşa
  bastığında (ör. A) klavye bastığın noktanın hizasından dört
  rastgele renk bölgesine bölünür; bölünme çizgileri beyaz yanar.
  Her basışta bölünme yeri ve renkler rastgele değişir.
- **Araba:** Pixel art kırmızı spor araba klavyede tuş pikselleriyle
  çizilir: kırmızı gövde, siyah kontur ve tekerlekler, mavi camlar,
  gri jantlar ve beyaz far. Sabit bir görseldir.
- **Rastgele Renk:** Klavyenin tamamı tek renk (mavi) yanar. Hangi
  tuşa basarsan bas, tüm klavye rastgele seçilmiş yeni bir renge
  geçer; her basışta yeni bir renk gelir.
- **Gelişmiş Dalga:** Bir tuşa bastığında ışık o tuşta yanar, ardından
  çevresindeki tuşlara dairesel dalgalar yayılır; dalga ilerledikçe
  renk değiştirir. Birden çok tuşa basarsan birden çok dalga oluşur.
  Dalganın hızı ve yayılma mesafesi kaydırıcılardan ayarlanır.
- **Aurora:** Kuzey ışıkları gibi yeşil, mor ve mavi tonlar tuşların
  üzerinde perde perde akar; renkler sürekli ve yumuşak geçişlerle
  birbirine karışır. Basılan tuş beyaz flaşla parlar.
- **Meteor Yağmuru:** Farklı renklerde ışık meteorları klavyenin bir
  tarafından diğerine geçer; her meteor arkasında kısa süreli,
  sönerek kaybolan bir ışık izi bırakır.
- **Renkli Nefes:** Klavye topluca yavaşça parlayıp kararır. Her bölge
  farklı renkte nefes alır; geçişler kesintisiz ve yumuşaktır.
- **Alev:** Turuncu, kırmızı ve sarı ışıklar rastgele hareket eder;
  gerçek alevi taklit eder, ışık yoğunluğu sürekli değişir.
- **Ses Tepkisi:** Bilgisayar sesine tepki verir; bas yükseldikçe
  ışıklar güçlenir, müziğin ritmine göre renk değiştirir.
- **Yıldızlı Gece:** Tuşlar arasında rastgele yıldız parlamaları
  oluşur; bazı tuşlar aniden parlayıp yavaşça söner. Koyu mavi ve
  mor tonları kullanılır.
- **Disko 1:** Her tuş farklı renkte yanar ve tüm renkler sürekli
  döner; komşu tuşlar asla aynı renkte değildir. Dönüş hızı
  "Disko hızı" kaydırıcısından ayarlanır.
- **Disko 2:** Klavye tamamen beyaz yanar. Bastığın tuş disko
  gibi hızlı renk değiştirir ve bıraktıktan sonra 5 saniye devam
  edip beyaza döner. Birden çok tuş aynı anda diskoda olabilir.
  Renk dönüş hızı "Disko hızı" kaydırıcısından ayarlanır.

## Desteklenen klavyeler

Uygulama bağlı Aula klavyesini otomatik bulur ve model adını gösterir:

- **Aula WIN60 HE** — tam destek (RLW protokolü)
- **Aula WIN68 HE** — tam destek (aynı RLW protokolü, 68 tuşluk yerleşim)
- **Aula WIN60/68 HE PRO/MAX, HERO 68 HE PRO/ULTRA** — SparkLinkV1
  backend'i uygulandı (deneysel; gerçek PRO cihazla doğrulanmadı)
- **Aula F75 HE, MINI 60/68 HE** — HFD backend'i uygulandı
  (deneysel; gerçek F75 HE cihazla doğrulanmadı)
- **Aula F75 (mekanik), F87/F87 Pro** — ByteTech backend'i uygulandı
  (deneysel; gerçek cihazla doğrulanmadı, model UUID ile seçilir)
- **AG60/AG75, BOX63, WIN EVO, AULA60/66, GALAXY 600, AG63, F68RX**
  — SparkLinkV2 backend'i uygulandı (deneysel; gerçek cihazla
  doğrulanmadı, yerleşim eşlemeleri geometriden türetildi)

### aulastar.com'daki modellerin destek durumu

Site (mevcut ürünler) taraması: 38 mekanik + 14 manyetik model.
Aula Hub'da protokolü bulunanlar (yukarıda) destekleniyor;
kalanlar ailelerine göre şöyle:

- **SparkLinkV2** ✓ eklendi (deneysel): BOX63/MAX, AG60/75 serisi,
  AG63, WIN 60/68 EVO, AULA60/66, GALAXY 600, F68RX
- **WYFX** (sırada): NEOS75
- **ByteTech (Ga)** (sırada): HERO 68/84/99 HE, HERO 75 HE,
  HERO 68 MINI/Air/XS, WIN68HE Ultra
- **HFD mekanik** (sırada): F87 Pro V2, F108 Pro V2, NOVA98, F87S 8K
- **Aula Hub'da yok** (bilinen per-key protokolü yok, desteklenemez):
  F65, F99, F99 PRO, F75 Ergonomic, F75 Master Edition, F2058,
  F2066-II, F2088, F2183, F3032/33, F3061, F3287, S75 PRO, S98/PRO,
  S99, S100Pro, S102/PRO, S500, S2022, LEOBOG A75/AMG65/HI8/HI75/
  Hi75C Pro/HI98, AU75

Her aile kendi protokolünü gerektirir; protokoller tek tek
çözülüp profil olarak eklenecek. Yeni model eklemek
`cihazlar.py`/`hfd_cihazlar.py` dosyalarına profil tanımlamaktan
ibaret olacak şekilde tasarlandı.

## OpenRGB köprüsü (isteğe bağlı)

Klavyeyi OpenRGB ekosistemine açar (OpenRGB ve ona bağlanan programlar
per-key renk gönderebilir):

```
python openrgb_sdk.py
```

- OpenRGB açıkken: **Settings → SDK Server → istemci ekle**: `127.0.0.1:6743`
  (OpenRGB'nin kendi SDK sunucusu 6742'yi kullanır; köprü 6743'te dinler,
  `--port` ile değiştirilebilir.)
- Aula Hub kapalı olmalı; `tus_isigi.py` ile aynı anda çalıştırmayın.
- Klavye OpenRGB'de `Aula WIN60 HE` gibi bir cihaz olarak görünür: matrix
  bölgesi, her tuş bir LED.

## Nasıl çalıştırılır?

1. Klavyeyi **USB kabloyla** bağla (WIN60 HE kablolu modeldir).
2. **Aula Hub'ı kapat.** (Açık olursa iki program da ışıkları yönetmeye çalışır, çakışır.)
3. `baslat.bat` dosyasına çift tıkla (ya da terminalde `py tus_isigi.py` yaz).
4. **BAŞLAT** düğmesine bas, yazmaya başla. Bastığın tuş yanacak!

### Başka bir bilgisayarda açmak için

- O bilgisayarda **Python 3.10+ kurulu olmalı**: https://www.python.org/downloads/
  Kurulumda **"Add python.exe to PATH"** seçeneğini işaretle.
  (Python yoksa uygulama hiç açılmaz; `baslat.bat` bunu söyler.)
- Zip'in tamamını aç (`Aula RGB Control` klasörü), sonra `baslat.bat`'e çift tıkla.
- Açılmazsa konsol penceresindeki hata metnini ya da klasördeki
  `hata_gunlugu.txt` dosyasını bize gönder.
- EQ / Bas Dalgası / Ses Tepkisi efektleri için ayrıca:
  `pip install numpy SoundCard` (yoksa diğer efektler yine çalışır).

## Ayarlar

- **Efekt:** "Tuş", "Kara Delik", "Matrix", "WPM", "Sıvı", "EQ", "Bas Dalgası", "Bölünme", "Araba", "Rastgele Renk", "Gelişmiş Dalga", "Aurora", "Meteor Yağmuru", "Renkli Nefes", "Alev", "Ses Tepkisi", "Yıldızlı Gece", "Disko 1" veya "Disko 2".
- **Parlaklık:** Tuş ışığının şiddeti.
- **Tuş rengi:** "Gökkuşağı" her basışta başka renk verir; "Sabit renk" seçtiğin rengi kullanır.

Arayüz bilerek sade tutuldu. (İleri ayarlar — sönme süresi, bekleme ışığı —
`ayarlar.json` dosyasında durur, istersen oradan değiştirebilirsin.)

Ayarların hepsi `ayarlar.json` dosyasına kendiliğinden kaydedilir.

## Kapatınca ne olur?

Uygulamayı kapatırsan (ya da DURDUR'a basarsan), klavyenin **eski ışık ayarı geri
yüklenir**. Yani WASD tuşlarındaki kırmızılar ve önceki efekti aynen geri gelir,
korkma.

## Notlar

- **Fn tuşu yanmaz:** Fn tuşu bilgisayara sinyal göndermez (klavyenin içinde
  çalışır), o yüzden hiçbir program Fn'i yakamaz. Normal bir durum.
- Fn ile birlikte basılan tuşlar (F1, F2 gibi) o tuşların kendi ışığını yakar.
- Klavye hızına göre ışıkta milisaniyelik gecikme olabilir; normaldir.

## Sorun çıkarsa

- **Hiç açılmıyorsa:** Diğer bilgisayarda Python kurulu mu kontrol et
  (yukarıdaki bölüme bak). `baslat.bat` artık hatayı konsolda gösterir;
  hata metnini / `hata_gunlugu.txt` dosyasını gönder.
- **"Klavye bulunamadı"** yazıyorsa: kabloyu kontrol et, Aula Hub'ın kapalı
  olduğundan emin ol, uygulamayı kapatıp yeniden BAŞLAT'a bas. Uygulama bu
  durumda bağlı HID cihazlarının listesini (VID/PID/usagePage) klasördeki
  `hata_gunlugu.txt` dosyasına yazar; bu dosyayı bize gönder, yeni model
  desteğini ona göre ekleyelim.
- **Yanlış tuş yanıyor gibi hissedersen:** Klavye düzenini (Q/F, Türkçe/İngilizce)
  Aula Hub'dan "varsayılan"a çekip tekrar dene.
