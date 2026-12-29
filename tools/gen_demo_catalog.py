"""ApexFit demo katalog üreticisi.

Bu betik TAMAMEN ÖRNEK VERİ üretir. Fiyatlar gerçek mağaza fiyatı değildir.
Her ürün ve teklif kaydı `demo` olarak işaretlenir; arayüzde demo uyarısı gösterilir.
"""
import hashlib
import sqlite3
import unicodedata
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "apexfit.sqlite3"

# (marka, ürün adı, fiyat kademesi)  kademe: 1=100-500, 2=500-1500, 3=1500-4000, 4=4000-9000, 5=9000-30000
CATALOG = {
    "Futbol": [
        ("Nike", "Phantom GX 2 Elite FG Krampon", 4),
        ("Nike", "Mercurial Superfly 10 Elite FG Krampon", 4),
        ("Nike", "Tiempo Legend 10 Pro FG Krampon", 4),
        ("Adidas", "Predator Elite FG Krampon", 4),
        ("Adidas", "F50 League FG Krampon", 3),
        ("Adidas", "Copa Pure 2 League Krampon", 3),
        ("Puma", "Future 8 Ultimate FG Krampon", 4),
        ("Puma", "King Ultimate FG Krampon", 3),
        ("Mizuno", "Morelia Neo IV Beta Krampon", 4),
        ("New Balance", "Tekela V4 Magia Krampon", 3),
        ("Adidas", "Pro 3.0 Resmî Maç Topu 5 Numara", 2),
        ("Nike", "Flight Resmî Maç Topu", 2),
        ("Puma", "Orbita LaLiga Maç Topu", 2),
        ("Uhlsport", "Soft HN Kalecilik Eldiveni", 3),
        ("Reusch", "Attrakt Kalecilik Eldiveni", 3),
        ("Decathlon", "Kipsta F500 Antrenman Yeleği", 1),
        ("Nike", "Dri-FIT Kaptanlık Pazubandı", 1),
        ("Adidas", "Tiro Antrenman Şortu", 2),
        ("Puma", "TeamLIGA Futbol Çorabı", 2),
        ("Decathlon", "Kipsta F900 Kaleci Forması", 2),
    ],
    "Basketbol": [
        ("Spalding", "NBA Official Game Ball", 3),
        ("Wilson", "Evolution Indoor Basketbol Topu", 3),
        ("Molten", "BG4500 FIBA Basketbol Topu", 3),
        ("Nike", "LeBron 21 Basketbol Ayakkabısı", 4),
        ("Nike", "Ja 2 Basketbol Ayakkabısı", 3),
        ("Adidas", "Harden Vol. 9 Basketbol Ayakkabısı", 4),
        ("Adidas", "Dame 9 Basketbol Ayakkabısı", 3),
        ("Puma", "MB.04 Basketbol Ayakkabısı", 4),
        ("Under Armour", "Curry 12 Basketbol Ayakkabısı", 4),
        ("Under Armour", "HOVR Havoc 5 Basketbol Ayakkabısı", 3),
        ("Spalding", "Reactive TF Antrenman Topu", 2),
        ("Wilson", "NBA Authentic Outdoor Basketbol Topu", 2),
        ("Nike", "Dri-FIT Basketbol Forması", 2),
        ("Adidas", "Own The Game Basketbol Şortu", 2),
        ("Puma", "Basketbol Dizlik", 1),
        ("Nike", "Elite Basketbol Çorabı", 2),
        ("Spalding", "Basketbol Pota Filesi", 1),
        ("Decathlon", "Tarmak B700 Basketbol Topu", 2),
        ("Molten", "Hakem Düdüğü", 1),
        ("Nike", "Baller Bileklik", 1),
    ],
    "Tenis": [
        ("Wilson", "Pro Staff 97 v14 Tenis Raketi", 4),
        ("Wilson", "Blade 98 v9 Tenis Raketi", 4),
        ("Wilson", "Clash 100 v2 Tenis Raketi", 4),
        ("Babolat", "Pure Drive 2025 Tenis Raketi", 4),
        ("Babolat", "Pure Aero 98 Tenis Raketi", 4),
        ("Head", "Speed MP 2024 Tenis Raketi", 4),
        ("Head", "Radical MP 2024 Tenis Raketi", 4),
        ("Yonex", "Ezone 100 Tenis Raketi", 4),
        ("Yonex", "Vcore 98 Tenis Raketi", 4),
        ("Dunlop", "CX 200 Tenis Raketi", 3),
        ("Tecnifibre", "TFight 300 Tenis Raketi", 4),
        ("Artengo", "TR990 Pro Tenis Raketi", 3),
        ("Wilson", "US Open Tenis Topu 3'lü", 2),
        ("Head", "Tour Tenis Topu 4'lü", 2),
        ("Babolat", "Gold Tenis Topu 3'lü", 2),
        ("Dunlop", "Fort All Court Tenis Topu 3'lü", 2),
        ("Wilson", "Pro Overgrip 3'lü", 1),
        ("Head", "Prestige Tenis Raket Kılıfı", 2),
        ("Nike", "Court Dri-FIT Tenis Tişörtü", 2),
        ("Artengo", "TR160 Turuncu Tenis Topu 3'lü", 1),
    ],
    "Koşu": [
        ("Nike", "Air Zoom Pegasus 41 Koşu Ayakkabısı", 4),
        ("Nike", "Vaporfly 3 Koşu Ayakkabısı", 5),
        ("Nike", "Structure 25 Koşu Ayakkabısı", 3),
        ("Adidas", "Adizero Boston 12 Koşu Ayakkabısı", 4),
        ("Adidas", "Supernova Rise Koşu Ayakkabısı", 3),
        ("Asics", "Gel-Nimbus 27 Koşu Ayakkabısı", 4),
        ("Asics", "Novablast 5 Koşu Ayakkabısı", 4),
        ("Brooks", "Ghost 16 Koşu Ayakkabısı", 4),
        ("Brooks", "Glycerin 22 Koşu Ayakkabısı", 4),
        ("Hoka", "Clifton 10 Koşu Ayakkabısı", 4),
        ("Hoka", "Speedgoat 6 Trail Ayakkabısı", 4),
        ("Saucony", "Endorphin Speed 4 Koşu Ayakkabısı", 4),
        ("On", "Cloudmonster 2 Koşu Ayakkabısı", 4),
        ("New Balance", "Fresh Foam 1080v14 Koşu Ayakkabısı", 4),
        ("Mizuno", "Wave Rider 28 Koşu Ayakkabısı", 3),
        ("Kiprun", "KD900X Koşu Ayakkabısı", 3),
        ("Kiprun", "Run900 Koşu Çorabı", 2),
        ("Nike", "Dri-FIT ADV Koşu Atleti", 2),
        ("Adidas", "Own The Run Koşu Şortu", 2),
        ("Decathlon", "Kiprun Göğüs Bandı", 2),
    ],
    "Fitness": [
        ("Domyos", "20 kg Ayarlanabilir Dambıl", 4),
        ("Domyos", "10 kg Kettlebell", 2),
        ("Domyos", "Direnç Bandı Seti", 1),
        ("Domyos", "TPE Yoga Matı 8 mm", 2),
        ("Domyos", "Barfiks Çubuğu", 2),
        ("Domyos", "Atlama İpi", 1),
        ("Domyos", "Foam Roller", 1),
        ("Nike", "Fundamental Ağırlık Eldiveni", 2),
        ("Adidas", "Performance Direnç Bandı", 1),
        ("Under Armour", "Project Rock Antrenman Eldiveni", 2),
        ("Reebok", "Nano X5 Antrenman Ayakkabısı", 4),
        ("Theragun", "Relief Masaj Tabancası", 4),
        ("TriggerPoint", "GRID Foam Roller", 2),
        ("Domyos", "Abdomen Tekerleği", 1),
        ("Domyos", "Pilates Topu 65 cm", 1),
        ("Nike", "Ultimate Fitness Eldiveni", 2),
        ("Adidas", "Ankle Weight 2x1 kg", 2),
        ("Domyos", "Protein Shaker 700 ml", 1),
        ("Decathlon", "Core Slider Set", 1),
        ("Domyos", "Kapı Barfiks Aparatı", 2),
    ],
    "Spor Giyim": [
        ("Nike", "Sportswear Club Fleece Sweatshirt", 3),
        ("Nike", "Dri-FIT Legend Tişört", 2),
        ("Nike", "Pro Dri-FIT Tayt", 2),
        ("Adidas", "Essentials 3-Stripes Sweatshirt", 2),
        ("Adidas", "Train Essentials Şort", 2),
        ("Adidas", "Terrex Yağmurluk", 4),
        ("Puma", "Essentials Logo Kapüşonlu", 3),
        ("Puma", "TeamLIGA Eşofman Altı", 2),
        ("Under Armour", "Tech 2.0 Tişört", 2),
        ("Under Armour", "Rival Fleece Sweatshirt", 3),
        ("Reebok", "Identity Fleece", 2),
        ("Columbia", "Silver Ridge Gömlek", 3),
        ("The North Face", "Resolve 2 Mont", 4),
        ("Domyos", "500 Fitness Tişörtü", 1),
        ("Kiprun", "Koşu Taytı", 2),
        ("Nike", "Sportswear Club Şort", 2),
        ("Adidas", "Adicolor Firebird Eşofman Üstü", 3),
        ("Puma", "Exhale Sporcu Sütyeni", 2),
        ("Under Armour", "Armour Fleece Hoodie", 3),
        ("Decathlon", "Quechua MH500 Termal İçlik", 2),
    ],
    "Bisiklet": [
        ("Rockrider", "ST100 Dağ Bisikleti", 5),
        ("Rockrider", "EXPL 540 Dağ Bisikleti", 5),
        ("BTWIN", "Riverside 120 Şehir Bisikleti", 5),
        ("BTWIN", "Triban RC100 Yol Bisikleti", 5),
        ("Garmin", "Edge 530 Bisiklet Bilgisayarı", 5),
        ("Garmin", "Varia RTL515 Radar", 5),
        ("Shimano", "PD-M520 SPD Pedal", 2),
        ("Shimano", "Deore XT Zincir", 2),
        ("SRAM", "NX Eagle Arka Aktarıcı", 3),
        ("Giro", "Register Kask", 3),
        ("Abus", "Granit XPlus Kilit", 4),
        ("Rockrider", "500 Bisiklet Eldiveni", 1),
        ("BTWIN", "900 Bisiklet Forması", 3),
        ("BTWIN", "500 Suluk 750 ml", 1),
        ("Rockrider", "ST 100 Kask", 2),
        ("BTWIN", "100 Mini Pompa", 1),
        ("Rockrider", "USB Ön Far 500", 2),
        ("BTWIN", "Arka Işık Seti", 1),
        ("Decathlon", "Van Rysel Bisiklet Çorabı", 2),
        ("Rockrider", "Kadans Sensörü", 2),
    ],
    "Yüzme": [
        ("Speedo", "Fastskin Speedsocket 2 Gözlük", 3),
        ("Speedo", "Biofuse 2.0 Gözlük", 2),
        ("Arena", "Cobra Ultra Gözlük", 3),
        ("Arena", "Powerskin Carbon Air2 Mayo", 5),
        ("TYR", "Tracer X Gözlük", 3),
        ("TYR", "Alliance 45L Çanta", 3),
        ("Nabaiji", "100 Yüzme Gözlüğü", 1),
        ("Nabaiji", "500 Silikon Bone", 1),
        ("Nabaiji", "900 Mayo", 2),
        ("Nabaiji", "Palet", 2),
        ("Finis", "Snorkel", 2),
        ("Aqua Sphere", "Seal 2.0 Gözlük", 2),
        ("Speedo", "Endurance+ Mayo", 2),
        ("Arena", "One Biglogo Mayo", 2),
        ("TYR", "Silikon Bone", 1),
        ("Nabaiji", "Mikrofiber Havlu", 1),
        ("Nabaiji", "Yüzme Çantası 25L", 2),
        ("Speedo", "Kulak Tıkacı", 1),
        ("Arena", "Burun Klipsi", 1),
        ("Nabaiji", "Çocuk Yüzme Gözlüğü", 1),
    ],
    "Outdoor": [
        ("Quechua", "MH100 20L Sırt Çantası", 2),
        ("Quechua", "MH500 30L Sırt Çantası", 3),
        ("Quechua", "Arpenaz 2 Kişilik Çadır", 4),
        ("Quechua", "Forclaz 500 Trekking Ayakkabısı", 3),
        ("Salomon", "X Ultra 4 GTX Trekking Ayakkabısı", 4),
        ("Columbia", "Newton Ridge Plus Trekking Ayakkabısı", 4),
        ("The North Face", "Hedgehog 3 Trekking Ayakkabısı", 4),
        ("Osprey", "Talon 22 Sırt Çantası", 4),
        ("Black Diamond", "Trail Ergo Cork Trekking Sopası", 3),
        ("Petzl", "Actik Core Kafa Lambası", 2),
        ("Quechua", "0°C Uyku Tulumu", 3),
        ("Quechua", "Trekking Matı", 2),
        ("Quechua", "1L Matara", 1),
        ("Salomon", "Advanced Skin 12 Set", 4),
        ("The North Face", "Borealis Sırt Çantası", 4),
        ("Columbia", "Watertight II Mont", 4),
        ("Petzl", "Tikkina Kafa Lambası", 1),
        ("Quechua", "Termos 1L", 2),
        ("Decathlon", "Forclaz Trekking Çorabı", 2),
        ("Black Diamond", "Astro 300 Kafa Lambası", 2),
    ],
    "Aksesuar": [
        ("Garmin", "Forerunner 165 Spor Saati", 5),
        ("Garmin", "Venu 3 Akıllı Saat", 5),
        ("Polar", "Pacer Pro Spor Saati", 5),
        ("Suunto", "Race Spor Saati", 5),
        ("Apple", "Watch SE 2. Nesil", 5),
        ("Nike", "Sport Band Kordon", 2),
        ("Adidas", "Matara 750 ml", 2),
        ("Nike", "Brasilia Spor Çantası", 2),
        ("Under Armour", "Undeniable 5.0 Çanta", 2),
        ("JBL", "Endurance Peak 3 Kulaklık", 4),
        ("JBL", "Reflect Flow Pro Kulaklık", 4),
        ("Decathlon", "1.5L Spor Matarası", 1),
        ("Nike", "Everyday Plus Çorap 3'lü", 1),
        ("Adidas", "Performance Havlu", 1),
        ("Garmin", "HRM-Dual Göğüs Bandı", 3),
        ("Polar", "H10 Göğüs Bandı", 3),
        ("Nike", "Swoosh Bileklik", 1),
        ("Adidas", "Sporcu Çantası", 2),
        ("Decathlon", "Spor Havlusu", 1),
        ("Suunto", "Smart Sensor Göğüs Bandı", 3),
    ],
    "Takviye": [
        ("Optimum Nutrition", "Gold Standard Whey 2.27 kg", 4),
        ("Optimum Nutrition", "Creatine 300 g", 2),
        ("MyProtein", "Impact Whey 1 kg", 3),
        ("MyProtein", "Clear Whey 500 g", 3),
        ("Hardline", "Whey 3 Matrix 2.3 kg", 4),
        ("Hardline", "BCAA 2:1:1 300 g", 2),
        ("Protein Ocean", "Whey 1.6 kg", 3),
        ("Protein Ocean", "Creatine 300 g", 2),
        ("GNC", "AMP Wheybolic 1.6 kg", 4),
        ("GNC", "Mega Men Multivitamin 90 Tablet", 2),
        ("Barebells", "Protein Bar 12'li", 3),
        ("Optimum Nutrition", "Amino Energy 270 g", 2),
        ("MyProtein", "Omega 3 90 Kapsül", 2),
        ("Hardline", "L-Carnitine 1000 mg", 2),
        ("Protein Ocean", "Pre-Workout 300 g", 2),
        ("GNC", "Fish Oil 1000 mg", 2),
        ("Decathlon", "Protein Shaker 700 ml", 1),
        ("Optimum Nutrition", "Shaker", 1),
        ("MyProtein", "Vitamin D3 90 Tablet", 1),
        ("Barebells", "Milkshake 8'li", 3),
    ],
    "Kamp": [
        ("Quechua", "2 Saniyede Kurulan Çadır", 4),
        ("Quechua", "Kamp Sandalyesi", 2),
        ("Quechua", "Kamp Masası", 3),
        ("Coleman", "4 Kişilik Çadır", 5),
        ("Coleman", "Kamp Ocağı", 3),
        ("Stanley", "Termos 1L", 2),
        ("Stanley", "Kamp Bardağı", 1),
        ("Opinel", "No.8 Çakı", 2),
        ("Petzl", "Kamp Feneri", 2),
        ("Quechua", "Uyku Tulumu 5°C", 3),
        ("Quechua", "Şişme Mat", 3),
        ("Quechua", "Kamp Yastığı", 1),
        ("Coleman", "LED Kamp Lambası", 2),
        ("Quechua", "Kamp Mutfak Seti", 2),
        ("Stanley", "Kamp Tencere Seti", 3),
        ("Quechua", "Kamp Çatal-Bıçak Seti", 1),
        ("Coleman", "Sırt Çantası 30L", 3),
        ("Quechua", "Trekking Batonu", 2),
        ("Decathlon", "Kamp Çamaşır İpi", 1),
        ("Quechua", "Acil Durum Düdüğü", 1),
    ],
}

