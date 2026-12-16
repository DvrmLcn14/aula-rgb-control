# OpenRGB Desteği - Rapor

## Kapsam
Aula RGB Control'e **OpenRGB SDK köprüsü** eklendi: uygulama bir OpenRGB SDK
sunucusu gibi davranır; OpenRGB (ve SDK'ya bağlanan programlar) klavyeye
per-key renk gönderebilir.

## Yeni dosyalar
- `openrgb_sdk.py` - SDK sunucusu (TCP, varsayılan 6743):
  - Klavye, OpenRGB'de tek cihaz olarak görünür (MATRIX bölgesi, her tuş bir LED,
    yerleşimden üretilen 2D harita).
  - Desteklenen istekler: protokol sürümü, cihaz sayısı/verisi, LED güncelleme,
    bölge LED güncelleme, tek LED güncelleme, özel mod, profil/eklenti listesi (boş).
  - Gelen renkler tamponlanır ve ayrı iş parçacığında 30 kare/sn hızında klavyeye
    yazılır; bağlantı koparsa yeniden bağlanır.
- `tests_openrgb_sdk.py` - 13 birim testi (paket çözme, model, renk eşleme,
  openrgb-python ile çözülebilirlik).

## Doğrulama
- `openrgb-python` istemcisiyle uçtan uca: istemci bağlandı, cihazı gördü
  (1 cihaz, mod `Direct`, bölge `Klavye`, 61 LED / 5x14 matris - gerçek WIN60 HE).
- Ham soket testi: protokol sürümü 4, cihaz sayısı 1, controller verisi 204 bayt,
  LED renkleri köprüye ulaştı.
- `tests_openrgb_sdk.py`: 13/13 geçti.

## Bilinen sınırlar
- OpenRGB'nin kendi SDK sunucusu 6742'yi kullandığı için köprü varsayılan 6743'te
  dinler (`--port` ile değiştirilebilir).
- Aula Hub kapalı olmalı; `tus_isigi.py` ile aynı anda çalıştırılmamalı
  (ikisi de klavyeyi yönetir).
- F75 gibi başka modellerde yerleşim profil tablosundan geldiği için otomatik uyar.

## Ek işler (aynı oturumda)
- **F75 HE dongle profili eklendi** (`hfd_cihazlar.py`): Aula Hub tablosundan
  doğrulandı - `C549:FEFE`, usagePage 0xFF60, usage 97. Toplam profil: 37.
- **`baslat.bat` menüsü**: 1) Klavye ışık kontrolü 2) OpenRGB köprüsü.
- **Disko modları (`tus_isigi.py`)**: `disko1` (her aktif tuş farklı renk,
  sürekli renk değişimi) ve `disko2` (klavye tamamen beyaz; basılan tuşlar
  disko gibi 5 sn boyunca, sonra beyaza döner) olarak adlandırıldı; eski
  `disko`/`disko_beyaz` id'leri `ayar_temizle` içinde yeni isimlere çevriliyor.
  Detay: `DISKO_MODLARI_RAPORU.md`, `tests_disko.py`.

