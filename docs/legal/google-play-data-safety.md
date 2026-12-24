# Google Play Data Safety (Veri Güvenliği) Eşleştirme Belgesi (F13-8)

**Uygulama Kimliği:** `com.styloai.app` · **Sürüm:** `v1.0` · **Son Doğrulama:** `2026-12-24`  
**Web Hesap ve Veri Silme URL'si (Play Console):** `https://api.styloai.app/account-deletion`  
**Gizlilik Politikası URL'si (Play Console):** `https://api.styloai.app/legal/gizlilik_politikasi`

Bu belge, Google Play Console **Veri Güvenliği (Data Safety)** formundaki her beyanın StyloAI backend ve Android kaynak koduyla birebir uyumlu olduğunu kanıtlar.

---

## 1. Genel Güvenlik Beyanları (Play Console Üst Sorular)

| Play Console Sorusu | Beyan | Kod Gerçekliği ve Kanıt Referansı |
|---|---|---|
| Uygulamanızın topladığı tüm kullanıcı verileri aktarım sırasında şifreleniyor mu? | **Evet** | Tüm uçlar `HTTPS (TLS 1.2+)` zorunludur; Android istemcisinde `SslPinningConfig.kt` + `NetworkModule.kt` çift SPKI SHA-256 sertifika sabitlemesi uygular. |
| Kullanıcılara hesaplarını silmeleri için bir yol sunuyor musunuz? | **Evet (Uygulama İçi + Web)** | Uygulama içi: `SettingsScreen.kt` (`DELETE /api/v1/users/me`). Web: `app/api/compliance.py` (`GET /account-deletion` ve `POST /api/v1/account-deletion/confirm`, `scope="full_account"`). |
| Kullanıcılara hesaplarını silmeden verilerinin bir kısmını veya tamamını silme imkânı sunuyor musunuz? | **Evet (Uygulama İçi + Web)** | Uygulama içi: `SettingsScreen.kt` (`DELETE /api/v1/users/me/data`) ve `BodyPhotoScreen.kt` (`DELETE /api/v1/users/body-photo`). Web: `/account-deletion` (`scope="biometric_and_tryon_data"`). |

---

## 2. Veri Kalemi Bazında Birebir Eşleştirme Tablosu

