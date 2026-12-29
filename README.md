# 🏋️‍♂️ ApexFit — Spor Takviyeleri, Vitaminler ve Spor Ekipmanları Keşif & Fiyat Karşılaştırma Platformu

**Canlı Yayın Adresi:** [https://apexfit-spor.netlify.app/](https://apexfit-spor.netlify.app/)  
**Geliştirici:** Nureddin Berat Ateş (`254309257`)  
**Ders:** Mesleki Çözümleme — Bilgisayar Programcılığı (Tokat Gaziosmanpaşa Üniversitesi · Niksar MYO)  
**Ders Sorumlusu:** Öğr. Gör. Muhammet Esat Özdağ

---

## 🎯 Projenin Amacı
**ApexFit**, sporcu takviyeleri (*whey protein, kreatin, BCAA, sporcu vitaminleri*) ile spor ekipmanları ve spor giyim (*koşu ayakkabısı, krampon, basketbol/voleybol topları, yüzücü gözlüğü, fitness ağırlık/direnç ekipmanları, trekking botu, kamp malzemeleri*) arayan kullanıcıların **10 yetkili mağazadaki 30.077 gerçek ve orijinal ürünü** tek ekranda karşılaştırıp en uygun fiyatlı satıcıya doğrudan ulaşmasını sağlayan dikey bir keşif ve fiyat karşılaştırma platformudur.

> Platform üzerinde sepet veya ödeme işlemi yapılmaz; kullanıcı resmî Gelir Ortaklığı (Affiliate) bağlantılarıyla doğrudan ilgili yetkili mağazanın ürün sayfasına yönlendirilir.

---

## ✨ Öne Çıkan Özellikler (V8 Nihai Sürüm)
- **%100 Gerçek & İzinli Mağaza Kataloğu:** `Sportive`, `Sporthink`, `Supplementler.com`, `Vitaminler.com`, `Fitmoda`, `Puma`, `Columbia`, `Slazenger`, `Flo` ve `Ayakkabı Dünyası` resmî XML ürün beslemelerinden derlenen **30.077 tekil spor ürünü**, **32.845 mağaza fiyat teklifi** ve **200 orijinal marka**.
- **Barkod (`GTIN`) ve Model Kodu (`MPN`) Eşleştirmesi:** Aynı ürünün farklı mağazalardaki beden varyantları tek kartta birleştirilmiş; **2.308 modelde** 2 ila 5 mağaza arasında gerçek fiyat karşılaştırması sağlanmıştır.
- **🔔 E-posta & Telefon Girişli Fiyat Düşüşü Alarmı:** Kullanıcılar istedikleri ürüne hedef fiyat belirleyerek indirim anında masaüstü/tarayıcı bildirimi ve Bildirim Merkezi kaydı alabilir.
- **🎯 Akıllı Sporcu Paketi Sihirbazı:** Seçilen spor hedefine ve toplam bütçeye göre 4 parçalı en uygun ürün kombinasyonunu otomatik oluşturur.
- **🧪 Birim Fiyat Analizi (`100 g` / `1 Kapsül`):** Supplement ve vitaminlerde gramaj veya kapsül sayısına göre gerçek birim maliyeti hesaplar ve sıralar.
- **📊 Piyasa Fiyat Barometresi & ⚙️ 6 Arayüz Teması:** Ürün fiyatını alt kategori ortalamasıyla kıyaslayan görsel barometre ve `🎲 Rastgele Arayüz Uygula` destekli 6 farklı renk/görünüm teması.

---

## 📅 12 Haftalık Proje Gelişim Süreci

Her haftanın detaylı laboratuvar/ilerleme raporu ve ilgili kod çıktıları [`haftalik_gelisim/`](./haftalik_gelisim/) klasöründe ve Git **Commits** geçmişinde kronolojik olarak yer almaktadır:

| Hafta | Odak Konu ve Teslim Çıktısı | Klasör / Dosya |
| :--- | :--- | :--- |
| **1. Hafta** | Proje gereksinimleri, sektörel ihtiyaç ve ön analiz raporu | [`hafta-01-on-analiz`](./haftalik_gelisim/hafta-01-on-analiz/RAPOR.md) |
| **2. Hafta** | Sistem kapsamı, aktörler ve Use-Case (kullanım durumu) analizi | [`hafta-02-use-case-analizi`](./haftalik_gelisim/hafta-02-use-case-analizi/RAPOR.md) |
| **3. Hafta** | Ürün arama, filtreleme ve fiyat sıralama algoritması & Flowchart | [`hafta-03-algoritma-akis`](./haftalik_gelisim/hafta-03-algoritma-akis/RAPOR.md) |
| **4. Hafta** | İlişkisel veritabanı iş kuralları, 3NF normalizasyonu ve E-R diyagramı | [`hafta-04-er-diyagrami-3nf`](./haftalik_gelisim/hafta-04-er-diyagrami-3nf/RAPOR.md) |
| **5. Hafta** | İlk fiziksel SQL veritabanı tabloları, PK/FK kısıtları ve `JOIN` sorguları | [`hafta-05-sql-uygulama`](./haftalik_gelisim/hafta-05-sql-uygulama/RAPOR.md) · [`01_ilk_veritabani_semasi.sql`](./sql/01_ilk_veritabani_semasi.sql) |
| **6. Hafta** | İlk koyu tema web vitrini taslağı ve proje ara sunum mimarisi | [`hafta-06-ara-sunum-taslak`](./haftalik_gelisim/hafta-06-ara-sunum-taslak/RAPOR.md) |
| **7. Hafta** | Python + SQLite yerel sunucu prototipine geçiş (`server.py` ve 5 kaynak ürün) | [`hafta-07-python-sqlite-prototip`](./haftalik_gelisim/hafta-07-python-sqlite-prototip/RAPOR.md) |
| **8. Hafta** | Vize dönemi sistem analizi ve çoklu mağaza fiyat geçmişi SQL şeması | [`hafta-08-vize-sistem-analizi`](./haftalik_gelisim/hafta-08-vize-sistem-analizi/RAPOR.md) · [`02_fiyat_karsilastirma_semasi.sql`](./sql/02_fiyat_karsilastirma_semasi.sql) |
| **9. Hafta** | Backend JSON API, WAL modu, güvenli CSV içe aktarma ve vaka analizi | [`hafta-09-backend-api-vaka-analizi`](./haftalik_gelisim/hafta-09-backend-api-vaka-analizi/RAPOR.md) |
| **10. Hafta** | **ApexFit Global V6:** 12 kategoride 245 ürün, 5 dönem fiyat grafiği ve tanıtım videosu | [`hafta-10-v6-katalog-ve-fiyat-grafigi`](./haftalik_gelisim/hafta-10-v6-katalog-ve-fiyat-grafigi/RAPOR.md) |
| **11. Hafta** | **ApexFit Global V7:** 7.005 ürünlük hibrit mimari, 3'lü karşılaştırma ve Netlify yayını | [`hafta-11-v7-hibrit-mimari-ve-canli-yayin`](./haftalik_gelisim/hafta-11-v7-hibrit-mimari-ve-canli-yayin/RAPOR.md) |
| **12. Hafta** | **ApexFit Global V8 (Nihai):** 10 mağaza resmî XML entegrasyonu (**30.077 gerçek ürün**), fiyat alarmı, sihirbaz ve birim fiyat analizi | [`hafta-12-v8-resmi-xml-30bin-urun-fiyat-alarmi`](./haftalik_gelisim/hafta-12-v8-resmi-xml-30bin-urun-fiyat-alarmi/RAPOR.md) |

---

## 🚀 Kurulum ve Çalıştırma

Proje **hibrit mimariye** sahiptir; ek hiçbir üçüncü taraf paket (`pip install` vb.) gerektirmez:

### Yöntem 1 — Sunucusuz Tek Tıkla Çalıştırma (En Hızlı)
Depodaki **`ApexFit_TekParca_V8.html`** (veya `public/index.html`) dosyasına doğrudan çift tıklayarak tarayıcınızda tüm 30.077 ürünlük katalogla anında açabilirsiniz.

### Yöntem 2 — Python + SQLite Yerel Sunucu ile Çalıştırma
```bash
python server.py
```
*(Windows'ta doğrudan `TEK_TIKLA_SUNUCU.bat` dosyasına çift tıklayabilirsiniz.)*
- İlk çalıştırmada `tools/rebuild_sqlite_from_js.py` otomatik devreye girerek 1–2 saniye içinde `data/apexfit.sqlite3` veritabanını (`products`, `offers`, `history`, `users`, `price_alerts` tabloları) oluşturur ve **`http://127.0.0.1:8848`** adresinde sunucuyu başlatır.

---

## 🗂️ Dizin Yapısı
- `server.py` — Python 3 standart kütüphane (`ThreadingHTTPServer` + `sqlite3`) JSON API ve statik dosya sunucusu
- `public/index.html` — Ön yüz uygulaması (arama, filtreler, vitrin slider, fiyat alarmı, paket sihirbazı, birim fiyat, temalar)
- `public/katalog_veri.js` — Önek sıkıştırmalı 30.077 gerçek ürün ve 32.845 mağaza teklifi paketi
- `ApexFit_TekParca_V8.html` — Tek dosyada birleştirilmiş bağımsız taşınabilir sürüm
- `tools/build_real_catalog.py` — 10 yetkili mağaza XML beslemesini işleyen, beden birleştiren ve GTIN/MPN eşleştiren derleyici
- `tools/rebuild_sqlite_from_js.py` — Katalog paketinden yerel SQLite veritabanını otomatik kuran araç
- `sql/` — 5. ve 8. haftalarda tasarlanan ilişkisel SQL şema betikleri
- `haftalik_gelisim/` — 1. haftadan 12. haftaya tüm haftalık ilerleme raporları
