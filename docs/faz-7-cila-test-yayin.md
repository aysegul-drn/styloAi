# Faz 7: Cila, Yük Testi ve Yayın
Ön koşul: Faz 1-6.

## Performans / Dayanıklılık
- [ ] **F7-1** Yük testi (k6 veya Locust): auth, parse-screenshot (sahte sağlayıcı), fit/report; hedefleri `PROGRESS.md`'ye yaz (örn. p95 < 500 ms hafif uçlar).
- [ ] **F7-2** DB indeksleri (`user_id`, `product_hash`, `(user_id, created_at)`), `EXPLAIN` ile doğrula; bağlantı havuzu ayarı.
- [ ] **F7-3** Worker ölçekleme, zaman aşımı/fallback, "dead letter" ve yeniden deneme testleri. AI sağlayıcı çökünce kullanıcıya anlaşılır mesaj (circuit breaker).
- [ ] **F7-4** Maliyet panosu: günlük AI/VTON çağrı sayısı ve tahmini maliyet (basit log/metrik yeterli), bütçe alarmı.

## Android
- [ ] **F7-5** Coil disk/bellek önbelleği, WebP, Baseline Profile, soğuk açılış ölçümü.
- [ ] **F7-6** Karanlık tema, erişilebilirlik (TalkBack, font ölçeği), boş/hata/çevrimdışı durumları, Türkçe string kaynakları (hardcode yok).
- [ ] **F7-7** Sürüm: R8/ProGuard, `network_security_config`, `allowBackup=false`, `FLAG_SECURE` (foto/sonuç ekranlarında ekran görüntüsünü engelle), Crashlytics/Sentry.

## Güvenlik ve Uyum
- [ ] **F7-8** Bağımlılık taraması (`pip-audit`, Gradle dependency check), gizli anahtar taraması (gitleaks), temel pentest listesi (OWASP ASVS L2'den ilgili maddeler, IDOR testleri).
- [ ] **F7-9** Gizlilik Politikası, KVKK Aydınlatma, Açık Rıza metinleri (avukat onaylı), VERBİS değerlendirmesi, Play Data Safety formu, hesap silme web sayfası, destek e-postası.
- [ ] **F7-10** Play yayın: iç test → kapalı test → üretim; mağaza görselleri, yaş derecelendirmesi, AI içerik beyanı.

## Bitti kriterleri
Yük testi hedefleri karşılandı, güvenlik kontrol listesi kapalı, kapalı test kullanıcılarından ilk geri bildirim alındı.
