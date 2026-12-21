# PROGRESS (agent günceller, kısa tut)

## Durum
- Aktif faz: 7 (Faz 0–6 tamamlandı)
- Son tamamlanan task: F6-1..F6-8 (`docs/openapi.yaml` `/api/v1/try-on` + `/cancel` + SSE `/events` sözleşmesi, `TryOnProvider` + ticari lisanslı `FalFashnManagedTryOnProvider` + `FakeTryOnProvider`, `tryon_jobs` modeli + `0006_faz6_tryon_jobs` migrasyonu, atomik durum makinesi, SSRF/magic-byte/EXIF/1024px `garment_preprocessor.py`, ayrılmış `vton` ARQ kuyruğu + 90 sn sert zaman aşımı + 1 üstel geri çekilmeli retry + Redis Pub/Sub SSE yayını ve `test_tryon_pipeline_faz6.py`)

## Kararlar (değişmez)
- Ortak hata zarfı: `{"error": {"code": "STR", "message": "tr", "request_id": "..."}}` + `X-Request-ID` başlığı.
- Android derleme tabanı: Gradle 8.9, AGP 8.7.2, Kotlin 2.0.21, KSP + Hilt 2.52, `minSdk 26` / `compileSdk 35`.
- Kimlik güvenliği: Şifreler Argon2id, telefon Fernet (`phone_enc`) + HMAC-SHA256 (`phone_hash`), denetim logları yalnızca HMAC `actor_hash`/`ip_hash` tutar (sıfır PII).

## Varsayımlar
- Yerel nesne depolamada MinIO (`styloai-private` private bucket) R2/S3 muadili olarak kullanıldı.
- SMS/e-posta bildirimleri geliştirme/test ortamında maskeli konsol adaptörüyle (`SMS_PROVIDER=console`) çalışır; prod için `netgsm` ve `iletimerkezi` adaptörleri eklendi.
- Ayarlar'daki "Verilerimi Sil" aksiyonu için `DELETE /api/v1/users/me/data` ve rıza yönetimi için `GET|PATCH /api/v1/users/me/consents` uçları `docs/openapi.yaml` sözleşmesine eklendi.
- Ölçü profili kanonik olarak santimetre/kilogram (`*_cm`, `weight_kg`) saklar ve kullanıcının birim tercihini (`units`: `cm` | `in`) korur; yerel/test ortamında `STORAGE_BACKEND=memory` Fernet-SSE adaptörü, Docker/prod ortamında `STORAGE_BACKEND=s3` (`ServerSideEncryption=AES256`) kullanılır ve MediaPipe C++ paketi kurulu olmayan Python 3.12 ortamlarında deterministik CPU NumPy silüet/YCbCr güvenlik analizcisi devreye girer.
- Ürün çözümlemede `/api/v1/products/parse-link`, `/api/v1/products/parse-screenshot` ve `PATCH /api/v1/products/{product_id}` sözleşmesi `docs/openapi.yaml`'a eklendi; `AI_API_KEY` tanımlı değilken çevrimdışı `HeuristicProductAIExtractor` çalışır (düşük güvenle kullanıcı onayına düşer) ve ekran görüntüsü önbelleği 64-bit algısal `dHash` (`phash_<hex>`) kullanır.
- Faz 5 rapor önbellek anahtarı `(user_id, profile_version, product_hash)` olarak kuruldu; `profile_version` kullanıcının `BodyProfile` ölçülerinden deterministik SHA-256 hash ile üretilir ve `region_fit_json` içinde beden değiştirme önizlemesi için tüm aday bedenlerin bölgesel sonuçları (`by_size`, `size_scores`) saklanır.
- Android `FitReportScreen` alt barındaki "Üzerimde Gör (Sanal Kabin)" aksiyonu şimdilik `virtual_try_on/{productId}` yer tutucu rotasına yönlendirir (Faz 8'de gerçek Sanal Kabin ekranına bağlanacaktır).
- VTON lisans doğrulaması (F6-1): `IDM-VTON` ağırlıkları `CC BY-NC-SA 4.0` (ticari kullanım dışı) lisanslı olduğundan üretimde kesinlikle kullanılmaz; yönetilen adaptör (`FalFashnManagedTryOnProvider`) ticari kullanıma açık özel model olan `fal-ai/fashn/tryon/v1.5` Queue REST API'sini kullanır ve kullanıcı fotoğrafı için public URL üretmek yerine HTTPS üzerinden geçici base64 data URI gönderir (`TRYON_PROVIDER=fake` yerel/test varsayılanıdır).
- Asenkron VTON iş kuyruğu (F6-5) Docker/prod ortamında Redis tabanlı ARQ ayrılmış `vton` kuyruğu (`app.workers.vton_worker.WorkerSettings`) ve Redis Pub/Sub (`tryon:job:{id}:events`) üzerinde, yerel/test ortamında ise aynı `execute_tryon_job` hattını çalıştıran `InProcessTryOnJobDispatcher` + `InMemoryTryOnEventBus` üzerinde çalışır.

## Açık sorunlar
- Backend `backend/.venv` üzerinde `ruff check .`, `alembic heads` (`0006_faz6_tryon_jobs`) ve `pytest -q` (86/86) doğrulandı; yerel makinede Docker Desktop ve JDK 17 / Android SDK (`JAVA_HOME`) kurulu olmadığından `alembic upgrade head` ve `./gradlew assembleDebug testDebugUnitTest` kurulum sonrası veya GitHub Actions CI üzerinde çalıştırılmalıdır.
