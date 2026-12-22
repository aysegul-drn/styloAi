# Faz 9: Kural Tabanlı Kombin Motoru ve Pazaryeri Yönlendirme
Ön koşul: Faz 3 + Faz 4–5.
Hedef: İncelenen ana ürüne renk, doku, mevsim ve stil açısından uyumlu 3 tamamlayıcı kategori önermek ve kullanıcıyı yasal/şeffaf biçimde pazaryerine yönlendirmek.

## İlke
Renk ve kategori uyumu **deterministik kural motoru** ile belirlenir; LLM yalnızca pazaryerinde aranabilir doğal Türkçe sorgu ifadelerini üretir. Yoğun pazaryeri kazıması (scraping) ve kanıtsız fiyat iddiası **kesinlikle yoktur**.

## Backend
- [x] **F9-1** Kategori tamamlama matrisi (`backend/app/services/outfits/outfit_rules.py`): ana parça kategorisine göre 3 tamamlayıcı yuva seçimi (`upper → lower + shoes + bag/outerwear`; `lower → upper + shoes + bag/outerwear`; `dress → shoes + bag + outerwear`; `outerwear → upper + lower + shoes`) ile mevsim (`yaz/kış/mevsimlik`) ve ortam (`casual | office | evening`) filtre kuralları.
- [x] **F9-2** Deterministik HSL renk uyumu motoru (`backend/app/services/outfits/color_harmony.py`): ürün çözümlemeden (Faz 3) gelen baskın rengi HSL uzayına dönüştür; tamamlayıcı (`complementary`), komşu (`analogous`), ton-sür-ton (`monochromatic`) ve zamansız kapsül nötr (`ekru, siyah, lacivert, vizon, toprak`) kurallarıyla her tamamlayıcı yuva için hedef renk paleti + Türkçe uyum etiketi (örn. `"Toprak & Ekru Nötr Dengesi"`) üret.
- [x] **F9-3** LLM arama sorgusu ve stil notu üreteci (`backend/app/ai_engine/prompts/outfit_query_v1.md`): girdi yalnızca `(ana_ürün_özeti, hedef_yuvalar, hedef_renkler, ortam)` JSON'udur; çıktı her yuva için pazaryeri aramasına optimize 3–6 kelimelik Türkçe arama sorgusu (örn. `"yüksek bel ekru keten bol paça pantolon"`) ve 1 cümlelik kombin gerekçesidir. `(product_hash, occasion)` anahtarıyla Redis'te `7 gün` önbellekle.
- [x] **F9-4** Pazaryeri ve affiliate bağlantı şablonları (`backend/app/services/outfits/marketplaces.py`):
  - Trendyol, Hepsiburada vb. desteklenen mağazalar için yapılandırılabilir resmi arama URL'si ve varsa affiliate/ortaklık parametre şablonları,
  - Android uygulama derin bağlantısı (`app_deep_link`) + tarayıcı yedeği (`web_fallback_url`),
  - Fiyat politikası: canlı stok/fiyat çekilmediğinden fiyat uydurma; `price_display: "Fiyatı mağazada gör"` sabit kuralı ve affiliate aktifse `is_affiliate: true` + Türkçe şeffaflık bildirimi.
- [x] **F9-5** Sözleşme ve uç nokta (`docs/openapi.yaml` + `POST /api/v1/outfits/recommend`): ana `product_hash` (veya ürün şeması) ve `occasion` parametresiyle 3 tamamlayıcı öneri kartı döndür; LLM erişilemezse kural motorunun renk + kategori adıyla şablon arama sorgusuna düş.
- [x] **F9-6** Birim ve entegrasyon testleri (`backend/tests/test_outfit_engine_faz9.py`): HSL renk uyumu hesapları, 4 ana kategori için yuva seçimi, URL kodlama/affiliate etiketi doğrulaması ve önbellek isabeti testleri.

## Android
- [x] **F9-7** Kombin veri katmanı ve `OutfitRecommendViewModel`: ortam seçici çipler (`Günlük / Ofis / Davet`), önbellekli durum yönetimi ve `OutfitRecommendViewModelTest` birim testleri.
- [x] **F9-8** Kombin Karuseli (Compose M3): renk uyumu renk noktası + Türkçe uyum etiketi, stil ipucu, affiliate şeffaflık rozeti ve `"Mağazada İncele ↗"` aksiyonu (`Intent.ACTION_VIEW` ile ilgili pazaryeri uygulaması kuruluysa doğrudan uygulamada, değilse Chrome Custom Tabs / tarayıcıda açma).

## Bitti kriterleri
Her ana ürün kategorisi için 3 tamamlayıcı öneri ve geçerli mağaza arama bağlantısı üretiliyor; affiliate şeffaflık etiketi ve kanıtsız fiyat göstermeme kuralı doğrulanmış; Android yönlendirme `Intent` akışı ve testler yeşil.
