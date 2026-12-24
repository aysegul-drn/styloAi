# StyloAI Gizlilik Politikası ve Veri Güvenliği Taahhüdü

**Doküman Kodu:** `gizlilik_politikasi` · **Sürüm:** `v1.0` · **Yürürlük Tarihi:** `2026-12-24`  
**Veri Sorumlusu:** `StyloAI Teknoloji A.Ş.` · **İletişim:** `kvkk@styloai.app`

## 1. Kapsam
Bu Gizlilik Politikası, **StyloAI** Android mobil uygulaması ve bağlı API servisleri aracılığıyla işlenen kullanıcı verilerinin gizliliğini, teknik güvenlik önlemlerini ve kullanıcı kontrol mekanizmalarını açıklar.

## 2. Sıfır-PII Günlükleme ve Teknik Güvenlik Standartları
- **Aktarım Güvenliği:** Tüm istemci-sunucu trafiği `HTTPS (TLS 1.2+)` ve Android istemcisinde çift anahtarlı **SSL Sertifika Sabitlemesi (`CertificatePinner`)** ile korunur.
- **Depolama Şifrelemesi:** Şifreler `Argon2id`, telefon numaraları `MultiFernet`, özel görsel nesneleri (`u/{user_uuid}/*` ve `tryon/{user_uuid}/*`) ise herkese kapalı (`private`) depolamada `SSE-AES256` ile şifrelenir. Hiçbir kullanıcı fotoğrafı için herkese açık (public) URL üretilmez; erişimler en fazla **15 dakika** geçerli imzalı bağlantılarla sağlanır.
- **İzin Minimalliği ve Ekran Mahremiyeti:** Android uygulamasında geniş galeri okuma izni (`READ_MEDIA_IMAGES`) istenmez; yalnızca sistem `Photo Picker` bileşeni kullanılır. Tam boy fotoğraf ve Sihirli Kabin ekranlarında `FLAG_SECURE` uygulanarak son uygulamalar (Recents) önizlemesinde biyometrik görüntü sızıntısı engellenir.
- **Sıfır-PII Loglama:** Uygulama loglarında, denetim kayıtlarında ve kilitlenme raporlarında e-posta, telefon, şifre, vücut ölçüsü veya imzalı görsel bağlantısı kesinlikle tutulmaz.

## 3. Üçüncü Taraf Hizmet Sağlayıcıları
- **Sanal Giydirme ve Görsel Analiz:** Yalnızca kullanıcının açık rızası (`acik_riza_foto` ve `yurtdisi_aktarim_ai`) mevcutsa, model eğitimi yapmayan ticari API sağlayıcılarına geçici çıkarım isteği gönderilir.
- **Pazaryeri Bağlantıları:** Kombin önerilerindeki mağaza yönlendirmeleri kullanıcı tıklamasıyla açılır; iş birliği (affiliate) bağlantısı içeren kartlarda açıkça Türkçe `"İş birliği"` bildirimi gösterilir.

## 4. Veri Saklama, Hesap ve Veri Silme Seçenekleri
Kullanıcılar hem uygulama içindeki `Ayarlar` ekranından hem de uygulamayı silmiş olsalar dahi **`https://api.styloai.app/account-deletion`** web adresinden:
1. Hesaplarını kapatmadan yalnızca fotoğraf, ölçü, uyum raporu ve sanal kabin verilerini silebilir,
2. Tüm hesaplarını ve ilişkili tüm kayıtlarını kalıcı olarak silebilir.
