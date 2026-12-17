# F75 "Klavye Bulunamadı" Şikayeti - Çözüm Raporu

## Şikayet
Aula F75 (düz/mekanik F75) kullanıcısı: klavye kabloyla bağlı, Aula Hub kapalı
ama uygulama "Klavye bulunamadı" diyor.

## Kök neden (bulundu ve düzeltildi)
`bytech_cihazlar.py` içindeki F75 profili yanlış VID ile tanımlanmıştı:

| Alan | Hatalı değer | Doğru değer (Aula Hub'dan) |
|------|-------------|---------------------------|
| VID (kablolu) | 0x2582 | **0x258A** |

Aula Hub kurulumunun `app.asar` arşivindeki cihaz tablosunda düz F75 kaydı:
- **F75 kablolu**: `vId: 9610 (0x258A)`, `pId: 268 (0x010C)`,
  `usagePage: 0xFF00`, `usage: 1`
- **F75 2.4G alıcı**: `vId: 13652 (0x3554)`, `pId: 64009 (0xFA09)`,
  `usagePage: 0xFF02`, `usage: 2`
- Model UUID: `3298534883533` (F75/F87 ayrımı UUID ile yapılır)

Yanlış VID yüzünden F75 hiçbir zaman eşleşmiyordu.

## Yapılan düzeltmeler (`bytech_cihazlar.py`)
1. F75 kablolu profil VID: `0x2582 -> 0x258A`
2. Yeni profil: **Aula F75 (2.4G Alıcı)** `3554:FA09`, usagePage 0xFF02 usage 2
3. `BYTECH_PROFILLER` iki profili içeriyor

## Teşhis iyileştirmesi (önceki turdan)
- `aula_hid.py`: `hid_cihazlarini_listele()` - bağlı HID arayüzlerinin VID/PID/
  usagePage/usage/ürün listesi.
- `tus_isigi.py`: "Klavye bulunamadı" durumunda liste `hata_gunlugu.txt`'ye
  yazılır; tanıdık Aula VID'i olan ama desteklenmeyen cihazlar
  "<= AULA CİHAZI (desteklenmiyor)" ile işaretlenir.
- `README.md`: sorun giderme notu eklendi.

## Doğrulama
- 36 profil yükleniyor; F75 kablolu (258A:010C) ve F75 alıcı (3554:FA09) listede.
- Bu makinede gerçek cihaz testi: WIN 60 HE hâlâ sorunsuz tanınıyor
  `[('Aula WIN60 HE', 64, 64)]` (regresyon yok).
- `py_compile` temiz.

## Notlar
- F75 HE (Hall Effect) için kimlikler de Aula Hub'dan doğrulandı ve zaten
  eşleşiyordu: kablolu `38A6:2729` / `38A6:2742` (usagePage 0xFF68 usage 97),
  dongle `C549:FEFE` (usagePage 0xFF60) - dongle profili ileride eklenebilir.
- Kullanıcı gerçek F75 ile test edip `hata_gunlugu.txt` gönderirse sonuç
  doğrulanabilir.

## Saha bulgusu (2. tur): VID düzeltmesi sonrası hâlâ tanınmıyordu
Bir kullanıcının `hata_gunlugu.txt` dosyasında F75 kablolu (`258A:010C`)
arayüzleri görünüyordu, `usagePage=0xFF00 usage=1` vardı; yani profil
VID/PID ve usage olarak eşleşiyordu. Buna rağmen "Klavye bulunamadı" dedi.

**Kök neden:** `cihazlari_bul()` her profilde
`caps.OutputReportByteLength > 0` şartı arıyordu. ByteTech (düz F75/F87)
protokolü **Feature Report** ile çalışır (`HidD_SetFeature`); bu cihazın
vendor koleksiyonunda OutputReportByteLength **0** olabildiği için arayüz
eleniyordu. Teşhis dosyasındaki "desteklenmiyor" etiketi de yalnızca VID'ye
baktığı için yanıltıcıydı (profil eşleşse bile basılıyordu).

**Düzeltme:**
- `aula_hid.py`: `_rapor_yonu_uygun(profil, out_len, feature_len)` eklendi;
  `bytech` profilleri için FeatureReportByteLength > 0 yeterli, diğer
  ailelerde yine OutputReportByteLength > 0 şartı korunuyor.
- `hid_cihazlarini_listele()` artık `out_len` ve `feature_len` da döndürüyor.
- `tus_isigi.py` teşhis dosyası: rapor uzunlukları yazılıyor; profil
  eşleşen arayüzler "<== profil: ... (eşleşiyor)", Aula VID'li ama
  eşleşmeyenler "<== AULA CİHAZI (bu arayüz için profil yok)" şeklinde.
- `tests_profiller.py`: 4 yeni test (Feature Report eşleşmesi, RLW şartı,
  F75 profili). Toplam 41 test geçiyor.
- EXE yeniden derlendi, RAR güncellendi ve GitHub Release **v3.1** yayınlandı.

## Saha bulgusu (3. tur): "Hata: ışık modu ayarlanamadı"
F75 artık bulunuyor ve bağlanıyordu; ancak `ozel_mod_ac()` başarısız olup
"ışık modu ayarlanamadı" hatası veriyordu. Aula Hub'ın ByteTech sınıfı
incelendi:
- Feature Report tamponu **her zaman 519 bayt** (cihazın bildirdiği süre değil).
- Doğru `usagePage >= 0xFF00` koleksiyonunun **reportId**'si kullanılır;
  bu değer HID tanımlayıcısından alınır, genelde 0'dır ama garanti değildir.

**Düzeltme (`bytech_hid.py`):**
- `_feature_boy = 519` sabit (eski `_feature_boyu_bul` çağrısı kaldırıldı).
- `baglan()`: tüm aday arayüzleri ve `reportId` 0..8 değerlerini dener;
  config tablosuna (`132,0,0,1,0,128`) geçerli yanıt (çift 255,255 bulunan)
  veren arayüz+reportId çiftini kalıcı seçer. Hiçbiri yanıt vermezse eski
  davranışa düşer.
- `tus_isigi.py`: başlatma hatası artık `hata_gunlugu.txt`'ye model,
  protokol, rapor_id ve feature_boy bilgisiyle eklenir; sürüm etiketi
  **v3.1**, başlık "19 efekt" olarak güncellendi.
- Test: 42/42 geçti; WIN60 HE regresyonu çalışıyor (config okuma).
