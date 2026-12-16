# Disko Modları Raporu

## İstek
Aula RGB Control projesine iki türlü disko modu:
1. Her aktif tuş farklı renkte ve renkler sürekli değişsin (`disko1`).
2. Klavye tamamen beyaz; basılan tuşlar disko gibi full renk değiştirsin,
   5 sn boyunca (`disko2`).

## Yapılan değişiklikler

### `tus_isigi.py`
- Efekt id'leri `disko` → `disko1`, `disko_beyaz` → `disko2` olarak
  yeniden adlandırıldı (VARSAYILAN yorumu, `ayar_temizle` doğrulama listesi,
  `kare_hesapla` dispatch'ları, `_dongu` omur hesabı, EFEKTLER kartları,
  EFEKT_BILGI metinleri, arayüzde "Disko hızı" kaydırıcısının görünür
  kontrolü).
- Fonksiyon adları kod gerçeğiyle uyumlu hale getirildi:
  - `disko_karesi` → `disko1_karesi`
  - `disko_beyaz_karesi` → `disko2_karesi`
  - `DISKO_SURE` → `DISKO2_SURE`
- Geriye dönük uyum: `ayar_temizle` içinde eski değerler
  `"disko"` → `"disko1"`, `"disko_beyaz"` → `"disko2"` olarak çevriliyor.
- Modül docstring'i disko modlarını da listeliyor.

### Davranış (değişmedi, sadece adlandı)
- `disko1`: 132 tuş için her biri farklı hue, `hue = (tuş * 0.37 +
  zaman * 0.30 * hız)`; zamanla sürekli renk değişir, parlaklık ayarına uyar.
- `disko2`: zemin tamamen beyaz; basılan (0 < süre < 5 sn) tuşlar
  `zaman * 1.2 * hız` ile hızlı hue döndürür, 5 sn dolunca beyaza döner.
  `DISKO2_SURE = 5.0`.

### Dokümanlar
- `README.md`: Disko bölümü "Disko 1" / "Disko 2" olarak güncellendi.
- `DISKO_MODLARI_RAPORU.md`: yenisini aynen güncellendi.
- `OPENRGB_DESTEK_RAPORU.md`: disko notu eklendi.

## Testler (`tests_disko.py`, 18 test)
- Disko 1: tüm tuşlar yanar, komşular farklı, renkler zamana göre değişir,
  parlaklık ölçeklenir, hız ayarı rengi etkiler.
- Disko 2: boş klavye beyaz, basılan tuş diskoda, 5 sn sonra beyaza döner,
  renk zamana göre değişir, hız ayarı rengi etkiler, `kare_hesapla`
  yönlendirmesi.
- Liste tutarlılığı: her efektin bilgi metni var, anahtarlar benzersiz.
- Ayar temizleme: `disko` → `disko1`, `disko_beyaz` → `disko2`.

## Doğrulama
- `tests_disko.py`: 18/18 geçti.
- `tests_openrgb_sdk.py`: 13 test (1 skipped, OpenRGB yok), geçti.
- `tests_profiller.py`: 6/6 geçti.

## İlgili dosyalar
- `tus_isigi.py` (efekt enum, doğrulama, dispatch, `disko1_karesi`,
  `disko2_karesi`, `DISKO2_SURE`)
- `tests_disko.py`
- `README.md`, `DISKO_MODLARI_RAPORU.md`, `OPENRGB_DESTEK_RAPORU.md`
