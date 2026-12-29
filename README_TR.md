# ApexFit Global V7 — Çift Tıklamayla Çalışan 7.005 Ürünlük Hibrit Sürüm

Bu klasör, **ApexFit – Kapsamlı Spor Takviyeleri ve Ekipmanları E-Ticaret (Keşif ve Fiyat Karşılaştırma) Platformu** projesinin **hem sunucusuz çift tıklamayla (`.html`)** hem de **Python + SQLite (`server.py`)** ile çalışabilen V7 sürümüdür.

> **ÖNEMLİ ŞEFFAFLIK NOTU:** Katalogda V6'dan korunan **5 gerçek kaynak sayfası kaydı** (`✓ KAYNAK KAYDI`) ve proje gösterimi için üretilmiş **7.000 etiketli DEMO spor ürünü** (`DEMO ÜRÜN`) yer alır. Demo fiyatlar, tarihçeler ve açık lisanslı Unsplash kategori fotoğrafları örnek veridir; anlık canlı mağaza fiyatı veya stok garantisi taşımaz.

## Nasıl Açılır?

### Yöntem 1: Sunucusuz — Doğrudan Çift Tıklayarak Açma (En Kolay)
1. Klasördeki **`ApexFit_Cift_Tikla_Ac.html`** (veya `public/index.html`) dosyasına **çift tıklayın**.
2. Python veya terminal açmanıza gerek kalmadan **7.005 ürün, 21.129 mağaza teklifi ve 105.625 fiyat geçmişi kaydı** tarayıcıda anında yüklenir.

### Yöntem 2: Python + SQLite Sunucusuyla Açma (Ders Raporu / Backend Gösterimi İçin)
- Klasördeki **`TEK_TIKLA_SUNUCU.bat`** dosyasına çift tıklayın (veya terminalde `python server.py` çalıştırın).
- Tarayıcıda **http://127.0.0.1:8848** adresi otomatik açılır.

---

## Doğrulanan Katalog ve Veritabanı Özeti (16.12.2026)

| Özellik | Doğrulanan Değer |
|---|---|
| Toplam Ürün | **7.005** (5 kaynak sayfası kaydı + 7.000 etiketli DEMO ürün) |
| Ana / Alt Kategori | **12** ana kategori · **36** alt kategori |
| Spor Markası | **83** marka |
| Mağaza Teklifi | **21.129** teklif · **8** tekil mağaza adı |
| Fiyat Geçmişi | **105.625** tarihli gözlem kaydı (ISO `YYYY-AA-GG`) |
| Görsel Sistemi | **56** doğrulanmış açık lisanslı spor fotoğrafı (Unsplash) + çevrimdışı SVG çizim yedeği |
| Ek Özellikler | Yan yana ürün karşılaştırma (3 ürüne kadar), ♥ Favoriler, CSV fiyat/ürün içe-dışa aktarma, çizgi fiyat grafiği |

## V6'ya Göre Giderilen Teknik Sorunlar
1. 5 gerçek tohum ürünün eksik `history` kayıtları tamamlandı ve `observed_at` alanı standart ISO tarihe (`2026-11-14`) dönüştürüldü.
2. `"Decathlon"` ve `"Decathlon Türkiye"` isim çakışması tekil mağaza yapısında birleştirildi.
3. Kargo ücreti bilinmeyen (`NULL`) tekliflerin `0 TL` kargolu gibi öne geçirilmesi düzeltildi; kargo durumu her satırda açıkça gösteriliyor.
4. CSV içe aktarmada gözlem tarihi (`tarih` / `observed_at`) korunuyor.
5. Sayfa aralığı dışındaki istekler (`page=99999`) otomatik olarak son geçerli sayfaya (`292`) sabitleniyor.
6. `server.py` araması 7.005 ürün için SQL indeksli yapıya taşındı.
