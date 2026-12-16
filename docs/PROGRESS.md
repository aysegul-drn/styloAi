# PROGRESS (agent günceller, kısa tut)

## Durum
- Aktif faz: 2 (Faz 0 ve Faz 1 tamamlandı)
- Son tamamlanan task: F1-1..F1-11 (Argon2id + Fernet/HMAC `users`, sürümlü KVKK `consents`, refresh family reuse tespiti, OTP/SMS adaptörü, Redis rate-limit + hesap kilitleme + PII'sız denetim logu; Android auth/KVKK ekranları, `EncryptedSharedPreferences` + tek-uçuşlu `Authenticator`, çift pinli SSL pinning, Ayarlar rıza/veri/hesap silme)

## Kararlar (değişmez)
- Ortak hata zarfı: `{"error": {"code": "STR", "message": "tr", "request_id": "..."}}` + `X-Request-ID` başlığı.
- Android derleme tabanı: Gradle 8.9, AGP 8.7.2, Kotlin 2.0.21, KSP + Hilt 2.52, `minSdk 26` / `compileSdk 35`.
- Kimlik güvenliği: Şifreler Argon2id, telefon Fernet (`phone_enc`) + HMAC-SHA256 (`phone_hash`), denetim logları yalnızca HMAC `actor_hash`/`ip_hash` tutar (sıfır PII).

## Varsayımlar
- Yerel nesne depolamada MinIO (`styloai-private` private bucket) R2/S3 muadili olarak kullanıldı.
- SMS/e-posta bildirimleri geliştirme/test ortamında maskeli konsol adaptörüyle (`SMS_PROVIDER=console`) çalışır; prod için `netgsm` ve `iletimerkezi` adaptörleri eklendi.
- Ayarlar'daki "Verilerimi Sil" aksiyonu için `DELETE /api/v1/users/me/data` ve rıza yönetimi için `GET|PATCH /api/v1/users/me/consents` uçları `docs/openapi.yaml` sözleşmesine eklendi.

## Açık sorunlar
- Yerel makinede Docker Desktop ve JDK 17 / Android SDK kurulu olmadığından `openapi.yaml` şeması, `ruff`, `alembic heads` ve `pytest` (10/10 yeşil) yerelde doğrulandı; `docker compose up` ve `./gradlew assembleDebug testDebugUnitTest` kurulum sonrası veya GitHub Actions CI üzerinde çalıştırılmalıdır.
