# Faz 14: Google Play Yayın Hattı, Kapalı Beta, Canlı İzleme ve Lansman
Ön koşul: Faz 1–13.
Hedef: Üretim ortamını ayağa kaldırmak, imzalı Android App Bundle (`.aab`) yayın hattıyla Google Play iç/kapalı test aşamalarını tamamlamak, gerçek kullanıcı verisiyle kalibrasyon yapıp kademeli canlı yayına (Go-Live) çıkmak.

## Üretim Altyapısı ve Dağıtım Otomasyonu
- [x] **F14-1** Üretim (`production`) ve ön-üretim (`staging`) ortam kurulumu *(kod/konfigürasyon hazır: `infra/nginx/styloai.conf`, `infra/r2/lifecycle-rules.json`, `backend/docker-compose.prod.yml`, `.github/workflows/deploy.yml`, `docs/runbooks/deployment-and-rollback.md`; canlı bulut kaynakları bekleniyor)*:
  - TLS 1.3 / HTTPS zorunlu API ağ geçidi, yönetilen PostgreSQL (günlük otomatik yedek + PITR), şifreli Redis ve private Cloudflare R2 / S3 bucket yaşam döngüsü kuralları,
  - Dağıtım sırasında kesintisiz (backward-compatible) `alembic upgrade head` çalıştıran CI/CD iş akışı ve geri alma (rollback) prosedürü.
- [x] **F14-2** İmzalı Android Release (`.aab`) hattı *(hazır: `.github/workflows/android-release.yml` ve `android/app/build.gradle.kts` env imzalama; GitHub Secrets tanımlanması bekleniyor)*: Google Play App Signing etkinleştirmesi, yükleme anahtarının (upload keystore) GitHub Actions Secrets üzerinde güvenle saklanması, sürüm etiketi (`v*`) basıldığında imzalı `.aab` + R8 `mapping.txt` (sembol çözme dosyası) üreten otomatik yayın hattı.
- [x] **F14-3** Canlı gözlemlenebilirlik ve alarm panosu *(hazır: `infra/monitoring/prometheus-rules.yml`, `infra/monitoring/grafana-dashboard.json`, `docs/runbooks/observability-and-alerts.md`)*: API `5xx` hata oranı, `p95` gecikme, VTON kuyruk bekleme süresi, VTON başarı yüzdesi, disk/DB doluluğu ve günlük AI bütçe tüketimi için operasyonel uyarıların (Sentry + sunucu/maliyet alarmları) aktif edilmesi.

## Google Play Console ve Mağaza Hazırlığı
- [x] **F14-4** Play Console politika beyanları *(belge hazır: `docs/play-store/policy-declarations.md`; Play Console onayı bekleniyor)*:
  - IARC içerik ve yaş derecelendirmesi (`18+` kullanıcı şartıyla uyumlu hedef kitle ayarı),
  - Üretken Yapay Zekâ (Generative AI) içerik politikası ve uygulama içi uygunsuz içerik bildirme mekanizması beyanı,
  - Faz 13'te hazırlanan Gizlilik Politikası URL'si, uygulama içi + web hesap silme URL'si ve Data Safety formunun Play Console'da onaylanması.
- [x] **F14-5** Mağaza vitrini (Store Listing) varlıkları *(metin ve hikâye panosu hazır: `docs/play-store/store-listing-tr.md`; nihai görsel çekimler/yükleme bekleniyor)*: kapsayıcı ve dürüst Türkçe mağaza başlığı/açıklamaları, yüksek çözünürlüklü ekran görüntüleri (Paylaşım ile Ürün Çözümleme, Gerekçeli Beden Raporu, Sihirli Kabin Önce/Sonra, Kombin Karuseli, Dijital Gardırop) ve özellik grafiği (feature graphic).

## Kademeli Test, Kalibrasyon ve Lansman
- [ ] **F14-6** İç Test (Internal Track) ve Gerçek Cihaz Duman Testi *(kontrol listesi hazır: `docs/play-store/internal-smoke-test-checklist.md`; gerçek cihaz testi bekleniyor)*: Play Store üzerinden indirilen imzalı üretim paketiyle farklı ekran boyutu ve Android sürümlerinde (`Android 8.0` – güncel sürüm) SSL pinning, Trendyol/Hepsiburada `Share Intent`, CameraX/Photo Picker, OTP, uyum raporu ve VTON arka plan bildirimi akışlarının uçtan uca doğrulanması.
- [ ] **F14-7** Kapalı Test (Closed Beta) ve Kalıp Kalibrasyonu *(protokol hazır: `docs/play-store/closed-beta-and-release-gate.md`; 15–20 gerçek kullanıcı beta süreci bekleniyor)*: en az 15–20 gerçek kullanıcıyla kapalı beta yürütülmesi; Faz 5 `"Kalıp Nasıldı?"` geri bildirimleri ile Faz 8 VTON kalite bildirimlerinin toplanması ve ilk kullanıcı memnuniyet metriklerinin ölçülmesi.
- [ ] **F14-8** Beta hata triyajı ve ince ayar *(kapı kriterleri hazır: `docs/play-store/closed-beta-and-release-gate.md`; beta bulguları bekleniyor)*: kapalı betada saptanan kilitlenmelerin (`crash-free sessions >= %99.5` hedefi), kalıp tolerans sapmalarının veya ürün çözümleme kenar durumlarının giderilip sürüm adayının (Release Candidate) dondurulması.
- [ ] **F14-9** Kademeli Üretim Yayını (Staged Rollout) *(plan ve sürüm notları hazır: `docs/play-store/release-notes-tr.md`; canlı yayın bekleniyor)*: Google Play üretim kanalında `%10 → %50 → %100` kademeli açılış, sürüm notlarının yayınlanması, ilk 72 saatlik canlı maliyet/hata nöbeti ve nihai yayın özetinin `docs/PROGRESS.md`'ye kaydedilmesi.

## Bitti kriterleri
Staging ve Production ortamları ayakta; Google Play politika/Data Safety incelemeleri onaylanmış; kapalı test kullanıcılarından geri bildirim alınıp kritik bulgular kapatılmış (`crash-free >= %99.5`) ve kademeli üretim yayını başarıyla başlatılmış durumda.