| Google Play Veri Kategorisi | Veri Kalemi | Toplanıyor mu? | Üçüncü Tarafla Paylaşılıyor mu?* | Zorunlu / İsteğe Bağlı | İşlenme Amacı | Depolama Şifrelemesi | Silinebilirlik & Saklama | Kod Referansı |
|---|---|---|---|---|---|---|---|---|
| **Kişisel Bilgiler** | Ad ve Soyad | Evet | Hayır | Zorunlu | Hesap yönetimi, uygulama işlevselliği | PostgreSQL disk şifrelemesi + TLS | Hesap silme ile kalıcı silinir | `models/auth.py` (`User.first_name`, `last_name`), `api/auth.py` |
| **Kişisel Bilgiler** | E-posta Adresi | Evet | Hayır *(yalnızca işlemsel doğrulama e-postası)* | Zorunlu | Hesap yönetimi, kimlik doğrulama, güvenlik bildirimleri | TLS + denetim izlerinde yalnızca `HMAC-SHA256` | Hesap silme ile kalıcı silinir | `models/auth.py` (`User.email`), `services/notifications.py` |
| **Kişisel Bilgiler** | Telefon Numarası | Evet | Hayır *(yalnızca SMS OTP hizmet sağlayıcı iletimi)* | İsteğe Bağlı | OTP doğrulama ve dolandırıcılık önleme | `MultiFernet` (`phone_enc`) + `HMAC-SHA256` (`phone_hash`) | `Verilerimi Sil` veya `Hesabımı Sil` ile kalıcı silinir | `core/security.py` (`encrypt_phone`), `cli/rotate_keys.py` |
| **Kişisel Bilgiler** | Doğum Yılı / 18+ Onayı | Evet | Hayır | Doğum yılı İsteğe Bağlı / 18+ Beyanı Zorunlu | Yasal 18+ yaş uyumluluğu | PostgreSQL + TLS | `Verilerimi Sil` veya `Hesabımı Sil` ile silinir | `api/auth.py` (`UNDERAGE_NOT_ALLOWED`) |
| **Fotoğraflar ve Videolar** | Tam Boy Kullanıcı Fotoğrafı & VTON Çıktısı | Evet | Hayır *(Yalnızca açık rıza ile model eğitimi yapmayan alt işleyici AI API'sine geçici çıkarım)* | İsteğe Bağlı (`acik_riza_foto` + `yurtdisi_aktarim_ai`) | Duruş analizi ve Sanal Kabin (`VTON`) işlevselliği | EXIF temizliği + Private Bucket `SSE-AES256` + 15 dk Presigned URL + Android `FLAG_SECURE` | Tek tıkla silme; VTON çıktısı **30 gün TTL**; **12 ay hareketsizlikte** otomatik imha | `api/users.py`, `services/storage.py`, `services/retention.py`, `BodyPhotoScreen.kt` |
| **Fotoğraflar ve Videolar** | Ürün Ekran Görüntüsü | Evet | Hayır *(Alt işleyici Vision API geçici çıkarımı)* | İsteğe Bağlı | Pazaryeri ürün kumaş/kalıp çözümlemesi | Bellek içi `WebP` dönüşümü + `64-bit dHash` (ham görsel saklanmaz) | Kullanıcıya özel ekran görüntüsü kaydı veri/hesap silmede silinir | `services/product_parser.py`, `services/erasure.py` |
| **Uygulama Etkinliği / Kullanıcı İçeriği** | Vücut Ölçüleri (`boy, kilo, göğüs, bel, kalça, omuz, iç bacak`) | Evet | Hayır | Beden raporu için Zorunlu (kayıtta isteğe bağlı) | Deterministik beden/kalıp hesaplama ve bölgesel uyum skoru | Kanonik `cm/kg` DB kaydı; loglarda `ZeroPiiLogFilter` ile maskeli | `Verilerimi Sil` veya `Hesabımı Sil` ile kalıcı silinir | `models/body.py` (`BodyProfile`), `core/telemetry.py` |
| **Uygulama Etkinliği** | Dijital Gardırop, Kombin & Kalıp Geri Bildirimleri | Evet | Hayır | İsteğe Bağlı | Uygulama işlevselliği ve kişisel gardırop yönetimi | Sunucuda PostgreSQL; cihazda `allowBackup="false"` ve `data_extraction_rules.xml` ile korunan Room DB | Uygulama içi kaydırarak silme, `Verilerimi Sil` veya `Hesabımı Sil` | `api/wardrobe.py`, `AndroidManifest.xml`, `data_extraction_rules.xml` |
| **Cihaz veya Diğer Tanımlayıcılar** | Uygulama İçi Cihaz Tanımlayıcısı (`andr_<uuid>`) | Evet | Hayır | Zorunlu (oturum güvenliği) | Çoklu cihaz refresh token aile takibi ve çalıntı token tespiti | Cihazda `EncryptedSharedPreferences` (`AES256-GCM`); bulut yedeğinden hariç | Oturum kapatma / uygulama kaldırma / hesap silme ile temizlenir | `TokenStorage.kt`, `models/auth.py` (`RefreshToken`) |
| **Uygulama Bilgileri ve Performans** | Kilitlenme Kayıtları ve Soğuk Açılış Süresi | Evet | Hayır | Otomatik (PII'sız) | Hata teşhisi ve kararlılık | İstemcide `PiiSanitizer` ve sunucuda `sentry_before_send` tüm e-posta/telefon/URL/token verilerini siler | Kişisel veri içermez (anonim telemetri) | `PiiScrubbingCrashReporter.kt`, `app/core/telemetry.py` |

*\*Not: Google Play Data Safety politikasına göre, verileri yalnızca geliştiricinin talimatları doğrultusunda ve sözleşmesel veri işleyen (service provider / sub-processor) sıfatıyla model eğitimi yapmaksızın işleyen altyapı sağlayıcıları "üçüncü taraflarla paylaşım (sharing)" olarak sınıflandırılmaz; buna rağmen StyloAI tam şeffaflık gereği hem KVKK Aydınlatma Metni'nde hem de ayrı Yurt Dışı AI Açık Rızası'nda bu alt işleyicileri açıkça beyan eder.*
