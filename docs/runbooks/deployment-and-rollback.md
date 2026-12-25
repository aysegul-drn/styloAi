# Dağıtım, Üretim Altyapısı ve Geri Alma (Rollback) Runbook — F14-1

## 1. Ortam Mimarisi (`staging` & `production`)
- **API Ağ Geçidi:** `infra/nginx/styloai.conf` — TLS 1.3 zorunlu (`ssl_protocols TLSv1.3`), HSTS (`max-age=63072000; includeSubDomains; preload`), HTTP→HTTPS 301 yönlendirme, `15m` yükleme sınırı.
- **Veritabanı:** Yönetilen PostgreSQL 16 (günlük otomatik snapshot + en az 7 günlük PITR etkin, yalnızca private VPC/TLS erişimi).
- **Önbellek / Kuyruk:** Şifreli Redis 7 (TLS `rediss://`, auth aktif, `vton` ayrılmış ARQ kuyruğu).
- **Nesne Depolama:** Private Cloudflare R2 / S3 bucket (`styloai-private`), public erişim kapalı, SSE-AES256 aktif. Yaşam döngüsü kuralları: `infra/r2/lifecycle-rules.json`:
  - `tryon/`: 30 gün sonra otomatik silme
  - `screenshots/`: 7 gün sonra otomatik silme
  - `tmp/`: 1 gün sonra otomatik silme
  - Tamamlanmamış multipart yüklemeler: 1 gün sonra iptal
- **Uygulama Yığını:** `backend/docker-compose.prod.yml` (`read_only: true`, `no-new-privileges`, `tmpfs`, 2 API replika + `vton-worker`).

## 2. Geriye Dönük Uyumlu (Backward-Compatible) Migrasyon Kuralı
- Her Alembic revizyonu expand → deploy → contract desenine uymalıdır: yeni kolonlar önce nullable/default eklenir, eski kolon bir sonraki sürümde kaldırılır.
- `.github/workflows/deploy.yml` yeni imajı yayına almadan önce `alembic upgrade head` çalıştırır.

## 3. Hızlı Geri Alma (Rollback) Prosedürü
1. Önceki kararlı imaj etiketine `deploy.yml` üzerinden `workflow_dispatch` ile `skip_migrations=true` seçerek dönün.
2. Sunucu üzerinde manuel acil rollback gerekirse:
   ```bash
   cd /opt/styloai/backend
   PREV=$(cat .previous_image)
   APP_ENV=production ENV_FILE=.env.production BACKEND_IMAGE="$PREV" \
     docker compose -f docker-compose.prod.yml up -d --remove-orphans
   ```
3. Doğrulama:
   ```bash
   curl -fsS https://api.styloai.app/health
   curl -fsS https://api.styloai.app/health/ready
   ```
4. Yalnızca şema kaynaklı kritik hata varsa PostgreSQL PITR veya son snapshot ile kurtarma uygulayın; veri kaybını önlemek için kör `alembic downgrade` çalıştırmayın.

## 4. Gerekli GitHub Environment Secrets
- `DEPLOY_HOST`, `DEPLOY_USER`, `DEPLOY_SSH_KEY`, `PUBLIC_API_BASE_URL`
- Android Release (`.github/workflows/android-release.yml`): `ANDROID_UPLOAD_KEYSTORE_BASE64`, `ANDROID_UPLOAD_KEYSTORE_PASSWORD`, `ANDROID_UPLOAD_KEY_ALIAS`, `ANDROID_UPLOAD_KEY_PASSWORD`, `PROD_API_BASE_URL`, `PROD_SSL_PIN_HOST`, `PROD_SSL_PIN_ACTIVE`, `PROD_SSL_PIN_BACKUP`, `PROD_SSL_PIN_EXPIRATION_ISO`, `ANDROID_SENTRY_DSN`, `GOOGLE_PLAY_SERVICE_ACCOUNT_JSON`.
