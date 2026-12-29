# 📅 3. Hafta İlerleme Raporu — Algoritma ve İş Akış Tasarımı

- **Öğrenci:** Nureddin Berat Ateş (`254309257`)
- **Ders:** Mesleki Çözümleme
- **Tarih:** 06.10.2026

## 1. Haftanın Hedefi ve Sorumluluk Alanım
Ürün arama, çoklu kriter filtreleme ve mağaza tekliflerini en uygun fiyata göre sıralama algoritmalarının adım adım iş akış şemasını (Flowchart) oluşturmak.

## 2. Çekirdek Algoritma Mantığı
1. Kullanıcının girdiği arama metni Türkçe karakter dönüşümünden (`ı->i, ş->s, ğ->g, ü->u, ö->o, ç->c`) geçirilir ve kelimelere ayrılır.
2. Veritabanında kategori, marka ve minimum/maksimum fiyat sınırlarına uyan ürünler sorgulanır.
3. Her ürün için ilişkili mağaza teklifleri (`offers`) en düşük fiyattan en yükseğe sıralanır; stokta olmayan veya kargo bilgisi belirsiz teklifler şeffaf biçimde ayrıştırılır.

## 3. İş Akış Diyagramı (Flowchart)
```mermaid
flowchart TD
    A(["BAŞLA"]) --> B["Ana Sayfa ve Kategori Listesini Yükle"]
    B --> C["Kullanıcı Arama Terimi / Filtre Girer"]
    C --> D["Türkçe Karakter Normalizasyonu ve Sorgu Hazırlığı"]
    D --> E{"Eşleşen Ürün Var mı?"}
    E -- "Hayır" --> F["Sonuç Bulunamadı ve Filtre Sıfırlama Önerisi Göster"]
    E -- "Evet" --> G["Ürün Kartlarını En Düşük Mağaza Fiyatıyla Listele"]
    G --> H["Kullanıcı Ürün Kartını Açar"]
    H --> I["Tüm Mağaza Tekliflerini, Kayıt Tarihini ve Fiyat Geçmişini Göster"]
    I --> J["Seçilen Yetkili Mağaza Bağlantısına Yönlendir"]
    F --> K(["BİTİR"])
    J --> K
```
