# Faz 7: VTON Kota, Maliyet Kontrolü, Filigran ve İçerik Güvenliği
Ön koşul: Faz 6.
Hedef: Sistemin en maliyetli parçası olan sanal giydirmeyi bütçe aşımına, yarış koşullarına (race conditions) ve politika ihlallerine karşı sertleştirmek.

## İlke
Önce kota ve maliyet muhasebesi, sonra üretim. Başarısız hiçbir iş kullanıcının hakkını yakmaz; aynı `(fotoğraf, ürün)` çifti ikinci kez GPU maliyeti doğurmaz.

## Backend
- [x] **F7-1** Atomik kota ve eşzamanlılık servisi (`backend/app/services/tryon_quota.py`):
  - Kullanıcı başına günlük `N` (yapılandırılabilir, örn. `5/gün`) ve aylık `M` giydirme limiti,
  - Kullanıcı başına aynı anda yalnızca **1 aktif VTON işi** (`TRYON_ALREADY_IN_PROGRESS` `409`),
  - Yarış koşullarını önlemek için Redis Lua scripti (veya DB satır kilidi) ile atomik `reserve → commit | refund` akışı.
- [x] **F7-2** Tekilleştirme önbelleği ve Idempotency:
  - Aynı `Idempotency-Key` ile gelen mükerrer isteklerde yeni iş açmadan mevcut `job_id` döndür,
  - Aynı `(body_photo_hash, product_hash, garment_category)` için son 30 gün içinde `done` durumunda geçerli çıktı varsa **kota düşmeden** mevcut sonucu anında hazır döndür (`cached: true`).
- [x] **F7-3** Otomatik kota iadesi (Refund garantisi): ön işleme hatası, sağlayıcı zaman aşımı, güvenlik filtresi reddi veya kuyrukta iptal (`queued` aşamasında) gerçekleştiğinde rezerve edilen kotayı atomik iade et ve `cost_ledger` denetim kaydına yaz.
- [x] **F7-4** Çıktı son işleme ve AI işaretleme (`postprocessor.py`):
  - Sağlayıcıdan dönen görselin tüm EXIF/meta verilerini temizle, WebP formatına dönüştür,
  - Görselin sağ alt köşesine kontrast uyumlu, şık `"AI ile üretildi • Tahmini görünüm"` görünür etiketi ve C2PA/XMP `digitalSourceType=trainedAlgorithmicMedia` üst verisini ekle.
- [x] **F7-5** Özel depolama ve 30 gün yaşam döngüsü:
  - Çıktıyı yalnızca private bucket'ta `tryon/{user_uuid}/{job_uuid}.webp` anahtarıyla şifreli (SSE) sakla; public URL asla üretme, yalnızca `15 dk` ömürlü presigned GET URL ver,
  - `30 gün` TTL sonunda süresi dolan VTON çıktılarını temizleyen zamanlanmış görev ekle; kullanıcı boy fotoğrafını veya hesabını sildiğinde tüm türev VTON nesnelerini anında sil.
- [x] **F7-6** Çıktı güvenlik filtresi ve dürüstlük şeffaflığı: bozuk/NSFW üretim kontrolü; API yanıtına `"Bu görsel yapay zekâ ile üretilmiş tahmini bir duruştur; gerçek beden ve kalıp uyumu için Beden Raporu esas alınmalıdır."` Türkçe beyanını (`disclaimer_tr`) sabit alan olarak ekle.
- [x] **F7-7** Google Play Üretken AI içerik bildirme ucu (`docs/openapi.yaml` + `POST /api/v1/try-on/{job_id}/report`): `reason` (`inappropriate | distorted | wrong_garment | other`) ve kısa açıklama ile kullanıcı bildirimini PII'sız kaydet; tekrarlanan hatalı ürünleri kalite incelemesine işaretle.
- [x] **F7-8** Güvenlik, kota ve kalite doğrulaması (`backend/tests/test_tryon_quota_security_faz7.py`): eşzamanlı 5 paralel `POST /try-on` çağrısında yalnızca 1 işin kabul edilmesi, hata durumunda tam kota iadesi, `(foto, ürün)` önbellek isabeti, başka kullanıcının `job_id`'sine erişimde `404/403` (IDOR) testleri + gerçek sağlayıcıyla **en az 10 manuel kalite/maliyet denemesi** yapılıp özetinin `docs/PROGRESS.md`'ye işlenmesi.

## Bitti kriterleri
Kota aşımı, eşzamanlı istek kilidi, otomatik iade, önbellek tekilleştirmesi ve IDOR testleri `%100` yeşil; çıktılarda AI etiketi mevcut ve 10 gerçek deneme kalite/birim maliyet notu `docs/PROGRESS.md`'de kayıtlı.
