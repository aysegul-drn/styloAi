# PROGRESS (agent günceller, kısa tut)

## Durum
- Aktif faz: 4 (Faz 0, Faz 1, Faz 2 ve Faz 3 tamamlandı; yol haritası Faz 4–7 → Faz 4–14 olarak detaylandırılıp genişletildi)
- Son tamamlanan task: F3-1..F3-8 (`products` tablosu + `0004_faz3_products` migrasyonu, F3-1 Pydantic şeması, SSRF korumalı `POST /api/v1/products/parse-link` (HTTPS/allowlist/DNS-pinning/redirect-hop/boyut-süre limiti + JSON-LD/OG/LLM fallback), `POST /api/v1/products/parse-screenshot` (1024px WebP + dHash + tek çağrı Vision + 1 retry), Redis 24 saat + DB kalıcı önbellek, sürümlü `ai_engine/prompts/*.md`, günlük kota/rate-limit, `GET|PATCH /api/v1/products/{product_id}`; Android `ACTION_SEND` Share Intent yakalama + giriş yoksa login sonrası devam + düzenlenebilir ürün onay ekranı ve ViewModel/UseCase testleri)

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
- Yol haritası genişletmesinde Faz 0–3 korundu; eski Faz 4–7 kapsamı mimari sınırlar bozulmadan tek oturumluk odaklanmış alt fazlara bölünerek Faz 4–14 (`faz-4-beden-kural-motoru.md` .. `faz-14-test-ve-play-yayin.md`) olarak yapılandırıldı.

## Açık sorunlar
- Backend `backend/.venv` üzerinde `ruff check .`, `alembic heads` (`0004_faz3_products`) ve `pytest -v` (20/20) doğrulandı; yerel makinede Docker Desktop ve JDK 17 / Android SDK (`JAVA_HOME`) kurulu olmadığından `alembic upgrade head` ve `./gradlew assembleDebug testDebugUnitTest` kurulum sonrası veya GitHub Actions CI üzerinde çalıştırılmalıdır.
