# StyloAI — React Native Mobil Uygulama (`mobile/`)

StyloAI prototip arayüzüne (`Orman Yeşili #1B4332`, `Toprak #6F4E37`, `Kırık Beyaz #FAF9F6` ve tam Karanlık Tema desteği) birebir uyumlu, çevrimdışı deterministik kural motoru ve opsiyonel FastAPI sunucu bağlantısına sahip **React Native (Expo SDK 52 + TypeScript)** uygulamasıdır.

## Özellikler

1. **Keşfet & Ürün Çözümleme (`Share Intent` + Ekran Görüntüsü + Panodan Yapıştır):**
   - Trendyol, Hepsiburada, Zara vb. ürün bağlantılarını veya galeriden seçilen gerçek ürün ekran görüntülerini 3 aşamalı deterministik analiz hattından geçirir.
   - Android sistem paylaşım menüsünde (`ACTION_SEND`) yer alır.
2. **Deterministik Beden & Kalıp Raporu:**
   - SVG dairesel uyum halkası (`0–100`), `S / M / L` beden önizleme kontrolü, bölgesel kalıp uyum çubukları (`Omuz`, `Göğüs`, `Bel`, `Basen`, `Boy`), kumaş/kesim uyarıları, kapsayıcı Türkçe yapay zekâ gerekçesi ve rapor paylaşma.
3. **Sihirli Kabin (`VTON` & Sürüklenebilir Önce/Sonra Kaydırıcı):**
   - Parmağınızla sürüklenebilen (`PanResponder`) gerçek zamanlı **Önce / Sonra** karşılaştırma ekranı, görünür AI filigranı, günlük/aylık kota takibi, asenkron kuyruk simülasyonu, içerik bildirme penceresi ve HSL uyumlu kombin önerileri.
4. **Dijital Gardırop & Yan Yana Kıyaslama:**
   - Kategori filtreli kayıtlı parçalar ızgarası ve iki ürünü uyum skoru, önerilen beden, esneklik, kalıp, kombin potansiyeli ve fiyat bazında kıyaslayan matris.
5. **Profil, Ölçüler & KVKK Merkezi:**
   - Kalıcı (`AsyncStorage`) vücut ölçü formu, galeriden özel tam boy fotoğraf seçimi, opsiyonel FastAPI `/health` bağlantı testi, yurt dışı AI açık rıza anahtarı ve KVKK kalıcı veri silme akışı.

---

## Android Telefonlara APK Olarak İndirme ve Kurma (3 Yöntem)

### Yöntem 1 — GitHub Actions ile Tek Tıkla Hazır `.apk` İndirme *(Android Studio Gerekmez)*
Depodaki [`.github/workflows/react-native-apk.yml`](../.github/workflows/react-native-apk.yml) iş akışı bulutta otomatik olarak imzalı ve telefona doğrudan kurulabilir `StyloAI-v1.0.0-android.apk` üretir:
1. Kodu GitHub'a gönderin (`git push`) veya GitHub **Actions > React Native Android APK > Run workflow** butonuna tıklayın.
2. Tamamlanan çalışmanın altındaki **Artifacts > `StyloAI-Android-APK`** paketini indirin.
3. İndirilen `.apk` dosyasını Android telefonunuza gönderip dokunarak kurun.

### Yöntem 2 — Expo EAS Cloud ile QR Kod / Link Üzerinden Telefona `.apk` İndirme *(Android Studio Gerekmez)*
[`eas.json`](./eas.json) içinde doğrudan `.apk` üreten `apk` ve `preview` profilleri hazırdır:
```bash
cd mobile
npm install
npx eas-cli login
npm run build:apk:eas
```
İşlem bittiğinde terminalde verilen **QR kodu** Android telefonunuzun kamerasıyla okutarak `.apk` dosyasını doğrudan telefonunuza indirip kurabilirsiniz.

### Yöntem 3 — Yerel Bilgisayarda Gradle ile `.apk` Derleme *(JDK 17 + Android SDK Kuruluysa)*
```bash
cd mobile
npm install
npx expo prebuild --platform android
cd android
./gradlew assembleRelease
```
Üretilen APK dosyası:
`mobile/android/app/build/outputs/apk/release/app-release.apk`

---

## Geliştirme ve Test Komutları

```bash
cd mobile
npm run typecheck   # TypeScript tip doğrulaması
npm test            # Jest deterministik kural motoru birim testleri
npm start           # Expo Go / Android Emülatör canlı geliştirme sunucusu
```
