# Google Play Console Politika Beyanları — F14-4

Bu belge, Google Play Console'da onaylanması gereken zorunlu politika ve uyumluluk beyanlarını içerir.

## 1. IARC İçerik ve Yaş Derecelendirmesi
- **Hedef Kitle:** `18+` (bkz. `docs/legal/kullanim-kosullari-18plus-v1.0.md`).
- **Uygulama İçi Doğrulama:** Kayıt sırasında `18+` yaş beyanı ve açık rıza zorunluluğu aktiftir.
- **Play Console İşlemi:** IARC anketini doldurun; çocuklara yönelik olmadığı beyanını işaretleyin.

## 2. Üretken Yapay Zekâ (Generative AI) İçerik Politikası
- **Kullanılan Model:** `fal-ai/fashn/tryon/v1.5` (ticari kullanıma açık özel lisanslı yönetilen API; bkz. `docs/legal/verbis-ve-ticari-ai-lisans-kapanis.md`).
- **Şeffaflık ve Filigran:** Üretilen tüm VTON görselleri `C2PA/XMP trainedAlgorithmicMedia` etiketi ve görünür AI filigranı içerir.
- **Uygunsuz İçerik Bildirimi:** Sihirli Kabin ekranında kullanıcıya açık **"Sonucu Bildir"** akışı mevcuttur; `3` bildirim eşiğinde otomatik kalite incelemesi tetiklenir.
- **Güvenlik Korumaları:** Reşit olmayan / güvenlik dışı görseller yükleme hattında reddedilir; kullanıcı fotoğrafı için asla public URL üretilmez.

## 3. Gizlilik, Hesap Silme ve Data Safety
- **Gizlilik Politikası URL:** `https://api.styloai.app/legal/privacy` (kaynak: `docs/legal/gizlilik-politikasi-v1.0.md`).
- **Web Hesap ve Veri Silme URL:** `https://api.styloai.app/account-deletion` (Faz 13'te açılan web kapısı).
- **Uygulama İçi Veri Silme:** Ayarlar → `"Verilerimi Sil"` (`DELETE /api/v1/users/me/data`, DB + Redis + S3 tam silme).
- **Data Safety Formu:** `docs/legal/google-play-data-safety.md` dosyasındaki veri türleri ve amaç eşlemeleriyle birebir doldurulmalıdır.
