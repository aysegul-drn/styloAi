# Faz 5: Sanal Giydirme (VTON)
Ön koşul: Faz 2 + 3 (Faz 4 önerilir). En pahalı faz: önce kota ve maliyet, sonra özellik.

## Backend
- [ ] **F5-1** `TryOnProvider` arayüzü + MVP'de **yönetilen API** adaptörü + `FakeProvider` (testler için sabit görsel döner). Ticari lisans uygun olduğundan emin ol.
- [ ] **F5-2** `tryon_jobs`: `id, user_id, product_hash, photo_id, status, stage, result_key, error_code, cost_units, created_at`. Durumlar: queued → parsing_garment → fitting → done/failed.
- [ ] **F5-3** `POST /try-on` (Idempotency-Key başlığı; aynı `(foto, ürün)` için hazır sonuç varsa tekrar üretme) → `task_id`. `GET /try-on/{id}` + SSE `/try-on/{id}/events` (WebSocket gereksiz).
- [ ] **F5-4** Ürün görseli ön işleme: arka plan temizleme/kırpma; üst/alt/elbise kategorisi seçimi; desteklenmeyen kategori için net hata.
- [ ] **F5-5** Kota: kullanıcı başı günlük N giydirme; eşzamanlı 1 iş; iş zaman aşımı 90 sn, 1 otomatik yeniden deneme, başarısızsa **kota iade**.
- [ ] **F5-6** Çıktı: private depolama, 30 gün TTL, presigned URL. Çıktıya görünmez/görünür "AI ile üretildi" işareti.
- [ ] **F5-7** Dürüstlük: sonuç "tahmini görünüm"dür; beden uyumunu belirleyen Faz 4 raporudur. Metinde belirt.

## Android
- [ ] **F5-8** Yükleme deneyimi: aşama animasyonlu skeleton + moda ipuçları; uygulama arka plana atılırsa bildirim ile haber ver; iptal butonu.
- [ ] **F5-9** **Sihirli Kabin** Önce/Sonra kaydırıcı, kaydet/paylaş, "Sonuç hatalı/uygunsuz" bildirme butonu (Play AI içerik politikası).

## Bitti kriterleri
FakeProvider ile uçtan uca test yeşil; kota/iade/idempotency testleri geçiyor; gerçek sağlayıcıyla en az 10 elle deneme yapılmış ve `PROGRESS.md`'ye kalite notu yazılmış.
