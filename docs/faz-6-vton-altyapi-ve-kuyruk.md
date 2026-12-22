# Faz 6: Sanal Giydirme (VTON) Sağlayıcı Çekirdeği, Ön İşleme ve İş Kuyruğu
Ön koşul: Faz 2 + Faz 3 (Faz 4–5 önerilir).
Hedef: Ticari lisansı doğrulanmış VTON adaptör mimarisi, kıyafet görseli ön işleme hattı ve SSE destekli asenkron iş kuyruğu.

## İlke
Sanal giydirme uzun süren (`15–60 sn`) ve dış GPU servisine bağımlı bir işlemdir; API katmanını asla bloklamaz. Tüm sağlayıcı iletişimi tek bir `TryOnProvider` adaptörü arkasından yürür.

## Backend
- [x] **F6-1** Sağlayıcı soyutlaması (`backend/app/ai_engine/tryon/base.py`): `TryOnProvider` arayüzü (`submit_tryon`, `fetch_result`, `cancel_tryon`), MVP için **ticari kullanıma izin veren yönetilen VTON API** adaptörü (lisans doğrulama notunu `docs/PROGRESS.md`'ye işle; CC BY-NC-SA ağırlıkları doğrudan ticari kullanma) ve deterministik testler için `FakeTryOnProvider`.
- [x] **F6-2** `tryon_jobs` veri modeli ve Alembic migration'ı: `id (UUID), user_id, body_photo_id, product_hash, garment_category (upper_body | lower_body | dresses), idempotency_key, status, stage, provider_name, provider_job_id, result_object_key, error_code, cost_units, duration_ms, created_at, updated_at, completed_at`.
- [x] **F6-3** Durum makinesi: `queued → preprocessing → parsing_garment → fitting → postprocessing → done | failed | cancelled`. Geçersiz durum geçişlerini (örn. `done → failed`) engelleyen atomik DB güncelleme yardımcısı.
- [x] **F6-4** Kıyafet görseli ön işleme (`garment_preprocessor.py`):
  - Ürün görselini SSRF korumalı indirici veya özel bucket üzerinden al, magic-byte doğrula, EXIF temizle,
  - Kategori eşlemesi yap; ayakkabı, çanta, takı, kozmetik gibi desteklenmeyen kategorilerde işi kuyruğa sokmadan `UNSUPPORTED_GARMENT_CATEGORY` (`422`) döndür,
  - Görseli merkeze hizalayıp `max 1024px` çözünürlüğe optimize et ve arka plan parazitini temizle.
- [x] **F6-5** Asenkron worker hattı (Celery + Redis veya ARQ): ayrılmış `vton` kuyruğu, iş başına `90 sn` sert zaman aşımı (hard timeout), sağlayıcı `5xx`/ağ zaman aşımında üstel geri çekilmeli **1 otomatik yeniden deneme**, her aşama değişiminde Redis Pub/Sub olay yayını.
- [x] **F6-6** Sözleşme ve uç noktalar (`docs/openapi.yaml` + FastAPI):
  - `POST /api/v1/try-on` (`Idempotency-Key` başlığı zorunlu; `acik_riza_foto` ve `yurtdisi_aktarim_ai` rızaları aktif değilse `403 CONSENT_REQUIRED`) → `202 Accepted` + `job_id`,
  - `GET /api/v1/try-on/{job_id}` → anlık durum ve tamamlandıysa kısa ömürlü presigned sonuç bilgisi,
  - `POST /api/v1/try-on/{job_id}/cancel` → kuyrukta veya çalışmakta olan işi iptal et.
- [x] **F6-7** Gerçek zamanlı ilerleme akışı: `GET /api/v1/try-on/{job_id}/events` Server-Sent Events (SSE) ucu (`stage_changed`, `completed`, `failed` olayları; kalp atışı `ping` ile bağlantı koruma; WebSocket kullanılmaz).
- [x] **F6-8** Entegrasyon testleri (`backend/tests/test_tryon_pipeline_faz6.py`): `FakeTryOnProvider` ile uçtan uca durum geçişleri, SSE olay akışı, rıza eksikliğinde `403`, desteklenmeyen kategoride `422`, iptal ve `90 sn` zaman aşımı senaryoları.

## Bitti kriterleri
`FakeTryOnProvider` ile `POST /try-on` → worker ön işleme/giydirme → SSE `completed` akışı uçtan uca yeşil; rızasız veya desteklenmeyen kategorili istekler GPU kuyruğuna girmeden reddediliyor.
