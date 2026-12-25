# Kapalı Beta (Closed Beta), Kalibrasyon ve Yayın Kapısı — F14-7 & F14-8

## 1. Kapalı Beta Protokolü (F14-7)
- **Katılımcı Hedefi:** En az `15–20` gerçek kullanıcı (farklı vücut tipleri, ekran boyutları ve Android sürümleri).
- **Süre:** Minimum 14 gün (Google Play üretim erişimi şartlarıyla uyumlu).
- **Toplanan Sinyaller (Sıfır-PII):**
  - Faz 5 `"Kalıp Nasıldı?"` geri bildirim dağılımı (`tam oldu` / `dar` / `bol`).
  - Faz 8 VTON `"Sonucu Bildir"` neden kırılımı ve inceleme kuyruğu.
  - Günlük AI/VTON birim maliyeti (`/api/v1/metrics/ai-cost`) ve önbellek isabet oranı.
  - Google Play Vitals / Sentry: `crash-free sessions`, ANR oranı, cold start süresi.

## 2. Triyaj ve Yayın Kapısı (Release Candidate Freeze — F14-8)
- **Zorunlu Kalite Kapısı:**
  - `crash-free sessions >= %99.5`
  - Kritik (`P0/P1`) açık çökme veya veri/gizlilik hatası: `0`
  - API `5xx` oranı: `< %1.0`
  - VTON başarı oranı: `>= %92`
- **Öncelik Matrisi:**
  - `P0` (çökme, auth/IDOR, SSL/güvenlik): anında düzelt ve yeni beta build çık.
  - `P1` (ürün çözümleme veya VTON kenar durumu, ciddi kalıp sapması): RC öncesi kapat.
  - `P2` (kozmetik/metin iyileştirmesi): `v1.0.1` backlog'una al.
- Tüm `P0/P1` bulguları kapatıldığında sürüm etiketi (`v1.0.0`) dondurulur ve `android-release.yml` ile üretim adayı `.aab` üretilir.
