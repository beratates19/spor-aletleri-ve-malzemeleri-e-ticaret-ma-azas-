# Haftalık İlerleme Raporu — 14.12.2026

**Proje:** ApexFit — Spor Takviyeleri ve Ekipmanları E-Ticaret Platformu
**Ders:** Mesleki Çözümleme · Bilgisayar Programcılığı
**Öğrenci:** Nureddin Berat Ateş · 254309257
**Çalışma klasörü:** `ApexFit Global V6` (V5 tabanlı, yeni sürüm)

---

## 1. Haftanın hedefi ve sorumluluk

Bu haftanın hedefi, sunumdan önce projeyi "birkaç örnek ürün" seviyesinden **yüzlerce ürünlük gezilebilir bir kataloğa** çıkarmak ve 60 saniyelik tanıtım filmini hazırlamaktı.

Sorumluluklar:

- Mevcut V5 sürümünü bozmadan yeni bir sürüm (V6) oluşturmak.
- Yüzlerce ürünlük, **gerçek fiyat iddiası taşımayan** etiketli demo katalog üretmek.
- Arayüzde demo veri uyarısını görünür kılmak.
- Fiyat geçmişi grafiğini gerçekten çalışır hâle getirmek.
- Gerçek arayüz görüntülerinden 16:9, 60 saniyelik tanıtım filmi üretmek.
- Yapılanları test edip kanıtlarıyla raporlamak.

---

## 2. Yapılanlar

### 2.1 Yedek ve sürüm ayrımı

- Eski sürüm `yedek_ApexFit_Global_2026-12-13.zip` olarak yedeklendi.
- V5 çalışma kopyası `ApexFit Global V6` klasörüne alındı; eski klasörlere dokunulmadı.

### 2.2 Demo katalog üretimi

`tools/gen_demo_catalog.py` yazıldı. Üretilen veri:

| Öğe | Sayı |
|---|---|
| Ürün | 245 (240 demo + 5 kaynak sayfasından alınmış tohum kayıt) |
| Mağaza teklifi | 614 |
| Fiyat geçmişi kaydı | 3.045 |
| Kategori | 12 |
| Farklı mağaza adı | 6 |

- Her demo ürün `source = demo_catalog`, her demo teklif `source = demo_snapshot` olarak işaretlendi.
- Her ürüne 2–3 mağaza teklifi ve 5 farklı tarihli (22.09, 13.10, 03.11, 24.11, 13.12.2026) fiyat gözlemi eklendi.
- Ürün ve fiyatlar tamamen örnektir; gerçek mağaza fiyatı değildir.
- `demo_katalog_ornek.csv` belgeleme için üretildi.

### 2.3 Arayüz geliştirmeleri (`public/index.html`)

- Sayfa üstüne sabit **"DEMO KATALOG · Fiyatlar örnektir"** şeridi eklendi.
- Ürün kartlarında "DEMO ÜRÜN" etiketi ve "demo fiyat" açıklaması gösteriliyor.
- Ürün detayında teklif kaynağı "DEMO kayıt (gerçek fiyat değil)" olarak yazılıyor.
- Hero metni yeni katalog akışına göre güncellendi.
- Ana sayfa istatistiğine **farklı mağaza sayısı** eklendi.
- 12 kategoriye ait simgeler tamamlandı.
- Fiyat geçmişi çubuk grafiği, 5 tarihli gözlem sayesinde artık gerçekten görünüyor.

### 2.4 Sunucu geliştirmesi (`server.py`)

- `/api/search` yanıtına `store_count` alanı eklendi.
- Mevcut arama (Türkçe karakter duyarlı), kategori/marka/fiyat filtresi, sayfalama ve detay uçları korundu.

### 2.5 Tanıtım filmi (60 sn)

`video/make_video_v2.py` ile üretildi: `video/ApexFit_tanitim_60s.mp4`

