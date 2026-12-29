# 📅 7. Hafta İlerleme Raporu — Python ve SQLite Yerel Prototipinin Kurulması

- **Öğrenci:** Nureddin Berat Ateş (`254309257`)
- **Ders:** Mesleki Çözümleme
- **Tarih:** 14.11.2026

## 1. Haftanın Hedefi ve Sorumluluk Alanım
Harici paket kurulumu gerektirmeyen **Python (`http.server` + `sqlite3`)** arka ucu ve vanilla **HTML/CSS/JS** ön yüzü ile çalışan ilk uçtan uca yerel prototipi (`http://127.0.0.1:8848`) ayağa kaldırmak.

## 2. Bu Hafta Gerçekten Yapılan Geliştirmeler
- `server.py` yazılarak SQLite üzerinde `products`, `offers` ve `price_history` tabloları otomatik kurulur hâle getirildi.
- Kaynak ürün sayfalarından marka ve model kodları doğrulanmış ilk **5 gerçek spor ürünü** (`Adidas Predator JS0349 Krampon`, `Adidas Pro 3.0 HM4976 Basketbol Topu`, `Artengo TB160 / TB110 Tenis Topları`, `Kiprun Run900 Koşu Çorabı`) eklendi.
- `GET /api/products` (Türkçe karakter normalize arama ve kategori filtresi) ve `GET /api/product/{id}` JSON uçları kodlandı.
- `index.html` ile sunucu arasında `fetch()` üzerinden dinamik ürün listeleme ve detay görüntüleme bağlandı.

## 3. Değişen Dosyalar ve Test
- `server.py`, `index.html` eklendi. `python server.py` komutuyla `http://127.0.0.1:8848` üzerinde arama ve kategori filtreleri doğrulandı.
