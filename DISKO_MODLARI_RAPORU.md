# Disko Modları - Rapor

## İstek
İki türlü disko modu:
1. Her tuş farklı renkte ve sürekli renk değiştirsin.
2. Klavye tamamen beyaz; basılan tuşlar disko gibi renk değiştirsin, 5 sn boyunca.

## Uygulama (`tus_isigi.py`)
- **`disko1` - "Disko 1"**: 132 tuşun her biri için `hue = (tuş * 0.37 + zaman * 0.30 * hız)`
  - komşu tuşlar hep farklı renk, renkler zamanla döner. Parlaklık ayarına uyar.
- **`disko2` - "Disko 2"**: zemin tamamen beyaz; basılan tuş 5 saniye
  boyunca hızlı hue döndürür (`zaman * 1.2 * hız`), sonra beyaza döner. Basılı tuşta
  süre sınırı yok; bırakınca 5 sn sayılır. `DISKO2_SURE = 5.0` sabiti.
- **Disko hızı ayarı**: `disko_hizi` (0.2-4.0, varsayılan 1.0) - arayüzde
  "Disko hızı" kaydırıcısı yalnızca disko1/disko2 efektleri seçiliyken görünür;
  ayarlar.json'a kaydedilir.
- Eski efekt adları ("disko", "disko_beyaz") `ayar_temizle` içinde
  `disko1`/`disko2` olarak çevriliyor (geriye dönük uyum).
- Efekt kaydının 5 sn yaşaması için döngüdeki ömür hesabı güncellendi.
- Arayüz: "EFEKT SEÇ" ızgarasına iki kart + "Nasıl çalışır?" bilgi metinleri.
- Ayar doğrulama listesine `disko1`, `disko2` eklendi.

## Testler (`tests_disko.py`, 17 test)
- Disko 1: tüm tuşlar yanar, komşular farklı, renkler zamana göre değişir,
  parlaklık ölçeklenir, hız ayarı rengi etkiler.
- Disko 2: boş klavye beyaz, basılan tuş diskoda, 5 sn sonra beyaza döner,
  disko rengi zamana göre değişir, hız ayarı rengi etkiler, kare_hesapla
  yönlendirmesi.
- Liste tutarlılığı: her efektin bilgi metni var, anahtarlar benzersiz.
- Ayar temizleme: eski adlar `disko`/`disko_beyaz` → `disko1`/`disko2`.

## Sonuç
Toplam 31 test geçti (disko + OpenRGB + profil). README güncellendi
(17 -> 19 efekt).
