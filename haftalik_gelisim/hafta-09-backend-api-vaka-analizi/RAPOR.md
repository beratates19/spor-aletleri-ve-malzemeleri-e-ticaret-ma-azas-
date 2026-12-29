# 📅 9. Hafta İlerleme Raporu — Backend API Geliştirme, CSV İçe Aktarma ve Vaka Analizi

- **Öğrenci:** Nureddin Berat Ateş (`254309257`)
- **Ders:** Mesleki Çözümleme · Haftalık Rol: Arka Plan (Backend) Geliştirme
- **Tarih:** 24.11.2026

## 1. Haftanın Hedefi ve Sorumluluk Alanım
Python + SQLite arka ucunda çoklu iş parçacıklı (`ThreadingHTTPServer`) JSON API mimarisini, güvenli URL doğrulamasını ve CSV üzerinden toplu fiyat/ürün içe aktarma altyapısını kurmak; ayrıca sektörel backend darboğazlarını proje mimarimizle ilişkilendirmek.

## 2. Yapılan Backend Çalışmaları ve Mimari İlişkilendirme
- **SQLite WAL (Write-Ahead Logging) ve Okuma Performansı:** Yoğun eşzamanlı arama isteklerinde veritabanı kilitlenmesini (`database is locked`) önlemek için SQLite `PRAGMA journal_mode=WAL` ve `ThreadingHTTPServer` yapısına geçiş tasarlandı.
- **Güvenli CSV Veri Besleme Hattı:** İzinsiz web kazıma (scraping) yerine, yalnızca `http/https` şeması doğrulanmış izinli CSV/XML katalog satırlarını veritabanına tarihli olarak işleyen içe aktarıcı tasarlandı.
- **Yazma Uçlarının Kapatılması:** Dışarıdan yetkisiz veri değiştirilmesini engellemek için HTTP `POST` isteklerine `405 Method Not Allowed` döndürülerek yalnızca yerel CLI üzerinden veri yükleme kuralı benimsendi.
