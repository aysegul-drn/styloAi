# Faz 10: Dijital Gardırop, Çevrimdışı Senkronizasyon ve Yan Yana Kıyaslama
Ön koşul: Faz 5 + Faz 8 + Faz 9.
Hedef: Kullanıcının incelediği ürünleri, beden raporlarını, sanal giydirme çıktılarını ve kombinlerini çevrimdışı erişilebilir kişisel gardırobunda saklaması ve iki ürünü yan yana kıyaslayabilmesi.

## Backend
- [ ] **F10-1** Veri modelleri ve Alembic migration'ı (`wardrobe_items` ve `saved_outfits`):
  - `wardrobe_items`: `id (UUID), user_id, product_hash, product_snapshot_json, fit_report_id?, latest_tryon_job_id?, personal_note, season_tag, is_favorite, created_at, updated_at`,
  - `saved_outfits`: `id (UUID), user_id, title, anchor_wardrobe_item_id, suggestions_snapshot_json, occasion, is_favorite, created_at`.
- [ ] **F10-2** Gardırop CRUD ve sayfalama uçları (`docs/openapi.yaml` + FastAPI):
  - `POST /api/v1/wardrobe` (aynı kullanıcıda aynı `product_hash` varsa çoğaltmak yerine mevcut kaydı güncelle/zenginleştir — upsert),
  - `GET /api/v1/wardrobe` (kategori, `is_favorite`, `season_tag` filtreleri ve cursor tabanlı sayfalama),
  - `PATCH /api/v1/wardrobe/{item_id}` (favori, not, sezon etiketi güncelleme) ve `DELETE /api/v1/wardrobe/{item_id}`.
- [ ] **F10-3** Kayıtlı kombin uçları: `POST /api/v1/outfits/saved`, `GET /api/v1/outfits/saved`, `DELETE /api/v1/outfits/saved/{outfit_id}`.
- [ ] **F10-4** Yan yana kıyaslama ucu (`GET /api/v1/wardrobe/compare?left_id=...&right_id=...`): iki gardırop öğesinin ürün özetini, uyum skorunu, önerilen bedenini, bölgesel ölçü farklarını, kumaş uyarılarını ve mevcutsa taze `15 dk` presigned VTON görsel URL'lerini tek JSON yanıtında döndür (görsel birleştirme sunucuda değil istemcide yapılır).
- [ ] **F10-5** Kullanıcı izolasyonu ve KVKK silme entegrasyonu (`backend/tests/test_wardrobe_faz10.py`): Kullanıcı A'nın Kullanıcı B'ye ait gardırop, kombin veya kıyas uçlarına erişiminde `404/403` (IDOR) testleri; `DELETE /api/v1/users/me` ve `DELETE /api/v1/users/me/data` çağrılarında tüm gardırop/kombin kayıtlarının kaskad silindiğinin doğrulanması.

## Android
- [ ] **F10-6** Çevrimdışı öncelikli (Offline-First) Room veritabanı (`WardrobeDatabase`, `WardrobeItemEntity`, `SavedOutfitEntity`, `WardrobeDao`): metin tabanlı ürün, beden skoru, önerilen beden ve kullanıcı notlarını yerelde sakla; ağ yokken gardırobu anında Room'dan listele, ağ geldiğinde sunucuyla senkronize et (`WardrobeRepository`).
- [ ] **F10-7** Dijital Gardırop ekranı (Compose M3): kategori filtre çipleri (`Tümü, Üst, Alt, Elbise, Dış Giyim, Favoriler`), kayıtlı kombinler sekmesi, favori yıldızlama, kişisel not düzenleme alt sayfası ve kaydırarak silme (geri al `Snackbar` destekli).
- [ ] **F10-8** Yan Yana Kıyaslama (Side-by-Side Compare) ekranı: gardıroptan seçilen iki aday ürünü iki sütunlu düzende **Uyum Skoru**, **Önerilen Beden**, **Kumaş & Mevsim Uyarıları** ve varsa **Sanal Kabin Görünümü** satırlarıyla karşılaştıran karar ekranı.
- [ ] **F10-9** Android birim testleri (`WardrobeViewModelTest` & `CompareViewModelTest`): çevrimdışı önbellekten okuma, favori iyimser güncelleme (optimistic update) + hata geri alma (rollback) ve iki ürün kıyas seçim mantığı testleri.

## Bitti kriterleri
Gardırop uçak modunda (çevrimdışı) tam listeleniyor ve rapor özetlerini açıyor; iki ürün yan yana kıyaslanabiliyor; kullanıcı izolasyonu (IDOR) ve veri silme kaskad testleri `%100` yeşil.