BRAND_URLS = {
    "Nike": "https://www.nike.com/tr", "Adidas": "https://www.adidas.com.tr",
    "Puma": "https://tr.puma.com", "Mizuno": "https://www.mizuno.com.tr",
    "New Balance": "https://www.newbalance.com.tr", "Uhlsport": "https://www.uhlsport.com",
    "Reusch": "https://www.reusch.com", "Decathlon": "https://www.decathlon.com.tr",
    "Spalding": "https://www.spalding.com.tr", "Wilson": "https://www.wilson.com",
    "Molten": "https://www.molten.com.tr", "Under Armour": "https://www.underarmour.com.tr",
    "Head": "https://www.head.com", "Babolat": "https://www.babolat.com",
    "Yonex": "https://www.yonex.com", "Dunlop": "https://www.dunlopsports.com",
    "Tecnifibre": "https://www.tecnifibre.com", "Artengo": "https://www.decathlon.com.tr",
    "Asics": "https://www.asics.com.tr", "Brooks": "https://www.brooksrunning.com",
    "Hoka": "https://www.hoka.com", "Saucony": "https://www.saucony.com",
    "On": "https://www.on-running.com", "Kiprun": "https://www.decathlon.com.tr",
    "Domyos": "https://www.decathlon.com.tr", "Reebok": "https://www.reebok.com.tr",
    "Theragun": "https://www.theragun.com", "TriggerPoint": "https://www.tptherapy.com",
    "Columbia": "https://www.columbia.com.tr", "The North Face": "https://www.thenorthface.com.tr",
    "Rockrider": "https://www.decathlon.com.tr", "BTWIN": "https://www.decathlon.com.tr",
    "Garmin": "https://www.garmin.com.tr", "Shimano": "https://www.shimano.com",
    "SRAM": "https://www.sram.com", "Giro": "https://www.giro.com",
    "Abus": "https://www.abus.com", "Speedo": "https://www.speedo.com.tr",
    "Arena": "https://www.arena.com.tr", "TYR": "https://www.tyr.com",
    "Nabaiji": "https://www.decathlon.com.tr", "Finis": "https://www.finisinc.com",
    "Aqua Sphere": "https://www.aquasphereswim.com", "Quechua": "https://www.decathlon.com.tr",
    "Salomon": "https://www.salomon.com.tr", "Osprey": "https://www.osprey.com",
    "Black Diamond": "https://www.blackdiamondequipment.com", "Petzl": "https://www.petzl.com",
    "Polar": "https://www.polar.com", "Suunto": "https://www.suunto.com",
    "Apple": "https://www.apple.com/tr", "JBL": "https://www.jbl.com.tr",
    "Optimum Nutrition": "https://www.optimumnutrition.com", "MyProtein": "https://www.myprotein.com.tr",
    "Hardline": "https://www.hardline.com.tr", "Protein Ocean": "https://www.proteinocean.com",
    "GNC": "https://www.gnc.com.tr", "Barebells": "https://www.barebells.com",
    "Coleman": "https://www.coleman.com", "Opinel": "https://www.opinel.com",
    "Stanley": "https://www.stanley1913.com",
}

