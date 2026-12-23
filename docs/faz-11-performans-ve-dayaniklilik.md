# Faz 11: Performans Mühendisliği, Yük Testi, Dayanıklılık ve Maliyet Gözlemlenebilirliği
Ön koşul: Faz 1–10.
Hedef: Üretim trafiği altında API gecikme hedeflerini (SLA) doğrulamak, dış AI servis arızalarında sistemin zarifçe ayakta kalmasını sağlamak ve AI/VTON maliyetlerini anlık denetim altına almak.

## Performans ve Veritabanı
- [x] **F11-1** Yük ve stres testi paketi (`backend/tests/load/locustfile.py` veya `k6`): `auth/login`, `products/parse-screenshot` (`FakeVisionProvider`), `fit/report` (önbellekli ve önbelleksiz), `try-on` (`FakeTryOnProvider`) ve `wardrobe` uçlarını eşzamanlı kullanıcı senaryolarıyla koştur. Hedef SLA'ları (`p95 < 300 ms` hafif CRUD/auth uçları, `p95 < 500 ms` önbellekli uyum raporu, `%0` 5xx hata oranı) doğrula ve sonuç tablosunu `docs/PROGRESS.md`'ye kaydet.
- [x] **F11-2** PostgreSQL indeks ve sorgu optimizasyonu (Alembic migration): `user_id`, `product_hash`, `(user_id, created_at DESC)`, `(user_id, is_favorite)` ve `tryon_jobs(status, created_at)` indekslerini gözden geçir; en sık çalışan 5 sorguyu `EXPLAIN (ANALYZE, BUFFERS)` ile sıralı tarama (Seq Scan) darboğazlarına karşı doğrula.
- [x] **F11-3** Bağlantı havuzu ve Redis optimizasyonu: Async SQLAlchemy (`pool_size`, `max_overflow`, `pool_recycle`, `pool_pre_ping`) ile Redis bağlantı havuzu ve HTTP istemci (`httpx.AsyncClient` tekil yaşam döngüsü, keep-alive) ayarlarını üretim yüküne göre yapılandır.

## Dayanıklılık (Resilience) ve Kuyruk Güvenilirliği
- [x] **F11-4** Dış AI sağlayıcı devre kesicisi (`backend/app/core/circuit_breaker.py`): Vision/LLM ve VTON adaptörleri önünde ardışık hata/zaman aşımı eşiğinde açılan **Circuit Breaker** (`closed → open → half_open`). LLM devresi açıkken Faz 5 uyum raporu ve Faz 9 kombin motoru deterministik şablon yedeğiyle hizmet vermeye devam eder; VTON devresi açıkken kota düşmeden hızlı ve anlaşılır Türkçe `AI_PROVIDER_TEMPORARILY_UNAVAILABLE` (`503`) yanıtı döner.
- [x] **F11-5** Worker dayanıklılığı ve Zombi İş Toplayıcı (Reaper): Celery/ARQ `acks_late` ve görünürlük zaman aşımı ayarları; worker çökmesi nedeniyle `>120 sn` boyunca `preprocessing/fitting` durumunda asılı kalan işleri tespit edip `failed` durumuna çeken, **kotayı otomatik iade eden** ve kalıcı hataları Dead Letter Queue (DLQ) kaydına aktaran periyodik görev.
- [x] **F11-6** Derin sağlık kontrolleri (`GET /health/live` ve `GET /health/ready`): PostgreSQL `SELECT 1`, Redis `PING`, R2/S3 bucket erişimi ve aktif worker heartbeat durumunu denetleyen orkestrasyon uyumlu hazırlık uçları.

## Maliyet Gözlemlenebilirliği
- [x] **F11-7** AI ve VTON maliyet telemetrisi (`backend/app/services/cost_telemetry.py`): PII içermeden sağlayıcı bazında günlük çağrı sayısı, girdi/çıktı token adedi, VTON birim kredi harcaması, ortalama süre ve **önbellek isabet oranı (`cache_hit_ratio`)** metriklerini yapılandırılmış log ve özet tablo/metrik ucunda topla.
- [x] **F11-8** Otomatik bütçe koruma ve alarm: günlük ve aylık toplam AI maliyet tavanı yapılandırması (`DAILY_AI_BUDGET_USD`); `%80` eşiğinde yönetici uyarı bildirimi (webhook/e-posta), `%100` eşiğinde yeni ücretli VTON çağrılarını geçici duraklatan koruma anahtarı (kill-switch) ve bunların `pytest` doğrulama testleri.

## Bitti kriterleri
Yük testi SLA hedefleri karşılanıp `docs/PROGRESS.md`'ye işlendi; AI sağlayıcıları tamamen kapatıldığında devre kesici devreye giriyor, beden/kombin uçları fallback ile ayakta kalıyor ve hiçbir zombi iş kullanıcı kotasını yakmıyor.
