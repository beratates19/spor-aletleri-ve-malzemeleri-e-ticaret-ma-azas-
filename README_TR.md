# ApexFit Global V6 — Demo katalog + çalışan yerel prototip

Bu klasör, **ApexFit – Spor Takviyeleri ve Ekipmanları** projesinin çalışan yerel sürümüdür. PHP stok paneli ayrı bir derstir; bu projeye karıştırılmaz.

> **ÖNEMLİ:** Katalogdaki ürünler ve fiyatlar **DEMO veridir**. Gerçek mağaza fiyatı, gerçek stok veya gerçek indirim iddiası değildir. Arayüzde ve videoda bu uyarı sürekli görünür.

## Bu sürümde ne var?

| Özellik | Durum |
|---|---|
| Ürün kataloğu | 245 ürün (240 demo + 5 kaynak sayfasından alınmış tohum kayıt) |
| Kategori | 12 (Futbol, Basketbol, Tenis, Koşu, Fitness, Spor Giyim, Bisiklet, Yüzme, Outdoor, Aksesuar, Takviye, Kamp) |
| Mağaza teklifi | 614 teklif, 6 farklı mağaza adı |
| Fiyat geçmişi | 3.045 tarihli gözlem kaydı (5 farklı tarih, demo) |
| Arama | Ürün adı, marka, model, renk üzerinde Türkçe karakter duyarlı arama |
| Filtreler | Kategori + marka + min/max fiyat birlikte |
| Ürün detayı | Mağaza teklifleri, kargo bilgisi, tarihli fiyat geçmişi çubuk grafiği |
| Sayfalama | Sayfa başına 12 ürün |
| CSV içe aktarma | `python server.py import dosya.csv` |
| Demo etiketi | Sayfa üstünde sabit şerit, ürün kartlarında "DEMO ÜRÜN", teklif kaynağında "DEMO kayıt" |

### Henüz gerçek olmayanlar (dürüstçe)

- Canlı/otomatik fiyat toplama **yok**. Fiyatlar betikle üretilmiş demo değerlerdir.
- 50.000 ürün hedefi **yok**; bu sürüm 245 ürünlük bir demo katalogdur.
- Kullanıcı hesabı, favori, fiyat alarmı, ödeme, sepet ve sipariş **yok**.
- Ürün fotoğrafları **yok** (lisans doğrulanmadığı için bilinçli olarak boş bırakıldı, yerine kategori simgesi gösterilir).
- PHP/MySQL stok paneli ile veri alışverişi **yok**; entegrasyon ileride planlanıyor.

## Kurulum ve çalıştırma (Windows)

1. Python 3 kurulu olmalı. Terminalde kontrol: `python --version`
2. Bu klasörde terminal aç.
3. Sunucuyu başlat:
   ```
   python server.py
   ```
4. Tarayıcıda **http://127.0.0.1:8848** adresini aç.
5. Kapatmak için terminalde `Ctrl+C`.

Not: Windows'ta `python` komutu Microsoft Store'a yönleniyorsa,
`C:\Users\<kullanıcı>\AppData\Local\Python\pythoncore-3.14-64\python.exe server.py`
gibi tam yolu kullan. `run_windows.bat` da `py -3 server.py` dener.

## Demo kataloğu yeniden üretme

`data/apexfit.sqlite3` dosyasını sıfırdan demo verisiyle oluşturur:

```
python tools/gen_demo_catalog.py
```

Üretilen örnek CSV: `demo_katalog_ornek.csv` (ilk teklif satırları, belgeleme amaçlı).
Sunucu ilk açılışta 5 tohum kaydı tekrar ekler; bu yüzden toplam 245 ürün görünür.

## İzinli CSV ile gerçek veri ekleme (ileride)

```
python server.py import ornek_akis.csv
```

Zorunlu sütunlar: `id,name,brand,category,model,product_url,store,price,offer_url`.
Opsiyonel: `color,image_url,shipping,currency`.

- Aynı `id` aynı ürünü temsil eder; farklı mağaza satırları tek üründe birleşir.
- Aynı mağaza + aynı teklif bağlantısında fiyat değişirse fiyat geçmişine yeni gözlem eklenir.
- Yalnızca kullanma hakkına sahip olduğun katalogları içe aktar.
- Farklı para birimleri birbiriyle karşılaştırılmaz.

## Tanıtım videosu

`video/ApexFit_tanitim_60s.mp4`

- 1920×1080 (16:9), 30 fps, 60 saniye, H.264 + AAC
- Gerçek çalışan arayüzden alınan 13 ekran görüntüsü (`video/shots_hi/`)
- Tarayıcı penceresi mockup'ı, imleç/tıklama animasyonları, sahne geçişleri
- Türkçe yazılar + sentezlenmiş müzik ve tıklama/geçiş sesleri, seslendirme yok
- Video boyunca "DEMO KATALOG · Fiyatlar örnektir" uyarısı görünür

Yeniden üretmek için:

```
pip install pillow numpy imageio-ffmpeg
python video/make_video_v2.py
```

## Doğrulanan testler

| Test | Sonuç |
|---|---|
| Ana sayfa `GET /` | 200 |
| `GET /api/search?q=pegasus` | 1 ürün |
| `GET /api/search?category=Tenis&brand=Wilson` | 5 ürün |
| `GET /api/search?min=5000&max=10000` | 46 ürün |
| `GET /api/search?q=krampon` | 11 ürün |
| `GET /api/product/<id>` | teklifler + 5 tarihli geçmiş |
| Sayfalama `page=21` | 21/21 sayfa |
| Video | 1800 kare, 60,0 sn, ses kanalı var |

## Güvenlik / sınırlar

- Sunucu yalnızca `127.0.0.1` dinler; internete açmayın.
- Yazma API'si kapalıdır (`POST` → 405). Veri ekleme yalnızca terminalden CSV ile yapılır.
- Dış bağlantılar `http/https` şeması ve kullanıcı adı/şifre içermeme yönünden doğrulanır.
