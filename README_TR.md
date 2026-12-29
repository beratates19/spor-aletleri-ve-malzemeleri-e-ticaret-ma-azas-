# ApexFit Global V8 (%100 Tam Katalog + Fiyat Alarmı Sürümü)

**Öğrenci:** Nureddin Berat Ateş (`254309257`)  
**Ders:** Mesleki Çözümleme — Bilgisayar Programcılığı  
**Canlı Yayın Adresi:** https://apexfit-spor.netlify.app/

## Bu Sürümde Neler Var?
- **%100 Eksiksiz Gerçek ve İzinli Ürün Kataloğu (~30.100+ Tekil Spor Ürünü):** ReklamAction Yayıncı (Affiliate) ağı üzerinden onaylı **10 yetkili mağazanın** (`Sportive`, `Sporthink`, `Supplementler.com`, `Vitaminler.com`, `Fitmoda`, `Puma`, `Columbia`, `Slazenger`, `Flo`, `Ayakkabı Dünyası`) resmî XML ürün beslemelerindeki stokta bulunan **tüm spor ürünleri (%100)** tek bir ürün bile dışarıda bırakılmadan derlenmiştir.
- **Mağazalar Arası Gerçek Fiyat Karşılaştırması:** Ortak barkod (`GTIN`), üretici model kodu (`MPN`) ve normalize ürün adı algoritmasıyla **2.300'den fazla ürün** 2 ila 5 farklı mağazada eşzamanlı karşılaştırılır.
- **E-posta & Telefon ile Üye Girişi ve Fiyat Düşüşü Alarmı (`🔔`):**
  - Kullanıcılar e-posta adresi ve cep telefonu numarasıyla giriş yaparak kişisel hesaplarını oluşturabilir.
  - İstedikleri ürüne hedef fiyat (`%5`, `%10`, `%15`, `%20` indirim veya özel tutar / herhangi bir düşüş) alarmı kurabilir.
  - Fiyat hedef tutara düştüğünde **tarayıcı/masaüstü anlık bildirimi (Web Notification API)**, **sesli/görsel uygulama içi uyarı balonu**, **Bildirim Merkezi kaydı**, e-posta/WhatsApp paylaşım aksiyonları ve `server.py` üzerinde isteğe bağlı gerçek SMTP e-posta gönderimi (`APEXFIT_SMTP_USER` / `APEXFIT_SMTP_PASS`) devreye girer.
- **Hibrit Çalışma Mimarisi:**
  1. **Sunucusuz Çift Tık Modu:** `ApexFit_TekParca_V8.html` veya `public/index.html` dosyasına doğrudan çift tıklayarak internet tarayıcısında anında açabilirsiniz.
  2. **Python + SQLite Sunucu Modu:** `TEK_TIKLA_SUNUCU.bat` dosyasına çift tıklayarak veya `python server.py` komutuyla `http://127.0.0.1:8848` adresinde `data/apexfit.sqlite3` (`products`, `offers`, `history`, `users`, `price_alerts` tabloları) üzerinden çalıştırabilirsiniz.

## Güvenlik Notu
Özel yayıncı XML besleme token adresleri bu klasörde, veritabanında veya kaynak kodlarda **saklanmaz**; yalnızca herkese açık ürün vitrin bilgileri ve resmî gelir ortaklığı yönlendirme bağlantıları yer alır.
