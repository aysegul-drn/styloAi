# Faz 6: Kombin Önerisi ve Dijital Gardırop
Ön koşul: Faz 3-4.

## Backend
- [ ] **F6-1** Kombin motoru: ana parça kategorisine göre 3 tamamlayıcı kategori (ayakkabı, çanta, alt/üst/dış giyim). Renk uyumu **kural tabanlı** (HSL: tamamlayıcı/analog/nötr tablo); LLM yalnızca arama sorgusu cümlelerini üretir.
- [ ] **F6-2** Pazaryeri yönlendirme: önce affiliate/resmi arama linki şablonları (`marketplaces.py` yapılandırması), "Mağazada İncele ↗" için derin link + web yedeği. Fiyat **iddia etme** (kanıt yoksa "fiyatı mağazada gör"). Affiliate varsa şeffaf bilgilendirme.
- [ ] **F6-3** `wardrobe_items` (ürün anlık görüntüsü, rapor, giydirme sonucu, not, favori) + `outfits`. CRUD, sayfalama, kullanıcı izolasyonu testi.
- [ ] **F6-4** Karşılaştırma: iki denemeyi yan yana getiren uç (veri döner, birleştirme istemcide).

## Android
- [ ] **F6-5** Kombin karuseli (görsel, renk uyumu etiketi, "Mağazada İncele ↗" → `Intent` ile pazaryeri uygulaması, yoksa tarayıcı).
- [ ] **F6-6** Dijital gardırop: Room ile çevrimdışı önbellek, favoriler, yan yana kıyas ekranı.

## Bitti kriterleri
Bir ürün için 3 kategori öneri linki üretilir ve açılır; gardırop çevrimdışı listelenir; kullanıcı izolasyonu testi yeşil.
