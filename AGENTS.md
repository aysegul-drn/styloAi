# AGENTS.md — Stil Danışmanı (kısa tut, her oturumda okunur)

## Proje
Android uygulaması: kullanıcı ölçüleri + tam boy foto + pazaryeri ürünü (link/ekran görüntüsü) → beden/kalıp raporu, sanal giydirme (VTON), kombin önerisi.
Monorepo: `backend/` (FastAPI, Python 3.11) · `android/` (Kotlin, Compose) · `docs/` (plan).

## Çalışma kuralları (token tasarrufu)
1. Önce `docs/PROGRESS.md`'yi oku. Sadece verilen faz dosyasını oku. Diğer docs'a, tüm repoya DOKUNMA.
2. Tek oturum = tek faz = tek task grubu. Task bitince `PROGRESS.md`'ye 1-2 satır yaz.
3. Uzun açıklama yazma. Çıktı: kod + 3 satırlık özet. Büyük dosyaları baştan yazma, sadece diff/yama uygula.
4. Önce sözleşme: API değişikliği önce `docs/openapi.yaml`'a, sonra kod.
5. Tarayıcı/ekran görüntüsü aracını sadece UI doğrulaması gerekince kullan.
6. Test: yeni her endpoint için en az 1 pytest; Android'de sadece ViewModel/UseCase testleri.
7. Emin değilsen varsayım yap, `PROGRESS.md > Varsayımlar`'a yaz; soru sorma.

## Teknik standartlar
- Backend: async SQLAlchemy 2 + Alembic, Pydantic v2, `ruff`, `pytest`. Gizli bilgi sadece `.env` (commit etme).
- Android: Hilt, Navigation-Compose, Retrofit+Moshi, Coil, Room, DataStore/EncryptedSharedPreferences. minSdk 26.
- Hata formatı (tek): `{"error": {"code": "STR", "message": "tr", "request_id": "..."}}`
- Dil: kullanıcıya dönük metinler Türkçe, kod/yorum İngilizce.

## Asla
- Kullanıcı fotoğrafı/ölçüsü loglama. Public URL üretme. Token/anahtarı koda gömme.
- Pazaryeri sayfasını izinsiz yoğun scrape etme (bkz. faz-3).
- Fazı atlayıp ileri faz işi yapma.

## Komutlar
- Backend: `cd backend && docker compose up -d && pytest -q`
- Android: `cd android && ./gradlew assembleDebug testDebugUnitTest`
