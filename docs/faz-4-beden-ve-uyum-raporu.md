# Faz 4: Gerekçeli Beden ve Kalıp Uyum Raporu (VTON'dan ÖNCE)
Ön koşul: Faz 2 + 3. Bu faz tek başına değer üretir ve ucuzdur.

## Backend
- [ ] **F4-1** Kural motoru `fit_engine.py` (LLM yok): ürün beden tablosu × kullanıcı ölçüleri → her beden için farklar (cm), kalıba göre pay (slim -2..0, regular 0..+4, oversize +6..), esneklik toleransı (`stretch`), **önerilen beden + alternatif**. Birim testli.
- [ ] **F4-2** Uyum skoru (0-100) formülü dosyada belgeli: ölçü uyumu %60, vücut tipi/kesim uyumu %25, boy/uzunluk %15. Skor LLM'den GELMEZ.
- [ ] **F4-3** Uyarı kuralları: kumaş (sentetik/terletir, ince/iç gösterir, esnemez/çeker), mevsim, boy-uzunluk (etek/paça ucu nerede biter).
- [ ] **F4-4** LLM yalnızca **gerekçe metni** üretir: girdi = motorun JSON sonucu (kısa), çıktı = 3 bölüm ("Neden yakışır", "Dikkat", "Beden tavsiyesi"), Türkçe, yargılamayan ton. Önbellek: `(profile_version, product_hash)`.
- [ ] **F4-5** `POST /fit/report` (senkron, hızlı) → rapor JSON. Ölçü eksikse hangi ölçünün eksik olduğunu söyle.
- [ ] **F4-6** Örnek çıktı sözleşmede: `recommended_size: "M"`, `score: 92`, `reasons[]`, `warnings[]`.

## Android
- [ ] **F4-7** Rapor ekranı: Akıllı gerekçe kartları (ikonlu), beden seçici, skor göstergesi.

## Bitti kriterleri
Aynı girdi → her zaman aynı beden/skor; en az 15 birim test senaryosu; rapor <2 sn (LLM önbellekliyse).
