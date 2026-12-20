# Faz 5: Yapay Zekâ Gerekçe Sentezi ve Beden Uyum Raporu Ekranı
Ön koşul: Faz 4.
Hedef: Faz 4 motorunun teknik çıktısını kapsayıcı Türkçe rapora dönüştürüp önbelleklemek ve Android'de etkileşimli beden/kalıp raporu deneyimini sunmak.

## İlke
LLM beden veya skor seçmez; yalnızca Faz 4'ün ürettiği yapılandırılmış JSON sonucunu **vücut yargılamayan**, yapıcı bir Türkçe ile açıklar. LLM erişilemezse bile şablon tabanlı yedek metinle rapor kesintisiz döner.

## Backend
- [x] **F5-1** Sözleşme güncellemesi (`docs/openapi.yaml`): `POST /api/v1/fit/report` (senkron rapor üretimi/getirme), `GET /api/v1/fit/reports/{report_id}` ve `POST /api/v1/fit/reports/{report_id}/feedback` (`fit_feedback: too_small | ideal | too_large`, isteğe bağlı bölge notu) şemalarını tanımla.
- [x] **F5-2** Veritabanı modeli ve Alembic migration'ı (`fit_reports` ve `fit_feedbacks`): `id, user_id, product_hash, profile_version, recommended_size, alternative_size, is_estimated_chart, score, region_fit_json, reasons_json, warnings_json, prompt_version, created_at`.
- [x] **F5-3** Gerekçe prompt'u ve LLM adaptörü (`backend/app/ai_engine/prompts/fit_explanation_v1.md`): girdi yalnızca motorun kısa JSON özetidir (ham kullanıcı fotoğrafı gönderilmez). Çıktı 3 zorunlu Türkçe bölüm içerir: `why_it_fits[]` ("Neden Yakışır"), `watch_outs[]` ("Dikkat Edilmesi Gerekenler"), `size_advice` ("Beden Tavsiyesi").
- [x] **F5-4** Etik dil muhafızı ve şablon yedeği (`tone_guard.py` & `fallback_formatter.py`): kilo/diyet/vücut yargılayıcı yasaklı ifadeleri denetle; ihlal, şema hatası veya sağlayıcı zaman aşımında (`>4 sn`) motor kodlarından deterministik Türkçe cümle üreten şablon yedeğine otomatik düş.
- [x] **F5-5** Çok katmanlı rapor önbelleği: `(user_id, profile_version, product_hash)` anahtarıyla Redis (`7 gün TTL`) + PostgreSQL kalıcı kayıt. Kullanıcı ölçü profilini güncellemedikçe aynı ürün için ikinci kez LLM çağrılmaz.
- [x] **F5-6** Backend testleri (`backend/tests/test_fit_report_faz5.py`): önbellek isabeti (ikinci çağrıda `0` LLM isteği), LLM hata/timeout durumunda şablon fallback çalışması, yasaklı kelime filtresi, eksik ölçü hatası ve geri bildirim kaydı testleri.

## Android
- [x] **F5-7** Veri ve durum katmanı (`FitApiService`, `FitRepository`, `FitReportViewModel`): rapor yükleme, `MISSING_BODY_MEASUREMENTS` durumunda eksik ölçü tamamlama sayfasına yönlendirme, beden geri bildirimi gönderme ve `FitReportViewModelTest` birim testleri.
- [x] **F5-8** Beden Uyum Raporu ekranı (Compose M3):
  - Orman yeşili / toprak paletine uyumlu animasyonlu `0–100` uyum skoru halkası ve tahmini tablo rozeti (`is_estimated_chart`),
  - Önerilen ve alternatif beden seçici çipler (beden değiştirildiğinde bölgesel bolluk/darlık çubuklarının güncellenmesi),
  - Bölgesel uyum barları (Göğüs, Bel, Basen, Boy/Paça) ve ikonlu cam efektli gerekçe/uyarı kartları.
- [x] **F5-9** Eylem köprüleri: rapor alt barında `"Üzerimde Gör (Sanal Kabin)"` birincil aksiyonu (Faz 8'e geçiş) ve satın alma/deneme sonrası `"Kalıp Nasıldı?"` hızlı geri bildirim çubuğu.

## Bitti kriterleri
Önbellekli rapor yanıt süresi `<200 ms`, önbelleksiz ilk rapor `<2 sn`; LLM kapatıldığında fallback rapor hatasız dönüyor; Android `FitReportViewModel` testleri yeşil ve rapor ekranında hiçbir vücut yargılayıcı ifade bulunmuyor.
