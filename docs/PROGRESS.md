# PROGRESS (agent günceller, kısa tut)

## Durum
- Aktif faz: 3 (Faz 0, Faz 1 ve Faz 2 tamamlandı)
- Son tamamlanan task: F2-1..F2-9 (`body_profiles` + saf `shape.py` 5 vücut tipi sınıflandırması, ≤10MB magic-byte/EXIF-strip/1024px/CPU MediaPipe+NumPy kalite ve NSFW/18+ güvenlik hattı, SSE özel depolama `u/{user_uuid}/{random}.webp` + 15 dk presigned URL + 403 sahiplik doğrulaması + VTON türev/önbellek temizliği, 12 ay hareketsizlik saklama işi; Android 3 adımlı silüet rehberli `cm`/`inç` ölçü formu, CameraX duruş rehberi + izinsiz Photo Picker önizleme/bilgilendirme ve fotoğraf yönetimi)

## Kararlar (değişmez)
- Ortak hata zarfı: `{"error": {"code": "STR", "message": "tr", "request_id": "..."}}` + `X-Request-ID` başlığı.
- Android derleme tabanı: Gradle 8.9, AGP 8.7.2, Kotlin 2.0.21, KSP + Hilt 2.52, `minSdk 26` / `compileSdk 35`.
- Kimlik güvenliği: Şifreler Argon2id, telefon Fernet (`phone_enc`) + HMAC-SHA256 (`phone_hash`), denetim logları yalnızca HMAC `actor_hash`/`ip_hash` tutar (sıfır PII).

## Varsayımlar
- Yerel nesne depolamada MinIO (`styloai-private` private bucket) R2/S3 muadili olarak kullanıldı.
- SMS/e-posta bildirimleri geliştirme/test ortamında maskeli konsol adaptörüyle (`SMS_PROVIDER=console`) çalışır; prod için `netgsm` ve `iletimerkezi` adaptörleri eklendi.
- Ayarlar'daki "Verilerimi Sil" aksiyonu için `DELETE /api/v1/users/me/data` ve rıza yönetimi için `GET|PATCH /api/v1/users/me/consents` uçları `docs/openapi.yaml` sözleşmesine eklendi.
- Ölçü profili kanonik olarak santimetre/kilogram (`*_cm`, `weight_kg`) saklar ve kullanıcının birim tercihini (`units`: `cm` | `in`) korur; yerel/test ortamında `STORAGE_BACKEND=memory` Fernet-SSE adaptörü, Docker/prod ortamında `STORAGE_BACKEND=s3` (`ServerSideEncryption=AES256`) kullanılır ve MediaPipe C++ paketi kurulu olmayan Python 3.12 ortamlarında deterministik CPU NumPy silüet/YCbCr güvenlik analizcisi devreye girer.

## Açık sorunlar
- Yerel makinede Docker Desktop ve JDK 17 / Android SDK kurulu olmadığından `openapi.yaml` şeması, `ruff`, `alembic heads` (`0003_faz2_body_profile_and_photo`) ve `pytest` (16/16 yeşil) yerelde doğrulandı; `docker compose up` ve `./gradlew assembleDebug testDebugUnitTest` kurulum sonrası veya GitHub Actions CI üzerinde çalıştırılmalıdır.