- 1920×1080 (16:9), 30 fps, **60,00 sn**, H.264 + AAC stereo.
- Gerçek çalışan arayüzden alınan 13 görüntü (`video/shots_hi/`) kullanıldı.
- Tarayıcı penceresi mockup'ı, yumuşak kamera zoom/pan hareketleri ve sahne geçişleri.
- Gerçek DOM koordinatlarına giden imleç, tıklama dalgası ve vurgu halkaları.
- 7 sahne: açılış → ana sayfa → katalog (Futbol filtresi) → arama ("pegasus") → filtre (Tenis + Wilson + ₺5.000–₺10.000) → ürün detayı + fiyat grafiği → kapanış.
- Geçişlerde whoosh, tıklamalarda click sesi; müzik Am–F–C–G akor döngüsü, pad/bass/arpej/kick/hat ile sentezlendi.
- Seslendirme yok (Türkçe TTS bulunmadığı için bilinçli tercih); anlatımı yazılar ve ritim taşıyor.
- Video boyunca üstte "DEMO KATALOG" rozeti, altta "Fiyatlar örnektir, gerçek mağaza fiyatı değildir" uyarısı ve ilerleme çubuğu görünür.
- İlk 50 sn'lik sürüm (`video/ApexFit_tanitim_50s.mp4`) arşiv olarak korunuyor.

### 2.6 Dokümantasyon

- `README_TR.md` V6 için yeniden yazıldı: kurulum, demo katalog, video, CSV içe aktarma, sınırlar ve test tablosu.

---

## 3. Kullanılan teknoloji ve dosyalar

| Katman | Teknoloji |
|---|---|
| Sunucu | Python 3.14, `http.server.ThreadingHTTPServer` |
| Veritabanı | SQLite (WAL modu) |
| Arayüz | HTML + CSS + vanilla JavaScript |
| Veri üretimi | Python + `hashlib`, `sqlite3` |
| Video | Pillow, NumPy, imageio-ffmpeg (ffmpeg), H.264/AAC |

| Dosya | Görev |
|---|---|
| `server.py` | Yerel API + statik dosya sunucusu, CSV içe aktarma |
| `public/index.html` | Katalog arayüzü, filtreler, detay modalı, fiyat grafiği |
| `tools/gen_demo_catalog.py` | 240 ürünlük etiketli demo katalog üreticisi |
| `data/apexfit.sqlite3` | 245 ürün, 614 teklif, 3.045 geçmiş kaydı |
| `demo_katalog_ornek.csv` | Örnek CSV (belgeleme) |
| `video/make_video_v2.py` | 60 sn tanıtım filmi üreticisi (motion-design + ses) |
| `video/ApexFit_tanitim_60s.mp4` | Teslim edilen 60 sn video |
| `video/shots_hi/*.png` | Videoda kullanılan 13 gerçek arayüz görüntüsü |
| `README_TR.md` | Kurulum ve sınırlar belgesi |

---

## 4. Testler

### 4.1 Site / API testleri

Sunucu `http://127.0.0.1:8848` üzerinde çalıştırılarak test edildi.

| Test | Beklenen | Sonuç |
|---|---|---|
| `GET /` | 200 | ✅ 200 |
| `GET /api/search?q=pegasus` | ürün bulma | ✅ 1 ürün |
| `GET /api/search?category=Tenis&brand=Wilson` | filtre | ✅ 5 ürün |
| `GET /api/search?min=5000&max=10000` | fiyat aralığı | ✅ 46 ürün |
| `GET /api/search?q=krampon` | arama | ✅ 11 ürün |
| `GET /api/search?q=raket` | arama | ✅ 13 ürün |
| `GET /api/search?q=protein` | arama | ✅ 10 ürün |
| `GET /api/search?q=çorap` | Türkçe karakter | ✅ 7 ürün |
| `GET /api/search?page=21` | sayfalama | ✅ 21/21 sayfa |
| `GET /api/product/wilson-blade-98-v9-tenis-raketi` | detay + geçmiş | ✅ 3 teklif, her teklifte 5 tarihli kayıt |
| `POST /` | kapalı olmalı | ✅ 405 |

### 4.2 Veritabanı doğrulaması

- 245 ürün, 614 teklif, 3.045 fiyat geçmişi kaydı.
- 12 farklı kategori, 6 farklı mağaza adı.
- Demo kayıtların tamamı `demo_catalog` / `demo_snapshot` kaynak etiketli.

### 4.3 Video doğrulaması (ffmpeg)

