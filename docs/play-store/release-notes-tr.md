# Kademeli Üretim Yayını ve Sürüm Notları (tr-TR) — F14-9

## Kademeli Açılış (Staged Rollout) Planı
1. **%10 Açılış (İlk 24 saat):** Sentry, Play Vitals, `/health/ready`, Prometheus alarmları ve günlük AI bütçesi yakından izlenir.
   - Durdurma ölçütü: `crash-free < %99.5`, `5xx > %2` veya günlük AI maliyeti beklenmedik sıçrama yaparsa rollout duraklatılır.
2. **%50 Açılış (24–48. saat):** İlk kullanıcı geri bildirimleri ve `"Kalıp Nasıldı?"` eğilimleri doğrulanır.
3. **%100 Açılış (48–72. saat):** Kritik anomali yoksa üretim yayını tamamlanır; ilk 72 saatlik canlı maliyet/hata nöbeti raporu `docs/PROGRESS.md`'ye işlenir.

## Google Play Sürüm Notları (`tr-TR`, en fazla 500 karakter)
StyloAI'ın ilk sürümü yayında!
- Pazaryeri bağlantısı veya ekran görüntüsü paylaşarak hızlı ürün analizi
- Ölçülerinize özel gerekçeli beden ve kalıp raporu
- Sihirli Kabin ile yapay zekâ destekli sanal giydirme önizlemesi
- Kişisel kombin önerileri ve dijital gardırop
- Gelişmiş gizlilik kontrolleri ve tek adımda hesap/veri silme
