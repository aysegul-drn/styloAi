# Faz 2: Ölçü Profili ve Güvenli Fotoğraf
Ön koşul: Faz 1 (özellikle `acik_riza_foto` rızası).

## Backend
- [ ] **F2-1** `body_profiles`: `user_id`, `height_cm`, `weight_kg`, `chest_cm`, `waist_cm`, `hip_cm`, `shoulder_cm?`, `inseam_cm?`, `body_shape_type`, `units`, `updated_at`. Aralık doğrulaması (örn. boy 120-230).
- [ ] **F2-2** `PUT /users/body-profile`: vücut tipi hesabı **saf fonksiyon** (`shape.py`) + birim testleri (kum saati, armut, elma, dikdörtgen, ters üçgen). Eşik değerleri sabit dosyada.
- [ ] **F2-3** `POST /users/body-photo`: ≤10MB, JPEG/PNG/WEBP, **magic-byte doğrulama** (uzantıya güvenme), EXIF strip, 1024px'e küçült, rıza yoksa 403.
- [ ] **F2-4** Kalite kontrolü (MediaPipe Pose, CPU'da): tam boy görünür mü, tek kişi mi, ışık, poz. NSFW/çıplaklık ve reşit olmayan görünümü için güvenlik sınıflandırması; başarısızsa net Türkçe neden.
- [ ] **F2-5** Depolama: private bucket, SSE, nesne anahtarı `u/{user_uuid}/{random}.webp`, presigned 15 dk. `DELETE /users/body-photo` bucket + önbellek + türev (VTON sonuçları) temizler.
- [ ] **F2-6** Saklama politikası: kullanıcı 12 ay giriş yapmazsa foto otomatik silinir (zamanlanmış iş).

## Android
- [ ] **F2-7** Ölçü formu: görsel rehber (silüet üstünde ölçü noktaları), cm/inç, adım adım (stepper), alan doğrulama.
- [ ] **F2-8** Kamera (CameraX) + duruş rehberi silüeti; galeri için **Photo Picker** (izin gerektirmez). Yükleme öncesi önizleme + "bu fotoğraf şu amaçla işlenecek" kısa metin.
- [ ] **F2-9** Fotoğraf yönetimi: değiştir, sil, durum göstergesi.

## Bitti kriterleri
Ölçü kaydı + foto yükleme/silme çalışır; EXIF'siz, küçültülmüş, şifreli depolanmış; başka kullanıcının nesnesine erişim testi 403.
