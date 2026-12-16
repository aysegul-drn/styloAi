# Faz 1: Kimlik Doğrulama ve Güvenlik Çekirdeği
Ön koşul: Faz 0. Hedef: güvenli kayıt/giriş + KVKK rızaları.

## Backend
- [x] **F1-1** `users`: `id UUID`, `first_name`, `last_name`, `email unique`, `phone_enc` (şifreli) + `phone_hash` (arama/unique için HMAC), `password_hash` (Argon2id), `birth_year`/`is_adult_confirmed`, `created_at`, `deleted_at`.
- [x] **F1-2** `consents`: `user_id`, `type` (kvkk_aydinlatma, acik_riza_foto, yurtdisi_aktarim_ai, pazarlama), `version`, `granted_at`, `revoked_at`. Rıza sürümlü ve geri alınabilir.
- [x] **F1-3** `refresh_tokens`: `jti`, `user_id`, `device_id`, `family_id`, `expires_at`, `revoked_at`. **Yeniden kullanım tespiti**: eski refresh token tekrar gelirse tüm family iptal.
- [x] **F1-4** Endpoints: `register`, `login`, `refresh`, `logout`, `logout-all`, `otp/send`, `otp/verify`, `password/forgot`, `password/reset`, `DELETE /users/me` (hesap + tüm veri silme).
- [x] **F1-5** OTP: 6 hane, 5 dk, hash'li saklama, 3 deneme limiti, SMS sağlayıcısı adaptörü (TR için Netgsm/İleti Merkezi tipi); geliştirmede konsola yaz.
- [x] **F1-6** Güvenlik: Redis rate limit (giriş 5/dk, OTP 3/10dk, IP+hesap), güçlü şifre politikası, güvenlik başlıkları, CORS whitelist, hesap kilitleme + e-posta bildirimi, e-posta/telefon enumeration'a karşı aynı yanıt.
- [x] **F1-7** Denetim logu: giriş/silme/rıza olayları (PII içermeden).

## Android
- [x] **F1-8** Kayıt, Giriş, OTP, Şifremi Unuttum, KVKK/Açık Rıza ekranları (rızalar ayrı ayrı checkbox, önceden işaretli DEĞİL).
- [x] **F1-9** `EncryptedSharedPreferences` + OkHttp `Authenticator` ile tek seferlik refresh (eşzamanlı 401'de kuyruk).
- [x] **F1-10** SSL pinning: **en az 2 pin (aktif + yedek)**, süre sonu planı. Debug'da kapalı.
- [x] **F1-11** Ayarlar: "Hesabımı Sil" (Play zorunluluğu), "Verilerimi Sil", rıza yönetimi.

## Bitti kriterleri
Kayıt→OTP→giriş→token yenileme→çıkış→hesap silme uçtan uca çalışır; rate limit ve refresh reuse testleri yeşil.
