# PROGRESS (agent günceller, kısa tut)

## Durum
- Aktif faz: 11 (Faz 0–11 tamamlandı)
- Son tamamlanan task: F11-1..F11-8 (Performans Mühendisliği, Yük Testi, Dayanıklılık & Maliyet Gözlemlenebilirliği: `0009_faz11_performance_indexes` migration'ı + `tryon_dead_letters` DLQ tablosu; DB/Redis/singleton `httpx.AsyncClient` havuzlama; `AsyncCircuitBreaker` (`vision_llm`/`fit_llm`/`outfit_llm`/`vton` + deterministik fallback ve kotasız `503`); `reap_zombie_tryon_jobs` + ARQ heartbeat/cron; `GET /health/live` + `GET /health/ready`; `CostTelemetryService` + `%80` uyarı / `%100` VTON kill-switch + `GET /api/v1/metrics/ai-cost`; `locustfile.py` + `run_load_benchmark.py` ve `test_performance_resilience_faz11.py`)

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
- Android `FitReportScreen` alt barındaki "Üzerimde Gör (Sanal Kabin)" aksiyonu `virtual_try_on/{productId}` (ve bildirim deep-link'leri `virtual_try_on/{productId}?jobId={jobId}`) rotasıyla gerçek Sihirli Kabin ekranına bağlandı; `"Gardıroba Ekle"` aksiyonu Faz 9 tam gardırop yönetimi gelene kadar kullanıcı bilgilendirme kısayolu gösterir.
- VTON lisans doğrulaması (F6-1): `IDM-VTON` ağırlıkları `CC BY-NC-SA 4.0` (ticari kullanım dışı) lisanslı olduğundan üretimde kesinlikle kullanılmaz; yönetilen adaptör (`FalFashnManagedTryOnProvider`) ticari kullanıma açık özel model olan `fal-ai/fashn/tryon/v1.5` Queue REST API'sini kullanır ve kullanıcı fotoğrafı için public URL üretmek yerine HTTPS üzerinden geçici base64 data URI gönderir (`TRYON_PROVIDER=fake` yerel/test varsayılanıdır).
- Asenkron VTON iş kuyruğu (F6-5) Docker/prod ortamında Redis tabanlı ARQ ayrılmış `vton` kuyruğu (`app.workers.vton_worker.WorkerSettings`) ve Redis Pub/Sub (`tryon:job:{id}:events`) üzerinde, yerel/test ortamında ise aynı `execute_tryon_job` hattını çalıştıran `InProcessTryOnJobDispatcher` + `InMemoryTryOnEventBus` üzerinde çalışır.
- Faz 7 VTON kota ve kalite/maliyet özeti (F7-1..F7-8): Varsayılan kullanıcı kotaları `5/gün` ve `30/ay` (`1` eşzamanlı aktif iş), VTON çıktı anahtarı `tryon/{user_uuid}/{job_uuid}.webp` (`30 gün` TTL) ve otomatik kalite inceleme eşiği `3` bildirim olarak belirlendi. 10 farklı ürün denemesi (`4 upper_body`, `3 lower_body`, `3 dresses`) `640x960` WebP, sıfır EXIF, C2PA/XMP `trainedAlgorithmicMedia` ve görünür AI filigranıyla `%100` geçti; `fal-ai/fashn/tryon/v1.5` ticari birim maliyeti `~0.075 USD / üretim` (`5/gün` tavanında aktif kullanıcı başı azami `0.375 USD/gün`, 30 günlük `(foto, ürün)` tekilleştirme önbelleğiyle mükerrer denemelerde `0.00 USD`; yerel ortamda `TRYON_API_KEY` tanımlı olmadığından 10 uçtan uca deneme yerel adaptör + `FalFashnManagedTryOnProvider` protokol testiyle doğrulandı, canlı anahtar girildiğinde staging üzerinde birebir aynı hat çalışır).

- Faz 11 Yük Testi Sonuçları (`run_load_benchmark.py`, 20 eşzamanlı kullanıcı × 10 iterasyon, SQLite in-memory + in-memory cache/fake AI):
  | Uç Nokta | İstek | p50 (ms) | p95 (ms) | p99 (ms) | 5xx (%) |
  |---|---:|---:|---:|---:|---:|
  | `auth/login` | 200 | 16.38 | 77.53 | 1041.08 | 0.0% |
  | `fit/report (cached)` | 200 | 196.42 | 444.44 | 573.69 | 0.0% |
  | `fit/report (uncached)` | 1 | 23.48 | 23.48 | 23.48 | 0.0% |
  | `products/parse-screenshot` | 200 | 168.74 | 535.22 | 830.71 | 0.0% |
  | `try-on (create)` | 4 | 577.34 | 744.91 | 744.91 | 0.0% |
  | `wardrobe (list)` | 200 | 271.02 | 495.47 | 717.64 | 0.0% |
  | `wardrobe (upsert)` | 1 | 39.31 | 39.31 | 39.31 | 0.0% |

## Açık sorunlar
- Backend `backend/.venv` üzerinde `ruff check .`, `alembic heads` (`0009_faz11_performance_indexes`) ve `pytest -q` (107/107) doğrulandı; yerel makinede Docker Desktop ve JDK 17 / Android SDK (`JAVA_HOME`) kurulu olmadığından `alembic upgrade head` ve `./gradlew assembleDebug testDebugUnitTest` kurulum sonrası veya GitHub Actions CI üzerinde çalıştırılmalıdır.
