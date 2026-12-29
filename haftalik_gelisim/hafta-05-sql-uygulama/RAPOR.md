# 📅 5. Hafta İlerleme Raporu — Fiziksel SQL Uygulaması ve Kısıt Doğrulaması

- **Öğrenci:** Nureddin Berat Ateş (`254309257`)
- **Ders:** Mesleki Çözümleme
- **Tarih:** 20.10.2026

## 1. Haftanın Hedefi ve Sorumluluk Alanım
4. haftada tasarlanan E-R şemasını fiziksel SQL tablolarına dönüştürmek, `PRIMARY KEY`, `FOREIGN KEY`, `UNIQUE` ve `CHECK` kısıtlarını uygulamak ve `INNER JOIN` sorgularıyla test etmek.

## 2. Bu Hafta Gerçekten Yapılan Geliştirmeler
- `sql/01_ilk_veritabani_semasi.sql` dosyasında bağımsız tablolardan (`Kategori`, `Kullanici`) bağımlı tabloya (`Urun`) doğru hiyerarşik tablo oluşturma betikleri yazıldı.
- Negatif fiyat ve stok girişini engelleyen `CHECK (Fiyat >= 0)` kısıtları ve tekil e-posta için `UNIQUE` kısıtı eklendi.
- İlk denemede karşılaşılan `FOREIGN KEY` oluşturma sırası hatası, önce referans verilen ebeveyn tabloların oluşturulmasıyla giderildi.
