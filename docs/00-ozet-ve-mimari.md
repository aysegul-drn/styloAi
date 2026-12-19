# Proje Özeti ve Mimari (v2)

## Ürün
Android; boy/kilo/ölçü + tam boy foto analizi, pazaryeri ürününü (Trendyol/Hepsiburada) link veya ekran görüntüsüyle alıp: (1) gerekçeli beden/kalıp raporu, (2) sanal giydirme, (3) satın alınabilir kombin önerisi sunar.

## Değer sırası (MVP mantığı)
Önce en ucuz ve en değerli parça çıksın, pahalı parça (VTON) sonra:
**Ürün çözümleme → Beden/kalıp raporu → VTON → Kombin/Gardırop**

## Teknoloji
| Katman | Seçim | Not |
|---|---|---|
| Android | Kotlin, Compose M3, Hilt, Retrofit+Moshi, Coil, Room, CameraX, Photo Picker | |
| Backend | FastAPI, SQLAlchemy async, Alembic, Pydantic v2 | |
| İş kuyruğu | Celery+Redis (alternatif: ARQ, daha hafif) | MVP'de tek worker yeter |
| DB/Cache | PostgreSQL, Redis | |
| Depolama | Cloudflare R2 / S3, private bucket, presigned URL (15 dk) | |
| Vision/LLM | Gemini veya GPT-4o (yapılandırılmış JSON çıktı) | Tek sağlayıcı arkasında adaptör |
| VTON | **MVP: yönetilen API** (fal/Replicate benzeri). Kendi GPU'n sonra | Lisansı kontrol et (aşağıda) |
| Gözlem | Sentry + yapılandırılmış log + `/health` | |

## Kritik tasarım kararları
1. **Beden önerisi deterministik**: beden tablosu + ölçü karşılaştırma kural motoru hesaplar; LLM sadece gerekçeyi Türkçe anlatır. (Hem ucuz, hem tutarlı, hem açıklanabilir.)
2. **Adaptör deseni**: `VisionProvider`, `TryOnProvider`, `StorageProvider` arayüzleri; sağlayıcı değişimi tek dosya.
3. **Maliyet kontrolü**: kullanıcı başı günlük/aylık kota (VTON), sonuç önbelleği `(foto_hash, ürün_hash)`, görsel küçültme (max 1024px) AI'ya göndermeden önce.
4. **Scrape yerine paylaşım öncelikli**: Share Intent + ekran görüntüsü birincil, link çözümleme "best effort".
5. **Monorepo + sözleşme önce**: `docs/openapi.yaml` tek gerçek kaynak.

## Lisans / Hukuk uyarıları (kod yazmadan önce karar ver)
- **IDM-VTON** ağırlıkları ticari kullanımı kısıtlayan (CC BY-NC-SA) lisansla yayınlanıyor; ticari üründe kullanmadan önce lisansı doğrula. Kolors için de ticari kullanım koşullarını kontrol et. En güvenlisi: ticari kullanıma izin veren yönetilen API.
- **Pazaryeri kullanım şartları** otomatik veri çekmeyi kısıtlayabilir. Mümkünse resmi ortaklık/affiliate programlarına başvur (hem yasal derin link hem gelir).
- **KVKK**: vücut fotoğrafı ve ölçüler hassas kabul edilmeli; açık rıza, aydınlatma metni, yurt dışı aktarım (AI sağlayıcısı) için ayrı açık rıza, saklama süresi, silme hakkı. Hukuki metinleri bir avukata onaylat.
- **Yaş**: 18+ doğrulama (kayıtta beyan + şartlarda). Reşit olmayanların tam boy fotoğrafı işlenmemeli.
- **Google Play**: uygulama içi hesap silme + web silme linki zorunlu; üretken AI içerik politikası (içerik bildirme butonu); Data Safety formu.

## Tasarım
Orman yeşili `#1B4332`, toprak `#6F4E37`, arka plan `#FAF9F6`. Cam efekti kartlar, Önce/Sonra kaydırıcı. Karanlık tema: Faz 12'de. Erişilebilirlik: min dokunma alanı 48dp, kontrast AA, TalkBack etiketleri.

## Ton ve etik
Rapor dili vücut yargılamaz: "zayıflamalısın / kilolusun" gibi ifadeler yasak. Sadece kıyafet-kalıp uyumundan bahset. Yeme bozukluğu hassasiyeti için kilo hedefi/diyet önerisi YOK.
