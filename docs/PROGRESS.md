# PROGRESS (agent günceller, kısa tut)

## Durum
- Aktif faz: 1 (Faz 0 tamamlandı)
- Son tamamlanan task: F0-1..F0-7 (Monorepo, Docker/FastAPI `/health`, Alembic, OpenAPI iskeleti, Android Compose+Hilt+Tema, CI, ortak hata/`request_id`)

## Kararlar (değişmez)
- Ortak hata zarfı: `{"error": {"code": "STR", "message": "tr", "request_id": "..."}}` + `X-Request-ID` başlığı.
- Android derleme tabanı: Gradle 8.9, AGP 8.7.2, Kotlin 2.0.21, KSP + Hilt 2.52, `minSdk 26` / `compileSdk 35`.

## Varsayımlar
- Yerel nesne depolamada MinIO (`styloai-private` private bucket) R2/S3 muadili olarak kullanıldı.

## Açık sorunlar
- Yerel makinede Docker Desktop ve JDK 17 / Android SDK kurulu olmadığından `ruff`, `alembic heads` ve `pytest` (4/4 yeşil) yerelde doğrulandı; `docker compose up` ve `./gradlew assembleDebug` kurulum sonrası veya GitHub Actions CI üzerinde çalıştırılmalıdır.
