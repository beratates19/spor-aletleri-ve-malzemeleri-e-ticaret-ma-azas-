# 📅 1. Hafta İlerleme Raporu — Proje Gereksinimleri ve Ön Analiz

- **Ders:** Mesleki Çözümleme · Bilgisayar Programcılığı (Niksar MYO)
- **Ders Sorumlusu:** Öğr. Gör. Muhammet Esat Özdağ
- **Öğrenci:** Nureddin Berat Ateş (`254309257`)
- **Proje:** ApexFit – Kapsamlı Spor Takviyeleri ve Ekipmanları E-Ticaret (Keşif ve Fiyat Karşılaştırma) Platformu
- **Tarih:** 22.09.2026

## 1. Haftanın Hedefi ve Sorumluluk Alanım
Bireysel olarak yürüttüğüm ApexFit projesinde sektörel ihtiyaç analizini yapmak, sporcu takviyeleri ile spor ekipmanları pazarındaki fiyat/ürün dağınıklığı problemini tanımlamak ve sistemin temel gereksinimlerini belirlemek.

## 2. Bu Hafta Yapılan Çalışmalar
- Spor ürünleri ve sporcu besinleri (protein tozu, kreatin, vitamin, antrenman ekipmanı, spor ayakkabı) arayan kullanıcıların farklı e-ticaret siteleri arasında yaşadığı fiyat karşılaştırma zorluğu analiz edildi.
- Sistemde yer alacak temel varlıklar (`Kullanıcı`, `Kategori`, `Ürün`, `Mağaza / Satıcı`, `Fiyat Teklifi`) belirlendi.
- İlk aşamada olası arka uç ve veritabanı alternatifleri (C# / ASP.NET Core / MS SQL Server ile hafif Python / SQLite mimarileri) karşılaştırmalı olarak değerlendirildi.

## 3. Karşılaşılan Zorluklar ve Çözüm Yaklaşımı
- **Zorluk:** Doğrudan satış yapan klasik bir e-ticaret sepeti ile çoklu mağaza fiyatlarını karşılaştıran keşif modeli arasındaki kapsam sınırının çizilmesi.
- **Çözüm:** Projenin odak noktası, kullanıcının doğru spor ürününü marka/model koduyla bulup farklı mağazalardaki fiyatları şeffafça karşılaştırabildiği bir keşif platformu olarak netleştirildi.
