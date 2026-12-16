# Faz 0: Repo, Sözleşme ve Yerel Ortam (YENİ)
Hedef: Sonraki fazların ucuz ve hatasız ilerlemesi için zemin.

## Görevler
- [ ] **F0-1** Monorepo: `backend/`, `android/`, `docs/`, `.gitignore`, `.editorconfig`, `.env.example`.
- [ ] **F0-2** `backend/docker-compose.yml`: postgres, redis, minio (R2/S3 yerine yerel), api. `GET /health`.
- [ ] **F0-3** Alembic kurulumu + ilk boş migration. `ruff` + `pytest` + `pre-commit`.
- [ ] **F0-4** `docs/openapi.yaml` iskeleti: auth, users, products, tryon, wardrobe uçlarının sadece yolları + şemaları (gövde yok).
- [ ] **F0-5** Android: boş Compose projesi, Hilt, tema (renkler), `./gradlew assembleDebug` geçiyor.
- [ ] **F0-6** GitHub Actions: backend `ruff+pytest`, android `assembleDebug+unit test`.
- [ ] **F0-7** Ortak hata formatı + `request_id` middleware (backend), Retrofit hata eşleyici (android).

## Bitti kriterleri
`docker compose up` ile API açılıyor, `/health` 200; Android debug build alınıyor; CI yeşil.

## Antigravity notu
Emülatör/Gradle için Android Studio da kurulu olsun; Antigravity kodu yazar, build/emülatör CLI veya Android Studio ile. Aynı klasörü ikisinde de aç.
