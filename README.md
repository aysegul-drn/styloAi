# StyloAI

**Yapay Zekâ Destekli Kişisel Stil, Beden Uyumu ve Sanal Giydirme (Virtual Try-On) Asistanı**

![Platform](https://img.shields.io/badge/Platform-Android%20(minSdk%2026)-1B4332?style=flat-square&logo=android&logoColor=white)
![Kotlin](https://img.shields.io/badge/Android-Kotlin%20%7C%20Jetpack%20Compose-7F52FF?style=flat-square&logo=kotlin&logoColor=white)
![Backend](https://img.shields.io/badge/Backend-FastAPI%20%7C%20Python%203.11-009688?style=flat-square&logo=fastapi&logoColor=white)
![Database](https://img.shields.io/badge/Data-PostgreSQL%20%7C%20Redis-336791?style=flat-square&logo=postgresql&logoColor=white)
![API](https://img.shields.io/badge/API-OpenAPI%20Contract--First-6BA539?style=flat-square&logo=openapiinitiative&logoColor=white)

StyloAI, çevrim içi kıyafet alışverişindeki **"Acaba üzerimde nasıl durur ve hangi bedeni almalıyım?"** belirsizliğini ortadan kaldıran uçtan uca bir mobil stil danışmanıdır. Kullanıcının vücut ölçüleri ve tam boy fotoğrafı ile e-ticaret pazaryerlerindeki (Trendyol, Hepsiburada vb.) ürün bağlantılarını veya ekran görüntülerini birleştirerek **gerekçeli beden/kalıp analizi**, **gerçekçi sanal giydirme (VTON)** ve **satın alınabilir kombin önerileri** üretir.

---

## İçindekiler

- [Öne Çıkan Özellikler](#öne-çıkan-özellikler)
- [Sistem Mimarisi](#sistem-mimarisi)
- [Teknoloji Yığını](#teknoloji-yığını)
- [Tasarım İlkeleri ve Gizlilik (KVKK)](#tasarım-ilkeleri-ve-gizlilik-kvkk)
- [Monorepo Dizin Yapısı](#monorepo-dizin-yapısı)
- [Geliştirme Yol Haritası (Faz 0 – Faz 7)](#geliştirme-yol-haritası-faz-0--faz-7)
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
│   ├── 00-ozet-ve-mimari.md
│   ├── PROGRESS.md          # Aktif geliştirme durumu ve teknik kararlar kaydı
│   └── faz-0..7-*.md        # Faz bazlı görev ve kabul kriterleri
├── .agent/                  # Otomasyon ve faz başlatma iş akışları
├── AGENTS.md                # Kodlama standartları ve çalışma kuralları
└── README.md
```

---

## Geliştirme Yol Haritası (Faz 0 – Faz 7)

Proje, en yüksek kullanıcı değerini en düşük operasyonel maliyetle erken aşamada doğrulayacak şekilde sekiz sıralı faza bölünmüştür:

| Faz | Odak Alanı | Doküman |
| :--- | :--- | :--- |
| **Faz 0** | Monorepo iskeleti, Docker (`postgres`, `redis`, `minio`), OpenAPI sözleşmesi, Android temel kurulum ve CI | [docs/faz-0-hazirlik.md](docs/faz-0-hazirlik.md) |
| **Faz 1** | Kimlik doğrulama (Auth), KVKK açık rıza akışları, güvenli oturum ve temel altyapı | [docs/faz-1-altyapi-ve-kimlik.md](docs/faz-1-altyapi-ve-kimlik.md) |
| **Faz 2** | Kullanıcı ölçü profili, tam boy fotoğraf yükleme (private storage) ve vücut analizi | [docs/faz-2-profil-ve-vucut-analizi.md](docs/faz-2-profil-ve-vucut-analizi.md) |
| **Faz 3** | Pazaryeri `Share Intent`, ekran görüntüsü ve bağlantıdan yapılandırılmış ürün çözümleme | [docs/faz-3-urun-cozumleme.md](docs/faz-3-urun-cozumleme.md) |
| **Faz 4** | Deterministik beden eşleştirme motoru ve LLM destekli Türkçe kalıp uyum raporu | [docs/faz-4-beden-ve-uyum-raporu.md](docs/faz-4-beden-ve-uyum-raporu.md) |
| **Faz 5** | Asenkron sanal giydirme (VTON) hattı, kota/önbellek katmanı ve Önce/Sonra arayüzü | [docs/faz-5-sanal-giydirme.md](docs/faz-5-sanal-giydirme.md) |
| **Faz 6** | Dijital gardırop yönetimi ve satın alınabilir tamamlayıcı kombin önerileri | [docs/faz-6-kombin-ve-gardirop.md](docs/faz-6-kombin-ve-gardirop.md) |
| **Faz 7** | Karanlık tema, performans/erişilebilirlik cilası, uçtan uca testler ve Google Play yayın hazırlığı | [docs/faz-7-cila-test-yayin.md](docs/faz-7-cila-test-yayin.md) |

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
