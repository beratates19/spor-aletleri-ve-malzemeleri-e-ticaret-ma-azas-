# 📅 2. Hafta İlerleme Raporu — Sistem Kapsamı ve Use-Case Analizi

- **Öğrenci:** Nureddin Berat Ateş (`254309257`)
- **Ders:** Mesleki Çözümleme
- **Tarih:** 29.09.2026

## 1. Haftanın Hedefi ve Sorumluluk Alanım
Platformu kullanacak aktörlerin sistemle olan etkileşimlerini (Use-Case) modellemek, arama ve fiyat karşılaştırma ekranlarının fonksiyonel gereksinimlerini çıkarmak.

## 2. Bu Hafta Yapılan Çalışmalar
- **Ziyaretçi / Sporcu Aktörü Senaryoları:**
  1. Ürün adı, marka veya üretici model kodu (MPN / Barkod) ile arama yapma.
  2. Spor branşına (Futbol, Koşu, Fitness, Supplement, Yüzme, Outdoor vb.), markaya ve fiyat aralığına göre filtreleme.
  3. Ürün detay kartında teknik özellikleri, farklı mağaza fiyat tekliflerini ve kayıt tarihlerini inceleme.
  4. En uygun fiyatlı yetkili mağazanın ürün sayfasına doğrudan yönlenme.
- **Veri / Katalog Yönetimi Senaryoları:**
  1. İzinli mağaza ürün/fiyat beslemelerinin (CSV / XML) tarihli olarak sisteme aktarılması.
  2. Mükerrer ürünlerin model kodu üzerinden tek ürün kartı altında gruplanması.

## 3. Kullanım Durumu (Use-Case) Şeması
```mermaid
flowchart LR
    Z["👤 Ziyaretçi / Sporcu"] --> UC1("Ürün Adı / Marka / Model Kodu Ara")
    Z --> UC2("Kategori ve Fiyat Aralığı Filtrele")
    Z --> UC3("Mağaza Fiyat Tekliflerini Karşılaştır")
    Z --> UC4("Tarihli Fiyat Geçmişini İncele")
    Z --> UC5("Yetkili Mağazaya Yönlen")
    Y["⚙️ Katalog İçe Aktarıcı"] --> UC6("Tarihli CSV / XML Fiyat Beslemesi Yükle")
```
