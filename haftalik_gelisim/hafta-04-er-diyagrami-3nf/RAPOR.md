# 📅 4. Hafta İlerleme Raporu — İlişkisel Veritabanı Tasarımı ve E-R Diyagramı

- **Öğrenci:** Nureddin Berat Ateş (`254309257`)
- **Ders:** Mesleki Çözümleme
- **Tarih:** 13.10.2026

## 1. Haftanın Hedefi ve Sorumluluk Alanım
Veri tekrarını önleyen 3. Normal Form (3NF) kurallarına uygun ilişkisel veritabanı şemasını ve Varlık-İlişki (E-R) diyagramını tasarlamak.

## 2. İş Kuralları ve 3NF Normalizasyon Kararları
- Bir kategori altında birden çok spor ürünü yer alır (`1:N`).
- Bir ürün, birden fazla mağazada farklı fiyatlarla satılabilir (`1:N` — `products -> offers`).
- Bir ürünün bir mağazadaki fiyatı zaman içinde değiştiğinde eski fiyatın kaybolmaması için tarihsel gözlemler ayrı bir `price_history` (`history`) tablosunda tutulur (`1:N` — `offers -> history`). Böylece geçmiş fiyat değişimleri grafik üzerinde doğru şekilde analiz edilir.

## 3. Varlık-İlişki (E-R) Diyagramı
```mermaid
erDiagram
    KATEGORI ||--o{ URUN : "icerir (1:N)"
    URUN ||--o{ FIYAT_TEKLIFI : "sahiptir (1:N)"
    MAGAZA ||--o{ FIYAT_TEKLIFI : "sunar (1:N)"
    FIYAT_TEKLIFI ||--o{ FIYAT_GECMISI : "kaydedilir (1:N)"

    URUN {
        string id PK
        string name
        string brand
        string category
        string model
        string official_url
    }
    FIYAT_TEKLIFI {
        int id PK
        string product_id FK
        string store
        float price
        float shipping
        string url
        string observed_at
    }
    FIYAT_GECMISI {
        int id PK
        int offer_id FK
        float price
        string recorded_at
    }
```