STORES = ["Trendyol", "Hepsiburada", "Amazon TR", "Decathlon"]
STORE_URL = {
    "Trendyol": "https://www.trendyol.com/sr?q=",
    "Hepsiburada": "https://www.hepsiburada.com/ara?q=",
    "Amazon TR": "https://www.amazon.com.tr/s?k=",
    "Decathlon": "https://www.decathlon.com.tr/search?q=",
}
TIERS = {1: (99, 449), 2: (399, 1299), 3: (1299, 3499), 4: (3499, 6999), 5: (7999, 24999)}
COLORS = ["Siyah", "Beyaz", "Lacivert", "Kırmızı", "Yeşil", "Gri", "Turuncu", "Mavi"]
DATES = ["2026-09-22", "2026-10-13", "2026-11-03", "2026-11-24", "2026-12-13"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
 id TEXT PRIMARY KEY, name TEXT NOT NULL, brand TEXT NOT NULL,
 category TEXT NOT NULL, model TEXT, official_url TEXT,
 color TEXT, image_url TEXT, source TEXT NOT NULL DEFAULT 'verified_page',
 verified_note TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS offers (
 id INTEGER PRIMARY KEY AUTOINCREMENT, product_id TEXT NOT NULL REFERENCES products(id),
 store TEXT NOT NULL, price REAL NOT NULL CHECK (price >= 0),
 shipping REAL, currency TEXT NOT NULL DEFAULT 'TRY',
 url TEXT NOT NULL, observed_at TEXT NOT NULL,
 source TEXT NOT NULL DEFAULT 'authorized_feed',
 UNIQUE(product_id, store, url)
);
CREATE TABLE IF NOT EXISTS history (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 offer_id INTEGER NOT NULL REFERENCES offers(id),
 price REAL NOT NULL CHECK (price >= 0),
 recorded_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_offer_product ON offers(product_id);
CREATE INDEX IF NOT EXISTS idx_history_offer ON history(offer_id,recorded_at);
"""


def slug(text):
    table = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
    text = text.translate(table).casefold()
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    out = []
    for ch in text:
        if ch.isalnum():
            out.append(ch)
        elif out and out[-1] != "-":
            out.append("-")
    return "".join(out).strip("-")


def h(text):
    return int(hashlib.md5(text.encode("utf-8")).hexdigest()[:12], 16)


def price_for(name, tier, salt):
    low, high = TIERS[tier]
    base = low + h(name + salt) % (high - low)
    return round(base / 10) * 10 + 0.90


def main():
    DB.parent.mkdir(parents=True, exist_ok=True)
    for suffix in ("", "-wal", "-shm"):
        p = Path(str(DB) + suffix)
        if p.exists():
            p.unlink()

    con = sqlite3.connect(DB)
    con.executescript(SCHEMA)

    products, offers = [], []
    idx = 0

    for category, items in CATALOG.items():
        for brand, name, tier in items:
            idx += 1
            pid = slug(f"{brand}-{name}")[:60]
            if not pid or any(p[0] == pid for p in products):
                pid = f"{pid}-{idx}"
            model = name if len(name) <= 34 else name[:34].rstrip()
            products.append((
                pid, name, brand, category, model,
                BRAND_URLS.get(brand, ""),
                COLORS[h(pid) % len(COLORS)],
                None,
                "demo_catalog",
                "DEMO kayıt: Ürün ve fiyat bilgisi örnektir; gerçek mağaza fiyatı/stok değildir.",
            ))
            base = price_for(name, tier, brand)
            n_offers = 2 + h(pid + "n") % 2  # 2 veya 3 mağaza
            chosen = []
            for k in range(n_offers):
                st = STORES[(h(pid + str(k)) + k) % len(STORES)]
                tries = 0
                while st in chosen and tries < len(STORES):
                    st = STORES[(STORES.index(st) + 1) % len(STORES)]
                    tries += 1
                chosen.append(st)
                factor = [1.0, 1.045, 0.982, 1.021][h(pid + st) % 4]
                price = round(base * factor / 10) * 10 + 0.90
                shipping = [None, None, 49.90, 79.90][h(pid + st + "s") % 4]
                url = STORE_URL[st] + quote(f"{brand} {name}")
                offers.append((pid, st, price, shipping, "TRY", url, "2026-12-13 (DEMO)", "demo_snapshot"))

    con.executemany(
        """INSERT INTO products(id,name,brand,category,model,official_url,color,image_url,source,verified_note)
           VALUES(?,?,?,?,?,?,?,?,?,?)""",
        products,
    )

    cur = con.cursor()
    for o in offers:
        cur.execute(
            """INSERT INTO offers(product_id,store,price,shipping,currency,url,observed_at,source)
               VALUES(?,?,?,?,?,?,?,?)""",
            o,
        )
        oid = cur.lastrowid
        pid, store, price = o[0], o[1], o[2]
        seed = h(pid + store)
        for i, day in enumerate(DATES):
            if i == len(DATES) - 1:
                value = price
            else:
                step = ((seed >> (i * 3)) & 7) - 3
                value = round(price * (1 + step / 100.0) / 10) * 10 + 0.90
            cur.execute(
                "INSERT INTO history(offer_id,price,recorded_at) VALUES(?,?,?)",
                (oid, max(1.0, value), day),
            )

    con.commit()
    n_p = con.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    n_o = con.execute("SELECT COUNT(*) FROM offers").fetchone()[0]
    n_h = con.execute("SELECT COUNT(*) FROM history").fetchone()[0]
    n_c = con.execute("SELECT COUNT(DISTINCT category) FROM products").fetchone()[0]
    n_s = con.execute("SELECT COUNT(DISTINCT store) FROM offers").fetchone()[0]

    # Örnek CSV (belgeleme için; ilk teklif satırı)
    csv_path = ROOT / "demo_katalog_ornek.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        f.write("id,name,brand,category,model,product_url,store,price,offer_url,color,currency,source\n")
        for p in products:
            offer = next(o for o in offers if o[0] == p[0])
            f.write(",".join([
                p[0], p[1], p[2], p[3], p[4], p[5],
                offer[1], f"{offer[2]:.2f}", offer[5], p[6], "TRY", "DEMO",
            ]) + "\n")

    con.close()
    print(f"Ürün: {n_p} | Teklif: {n_o} | Fiyat geçmişi: {n_h} | Kategori: {n_c} | Mağaza: {n_s}")
    print(f"CSV: {csv_path}")


if __name__ == "__main__":
    main()
