# Faz 8: Android Sihirli Kabin, Önce/Sonra Kaydırıcı ve Arka Plan Deneyimi
Ön koşul: Faz 5 + Faz 6 + Faz 7.
Hedef: Sanal giydirme bekleme sürecini keyifli ve arka plana dayanıklı kılmak; sonucu yüksek hassasiyetli **Sihirli Kabin** Önce/Sonra kaydırıcısıyla sunmak.

## Android
- [x] **F8-1** VTON ağ ve olay katmanı (`TryOnApiService`, `TryOnSseClient`, `TryOnRepository`): her yeni deneme için UUID `Idempotency-Key` üretimi, OkHttp üzerinden SSE olay dinleme ve ağ değişimi/kopmasında otomatik `GET /try-on/{id}` üstel geri çekilmeli polling yedeği.
- [x] **F8-2** `TryOnViewModel` durum makinesi ve birim testleri (`TryOnViewModelTest`): kalan günlük kota gösterimi, rıza eksikse KVKK rıza onay diyaloğuna yönlendirme, aşama bazlı ilerleme (`queued → preprocessing → parsing_garment → fitting → done`), iptal aksiyonu ve kota iade bilgili Türkçe hata durumları.
- [x] **F8-3** Bekleme ekranı deneyimi (Compose M3):
  - Cam efektli, yumuşak parıltılı (shimmer) silüet skeleton animasyonu ve canlı aşama göstergesi,
  - Her 6 saniyede değişen kapsayıcı kumaş/kalıp bakım ve stil ipuçları kartı,
  - Kullanıcı istediği an çıkabilsin veya vazgeçebilsin diye net `"İptal Et"` ve `"Hazır Olunca Bildir"` seçenekleri.
- [x] **F8-4** Arka plan dayanıklılığı ve bildirim (`WorkManager` + `NotificationCompat`): kullanıcı bekleme sırasında uygulamayı arka plana atarsa işi izlemeye devam et; tamamlandığında `"Sanal kabin görünümün hazır!"` yerel bildirimi gönder (`POST_NOTIFICATIONS` iznini yalnızca ilk arka plan ihtiyacında bağlamsal iste) ve bildirime dokunulduğunda doğrudan ilgili `job_id` sonuç ekranını aç.
- [x] **F8-5** **Sihirli Kabin** `BeforeAfterSlider` özel Compose bileşeni:
  - Orijinal boy fotoğrafı ile VTON çıktısını aynı en-boy oranında ve piksel hizasında üst üste bindiren `60fps` sürükleme ayracı,
  - Kumaş/dikiş detayı incelemek için çift dokunuş ve iki parmakla yakınlaştırma (`pinch-to-zoom`, iki katman senkron yakınlaşır),
  - Erişilebilirlik uyumu: `TalkBack` açıkken kaydırıcı yüzdesini (`%0 Önce – %100 Sonra`) sesli okuma ve artırma/azaltma eylemleri.
- [x] **F8-6** Beden Raporu & Dürüstlük şeridi: kabin ekranının üstünde Faz 5'ten gelen önerilen beden rozeti (`Önerilen Beden: M • %92 Uyum`, dokununca rapor detayına gider) ve altında `"Tahmini AI görünümüdür; kesin ölçü uyumu için Beden Raporunu esas alın."` bilgi şeridi.
- [x] **F8-7** Güvenli kaydetme ve paylaşım: görüntüyü cihaza indirirken veya sistem `ACTION_SEND` paylaşım sayfasına verirken **presigned S3 URL'sini asla metin olarak paylaşma**; yerel önbellekten `FileProvider` aracılığıyla AI filigranlı görsel dosyasını paylaş ve `"Gardıroba Ekle"` kısayolu sun.
- [x] **F8-8** Google Play AI içerik bildirme arayüzü: Sihirli Kabin sağ üst menüsünde `"Sonuç Hatalı / Uygunsuz Bildir"` butonu → neden seçimi alt sayfası (`BottomSheet`) → `POST /api/v1/try-on/{job_id}/report` entegrasyonu ve kullanıcıya onay geri bildirimi.

## Bitti kriterleri
Bekleme ekranı SSE ve polling fallback ile kesintisiz çalışıyor; uygulama arka plana atıldığında bildirim düşüp sonuç ekranına yönlendiriyor; Önce/Sonra kaydırıcı takılmadan çalışıyor, presigned URL sızdırmadan dosya paylaşımı yapıyor ve `TryOnViewModelTest` yeşil.
