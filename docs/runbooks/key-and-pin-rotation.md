# Anahtar, JWT `kid` ve Android Çift SSL Pin Rotasyon İşletim Rehberi (F13-4)

Sürüm: `v1.0` · Son Güncelleme: `2026-12-24` · Sorumlu Ekip: `Platform & Güvenlik`

Bu işletim rehberi (runbook), **StyloAI** üretim ortamında kesintisiz (zero-downtime) veya acil durum (anahtar sızıntısı) senaryolarında üç kritik kriptografik bileşenin nasıl döndürüleceğini tanımlar.

---

## 1. `users.phone_enc` Alanı İçin `MultiFernet` Anahtar Rotasyonu

Telefon numaraları veritabanında `cryptography.fernet.MultiFernet` (`AES-128-CBC + HMAC-SHA256`) ile şifreli (`users.phone_enc`) tutulur; arama/eşleştirme işlemleri ise ayrı `PII_HMAC_SECRET` anahtarıyla üretilen `phone_hash` üzerinden yürür.

### Adım 1 — Yeni Fernet Anahtarı Üretimi
Güvenli yönetici terminalinde yeni 32-byte URL-safe base64 Fernet anahtarı üretin (çıktıyı loglamayın, doğrudan gizli kasa yöneticisine yazın):
```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

### Adım 2 — İkili Anahtar (`Active + Legacy`) Konfigürasyonunun Yayına Alınması
Ortam değişkenlerinde yeni anahtarı birincil (`PHONE_ENCRYPTION_KEY`), mevcut anahtarı ise eski anahtar listesine (`PHONE_ENCRYPTION_LEGACY_KEYS`) tanımlayın:
```dotenv
PHONE_ENCRYPTION_KEY="<YENI_FERNET_ANAHTARI>"
PHONE_ENCRYPTION_LEGACY_KEYS="<ESKI_FERNET_ANAHTARI>"
```
- Uygulama yeniden başlatıldığında yeni kayıtlar `<YENI_FERNET_ANAHTARI>` ile şifrelenir; eski kayıtlar `<ESKI_FERNET_ANAHTARI>` ile kesintisiz çözülmeye devam eder.

### Adım 3 — Dry-Run ve Toplu Yeniden Şifreleme (`app.cli.rotate_keys`)
1. Önce veritabanını değiştirmeden tüm mevcut `phone_enc` kayıtlarının çözülebildiğini doğrulayın:
   ```bash
   python -m app.cli.rotate_keys --batch-size 200 --dry-run
   ```
2. Doğrulama başarılıysa kalıcı rotasyonu çalıştırın:
   ```bash
   python -m app.cli.rotate_keys --batch-size 200
   ```
   - Bu komut düz metin telefon numarasını hiçbir loga yazmadan `MultiFernet.rotate()` ile tüm `phone_enc` değerlerini `<YENI_FERNET_ANAHTARI>` altına taşır ve `audit_logs` tablosuna PII içermeyen `phone_encryption_keys_rotated` kaydı düşer.

### Adım 4 — Eski Anahtarın Emekliye Ayrılması
Rotasyon tamamlandıktan ve veritabanı yedeği alındıktan sonra `PHONE_ENCRYPTION_LEGACY_KEYS=""` olarak temizleyin.

---

## 2. JWT İmza Anahtarı (`kid`) Kesintisiz Geçişi

Backend erişim (`access`, 30 dk) ve yenileme (`refresh`, 30 gün) jetonları JOSE başlığında `{"kid": "<aktif_kid>"}` taşır (`app/core/security.py`).

### Planlı (Kesintisiz) Rotasyon
1. Yeni en az 32 byte entropili imza sırrı üretin (`k2`):
   ```bash
   python -c "import secrets; print(secrets.token_urlsafe(48))"
   ```
2. Ortam değişkenlerinde yeni anahtarı aktif yapıp eski anahtarı `JWT_PREVIOUS_KEYS` içine ekleyin:
   ```dotenv
   JWT_ACTIVE_KID="k2"
   JWT_SECRET_KEY="<YENI_K2_SIRRI>"
   JWT_PREVIOUS_KEYS="k1:<ESKI_K1_SIRRI>"
   ```
3. Dağıtım sonrası üretilen tüm yeni `access` ve `refresh` jetonları `kid=k2` ile imzalanır; mevcut kullanıcıların `kid=k1` jetonları `/api/v1/auth/refresh` çağrısında doğrulanıp otomatik olarak `kid=k2` jetonlarıyla değiştirilir.
4. `REFRESH_TOKEN_EXPIRE_DAYS` (30 gün) sonunda `JWT_PREVIOUS_KEYS=""` yapılarak `k1` tamamen devre dışı bırakılır.

### Acil Durum (Anahtar İfşası) Rotasyonu
Anahtar sızıntısı şüphesinde `JWT_PREVIOUS_KEYS` **boş bırakılır**, `JWT_ACTIVE_KID` ve `JWT_SECRET_KEY` derhal değiştirilir ve veritabanında aktif tüm `refresh_tokens` satırları iptal edilir (`UPDATE refresh_tokens SET revoked_at = NOW() WHERE revoked_at IS NULL;`).

---

## 3. Android Çift SSL Pin (`Active + Backup`) Yenileme Rehberi

Android istemcisi (`SslPinningConfig.kt` & `NetworkModule.kt`), `api.styloai.app` için **en az 2 farklı SPKI SHA-256 pini** (`SSL_PIN_ACTIVE` ve `SSL_PIN_BACKUP`) ile sertifika sabitlemesi (pinning) uygular ve `SSL_PIN_EXPIRATION_ISO` tarihinde güvenli platform CA moduna düşerek eski uygulama sürümlerinin kilitlenmesini önler.

### SPKI SHA-256 Pin Hesaplama
Yeni sunucu veya yedek CSR/anahtar çifti için SPKI özetini hesaplayın:
```bash
openssl x509 -in api_styloai_app.pem -pubkey -noout \
  | openssl pkey -pubin -outform der \
  | openssl dgst -sha256 -binary \
  | openssl enc -base64
```
Çıktıyı `sha256/<BASE64_OZET>` biçiminde kullanın.

### Planlı Sertifika Yenileme Takvimi (Sertifika Bitişinden En Az 60 Gün Önce)
1. Bir sonraki dönem için çevrimdışı tutulan yedek özel anahtardan (`Next Backup Key`) yeni `sha256/<YENI_YEDEK_PIN>` üretin.
2. `android/app/build.gradle.kts` (veya CI release secret'ları) içinde:
   - Mevcut `SSL_PIN_BACKUP` değerini `SSL_PIN_ACTIVE` konumuna yükseltin,
   - Yeni üretilen pini `SSL_PIN_BACKUP` olarak atayın,
   - `SSL_PIN_EXPIRATION_ISO` tarihini yeni sertifika bitiş tarihine güncelleyin.
3. `./gradlew assembleRelease testDebugUnitTest` çalıştırarak R8 küçültmeli (`isMinifyEnabled = true`) Google Play sürümünü yayınlayın.
4. Mağaza yayılımından (en az 14–30 gün) sonra sunucu TLS sertifikasını önceki yedek anahtarla yenileyin.
