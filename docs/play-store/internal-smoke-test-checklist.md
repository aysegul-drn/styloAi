# İç Test (Internal Track) ve Gerçek Cihaz Duman Testi — F14-6

Bu kontrol listesi, Google Play Internal Testing kanalından indirilen **imzalı üretim `.aab` paketi** üzerinde gerçek cihazlarda yürütülmelidir.

## Hedef Cihaz Matrisi
- En az 1 adet eski sürüm cihaz: **Android 8.0–9.0 (API 26–28)**, küçük/orta ekran
- En az 1 adet güncel sürüm cihaz: **Android 14–15 (API 34–35)**, büyük ekran
- Farklı en-boy oranı ve yazı ölçeği (`fontScale = 1.3`)

## Uçtan Uca Duman Testi Akışları
- [ ] **SSL Pinning:** Üretim API (`api.styloai.app`) bağlantısı başarılı; proxy/geçersiz sertifika ile istek fail-closed reddediliyor.
- [ ] **OTP Giriş & Rıza:** SMS OTP giriş, 18+ beyanı ve KVKK/AI açık rıza onay ekranları hatasız tamamlanıyor.
- [ ] **CameraX / Photo Picker:** Tam boy fotoğraf çekimi ve galeriden seçim, izin reddi sonrası anlamlı yönlendirme ile çalışıyor.
- [ ] **Share Intent (Trendyol / Hepsiburada):** Pazaryeri uygulamasından paylaşılan ürün bağlantısı ve ekran görüntüsü doğru çözümleniyor.
- [ ] **Uyum (Fit) Raporu:** Bölgesel uyum detayları, beden değiştirme önizlemesi ve `"Kalıp Nasıldı?"` geri bildirimi kaydediliyor.
- [ ] **Sihirli Kabin & Arka Plan Bildirimi:** VTON işi başlatılıp uygulama arka plana alındığında bildirim geliyor ve deep-link doğrudan sonucu açıyor.
- [ ] **AI Güvenlik & Veri Silme:** Görünür AI filigranı ve `"Sonucu Bildir"` butonu görünüyor; Ayarlar → `"Verilerimi Sil"` oturumu kapatıp verileri temizliyor.
