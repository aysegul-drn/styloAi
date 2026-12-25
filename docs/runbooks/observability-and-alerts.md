# Canlı Gözlemlenebilirlik ve Alarm Panosu — F14-3

## 1. Veri Kaynakları
- **Backend Sağlık:** `GET /health`, `GET /health/live`, `GET /health/ready` (DB + Redis + S3/R2 + VTON worker heartbeat).
- **AI / VTON Maliyet Telemetrisi (Sıfır-PII):** `GET /api/v1/metrics/ai-cost` (`app/api/metrics.py`).
- **Hata İzleme:** Sentry (`CRASH_REPORTING_DSN` / `SENTRY_DSN`), `ZeroPiiLogFilter` ile fotoğraf/ölçü/telefon/JWT alanları gönderim öncesi temizlenir.
- **Prometheus Kuralları:** `infra/monitoring/prometheus-rules.yml`.
- **Grafana Panosu:** `infra/monitoring/grafana-dashboard.json`.

## 2. Alarm Eşikleri ve Müdahale
| Alarm | Eşik | Süre | Önem | İlk Aksiyon |
|---|---|---|---|---|
| `StyloAiHigh5xxRate` | `5xx > %2` | 5 dk | Critical | `/health/ready`, Sentry ve son deploy kontrolü; sürerse rollback. |
| `StyloAiHighP95Latency` | `p95 > 1.5s` | 10 dk | Warning | DB yavaş sorgu, Redis gecikmesi ve API replika yükünü incele. |
| `StyloAiVtonQueueWaitHigh` | `p95 > 45s` | 5 dk | Warning | `vton-worker` sağlığını ve sağlayıcı (`fal-ai/fashn/tryon/v1.5`) gecikmesini kontrol et. |
| `StyloAiVtonSuccessRateLow` | `< %92` | 15 dk | Critical | Sağlayıcı hata kodlarını ve API anahtar/bütçe durumunu doğrula. |
| `StyloAiDiskSpaceLow` | `< %15` | 10 dk | Warning | Log rotasyonu, geçici dosya ve imaj temizliği yap. |
| `StyloAiPostgresConnectionsHigh` | `> %80` | 5 dk | Critical | Bağlantı havuzu (`pool_size`) ve kilitli sorguları kontrol et. |
| `StyloAiDailyAiBudgetWarning` | `> 50 USD/gün` | 5 dk | Warning | `ai-cost` özetinden anormal kullanıcı/ürün tekilleştirme kaybını incele. |
| `StyloAiDailyAiBudgetCritical` | `> 100 USD/gün` | 1 dk | Critical | VTON günlük kotasını geçici kıs / kötüye kullanım rate limitlerini sıkılaştır. |
