# Faz 12: Android Tasarım Cilası, Karanlık Tema, Erişilebilirlik ve İstemci Optimizasyonu
Ön koşul: Faz 1–10.
Hedef: Android uygulamasını görsel kimlik, Karanlık Tema, `WCAG AA` erişilebilirlik, tam Türkçe kaynak bütünlüğü, performans ve mahremiyet açısından mağaza kalitesine taşımak.

## Tasarım, Karanlık Tema ve Erişilebilirlik
- [x] **F12-1** Karanlık Tema (Dark Theme) tasarım sistemi: açık temadaki Orman Yeşili (`#1B4332`), Toprak (`#6F4E37`) ve Kırık Beyaz (`#FAF9F6`) marka kimliğini koruyan, göz yormayan koyu yüzey/kart/cam efekti renk belirteçleri (`darkColorScheme`); sistem temasını otomatik izleme + Ayarlar'da `Sistem Varsayılanı / Açık / Koyu` tema seçici.
- [x] **F12-2** Erişilebilirlik (`a11y`) uyumu:
  - Tüm etkileşimli bileşenlerde minimum `48dp × 48dp` dokunma alanı,
  - Açık ve koyu temada metin/arka plan çiftleri için `WCAG AA` (en az `4.5:1`) kontrast kontrolü,
  - Silüet ölçü noktaları, uyum skoru halkası, kombin kartları ve Sihirli Kabin Önce/Sonra kaydırıcısı dahil tüm görsel öğelerde anlamlı Türkçe `contentDescription` / `semantics` (`TalkBack` uyumu),
  - `%200` sistem yazı tipi büyütmesinde (`fontScale = 2.0f`) metin taşması veya buton kesilmesi olmadığının Compose Preview/test doğrulaması.
- [x] **F12-3** Tutarlı durum bileşenleri: tüm ekranlarda ortak `StyloEmptyState` (yol gösterici illüstrasyon/ikon + birincil aksiyon), çevrimdışı ağ durumu bandı (`ConnectivityObserver`), shimmer yükleme iskeletleri ve destek talebi için `request_id` kopyalama özellikli Türkçe hata kartları.
- [x] **F12-4** Tam Türkçe kaynak temizliği: tüm Compose ekranları ve `ViewModel` mesajlarındaki sabit kodlanmış (hardcoded) Türkçe dizgeleri `res/values/strings.xml` kaynaklarına taşı; çoğul (`plurals`), ölçü birimi (`cm/inç`, `kg/lb`) ve tarih biçimlendirmelerini standartlaştır.

## İstemci Performansı ve Mahremiyet Sertleştirme
- [x] **F12-5** Coil görsel ve bellek optimizasyonu: özel `ImageLoader` yapılandırması (RAM `%20` bellek önbelleği, sınırlı disk önbelleği, RGB_565/donanım bitmap optimizasyonu); presigned URL imzası her 15 dakikada yenilense bile görselin tekrar indirilmemesi için `product_hash` ve `tryon_job_id` tabanlı kararlı önbellek anahtarı (`MemoryCache.Key` / `diskCacheKey`).
- [x] **F12-6** Açılış hızı ve `Baseline Profile`: AndroidX `core-splashscreen` ile soğuk açılış (cold start) süresini ölç; uygulama başlangıcı, gardırop kaydırma ve Önce/Sonra kaydırıcı akışları için `Baseline Profile` üretip pakete dahil et.
- [x] **F12-7** Release derleme ve R8/ProGuard doğrulaması: `release` derlemesinde `isMinifyEnabled = true`, `isShrinkResources = true`; Retrofit, Moshi, Hilt, Room ve OkHttp SSL pinning için ProGuard kurallarını sıkılaştır; `AndroidManifest.xml` içinde `android:allowBackup="false"` ve bulut yedeklemeden hassas depoları dışlayan `data_extraction_rules.xml` tanımla.
- [x] **F12-8** Ekran mahremiyeti ve PII'sız kilitlenme takibi: tam boy fotoğraf önizleme ve Sihirli Kabin ekranlarında `WindowManager.LayoutParams.FLAG_SECURE` uygulayarak son uygulamalar (Recents) ekranında ve izinsiz ekran yakalamada biyometrik görsel sızıntısını önle; PII (e-posta, telefon, URL sorgu parametreleri) temizleyicili Crashlytics/Sentry istemci entegrasyonunu tamamla.

## Bitti kriterleri
Açık ve koyu temada tüm ekranlar görsel bütünlük ve `WCAG AA` kontrastını koruyor; kodda hardcoded kullanıcı metni kalmadı; R8 aktif `assembleRelease` derlemesi hatasız üretiliyor ve hassas ekranlarda `FLAG_SECURE` aktif.
