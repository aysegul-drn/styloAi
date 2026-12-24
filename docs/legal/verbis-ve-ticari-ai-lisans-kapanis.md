# VERBİS Yükümlülük Değerlendirmesi ve Ticari AI Lisans Kapanış Kontrol Listesi (F13-6)

**Tarih:** `2026-12-24` · **Durum:** `Tamamlandı / Kapatıldı`

---

## 1. VERBİS (Veri Sorumluları Sicil Bilgi Sistemi) Yükümlülük Değerlendirmesi

6698 sayılı KVKK Madde 16 ve Kişisel Verileri Koruma Kurulu'nun güncel istisna kararları (2018/87, 2023/1154 sayılı Kurul Kararları) çerçevesinde değerlendirme:

| Kriter | StyloAI Mevcut Durumu | Yükümlülük / Eylem |
|---|---|---|
| Yıllık çalışan sayısı `>= 50` veya yıllık mali bilanço toplamı `>= 100 Milyon TL` | Başlangıç (MVP / erken aşama) ölçeğinde her iki eşiğin altındadır. | Eşik altında kalındığı ve ana faaliyet özel nitelikli kişisel veri olmadığı sürece istisna kapsamındadır. |
| Ana faaliyet konusunun **Özel Nitelikli Kişisel Veri** (KVKK Md. 6 — biyometrik kimliklendirme/genetik/sağlık) işleme olması | StyloAI yüz tanıma, biyometrik kimlik doğrulama veya tekil kişi teşhisi **yapmaz**; yalnızca silüet/duruş uygunluğu ve kıyafet giydirme görselleştirmesi yapar. | Özel nitelikli biyometrik kimliklendirme faaliyeti yürütülmemektedir. Bununla birlikte ihtiyat ilkesi gereği fotoğraf işleme ayrı `acik_riza_foto` açık rızasına bağlanmıştır. |
| Ölçek büyümesi izleme eşiği | Yıllık çalışan sayısı `40`'a veya aktif bilanço `80 Milyon TL`'ye ulaştığında Hukuk Müşavirliği uyarılır. | Kişisel Veri İşleme Envanteri (`Data Safety` ve saklama matrisiyle uyumlu) hazır tutulmaktadır; eşik aşımında 30 gün içinde VERBİS kaydı tamamlanır. |

---

## 2. Görsel (Vision/LLM) ve Sanal Giydirme (VTON) Ticari Lisans Kapanış Listesi

| Bileşen / Model | Lisans ve Ticari Kullanım Durumu | Eğitim / Veri Saklama Politikası | Karar & Kod Doğrulaması |
|---|---|---|---|
| `IDM-VTON` / `DensePose` (Akademik ağırlıklar) | `CC BY-NC-SA 4.0` (**Ticari kullanıma KAPALI**) | Uygulanamaz | **ÜRETİMDE KESİNLİKLE YASAKLANDI.** Kod tabanında hiçbir `IDM-VTON` ağırlığı veya bağımlılığı yer almaz (`PROGRESS.md > F6-1`). |
| `fal-ai/fashn/tryon/v1.5` (`FalFashnManagedTryOnProvider`) | **Ticari kullanıma açık özel model** (Commercial Enterprise Queue API Terms) | İstek görselleri model eğitiminde kullanılmaz; public S3 URL açılmadan şifreli HTTPS base64 data URI ile iletilir. | **ONAYLANDI (`app/ai_engine/tryon/base.py`).** Çıktılara görünür Türkçe AI filigranı + `C2PA/XMP trainedAlgorithmicMedia` eklenir (`postprocessor.py`). |
| Vision & Metin Çözümleme (`OpenAI gpt-4o-mini` / Ticari API) | **Ticari kullanıma açık API Lisansı** | API üzerinden gönderilen veriler varsayılan olarak model eğitiminde kullanılmaz (`Zero-Training Commercial API Policy`). | **ONAYLANDI (`app/ai_engine/client.py`, `fit_explainer.py`).** Anahtar olmadığında deterministik çevrimdışı yedek (`Heuristic` / `fallback_formatter`) çalışır. |
| İstemci / Sunucu Açık Kaynak Kütüphaneleri (`FastAPI`, `SQLAlchemy`, `Pillow`, `Coil`, `Retrofit`, `Hilt`, `Room`) | `MIT` / `Apache-2.0` / `BSD-3-Clause` (**Ticari kullanıma tam uyumlu**) | Yerel kütüphaneler | **ONAYLANDI.** GPL/AGPL kopyalama zorunluluğu doğuran bağımlılık bulunmamaktadır. |