| Ölçüm | Değer |
|---|---|
| Süre | 00:01:00.00 (1800 kare) |
| Çözünürlük | 1920×1080 |
| Kare hızı | 30 fps |
| Video kodek | H.264 High, yuv420p, ~988 kb/s |
| Ses | AAC LC, 44.1 kHz, stereo, 200 kb/s |
| Ses seviyesi | ortalama −24,2 dB, tepe −4,5 dB |
| Dosya boyutu | 8.979.415 bayt (~8,6 MB) |
| Sahne hareketi | 1 fps örneklerde ardışık kare farkı ortalama 3,87 |
| Kare bütünlüğü | 9 farklı saniyede yazı ve demo uyarısı pikselleri doğrulandı |

- 46–52 sn detay sahnesinde yavaş kamera kayması, 53–60 sn kapanışta ışık/logo nefesi ölçüldü; uzun durağan kare kalmadı.
- Arama sahnesinde 24–25 sn arası en düşük hareket (0,10–0,15) — yazma anı olduğu için beklenen durum.

### 4.4 Test edilemeyenler

- Video kareleri bu oturumda **görsel olarak** izlenemedi (model görsel girdiyi desteklemiyor); doğrulama sayısal/teknik yapıldı. Yine de video izlenip onaylanmalı.
- Farklı tarayıcı ve mobil cihazlarda denenmedi.
- CSV içe aktarma bu hafta yeniden çalıştırılmadı (kod önceki sürümden korunuyor).

---

## 5. Durum, eksikler ve plan

### Tamamlanan

- 245 ürünlük etiketli demo katalog ve 12 kategori.
- Çalışan arama, kategori/marka/fiyat filtreleri, sayfalama.
- Ürün detayı, mağaza teklifleri, 5 tarihli fiyat geçmişi grafiği.
- Demo veri uyarıları (sayfa, kart, detay, video).
- 60 saniyelik, 16:9, motion-design'lı tanıtım filmi (imleç, tıklama, geçiş, ses efektleri).
- Güncel README ve test tablosu.

### Eksik / gerçek olmayan

- Canlı/otomatik fiyat toplama yok; fiyatlar demo.
- 50.000 ürün hedefi yok; katalog 245 ürün.
- Ürün fotoğrafları yok (lisans doğrulanmadı).
- Kullanıcı hesabı, sepet, ödeme, favori, fiyat alarmı yok.
- PHP/MySQL stok paneliyle entegrasyon yok.
- Git kurulu değil; commit/push yapılmadı.

### Sonraki adımlar

1. Videoyu izleyip metin/geçiş onayı almak.
2. Sergi için A2 (veya 50×70) dikey afiş + videoya QR kod hazırlamak.
3. Git kurup değişiklikleri göstermek, ardından GitHub'a göndermek.
4. Gerçek veri için izinli/anlaşmalı kaynak bağlantısını araştırmak.

---

## 6. Commit ve ekran görüntüleri

### Commit durumu

- Bu klasörde `.git` yok; makinede Git kurulu değil.
- GitHub deposu (`beratates19/spor-aletleri-...`) hâlâ eski `README.md` + 1. hafta dosyasını içeriyor.
- **Commit/push yapılmadı.** Git kurulduktan sonra değişen dosyalar gösterilip gönderilecek.

### Ekran görüntüleri (video için alınan gerçek arayüz kareleri)

| Dosya | İçerik |
|---|---|
| `video/shots_hi/hero.png` | Ana sayfa, demo şeridi, istatistikler |
| `video/shots_hi/catalog.png` | Kategori şeridi ve ürün kartları |
| `video/shots_hi/futbol.png` | Futbol filtresi (21 ürün) |
| `video/shots_hi/type_0…5.png` | "pegasus" yazılırken arama kareleri |
| `video/shots_hi/results830.png` | Arama sonucu ve "Fiyatları incele" düğmesi |
| `video/shots_hi/filter830.png` | Tenis + Wilson + fiyat aralığı filtresi |
| `video/shots_hi/detail_top.png` | Ürün detayı, teklifler |
| `video/shots_hi/detail_chart.png` | Fiyat geçmişi grafiği |

### Video

`video/ApexFit_tanitim_60s.mp4` — 60 sn, 1920×1080, 30 fps, sesli (müzik + tıklama/geçiş efektleri), yazılı.

### Yedek

`C:\Users\berat\OneDrive\Desktop\Apex Fit\yedek_ApexFit_Global_2026-12-13.zip`
