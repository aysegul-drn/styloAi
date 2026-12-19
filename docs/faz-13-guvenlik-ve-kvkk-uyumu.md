# Faz 13: Güvenlik Sertleştirme (ASVS), Sızma Testleri ve KVKK / Hukuki Uyumluluk
Ön koşul: Faz 1–12.
Hedef: Bağımlılık, kod, ağ ve veri yaşam döngüsü güvenliğini OWASP ASVS L2 / MASVS standartlarında doğrulamak; KVKK ve Google Play hukuki/teknik zorunluluklarını eksiksiz kapatmak.

## Siber Güvenlik ve Sızma Testleri
- [ ] **F13-1** Tedarik zinciri ve gizli bilgi tarama kapısı (CI zorunlu adım): GitHub Actions hattına `pip-audit` (Python paket zafiyetleri), Gradle bağımlılık denetimi, tüm git geçmişi üzerinde `gitleaks` (sızmış anahtar/token kontrolü) ve Docker taban imajı güvenlik kontrolü ekle.
- [ ] **F13-2** OWASP ASVS L2 & IDOR doğrulama paketi (`backend/tests/security/test_asvs_idor_faz13.py`):
  - Profil, fotoğraf, ürün geçmişi, uyum raporu, VTON işi/SSE akışı ve gardırop uçlarının tamamını kapsayan çapraz kullanıcı erişim (IDOR) matrisi,
  - Süresi dolmuş/iptal edilmiş/farklı amaçlı JWT ve refresh token aile iptali regresyon testleri,
  - Bozuk/polyglot görsel yükleme, aşırı büyük JSON gövdesi (`413`) ve Faz 3 SSRF (IPv6 loopback, bulut metadata `169.254.169.254`, DNS rebinding, açık yönlendirme) regresyon testleri.
- [ ] **F13-3** Sıfır-PII log ve telemetri kanıt testi: kayıt, giriş, fotoğraf yükleme, uyum raporu ve VTON hata senaryoları çalıştırıldığında uygulama loglarında ve Sentry olaylarında ham e-posta, telefon, şifre, vücut ölçüsü, fotoğraf byte'ı veya imzalı S3 URL'sinin **hiçbir koşulda** yer almadığını otomatik doğrula.
- [ ] **F13-4** Anahtar ve sertifika rotasyon hazırlığı: `phone_enc` alanı için `MultiFernet` (eski anahtarla çözüp yeni anahtarla şifreleme) rotasyon komutunu, JWT imza anahtarı geçiş desteğini (`kid`) ve Android çift SSL pin yenileme işletim rehberini (`docs/runbooks/key-and-pin-rotation.md`) hazırla.

## KVKK, Hukuk ve Google Play Zorunlulukları
- [ ] **F13-5** Veri saklama ve unutulma hakkı uçtan uca kanıtı:
  - 12 ay hareketsiz kullanıcılarda boy fotoğrafı ve türev VTON görsellerini otomatik temizleyen zamanlanmış işin testi,
  - `DELETE /api/v1/users/me` çağrıldığında PostgreSQL kayıtları, Redis önbellekleri ve private bucket içindeki tüm `u/{user_uuid}/*` ile `tryon/{user_uuid}/*` nesnelerinin kalıcı olarak silindiğinin entegrasyon kanıtı.
- [ ] **F13-6** Hukuki metinler ve ticari lisans kapanışı:
  - Avukat incelemesinden geçmiş **KVKK Aydınlatma Metni**, **Biyometrik/Fotoğraf ve Ölçü İşleme Açık Rıza Metni**, **Yurt Dışı Aktarım (AI Sağlayıcı) Açık Rızası**, **Gizlilik Politikası**, **Kullanım Koşulları (18+ Yaş Şartı)** metinlerini sürümlü olarak yayınla,
  - VERBİS yükümlülük değerlendirmesi ile kullanılan Vision ve VTON sağlayıcılarının ticari kullanım sözleşmelerini kontrol listesinde kapat.
- [ ] **F13-7** Google Play zorunlu **Web Hesap ve Veri Silme Kapısı**: uygulamayı cihazından kaldırmış kullanıcıların web tarayıcısı üzerinden doğrulanmış oturum veya OTP/e-posta onayıyla **1) Tüm hesabını silme** veya **2) Yalnızca fotoğraf/ölçü/VTON verilerini silme** işlemini başlatabildiği güvenli web sayfası ve destek iletişim adresi.
- [ ] **F13-8** Google Play **Data Safety (Veri Güvenliği)** eşleştirme belgesi: toplanan her veri kaleminin (ad, e-posta, telefon, fotoğraflar, vücut ölçüleri, uygulama içi etkileşim) amaç, şifreleme, üçüncü taraf işleyici ve silinebilirlik beyanlarını kod gerçekliğiyle birebir doğrulayan referans tablosu.

## Bitti kriterleri
`pip-audit`, `gitleaks`, ASVS/IDOR ve Sıfır-PII test paketleri `%100` yeşil; web üzerinden hesap/veri silme akışı çalışıyor; tüm KVKK metinleri, ticari AI lisans doğrulaması ve Data Safety beyan tablosu tamamlanmış durumda.
