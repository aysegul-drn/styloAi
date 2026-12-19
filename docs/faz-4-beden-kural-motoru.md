# Faz 4: Deterministik Beden ve Kalıp Kural Motoru (VTON Öncesi Çekirdek)
Ön koşul: Faz 2 + Faz 3.
Hedef: Sıfır LLM maliyetiyle çalışan, tamamen tekrarlanabilir (deterministik) beden eşleştirme, uyum skoru (0–100) ve kumaş/kesim uyarı motoru.

## İlke
Beden önerisi ve uyum skoru **asla** LLM çıkarımına bırakılmaz. Aynı `(kullanıcı_ölçüleri, ürün_şeması)` girdisi her çağrıda milimetrik olarak aynı bedeni, skoru ve teknik uyarıları üretir.

## Backend
- [x] **F4-1** Kategori ve ölçü eşleştirme matrisi (`backend/app/services/fit/categories.py`): `upper`, `lower`, `dress`, `outerwear` kategorileri için birincil ve ikincil kontrol ölçülerini (`chest_cm`, `waist_cm`, `hip_cm`, `shoulder_cm`, `inseam_cm`, `height_cm`) tanımla. Ürün beden tablosu (`size_chart`) eksik veya kısmi geldiğinde TR/EU standart beden tablosuna düşen (`is_estimated_chart: true` bayraklı) yedek mekanizma kur.
- [x] **F4-2** Saf kural motoru (`backend/app/services/fit/fit_engine.py` — ağ/DB/LLM bağımsız): ürün beden tablosu × kullanıcı ölçüleri üzerinden her aday beden (`XS..3XL` veya sayısal `34..48`) için bölge bazlı fark vektörünü (`delta_cm = garment_cm - body_cm`) hesapla.
- [x] **F4-3** Kalıp ve esneklik tolerans modeli: ürün kalıbına göre konfor payı aralıklarını (`slim: -2..+1 cm`, `regular: +1..+5 cm`, `oversize: +6..+14 cm`) ve kumaş esneklik katsayısını (`stretch: none=0 cm`, `low=+2 cm`, `high=+5 cm`) hesaba katarak her bölgeye `tight | ideal | relaxed | loose` etiketi ata.
- [x] **F4-4** Beden karar algoritması: dar bölge cezası yüksek (fermuar/düğme kapanmama riski) asimetrik kayıp fonksiyonuyla birincil önerilen bedeni (`recommended_size`) ve iki beden arasında kalan durumlar için alternatif bedeni (`alternative_size` + teknik neden kodu, örn. `BETWEEN_SIZES_CHEST_WAIST`) seç.
- [x] **F4-5** Belgeli uyum skoru formülü (`backend/app/services/fit/scoring.py`): `0–100` arası tam sayı skor = **Ölçü Uyumu (%60)** + **Vücut Tipi (`body_shape_type`) × Kesim/Yaka/Bel Yüksekliği Uyumu (%25)** + **Boy / Ürün Uzunluğu Oranı (%15)**. Ağırlıklar ve ceza eğrileri modül başında belgeli sabitlerde tutulur.
- [x] **F4-6** Kumaş, mevsim ve boy uyarı kuralları (`backend/app/services/fit/warnings_engine.py`):
  - Sentetik yoğunluğu (`polyester + acrylic + polyamide >= %70` → sıcak havada terletme uyarısı),
  - İnce/açık renk dokuma (iç gösterme riski),
  - Esnemez doğal lif (`%100 pamuk / keten / viskon` + `stretch=none` → yıkamada çekme payı uyarısı),
  - Boy-uzunluk izdüşümü (`height_cm` ve `inseam_cm` üzerinden etek/paça bitiş noktasının `diz üstü / midi / bilek / yere değme` tahmini).
- [x] **F4-7** Eksik ölçü doğrulayıcı: ürün kategorisinin gerektirdiği zorunlu ölçü kullanıcı profilinde yoksa standart hata zarfıyla `MISSING_BODY_MEASUREMENTS` kodu ve eksik alan listesini (`missing_fields: ["hip_cm"]`) döndüren doğrulama katmanı.
- [x] **F4-8** Birim test paketi (`backend/tests/test_fit_engine_faz4.py`): 5 vücut tipi (`hourglass`, `pear`, `apple`, `rectangle`, `inverted_triangle`) × farklı kalıp (`slim/regular/oversize`), esneklik, sınır değer, eksik beden tablosu fallback ve iki beden arası durumlarını kapsayan **en az 25 parametrik `pytest` senaryosu**.

## Bitti kriterleri
Aynı girdi her çalıştırmada birebir aynı `recommended_size`, `score` ve `warning_codes` çıktısını üretiyor; 25+ birim testi `%100` deterministik ve yeşil; tek hesaplama çağrısı CPU'da `<5 ms` sürüyor.
