# Faz 3: Ürün Çözümleme (Ekran Görüntüsü Öncelikli)
Ön koşul: Faz 0-1. Foto gerekmez, Faz 2 ile paralel gidebilir.

## İlke
Ekran görüntüsü + Share Intent **birincil**, link çözümleme **best-effort**. Yoğun scrape yok; sayfadaki `JSON-LD (schema.org/Product)` ve `og:` meta etiketleri yeterliyse onu kullan.

## Backend
- [x] **F3-1** Ortak ürün şeması (Pydantic): `title, brand, category, image_url, price, currency, fabric[{name,pct}], fit (slim/regular/oversize), neckline, length, rise, stretch (none/low/high), size_chart{size→{chest,waist,hip,length}}, season_tags, source, confidence`.
- [x] **F3-2** `POST /products/parse-link`: URL normalize (tracking parametrelerini at, kısa linkleri çöz) → **SSRF koruması**: https zorunlu, domain allowlist, DNS çözümü sonrası özel/loopback IP engeli, redirect'leri her adımda tekrar doğrula, boyut/süre limiti. Önce JSON-LD/OG; yetmezse metni LLM ile şemaya çevir.
- [x] **F3-3** `POST /products/parse-screenshot`: Vision modelinden **tek çağrıda** F3-1 şemasında JSON iste (şema doğrulama + 1 yeniden deneme). Görseli 1024px'e küçült.
- [x] **F3-4** Önbellek: `product_hash = sha256(normalized_url)` (ekran görüntüsünde görsel perceptual hash) → Redis 24 saat + `products` tablosu (kalıcı). `confidence` düşükse kullanıcıdan eksik alanı (kumaş/kalıp) elle girmesini iste.
- [x] **F3-5** Prompt'lar `backend/app/ai_engine/prompts/*.md` dosyalarında, sürümlü; kısa ve şema odaklı (token tasarrufu).
- [x] **F3-6** Kota/rate limit: kullanıcı başı günlük çözümleme limiti.

## Android
- [x] **F3-7** Share Intent: `ACTION_SEND` (`text/plain`, `image/*`) → ürün çözümleme ekranı. Giriş yoksa girişe yönlendir, sonra devam et.
- [x] **F3-8** Ürün onay ekranı: çözümlenen alanları düzenlenebilir göster (yanlış kumaş/kalıp düzeltme).

## Bitti kriterleri
Bir Trendyol/Hepsiburada ekran görüntüsü ve linki şemaya dönüşüyor; SSRF testleri (127.0.0.1, 169.254.169.254, yönlendirmeli, DNS rebinding) geçiyor; aynı ürün ikinci kez AI çağırmıyor.
