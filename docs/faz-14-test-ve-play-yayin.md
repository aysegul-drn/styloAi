# Faz 14: Google Play Yayın Hattı, Kapalı Beta, Canlı İzleme ve Lansman
Ön koşul: Faz 1–13.
Hedef: Üretim ortamını ayağa kaldırmak, imzalı Android App Bundle (`.aab`) yayın hattıyla Google Play iç/kapalı test aşamalarını tamamlamak, gerçek kullanıcı verisiyle kalibrasyon yapıp kademeli canlı yayına (Go-Live) çıkmak.

## Üretim Altyapısı ve Dağıtım Otomasyonu
- [ ] **F14-1** Üretim (`production`) ve ön-üretim (`staging`) ortam kurulumu:
  - TLS 1.3 / HTTPS zorunlu API ağ geçidi, yönetilen PostgreSQL (günlük otomatik yedek + PITR), şifreli Redis ve private Cloudflare R2 / S3 bucket yaşam döngüsü kuralları,
  - Dağıtım sırasında kesintisiz (backward-compatible) `alembic upgrade head` çalıştıran CI/CD iş akışı ve geri alma (rollback) prosedürü.
- [ ] **F14-2** İmzalı Android Release (`.aab`) hattı: Google Play App Signing etkinleştirmesi, yükleme anahtarının (upload keystore) GitHub Actions Secrets üzerinde güvenle saklanması, sürüm etiketi (`v*`) basıldığında imzalı `.aab` + R8 `mapping.txt` (sembol çözme dosyası) üreten otomatik yayın hattı.
- [ ] **F14-3** Canlı gözlemlenebilirlik ve alarm panosu: API `5xx` hata oranı, `p95` gecikme, VTON kuyruk bekleme süresi, VTON başarı yüzdesi, disk/DB doluluğu ve günlük AI bütçe tüketimi için operasyonel uyarıların (Sentry + sunucu/maliyet alarmları) aktif edilmesi.

## Google Play Console ve Mağaza Hazırlığı
- [ ] **F14-4** Play Console politika beyanları:
  - IARC içerik ve yaş derecelendirmesi (`18+` kullanıcı şartıyla uyumlu hedef kitle ayarı),
  - Üretken Yapay Zekâ (Generative AI) içerik politikası ve uygulama içi uygunsuz içerik bildirme mekanizması beyanı,
  - Faz 13'te hazırlanan Gizlilik Politikası URL'si, uygulama içi + web hesap silme URL'si ve Data Safety formunun Play Console'da onaylanması.
- [ ] **F14-5** Mağaza vitrini (Store Listing) varlıkları: kapsayıcı ve dürüst Türkçe mağaza başlığı/açıklamaları, yüksek çözünürlüklü ekran görüntüleri (Paylaşım ile Ürün Çözümleme, Gerekçeli Beden Raporu, Sihirli Kabin Önce/Sonra, Kombin Karuseli, Dijital Gardırop) ve özellik grafiği (feature graphic).

## Kademeli Test, Kalibrasyon ve Lansman
- [ ] **F14-6** İç Test (Internal Track) ve Gerçek Cihaz Duman Testi: Play Store üzerinden indirilen imzalı üretim paketiyle farklı ekran boyutu ve Android sürümlerinde (`Android 8.0` – güncel sürüm) SSL pinning, Trendyol/Hepsiburada `Share Intent`, CameraX/Photo Picker, OTP, uyum raporu ve VTON arka plan bildirimi akışlarının uçtan uca doğrulanması.
- [ ] **F14-7** Kapalı Test (Closed Beta) ve Kalıp Kalibrasyonu: en az 15–20 gerçek kullanıcıyla kapalı beta yürütülmesi; Faz 5 `"Kalıp Nasıldı?"` geri bildirimleri ile Faz 8 VTON kalite bildirimlerinin toplanması ve ilk kullanıcı memnuniyet metriklerinin ölçülmesi.
- [ ] **F14-8** Beta hata triyajı ve ince ayar: kapalı betada saptanan kilitlenmelerin (`crash-free sessions >= %99.5` hedefi), kalıp tolerans sapmalarının veya ürün çözümleme kenar durumlarının giderilip sürüm adayının (Release Candidate) dondurulması.
- [ ] **F14-9** Kademeli Üretim Yayını (Staged Rollout): Google Play üretim kanalında `%10 → %50 → %100` kademeli açılış, sürüm notlarının yayınlanması, ilk 72 saatlik canlı maliyet/hata nöbeti ve nihai yayın özetinin `docs/PROGRESS.md`'ye kaydedilmesi.

## Bitti kriterleri
Staging ve Production ortamları ayakta; Google Play politika/Data Safety incelemeleri onaylanmış; kapalı test kullanıcılarından geri bildirim alınıp kritik bulgular kapatılmış (`crash-free >= %99.5`) ve kademeli üretim yayını başarıyla başlatılmış durumda.
