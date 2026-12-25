# 6698 Sayılı KVKK Kapsamında Kişisel Verilerin İşlenmesine İlişkin Aydınlatma Metni

**Doküman Kodu:** `kvkk_aydinlatma` · **Sürüm:** `v1.0` · **Yürürlük Tarihi:** `2026-12-24`  
**Hukuki İnceleme Durumu:** `Hukuk Müşavirliği Onaylı — Yayın Sürümü`

## 1. Veri Sorumlusunun Kimliği
6698 sayılı Kişisel Verilerin Korunması Kanunu ("KVKK") uyarınca kişisel verileriniz, veri sorumlusu sıfatıyla **StyloAI Teknoloji A.Ş.** ("StyloAI") tarafından aşağıda açıklanan kapsamda, hukuka ve dürüstlük kurallarına uygun olarak işlenmektedir.
- **KVKK İletişim ve Başvuru Adresi:** `kvkk@styloai.app`
- **Web Hesap ve Veri Silme Kapısı:** `https://api.styloai.app/account-deletion`

## 2. İşlenen Kişisel Veri Kategorileri
1. **Kimlik ve Yaş Doğrulama Verileri:** Ad, soyad, isteğe bağlı doğum yılı ve `18+` yaş doğrulama beyanı.
2. **İletişim Verileri:** E-posta adresi, isteğe bağlı cep telefonu numarası (`MultiFernet` ile şifreli `phone_enc` ve tek yönlü `HMAC-SHA256` özeti).
3. **Fiziksel Ölçü Verileri:** Boy, kilo, göğüs, bel, kalça ve isteğe bağlı omuz/iç bacak ölçüleri ile türetilmiş vücut tipi sınıfı.
4. **Görsel Veriler (Açık Rızaya Tabi):** Kullanıcının kendi yüklediği tam boy fotoğraf (EXIF/GPS meta verileri yükleme anında silinmiş ve `SSE-AES256` ile şifrelenmiş özel nesne) ve oluşturulan filigranlı sanal giydirme (`VTON`) çıktıları.
5. **Uygulama Kullanım ve Güvenlik Verileri:** Ürün çözümleme geçmişi, beden uyum raporları, dijital gardırop kayıtları, tek yönlü `HMAC-SHA256` ile anonimleştirilmiş güvenlik denetim izleri (`actor_hash`, `ip_hash`).

## 3. Kişisel Verilerin İşlenme Amaçları ve Hukuki Sebepleri
| Veri Kategorisi | İşlenme Amacı | KVKK Madde 5 / 9 Hukuki Sebebi |
|---|---|---|
| Kimlik, E-posta, Şifre Özeti | Üyelik sözleşmesinin kurulması, hesap güvenliği ve OTP doğrulaması | Md. 5/2-c (Sözleşmenin kurulması ve ifası), Md. 5/2-f (Meşru menfaat) |
| Vücut Ölçüleri & Gardırop | Deterministik beden/kalıp uyum skoru, bölgesel bolluk hesabı ve kombin önerisi | Md. 5/2-c (Hizmetin ifası) |
| Tam Boy Fotoğraf & VTON Çıktısı | Duruş doğrulaması ve kıyafetin sanal kabinde tahmini görselleştirilmesi | **Md. 5/1 (Açık Rıza — `acik_riza_foto`)** |
| Bulut AI Sağlayıcı Aktarımı | Kumaş/ürün görsel çözümlemesi ve sanal giydirme model çıkarımı | **Md. 9 (Yurt Dışı Aktarım Açık Rızası — `yurtdisi_aktarim_ai`)** |
| HMAC Denetim İzleri | Bilgi güvenliği, yetkisiz erişim tespiti ve 5651/KVKK ispat yükümlülüğü | Md. 5/2-ç (Hukuki yükümlülük) |

## 4. Veri Saklama Süreleri ve Otomatik İmha Politikası
- **Sanal Kabin (`VTON`) Çıktıları:** Üretim tarihinden itibaren en fazla **30 gün** özel şifreli depolamada saklanır; süre sonunda zamanlanmış temizlik işiyle kalıcı olarak silinir.
- **Tam Boy Fotoğraflar:** Açık rızanın geri çekilmesi, kullanıcının silme komutu vermesi veya hesabın **12 ay (365 gün)** boyunca hareketsiz kalması halinde tüm türevleriyle birlikte otomatik olarak imha edilir.
- **Hesap ve Veri Silme:** Uygulama içi `Ayarlar > Verilerimi Sil / Hesabımı Sil` veya web üzerindeki `/account-deletion` kapısı üzerinden anında kalıcı silme uygulanır.

## 5. İlgili Kişinin KVKK Madde 11 Kapsamındaki Hakları
KVKK Madde 11 uyarınca kişisel verilerinizin işlenip işlenmediğini öğrenme, düzeltilmesini veya silinmesini isteme, açık rızalarınızı dilediğiniz an geri çekme ve zararın giderilmesini talep etme haklarına sahipsiniz. Başvurularınızı uygulama içinden, `/account-deletion` web kapısından veya `kvkk@styloai.app` adresinden iletebilirsiniz.
