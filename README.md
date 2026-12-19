# StyloAI

**Yapay Zekâ Destekli Kişisel Stil, Beden Uyumu ve Sanal Giydirme (Virtual Try-On) Asistanı**

![Platform](https://img.shields.io/badge/Platform-Android%20(minSdk%2026)-1B4332?style=flat-square&logo=android&logoColor=white)
![Kotlin](https://img.shields.io/badge/Android-Kotlin%20%7C%20Jetpack%20Compose-7F52FF?style=flat-square&logo=kotlin&logoColor=white)
![Backend](https://img.shields.io/badge/Backend-FastAPI%20%7C%20Python%203.11-009688?style=flat-square&logo=fastapi&logoColor=white)
![Database](https://img.shields.io/badge/Data-PostgreSQL%20%7C%20Redis-336791?style=flat-square&logo=postgresql&logoColor=white)
![API](https://img.shields.io/badge/API-OpenAPI%20Contract--First-6BA539?style=flat-square&logo=openapiinitiative&logoColor=white)

StyloAI, çevrim içi kıyafet alışverişindeki **"Acaba üzerimde nasıl durur ve hangi bedeni almalıyım?"** belirsizliğini ortadan kaldıran uçtan uca bir mobil stil danışmanıdır. Kullanıcının vücut ölçüleri ve tam boy fotoğrafı ile e-ticaret pazaryerlerindeki (Trendyol, Hepsiburada vb.) ürün bağlantılarını veya ekran görüntülerini birleştirerek **gerekçeli beden/kalıp analizi**, **gerçekçi sanal giydirme (VTON)** ve **satın alınabilir kombin önerileri** üretir.

---

## Ekip Üyeleri

| Adı Soyadı | Öğrenci Numarası |
| :--- | :--- |
| **Ayşegül Duran** | `25019921045` |
| **Semina Kılınç** | `25019921951` |
| **Özlem Arslan** | `25019921035` |

---

## İçindekiler

- [Ekip Üyeleri](#ekip-üyeleri)
- [Öne Çıkan Özellikler](#öne-çıkan-özellikler)
- [Sistem Mimarisi](#sistem-mimarisi)
- [Teknoloji Yığını](#teknoloji-yığını)
- [Tasarım İlkeleri ve Gizlilik (KVKK)](#tasarım-ilkeleri-ve-gizlilik-kvkk)
- [Monorepo Dizin Yapısı](#monorepo-dizin-yapısı)
- [Geliştirme Yol Haritası (Faz 0 – Faz 14)](#geliştirme-yol-haritası-faz-0--faz-14)
  - [Zaman Çizelgesi ve Görev Dağılımı (Gantt Şeması)](#zaman-çizelgesi-ve-görev-dağılımı-gantt-şeması)
- [Hızlı Başlangıç](#hızlı-başlangıç)
- [Branch ve Geliştirme Akışı](#branch-ve-geliştirme-akışı)

---

## Öne Çıkan Özellikler

1. **Paylaşım Öncelikli Ürün Çözümleme (`Share Intent`)**
   - Pazaryeri uygulamalarından paylaşılan ürün bağlantısı veya ekran görüntüsü üzerinden ürün görseli, kategori, kumaş/kesim bilgisi ve beden tablosunu otomatik olarak yapılandırılmış veriye dönüştürür.
2. **Deterministik Beden ve Kalıp Raporu**
   - Beden tahmini rastgele dil modeli çıkarımına bırakılmaz: kural motoru kullanıcı ölçüleri ile ürün kalıbını matematiksel olarak eşleştirir; büyük dil modeli (LLM) yalnızca sonucu anlaşılır ve yapıcı bir Türkçe ile açıklar.
3. **Sanal Giydirme (Virtual Try-On / VTON)**
   - Seçilen ürünü kullanıcının tam boy fotoğrafı üzerinde görselleştirir ve **Önce / Sonra** kaydırıcısı ile detaylı karşılaştırma sunar.
4. **Akıllı Kombin ve Dijital Gardırop**
   - İncelenen parçayla renk, doku ve stil açısından uyumlu tamamlayıcı ürünler ile kullanıcının mevcut gardırobuna uygun kombin alternatifleri önerir.

---

## Sistem Mimarisi

```mermaid
flowchart LR
    subgraph Android["Android İstemci (Kotlin / Compose)"]
        UI["Compose M3 Arayüz"]
        Share["Share Intent / Fotoğraf Seçici"]
        LocalDB["Room & Encrypted DataStore"]
    end

    subgraph Backend["FastAPI Backend (Python 3.11)"]
        API["REST API (OpenAPI Sözleşmeli)"]
        RuleEngine["Deterministik Beden Kural Motoru"]
        Worker["Asenkron İş Kuyruğu (Celery / ARQ)"]
    end

    subgraph Infra["Veri ve Depolama"]
        PG[("PostgreSQL")]
        RD[("Redis Önbellek & Kuyruk")]
        S3[("Private Object Storage (R2 / S3)")]
    end

    subgraph AI["AI Adaptör Katmanı"]
        Vision["VisionProvider (Gemini / GPT-4o)"]
        VTON["TryOnProvider (Managed VTON API)"]
    end

    Share --> UI
    UI <--> LocalDB
    UI <-->|"HTTPS / JSON"| API
    API --> RuleEngine
    API <--> PG
    API <--> RD
    API <-->|"15 dk Presigned URL"| S3
    API --> Worker
    Worker --> Vision
    Worker --> VTON
```

---

## Teknoloji Yığını

| Katman | Teknolojiler | Açıklama |
| :--- | :--- | :--- |
| **Android** | Kotlin, Jetpack Compose (M3), Hilt, Navigation-Compose, Retrofit + Moshi, Coil, Room, CameraX, Photo Picker | `minSdk 26`, MVVM / Clean Architecture, güvenli yerel oturum yönetimi |
| **Backend API** | Python 3.11, FastAPI, Async SQLAlchemy 2.0, Alembic, Pydantic v2 | Tam asenkron G/Ç, tek tip hata zarfı ve `request_id` izlenebilirliği |
| **Kuyruk & Önbellek** | Redis, Celery / ARQ | Uzun süren görüntü çözümleme ve VTON görevlerinin arka planda işlenmesi |
| **Veritabanı & Depolama** | PostgreSQL, Cloudflare R2 / AWS S3 (Yerelde MinIO) | Tamamen özel (private) bucket yapısı ve kısa ömürlü imzalı URL'ler |
| **Yapay Zekâ** | `VisionProvider` (Gemini / GPT-4o), `TryOnProvider` (Yönetilen VTON API) | Sağlayıcıdan bağımsız adaptör mimarisi ve yapılandırılmış JSON çıktıları |
| **Kalite & Gözlem** | Ruff, Pytest, JUnit, GitHub Actions, Sentry | Otomatik lint/birim test süreçleri, `/health` kontrolü ve yapılandırılmış loglama |

---

## Tasarım İlkeleri ve Gizlilik (KVKK)

- **Sözleşme Öncelikli (Contract-First):** Tüm uç nokta ve şema değişiklikleri kodlamadan önce `docs/openapi.yaml` üzerinde tanımlanır.
- **Maliyet ve Kota Yönetimi:** Görseller yapay zekâ servislerine iletilmeden önce maksimum `1024px` boyuta optimize edilir; `(foto_hash, urun_hash)` anahtarıyla sonuçlar önbelleklenir ve kullanıcı bazlı günlük/aylık VTON kotaları uygulanır.
- **Mahremiyet ve KVKK Uyumu:**
  - Kullanıcı fotoğrafları ve vücut ölçüleri **asla loglanmaz** ve herkese açık (public) URL üretilmez.
  - Kayıt aşamasında **18+ yaş doğrulaması**, aydınlatma metni ve yurt dışı AI işleme süreçleri için açık rıza mekanizmaları uygulanır.
  - Uygulama içi ve web üzerinden tek adımda hesap ve tüm biyometrik/görsel verileri kalıcı silme hakkı sunulur.
- **Kapsayıcı Dil ve Görsel Kimlik:** Rapor dili vücut yargılayıcı ifadeler içermez; yalnızca kıyafet-kalıp uyumuna odaklanır. Arayüzde Orman Yeşili (`#1B4332`), Toprak (`#6F4E37`) ve Kırık Beyaz (`#FAF9F6`) paletiyle `WCAG AA` kontrast ve minimum `48dp` dokunma alanı standartları gözetilir.

---

## Monorepo Dizin Yapısı

```text
styloAi/
├── android/                 # Kotlin & Jetpack Compose Android uygulaması (Faz 0+)
├── backend/                 # FastAPI servisi, Alembic migration'ları ve Docker ortamı (Faz 0+)
├── docs/                    # Mimari tasarım, OpenAPI sözleşmesi ve faz bazlı uygulama planları
│   ├── assets/              # Dokümantasyon görselleri ve Gantt zaman çizelgesi
│   ├── 00-ozet-ve-mimari.md
│   ├── PROGRESS.md          # Aktif geliştirme durumu ve teknik kararlar kaydı
│   └── faz-0..14-*.md       # Faz bazlı görev ve kabul kriterleri
├── .agent/                  # Otomasyon ve faz başlatma iş akışları
├── AGENTS.md                # Kodlama standartları ve çalışma kuralları
└── README.md
```

---

## Geliştirme Yol Haritası (Faz 0 – Faz 14)

Proje, en yüksek kullanıcı değerini en düşük operasyonel maliyetle erken aşamada doğrulayacak ve tek oturumda odaklanmış ilerlemeye olanak tanıyacak şekilde on beş sıralı faza bölünmüştür:

| Faz | Odak Alanı | Doküman |
| :--- | :--- | :--- |
| **Faz 0** | Monorepo iskeleti, Docker (`postgres`, `redis`, `minio`), OpenAPI sözleşmesi, Android temel kurulum ve CI | [docs/faz-0-hazirlik.md](docs/faz-0-hazirlik.md) |
| **Faz 1** | Kimlik doğrulama (Auth), KVKK açık rıza akışları, güvenli oturum ve temel altyapı | [docs/faz-1-altyapi-ve-kimlik.md](docs/faz-1-altyapi-ve-kimlik.md) |
| **Faz 2** | Kullanıcı ölçü profili, tam boy fotoğraf yükleme (private storage) ve vücut analizi | [docs/faz-2-profil-ve-vucut-analizi.md](docs/faz-2-profil-ve-vucut-analizi.md) |
| **Faz 3** | Pazaryeri `Share Intent`, ekran görüntüsü ve bağlantıdan yapılandırılmış ürün çözümleme | [docs/faz-3-urun-cozumleme.md](docs/faz-3-urun-cozumleme.md) |
| **Faz 4** | Deterministik beden eşleştirme kural motoru, uyum skoru (0–100) ve kumaş/kesim uyarı kuralları | [docs/faz-4-beden-kural-motoru.md](docs/faz-4-beden-kural-motoru.md) |
| **Faz 5** | LLM destekli kapsayıcı Türkçe gerekçe sentezi, rapor önbelleği ve Android Beden Uyum Raporu ekranı | [docs/faz-5-uyum-raporu-ve-arayuz.md](docs/faz-5-uyum-raporu-ve-arayuz.md) |
| **Faz 6** | Sanal giydirme (VTON) sağlayıcı adaptörü, kıyafet görseli ön işleme ve SSE destekli asenkron kuyruk | [docs/faz-6-vton-altyapi-ve-kuyruk.md](docs/faz-6-vton-altyapi-ve-kuyruk.md) |
| **Faz 7** | VTON atomik kota/iade muhasebesi, tekilleştirme önbelleği, AI filigranı ve içerik güvenliği | [docs/faz-7-vton-kota-ve-guvenlik.md](docs/faz-7-vton-kota-ve-guvenlik.md) |
| **Faz 8** | Android **Sihirli Kabin**, Önce/Sonra kaydırıcı, arka plan bildirimleri ve AI içerik bildirme | [docs/faz-8-sihirli-kabin-arayuzu.md](docs/faz-8-sihirli-kabin-arayuzu.md) |
| **Faz 9** | Deterministik HSL renk/kategori kombin motoru ve şeffaf pazaryeri/affiliate derin link yönlendirme | [docs/faz-9-kombin-motoru-ve-pazaryeri.md](docs/faz-9-kombin-motoru-ve-pazaryeri.md) |
| **Faz 10** | Dijital gardırop, Room ile çevrimdışı senkronizasyon, kayıtlı kombinler ve yan yana ürün kıyaslama | [docs/faz-10-dijital-gardirop-ve-kiyas.md](docs/faz-10-dijital-gardirop-ve-kiyas.md) |
| **Faz 11** | Yük testi, PostgreSQL indeks optimizasyonu, devre kesici (circuit breaker) ve AI maliyet/bütçe panosu | [docs/faz-11-performans-ve-dayaniklilik.md](docs/faz-11-performans-ve-dayaniklilik.md) |
| **Faz 12** | Karanlık tema, `WCAG AA` erişilebilirlik, Türkçe kaynak temizliği, Baseline Profile ve `FLAG_SECURE` | [docs/faz-12-android-cila-ve-erisilebilirlik.md](docs/faz-12-android-cila-ve-erisilebilirlik.md) |
| **Faz 13** | OWASP ASVS/IDOR güvenlik taramaları, sıfır-PII kanıtı, KVKK metinleri ve web hesap silme kapısı | [docs/faz-13-guvenlik-ve-kvkk-uyumu.md](docs/faz-13-guvenlik-ve-kvkk-uyumu.md) |
| **Faz 14** | Üretim ortamı, imzalı `.aab` CI/CD, Google Play Console onayları, kapalı beta kalibrasyonu ve lansman | [docs/faz-14-test-ve-play-yayin.md](docs/faz-14-test-ve-play-yayin.md) |

### Zaman Çizelgesi ve Görev Dağılımı (Gantt Şeması)

Faz 4 – Faz 14 geliştirme süreci ile test ve ayağa kaldırma aşamasının ekip içi görev dağılımı ve takvimi (19 – 29 Aralık 2026):

![Stil Danışmanı (StyloAI) Güncellenmiş Gantt Şeması (19 – 29 Aralık 2026)](docs/assets/gantt-semasi.png)

| Aşama / Faz | Sorumlu | Tarih |
| :--- | :--- | :--- |
| **Faz 4** | Semina Kılınç | 19 Aralık 2026 (Cumartesi) |
| **Faz 5** | Özlem Arslan | 20 Aralık 2026 (Pazar) |
| **Faz 6 ve Faz 7** | Ayşegül Duran | 21 Aralık 2026 (Pazartesi) |
| **Faz 8 ve Faz 9** | Semina Kılınç | 22 Aralık 2026 (Salı) |
| **Faz 10 ve Faz 11** | Özlem Arslan | 23 Aralık 2026 (Çarşamba) |
| **Faz 12 ve Faz 13** | Ayşegül Duran | 24 Aralık 2026 (Perşembe) |
| **Faz 14** | Semina Kılınç | 24 Aralık 2026 (Perşembe) |
| **Test ve Ayağa Kaldırma Aşaması** | Özlem Arslan | 29 Aralık 2026 (Salı) |

Güncel ilerleme durumu için [docs/PROGRESS.md](docs/PROGRESS.md) dosyasını inceleyebilirsiniz.

---

## Hızlı Başlangıç

### Gereksinimler

- **Backend:** Python 3.11+, Docker & Docker Compose
- **Android:** JDK 17+, Android Studio (Ladybug veya üzeri), Android SDK (`minSdk 26`)

### 1. Repoyu Klonlayın

```bash
git clone https://github.com/aysegul-drn/styloAi.git
cd styloAi
```

### 2. Backend Servislerini Çalıştırın *(Faz 0 kurulumu sonrası)*

```bash
cd backend
cp ../.env.example .env
docker compose up -d
pytest -q
```

API sağlık kontrolü: `GET http://localhost:8000/health`

### 3. Android Uygulamasını Derleyin ve Test Edin *(Faz 0 kurulumu sonrası)*

```bash
cd android
./gradlew assembleDebug testDebugUnitTest
```

---

## Branch ve Geliştirme Akışı

Bu repoda **Git Flow / Faz Tabanlı Branch** stratejisi ve **Conventional Commits** standardı uygulanır:

- `main` — Her zaman kararlı ve yayına hazır ana dal.
- `develop` — Tamamlanan faz ve özelliklerin birleştirildiği entegrasyon dalı.
- `feat/faz-<N>-<kisa-ad>` — İlgili faza ait yeni özellik geliştirmeleri (ör. `feat/faz-0-hazirlik`).
- `docs/<konu>` — Mimari, sözleşme ve dokümantasyon güncellemeleri.
- `fix/<konu>` / `chore/<konu>` — Hata düzeltmeleri ve altyapı/araç yapılandırmaları.

### Standart Hata Zarfı

Backend API üzerindeki tüm hata yanıtları istemci tarafında tutarlı şekilde işlenebilmesi için tek tip JSON şeması döner:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Geçersiz ölçü değeri girildi.",
    "request_id": "req_01J8Z9X4K2M3N4P5Q6"
  }
}
```
