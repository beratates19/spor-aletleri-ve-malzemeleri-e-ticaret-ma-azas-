#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ApexFit Global V7 — 7.005 Ürünlük Hibrit Katalog Üreticisi
- Mevcut V6'daki 5 gerçek kaynak sayfası kaydını (`verified_page` / `reference_snapshot`) birebir korur.
- 12 ana kategori ve 42 alt kategoride toplam 7.000 etiketli DEMO spor ürünü üretir (Toplam: 7.005 ürün).
- Hem SQLite veritabanını (`data/apexfit.sqlite3`) hem de çift tıklamayla sunucusuz açılan
  ön yüz veri dosyasını (`public/katalog_veri.js`) ve örnek CSV şablonunu aynı kaynaktan senkron üretir.
"""

import hashlib
import json
import sqlite3
import unicodedata
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "apexfit.sqlite3"
JS_DATA_PATH = ROOT / "public" / "katalog_veri.js"
CSV_SAMPLE_PATH = ROOT / "demo_katalog_ornek.csv"

DATES = ["2026-09-22", "2026-10-13", "2026-11-03", "2026-11-24", "2026-12-13"]

# HTTP-200 doğrulanmış açık lisanslı (Unsplash) spor ürünü fotoğraf kimlikleri
VERIFIED_IMAGES = {
    "Supplement": [
        "1593095948071-474c5cc2989d",
        "1579722821273-0f6c7d44362f",
        "1579722820308-d74e571900a9",
        "1556881286-fc6915169721",
    ],
    "Futbol": [
        "1579952363873-27f3bade9f55",
        "1511886929837-354d827aae26",
        "1553778263-73a83bab9b0c",
        "1614632537190-23e4146777db",
        "1574629810360-7efbbe195018",
    ],
    "Basketbol": [
        "1516802273409-68526ee1bdd6",
        "1546519638-68e109498ffc",
        "1519861531473-9200262188bf",
        "1579338559194-a162d19bf842",
    ],
    "Koşu": [
        "1542291026-7eec264c27ff",
        "1600269452121-4f2416e55c28",
        "1525966222134-fcfa99b8ae77",
        "1551107696-a4b0c5a0d9a2",
        "1549298916-b41d501d3772",
        "1606107557195-0e29a4b5b4aa",
        "1595950653106-6c9ebd614d3a",
        "1460353581641-37baddab0fa2",
    ],
    "Fitness": [
        "1627483298606-cf54c61779a9",
        "1583454110551-21f2fa2afe61",
        "1517836357463-d25dfeac3438",
        "1534438327276-14e5300c3a48",
        "1571019614242-c5c5dee9f50b",
        "1599058917212-d750089bc07e",
        "1601422407692-ec4eeec1d9b3",
    ],
    "Tenis": [
        "1530915365347-e35b749a0381",
        "1595435934249-5df7ed86e1c0",
        "1622279457486-62dcc4a431d6",
    ],
    "Spor Giyim": [
        "1521572163474-6864f9cf17ab",
        "1609873814058-a8928924184a",
        "1556821840-3a63f95609a7",
        "1515886657613-9f3515b0c78f",
        "1591047139829-d91aecb6caea",
    ],
    "Dövüş Sporları": [
        "1549719386-74dfcbf7dbed",
        "1517438322307-e67111335449",
        "1599058917765-a780eda07a3e",
    ],
    "Bisiklet": [
        "1485965120184-e220f721d03e",
        "1532298229144-0ec0c57515c7",
        "1507035895480-2b3156c31fc8",
        "1571068316344-75bc76f77890",
    ],
    "Yüzme": [
        "1530549387789-4c1017266635",
        "1519315901367-f34ff9154487",
        "1600965962102-9d260a71890d",
    ],
    "Outdoor": [
        "1553062407-98eeb64c6a62",
        "1622560480654-d96214fdc887",
        "1504280390367-361c6d9f38f4",
        "1478131143081-80f7f84ca84d",
    ],
    "Kamp ve Aksesuar": [
        "1583797227225-4233106c5a2a",
        "1602143407151-7111542de6e8",
        "1523275335684-37898b6baf30",
        "1508685096489-7aacd43bd3b1",
        "1505740420928-5e560c06d30e",
        "1590658268037-6bf12165a8df",
    ],
}

# Birleştirilmiş, tekil mağaza tanımları (V6'daki "Decathlon" / "Decathlon Türkiye" çift kaydı giderildi)
STORES = [
    ("Trendyol", "https://www.trendyol.com/sr?q="),
    ("Hepsiburada", "https://www.hepsiburada.com/ara?q="),
    ("Amazon Türkiye", "https://www.amazon.com.tr/s?k="),
    ("Decathlon", "https://www.decathlon.com.tr/search?Ntt="),
    ("Supplementler.com", "https://www.supplementler.com/arama?q="),
    ("Sporthink", "https://www.sporthink.com.tr/arama?q="),
    ("Boyner", "https://www.boyner.com.tr/arama?q="),
    ("Adidas Türkiye", "https://www.adidas.com.tr/tr/search?q="),
]
STORE_MAP = dict(STORES)

BRAND_URLS = {
    "Nike": "https://www.nike.com/tr", "Adidas": "https://www.adidas.com.tr",
    "Puma": "https://tr.puma.com", "Mizuno": "https://www.mizuno.com.tr",
    "New Balance": "https://www.newbalance.com.tr", "Uhlsport": "https://www.uhlsport.com",
    "Reusch": "https://www.reusch.com", "Kipsta": "https://www.decathlon.com.tr",
    "Select": "https://www.select-sport.com", "Spalding": "https://www.spalding.com",
    "Wilson": "https://www.wilson.com", "Molten": "https://www.molten.com.tr",
    "Under Armour": "https://www.underarmour.com.tr", "Jordan": "https://www.nike.com/tr",
    "Tarmak": "https://www.decathlon.com.tr", "Head": "https://www.head.com",
    "Babolat": "https://www.babolat.com", "Yonex": "https://www.yonex.com",
    "Dunlop": "https://www.dunlopsports.com", "Tecnifibre": "https://www.tecnifibre.com",
    "Artengo": "https://www.decathlon.com.tr", "Asics": "https://www.asics.com.tr",
    "Brooks": "https://www.brooksrunning.com", "Hoka": "https://www.hoka.com",
    "Saucony": "https://www.saucony.com", "On": "https://www.on.com",
    "Kiprun": "https://www.decathlon.com.tr", "Domyos": "https://www.decathlon.com.tr",
    "Bowflex": "https://www.bowflex.com", "Reebok": "https://www.reebok.com.tr",
    "Harbinger": "https://www.harbingerfitness.com", "TheraBand": "https://www.theraband.com",
    "Theragun": "https://www.therabody.com", "TriggerPoint": "https://www.tptherapy.com",
    "Kettler": "https://www.kettlersport.com", "Columbia": "https://www.columbia.com.tr",
    "The North Face": "https://www.thenorthface.com.tr", "Rockrider": "https://www.decathlon.com.tr",
    "Triban": "https://www.decathlon.com.tr", "Van Rysel": "https://www.decathlon.com.tr",
    "Bianchi": "https://www.bianchi.com", "Giant": "https://www.giant-bicycles.com",
    "Garmin": "https://www.garmin.com.tr", "Shimano": "https://bike.shimano.com",
    "Giro": "https://www.giro.com", "Abus": "https://www.abus.com",
    "Topeak": "https://www.topeak.com", "Speedo": "https://www.speedo.com",
    "Arena": "https://www.arenasport.com", "TYR": "https://www.tyr.com",
    "Nabaiji": "https://www.decathlon.com.tr", "Aqua Sphere": "https://www.aquasphereswim.com",
    "Finis": "https://www.finisinc.com", "Quechua": "https://www.decathlon.com.tr",
    "Forclaz": "https://www.decathlon.com.tr", "Salomon": "https://www.salomon.com",
    "Merrell": "https://www.merrell.com", "Osprey": "https://www.osprey.com",
    "Black Diamond": "https://www.blackdiamondequipment.com", "Petzl": "https://www.petzl.com",
    "Polar": "https://www.polar.com", "Suunto": "https://www.suunto.com",
    "JBL": "https://www.jbl.com.tr", "Stanley": "https://www.stanley1913.com",
    "Coleman": "https://www.coleman.com", "Opinel": "https://www.opinel.com",
    "Optimum Nutrition": "https://www.optimumnutrition.com", "Myprotein": "https://www.myprotein.com.tr",
    "Hardline": "https://www.hardline.com.tr", "Bigjoy": "https://www.bigjoy.com.tr",
    "Dymatize": "https://www.dymatize.com", "MuscleTech": "https://www.muscletech.com",
    "BSN": "https://www.gobsn.com", "Applied Nutrition": "https://appliednutrition.uk",
    "Protein Ocean": "https://proteinocean.com", "Barebells": "https://barebells.com",
    "Grenade": "https://www.grenade.com", "Solgar": "https://www.solgar.com.tr",
    "Venum": "https://www.venum.com", "Everlast": "https://www.everlast.com",
    "Hayabusa": "https://www.hayabusafight.com", "RDX": "https://rdxsports.com",
    "Outshock": "https://www.decathlon.com.tr",
}

# V6'dan korunan 5 gerçek kaynak sayfası kaydı (ISO tarih + ilk history kaydı düzeltilmiş)
REAL_SEEDS = [
    {
        "id": "adidas-JS0349",
        "name": "Predator Club Çim Saha/Çoklu Zemin Kramponu",
        "brand": "Adidas",
        "category": "Futbol",
        "sub": "Krampon",
        "model": "JS0349",
        "spec": "Çim saha / çoklu zemin futbol kramponu",
        "color": "Kırmızı / Siyah / Beyaz",
        "official_url": "https://www.adidas.com.tr/tr/predator-club-cim-saha-coklu-zemin-kramponu/JS0349.html",
        "store": "Adidas Türkiye",
        "price": 2339.0,
        "observed_at": "2026-11-14",
    },
    {
        "id": "adidas-HM4976",
        "name": "Pro 3.0 Resmi Maç Topu",
        "brand": "Adidas",
        "category": "Basketbol",
        "sub": "Basketbol Topu",
        "model": "HM4976",
        "spec": "Resmî standart 7 numara maç topu",
        "color": "Turuncu / Siyah",
        "official_url": "https://www.adidas.com.tr/tr/pro-3.0-resmi-mac-topu/HM4976.html",
        "store": "Adidas Türkiye",
        "price": 4449.0,
        "observed_at": "2026-11-14",
    },
    {
        "id": "artengo-8600512",
        "name": "Tenis Topu 3 Adet Sarı TB160",
        "brand": "Artengo",
        "category": "Tenis",
        "sub": "Tenis Topu",
        "model": "8600512",
        "spec": "3'lü basınçsız antrenman tenis topu",
        "color": "Sarı",
        "official_url": "https://www.decathlon.com.tr/p/tenis-topu-3-adet-sari-tb160/_/R-p-327414",
        "store": "Decathlon",
        "price": 250.0,
        "observed_at": "2026-11-14",
    },
    {
        "id": "artengo-8588569",
        "name": "Tenis Topu 3 Adet Turuncu TB110",
        "brand": "Artengo",
        "category": "Tenis",
        "sub": "Tenis Topu",
        "model": "8588569",
        "spec": "Başlangıç seviyesi 3'lü tenis topu",
        "color": "Turuncu",
        "official_url": "https://www.decathlon.com.tr/p/tenis-topu-3-adet-turuncu-tb110/_/R-p-325854",
        "store": "Decathlon",
        "price": 225.0,
        "observed_at": "2026-11-14",
    },
    {
        "id": "kiprun-8901351",
        "name": "Koşu Çorabı Orta Boy Konçlu Run900",
        "brand": "Kiprun",
        "category": "Koşu",
        "sub": "Koşu Giyim ve Çorap",
        "model": "8901351",
        "spec": "Nefes alabilen orta boy konçlu koşu çorabı",
        "color": "Beyaz",
        "official_url": "https://www.decathlon.com.tr/p/kosu-corabi-run900/_/R-p-352967",
        "store": "Decathlon",
        "price": 395.0,
        "observed_at": "2026-11-14",
    },
]

# 12 kategori x alt kategori şablonları -> 7.000 gerçekçi spor ürünü üretimi
TEMPLATES = [
    # (Kategori, Alt Kategori, Markalar, Seriler, Varyantlar, Fiyat Aralığı TL, Özellik Açıklaması)
    ("Supplement", "Whey Protein",
     ["Optimum Nutrition", "Myprotein", "Hardline", "Bigjoy", "Dymatize", "MuscleTech", "BSN", "Applied Nutrition", "Protein Ocean"],
     ["Gold Standard Whey", "Impact Whey", "Whey 3 Matrix", "BigWhey Classic", "ISO100 Hydrolyzed", "Nitro-Tech Gold", "Syntha-6 Edge", "Clear Whey Isolate"],
     ["908 g Çikolata", "908 g Çilek", "1000 g Muz", "1600 g Kurabiye", "2000 g Çikolata", "2270 g Çift Çikolata", "2270 g Vanilya", "2300 g Çilek", "2500 g Fındık"],
     (1150, 4890), "Yüksek protein oranlı antrenman sonrası whey protein tozu"),

    ("Supplement", "Kreatin",
     ["Optimum Nutrition", "Myprotein", "Hardline", "Bigjoy", "MuscleTech", "Applied Nutrition", "Protein Ocean"],
     ["Micronized Creatine", "Creatine Monohydrate", "Creapure Pro", "Platinum 100% Creatine", "Buffered Creatine"],
     ["120 g Aromasız", "250 g Aromasız", "300 g Aromasız", "300 g Limon", "400 g Aromasız", "500 g Aromasız", "500 g Karpuz", "1000 g Ekonomik"],
     (390, 1850), "Saf mikronize kreatin monohidrat güç ve performans takviyesi"),

    ("Supplement", "BCAA ve Amino Asit",
     ["Optimum Nutrition", "Myprotein", "Hardline", "Bigjoy", "Applied Nutrition", "Protein Ocean"],
     ["BCAA 2:1:1", "BCAA 4:1:1", "Essential EAA", "Amino Energy", "L-Glutamine Pure", "L-Carnitine Thermo"],
     ["250 g Karpuz", "270 g Yeşil Elma", "300 g Şeftali", "345 g Orman Meyveli", "420 g Limon", "450 g Tropikal", "500 g Aromasız"],
     (450, 1790), "Kas onarımı ve antrenman dayanıklılığı için amino asit formülü"),

    ("Supplement", "Pre-Workout ve Gainer",
     ["Optimum Nutrition", "Myprotein", "Hardline", "Dymatize", "Applied Nutrition", "Bigjoy", "Protein Ocean"],
     ["Gold Pre-Workout", "ABE Pre-Workout", "THE Pre-Workout", "Serious Mass Gainer", "Progainer", "Super Mass Gainer"],
     ["300 g Kola", "315 g Mavi Ahududu", "360 g Turunç", "2720 g Çikolata", "3000 g Çilek", "5000 g Çikolata", "5450 g Vanilya"],
     (690, 3950), "Antrenman öncesi enerji ve karbonhidrat-protein destek ürünü"),

    ("Supplement", "Protein Bar ve Vitamin",
     ["Barebells", "Grenade", "Myprotein", "Optimum Nutrition", "Solgar", "Hardline", "Protein Ocean"],
     ["Carb Killa Bar", "Layered Protein Bar", "Soft Protein Bar", "Opti-Men Multivitamin", "Omega 3 Fish Oil", "Vitamin D3+K2", "ZMA Night"],
     ["55 g Tekli", "60 g Karamel", "12'li Kutu Çikolata", "12'li Kutu Beyaz Çikolata", "60 Kapsül", "90 Tablet", "120 Softjel"],
     (120, 1690), "Günlük protein atıştırmalığı ve mikro besin vitamin desteği"),

    ("Futbol", "Krampon",
     ["Nike", "Adidas", "Puma", "Mizuno", "New Balance", "Kipsta"],
     ["Mercurial Vapor 16", "Mercurial Superfly 10", "Phantom GX 2", "Tiempo Legend 10", "Predator Elite", "Predator League", "F50 League", "Copa Pure 2", "Future 8 Match", "Ultra 5 Pro", "Morelia Neo IV"],
     ["FG Kırmızı 41", "FG Siyah 42", "FG/MG Beyaz 42.5", "FG Mavi 43", "AG Neon Sarı 44", "TF Halı Saha 42", "TF Halı Saha 43", "SG Çivili 44"],
     (1890, 9850), "Yüksek zemin tutuşlu çim saha ve halı saha futbol ayakkabısı"),

    ("Futbol", "Futbol Topu",
     ["Adidas", "Nike", "Puma", "Select", "Kipsta", "Molten"],
     ["UCL Pro Match", "Tiro League TB", "Flight Premier", "Academy Team", "Orbita LaLiga", "Brillant Super", "F500 Hybrid"],
     ["5 No Beyaz/Mavi", "5 No Sarı Kışlık", "5 No Turuncu", "4 No Antrenman", "5 No FIFA Quality Pro", "5 No Dikişsiz"],
     (590, 4250), "Isıl yapıştırma panelli maç ve antrenman futbol topu"),

    ("Futbol", "Kaleci Eldiveni ve Tekmelik",
     ["Reusch", "Uhlsport", "Adidas", "Nike", "Puma", "Kipsta"],
     ["Attrakt Gold X", "Speed Contact Grip", "Predator Pro GK", "Grip3 Kaleci", "Mercurial Lite Tekmelik", "Tiro League Tekmelik", "Ultra Sleeve Tekmelik"],
     ["8 Numara Siyah", "9 Numara Beyaz/Kırmızı", "10 Numara Neon", "11 Numara Pro", "M Beden", "L Beden"],
     (420, 3890), "Yüksek lateks tutuşlu kaleci eldiveni ve darbe emici tekmelik"),

    ("Futbol", "Futbol Forma ve Antrenman",
     ["Nike", "Adidas", "Puma", "Kipsta", "Under Armour"],
     ["Dri-FIT Academy 24 Forma", "Tiro 24 Antrenman Forma", "teamGOAL Maç Forması", "Milano 23 Konç Çorap", "Agility Huni Seti", "Çeviklik Merdiveni 6m"],
     ["S Lacivert", "M Kırmızı", "L Siyah", "XL Beyaz", "Çiftli Paket", "40'lı Antrenman Set"],
     (290, 1950), "Ter tutmayan maç forması ve saha içi çeviklik ekipmanı"),

    ("Basketbol", "Basketbol Ayakkabısı",
     ["Nike", "Jordan", "Adidas", "Under Armour", "Puma"],
     ["LeBron XXII", "G.T. Cut 3", "Giannis Immortality 4", "Ja 2", "Luka 3", "Tatum 3", "Dame 9", "Harden Vol. 9", "Curry 12", "MB.04"],
     ["41 Siyah/Altın", "42 Beyaz/Kırmızı", "42.5 Mor/Neon", "43 Lacivert", "44 Gri/Turuncu", "44.5 Özel Seri", "45 Siyah"],
     (2690, 8950), "Yüksek bilek destekli ve yastıklamalı salon basketbol ayakkabısı"),

    ("Basketbol", "Basketbol Topu",
     ["Wilson", "Spalding", "Molten", "Tarmak", "Nike"],
     ["Evolution Indoor", "NBA Authentic", "TF-1000 Legacy", "TF-250 React", "BG4500 FIBA", "BG5000 Pro", "BT900 Grip"],
     ["7 No Salon Deri", "7 No İç/Dış Saha", "6 No Kadın Maç", "5 No Genç", "7 No Kauçuk Street"],
     (650, 4190), "Yüksek tutuşlu kompozit deri salon ve dış saha basketbol topu"),

    ("Basketbol", "Basketbol Giyim ve Ekipman",
     ["Nike", "Jordan", "Adidas", "Tarmak", "Spalding", "Under Armour"],
     ["Dri-FIT Icon Forma", "DNA Mesh Şort", "Elite Crew Çorap", "B700 Duvar Potası", "Ağır Hizmet Pota Filesi", "Şut Kolluğu Sleeve"],
     ["M Siyah", "L Kırmızı", "XL Beyaz", "Standart Boy", "Çelik Çember Uyumlu"],
     (260, 5400), "Nefes alabilen fileli basketbol tekstili ve saha ekipmanı"),

    ("Koşu", "Yol Koşu Ayakkabısı",
     ["Nike", "Adidas", "Asics", "Brooks", "Hoka", "Saucony", "New Balance", "On", "Mizuno", "Kiprun"],
     ["Air Zoom Pegasus 41", "Vomero 18", "Vaporfly 3", "Adizero Boston 12", "Ultraboost 5", "Gel-Nimbus 27", "Novablast 5", "Ghost 16", "Clifton 10", "Endorphin Speed 4", "Fresh Foam 1080v14", "Cloudmonster 2", "Wave Rider 28"],
     ["40 Beyaz/Turuncu", "41 Siyah/Beyaz", "42 Neon Yeşil", "42.5 Mavi", "43 Gri/Lime", "44 Lacivert", "44.5 Kırmızı"],
     (2790, 10900), "Yüksek enerji dönüşümlü orta tabanlı asfalt koşu ayakkabısı"),

    ("Koşu", "Patika ve Trail Ayakkabısı",
     ["Hoka", "Salomon", "Asics", "Nike", "Adidas", "Brooks", "New Balance", "Saucony"],
     ["Speedgoat 6", "Speedcross 6", "Trabuco Max 3", "Pegasus Trail 5 GTX", "Terrex Agravic Speed", "Cascadia 18", "Hierro v8"],
     ["41 Haki", "42 Siyah/Turuncu", "42.5 Gore-Tex Gri", "43 Koyu Yeşil", "44 Toprak", "45 Siyah"],
     (3290, 9400), "Kaymaz dişli tabanlı ve su itici arazi koşu ayakkabısı"),

    ("Koşu", "Koşu Giyim ve Çorap",
     ["Nike", "Adidas", "Asics", "Kiprun", "Under Armour", "Hoka"],
     ["Dri-FIT ADV Koşu Atleti", "Own The Run 5\" Şort", "Run900 Konçlu Çorap", "Reflektörlü Koşu Rüzgarlığı", "Maraton Bel Kemeri", "Yumuşak Flask 500 ml"],
     ["S Siyah", "M Fosforlu Sarı", "L Lacivert", "XL Gri", "39-42 Numara", "43-46 Numara"],
     (290, 2890), "Ultra hafif ter tahliyeli koşu tekstili ve yarış aksesuarı"),

    ("Fitness", "Dambıl ve Kettlebell",
     ["Domyos", "Bowflex", "Reebok", "Kettler", "Adidas"],
     ["Hex Kauçuk Dambıl", "SelectTech Ayarlanabilir Dambıl", "Vidalı Dambıl Çantalı Set", "Döküm Kettlebell", "Vinil Kaplı Kettlebell", "Neopren Dambıl Çifti"],
     ["2x2 kg", "2x5 kg", "7.5 kg Tek", "10 kg Tek", "12.5 kg Tek", "16 kg Pro", "20 kg Çantalı Set", "24 kg Seçmeli", "32 kg Ağır"],
     (490, 12900), "Ev ve stüdyo ağırlık antrenmanı için dengeli serbest ağırlık"),

    ("Fitness", "Halter Barı ve Plaka",
     ["Domyos", "Reebok", "Kettler", "Bowflex"],
     ["Olimpik Halter Barı 50 mm", "EZ Curl Z-Bar", "Kauçuk Bumper Plaka", "Döküm Ağırlık Plakası", "Kilitli Yaylı Klips Çifti"],
     ["120 cm Krom", "180 cm Antrenman", "220 cm 20 kg Olimpik", "2x5 kg Plaka", "10 kg Bumper", "15 kg Bumper", "20 kg Olimpik Plaka"],
     (350, 8450), "Standart ve olimpik çap uyumlu çelik bar ve ağırlık plakası"),

    ("Fitness", "Bench Sehpası ve Kardiyo",
     ["Domyos", "Kettler", "Bowflex", "Reebok"],
     ["Bench 500 Katlanır Sehpa", "Bench 900 Eğimli Sehpa", "Power Rack Squat İstasyonu", "Run 500 Katlanır Koşu Bandı", "Alpha Run 200 Koşu Bandı", "Manyetik Kondisyon Bisikleti", "Kürek Çekme Makinesi"],
     ["Ev Tipi Kompakt", "Yarı Profesyonel", "Bluetooth Ekranlı", "150 kg Taşıma Kapasiteli", "Katlanabilir Şasi"],
     (2950, 29900), "Ayarlanabilir açı mekanizmalı ağırlık sehpası ve kardiyo cihazı"),

    ("Fitness", "Mat, Bant ve Toparlanma",
     ["Domyos", "TheraBand", "Theragun", "TriggerPoint", "Harbinger", "Nike", "Under Armour"],
     ["TPE Yoga Matı 8 mm", "Pilates Matı 15 mm", "Direnç Bandı Pro", "Relief Masaj Tabancası", "GRID Foam Roller", "Wristwrap Ağırlık Eldiveni", "Çelik Telli Atlama İpi", "Kapı Barfiks Barı"],
     ["Hafif Direnç 15 kg", "Orta Direnç 25 kg", "Sert Direnç 45 kg", "Siyah Kaymaz", "M Beden Eldiven", "L Beden Eldiven"],
     (250, 7490), "Esneklik, mobilite, kavrama desteği ve kas toparlanma ekipmanı"),

    ("Tenis", "Tenis Raketi",
     ["Wilson", "Babolat", "Head", "Yonex", "Dunlop", "Tecnifibre", "Artengo"],
     ["Pro Staff 97 v14", "Blade 98 16x19 v9", "Clash 100 v2", "Pure Drive 2025", "Pure Aero 98", "Speed MP 2024", "Radical MP", "EZONE 100", "VCORE 98", "TFight 300", "TR990 Power Pro"],
     ["Grip 2 (4 1/4) Kordajsız", "Grip 3 (4 3/8) Kordajsız", "Grip 2 Kordajlı", "Grip 3 Kordajlı", "300 g Turnuva", "285 g Lite"],
     (2190, 11400), "Grafit kompozit gövdeli kontrol ve spin odaklı tenis raketi"),

    ("Tenis", "Tenis Topu ve Aksesuar",
     ["Wilson", "Babolat", "Head", "Dunlop", "Artengo", "Yonex"],
     ["US Open Extra Duty", "Roland Garros Clay", "Tour XT Turnuva", "Fort All Court", "Super Tour 9'lu Çanta", "Pro Overgrip Set", "RPM Blast Kordaj 12m"],
     ["3'lü Kutu", "4'lü Basınçlı Kutu", "18'li Antrenman Paketi", "Beyaz 3'lü Grip", "6 Raket Kapasiteli", "9 Raket Termo Çanta"],
     (190, 4850), "ITF onaylı kort topu, raket taşıma çantası ve kordaj ekipmanı"),

    ("Tenis", "Tenis Ayakkabısı",
     ["Asics", "Nike", "Adidas", "Babolat", "Wilson", "Mizuno"],
     ["Gel-Resolution 9", "Solution Speed FF 3", "Court Air Zoom Vapor 11", "Barricade 13", "Jet Mach 3", "Rush Pro 4.0"],
     ["40 Beyaz/Lacivert", "41 Sert Kort", "42 Toprak Kort Clay", "42.5 Siyah/Lime", "43 Mavi/Beyaz", "44 Gri"],
     (2890, 7650), "Yanal kayma destekli aşınmaya dayanıklı sert ve toprak kort ayakkabısı"),

    ("Spor Giyim", "Antrenman Tişörtü",
     ["Nike", "Adidas", "Under Armour", "Puma", "Reebok", "New Balance", "Domyos"],
     ["Dri-FIT Legend Tee", "Own The Run Tee", "Tech 2.0 V-Neck", "Train Favorite Tee", "Workout Ready Mesh", "Athletics Core Tee"],
     ["S Siyah", "M Beyaz", "M Lacivert", "L Antrasit", "L Zeytin Yeşili", "XL Siyah", "XL Bordo"],
     (490, 1790), "Hızlı kuruyan mikro gözenekli günlük antrenman tişörtü"),

    ("Spor Giyim", "Sweatshirt ve Eşofman",
     ["Nike", "Adidas", "Puma", "Under Armour", "New Balance", "Reebok", "Columbia"],
     ["Sportswear Club Fleece Hoodie", "Essentials 3-Stripes Eşofman", "Adicolor Firebird Üst", "Rival Fleece Kapüşonlu", "Tech Fleece Jogger Alt", "TeamLIGA Dar Paça Eşofman"],
     ["S Gri Melanj", "M Siyah", "L Lacivert", "L Haki", "XL Siyah", "XL Krem"],
     (1190, 4590), "Yumuşak iç dokulu antrenman öncesi ve günlük spor giyim"),

    ("Spor Giyim", "Şort, Tayt ve Yağmurluk",
     ["Nike", "Adidas", "Under Armour", "Puma", "Columbia", "The North Face"],
     ["Challenger 7\" Şort", "Pro Dri-FIT Kompresyon Tayt", "Launch 2-in-1 Şort", "Terrex Su Geçirmez Yağmurluk", "Resolve 2 Rüzgarlık", "HeatGear Termal İçlik"],
     ["S Siyah", "M Lacivert", "L Siyah", "L Koyu Yeşil", "XL Antrasit"],
     (650, 5690), "Esnek hareket kesimli spor şortu, kompresyon taytı ve dış katman"),

    ("Dövüş Sporları", "Boks ve MMA Eldiveni",
     ["Venum", "Everlast", "Hayabusa", "RDX", "Adidas", "Outshock"],
     ["Challenger 3.0 Boks", "Elite Pro Boks", "T3 Bilek Destekli Boks", "Speed 50 Antrenman", "Challenger MMA Sparring", "F2 Grappling MMA"],
     ["10 oz Siyah/Altın", "12 oz Kırmızı/Siyah", "14 oz Mat Siyah", "16 oz Sparring Beyaz", "M/L Açık Parmak"],
     (890, 5490), "Çok katmanlı darbe emici köpüklü boks ve karma dövüş eldiveni"),

    ("Dövüş Sporları", "Kum Torbası ve Koruyucu",
     ["Everlast", "Venum", "Outshock", "RDX", "Adidas"],
     ["Nevatear Asılı Kum Torbası", "Deri Ağır Antrenman Torbası", "4.5 m El Bandajı", "Elite Kafa Koruyucu Kask", "Jel Dişlik", "Muay Thai Kaval Koruyucu"],
     ["100 cm 28 kg", "120 cm 35 kg", "150 cm Kickboks", "Çiftli Siyah Bandaj", "Çiftli Kırmızı Bandaj", "L Beden Koruyucu"],
     (240, 6290), "Dayanıklı zincir askılı kum torbası ve tam temas koruyucu ekipman"),

    ("Bisiklet", "Dağ ve Yol Bisikleti",
     ["Rockrider", "Triban", "Van Rysel", "Bianchi", "Giant"],
     ["ST 520 27.5\" MTB", "EXPL 540 29\" Dağ Bisikleti", "RC 520 Disk Yol Bisikleti", "RCR Alüminyum Yarış", "Magma 9.2 Hidrolik MTB", "Talon 3 29\" MTB"],
     ["S Kadro Antrasit", "M Kadro Mat Siyah", "L Kadro Kırmızı", "L Kadro Metalik Mavi", "XL Kadro Haki"],
     (11500, 34900), "Alüminyum kadrolu ve disk frenli arazi/yol performans bisikleti"),

    ("Bisiklet", "Kask, Kilit ve Elektronik",
     ["Garmin", "Giro", "Abus", "Shimano", "Topeak", "Rockrider", "Van Rysel"],
     ["Edge 540 GPS Bilgisayar", "Varia RTL515 Radar Işık", "Register MIPS Kask", "RCR Yol Kaskı", "Granit XPlus U-Kilit", "PD-M520 Kilitli Pedal", "Mini 20 Pro Alyan Seti", "USB Şarjlı Ön/Arka Far"],
     ["M (55-59 cm) Beyaz", "L (59-63 cm) Mat Siyah", "Standart Paket", "Sensörlü Bundle"],
     (450, 15900), "Sürüş güvenliği, navigasyon telemetrisi ve mekanik bakım donanımı"),

    ("Yüzme", "Yüzücü Gözlüğü ve Bone",
     ["Speedo", "Arena", "TYR", "Nabaiji", "Aqua Sphere", "Finis"],
     ["Fastskin Speedsocket 2", "Biofuse 2.0 Gözlük", "Cobra Ultra Swipe Mirror", "Tracer X Yarış Gözlüğü", "Kalıplı Silikon Bone", "Merkez Şnorkel"],
     ["Aynalı Cam Mavi", "Dumanlı Cam Siyah", "Şeffaf Havuz Camı", "Yetişkin Standart"],
     (280, 2950), "Buğu önleyici UV korumalı hidrodinamik yüzücü gözlüğü ve bone"),

    ("Yüzme", "Mayo, Palet ve Havuz Çantası",
     ["Speedo", "Arena", "TYR", "Nabaiji"],
     ["Endurance+ Antrenman Mayo", "One Biglogo Yüzücü Mayo", "Jammer Erkek Yarış Şortu", "Kısa Antrenman Paleti", "Alliance 45L Havuz Çantası", " Kompakt Mikrofiber Havlu"],
     ["S Lacivert", "M Siyah", "L Siyah/Mavi", "39-40 Palet", "41-42 Palet", "43-44 Palet", "L Boy 80x130 cm"],
     (340, 4290), "Klora dayanıklı havuz mayosu, ayak paleti ve ıslak bölmeli çanta"),

    ("Outdoor", "Trekking Botu ve Ayakkabı",
     ["Salomon", "Columbia", "The North Face", "Merrell", "Quechua", "Forclaz"],
     ["X Ultra 4 Mid GTX", "Quest 4 Gore-Tex Bot", "Newton Ridge Plus II", "Hedgehog 3 Su Geçirmez", "Moab 3 GTX", "MH500 Waterproof Bot"],
     ["40 Haki/Siyah", "41 Kahverengi", "42 Koyu Gri", "42.5 Siyah GTX", "43 Zeytin", "44 Antrasit"],
     (2950, 9650), "Vibram/Contagrip tabanlı su geçirmez doğa yürüyüşü botu"),

    ("Outdoor", "Sırt Çantası ve Baton",
     ["Osprey", "Salomon", "The North Face", "Quechua", "Forclaz", "Black Diamond", "Petzl"],
     ["Talon 22 Sırt Çantası", "Borealis 28L Çanta", "MH500 30L Havalandırmalı Çanta", "Adv Skin 12 Hidrasyon Yeleği", "Trail Ergo Cork Baton", "Actik Core 600 Lümen Kafa Lambası"],
     ["20 Litre Siyah", "28 Litre Lacivert", "30 Litre Haki", "45+10 Litre Kamp", "Çiftli Karbon/Alüminyum", "Şarjlı Bataryalı"],
     (590, 6850), "Ergonomik sırt destekli doğa çantası, yürüyüş batonu ve aydınlatma"),

    ("Kamp ve Aksesuar", "Çadır, Uyku Tulumu ve Termos",
     ["Stanley", "Coleman", "Quechua", "Forclaz", "Opinel"],
     ["Classic Vakumlu Termos", "Adventure Kamp Termosu", "2 Seconds Fresh&Black Çadır", "Darwin 3 Kişilik Çadır", "Arpenaz 0°C Uyku Tulumu", "Kendiliğinden Şişen Kamp Matı", "Paslanmaz Çelik Kamp Çakısı"],
     ["0.75 L Yeşil", "1.0 L Hammertone Yeşil", "1.4 L Mat Siyah", "2 Kişilik", "3 Kişilik", "4 Kişilik Aile"],
     (550, 11900), "Dört mevsim izolasyonlu kamp barınma ekipmanı ve çelik termos"),

    ("Kamp ve Aksesuar", "Akıllı Spor Saati ve Kulaklık",
     ["Garmin", "Polar", "Suunto", "JBL", "Nike", "Under Armour"],
     ["Forerunner 165 Music GPS", "Forerunner 265 AMOLED", "Venu 3 Spor Saati", "Pacer Pro Nabız Saati", "Race Titanyum GPS", "H10 Göğüs Nabız Bandı", "Endurance Peak 3 TWS Kulaklık", "Brasilia 60L Spor Çantası"],
     ["Siyah Silikon Kordon", "Beyaz/Turkuaz", "Titanyum Gri", "Su Geçirmez IP68", "Orta Boy 45L", "Büyük Boy 60L"],
     (790, 19800), "GPS antrenman takibi, kalp atış sensörü ve tere dayanıklı ses ekipmanı"),
]

COLORS = ["Siyah", "Beyaz", "Lacivert", "Kırmızı", "Zeytin Yeşili", "Antrasit Gri", "Turuncu", "Mavi"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
 id TEXT PRIMARY KEY,
 name TEXT NOT NULL,
 brand TEXT NOT NULL,
 category TEXT NOT NULL,
 sub TEXT NOT NULL DEFAULT '',
 model TEXT,
 spec TEXT DEFAULT '',
 official_url TEXT,
 color TEXT,
 image_url TEXT,
 norm_text TEXT NOT NULL DEFAULT '',
 source TEXT NOT NULL DEFAULT 'verified_page',
 verified_note TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS offers (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 product_id TEXT NOT NULL REFERENCES products(id),
 store TEXT NOT NULL,
 price REAL NOT NULL CHECK (price >= 0),
 shipping REAL,
 currency TEXT NOT NULL DEFAULT 'TRY',
 url TEXT NOT NULL,
 observed_at TEXT NOT NULL,
 source TEXT NOT NULL DEFAULT 'authorized_feed',
 UNIQUE(product_id, store, url)
);
CREATE TABLE IF NOT EXISTS history (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 offer_id INTEGER NOT NULL REFERENCES offers(id),
 price REAL NOT NULL CHECK (price >= 0),
 recorded_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_prod_cat ON products(category, sub);
CREATE INDEX IF NOT EXISTS idx_prod_brand ON products(brand);
CREATE INDEX IF NOT EXISTS idx_offer_product ON offers(product_id);
CREATE INDEX IF NOT EXISTS idx_history_offer ON history(offer_id, recorded_at);
"""


def normalize_tr(s: str) -> str:
    s = str(s or "").casefold().translate(
        str.maketrans({"ı": "i", "İ": "i", "ş": "s", "ğ": "g", "ü": "u", "ö": "o", "ç": "c"})
    )
    return "".join(ch for ch in unicodedata.normalize("NFKD", s) if not unicodedata.combining(ch))


def slug(text: str) -> str:
    t = normalize_tr(text)
    out = []
    for ch in t:
        if ch.isalnum():
            out.append(ch)
        elif out and out[-1] != "-":
            out.append("-")
    return "".join(out).strip("-")


def md5_int(text: str) -> int:
    return int(hashlib.md5(text.encode("utf-8")).hexdigest()[:12], 16)


def pick_stores_for_category(category: str, seed_val: int, count: int):
    if category == "Supplement":
        pool = ["Supplementler.com", "Trendyol", "Hepsiburada", "Amazon Türkiye"]
    elif category in ("Futbol", "Basketbol", "Koşu", "Spor Giyim", "Tenis"):
        pool = ["Trendyol", "Hepsiburada", "Amazon Türkiye", "Sporthink", "Boyner", "Decathlon"]
    else:
        pool = ["Decathlon", "Trendyol", "Hepsiburada", "Amazon Türkiye", "Sporthink"]
    picked = []
    for i in range(count):
        st = pool[(seed_val + i * 3) % len(pool)]
        while st in picked:
            st = pool[(pool.index(st) + 1) % len(pool)]
        picked.append(st)
    return picked


def generate_all():
    target_demo_count = 7000
    raw_candidates = []

    # Şablonların kartezyen çarpımından zengin, tekrarsız aday havuzu üret
    for cat, sub, brands, series_list, variants, price_range, spec in TEMPLATES:
        for b in brands:
            for ser in series_list:
                for var in variants:
                    raw_candidates.append((cat, sub, b, ser, var, price_range, spec))

    # Dengeli dağılım için deterministik karıştırma (her kategoriden eşit ağırlıklı seçim)
    raw_candidates.sort(key=lambda x: md5_int(f"{x[0]}|{x[1]}|{x[2]}|{x[3]}|{x[4]}"))

    # Alt kategorilere göre yuvarlak-robin (round-robin) seçerek tam 7.000 dengeli ürün al
    by_sub = {}
    for item in raw_candidates:
        by_sub.setdefault((item[0], item[1]), []).append(item)

    selected_demo = []
    sub_keys = sorted(by_sub.keys())
    cursors = {k: 0 for k in sub_keys}
    while len(selected_demo) < target_demo_count:
        progressed = False
        for k in sub_keys:
            if len(selected_demo) >= target_demo_count:
                break
            idx = cursors[k]
            arr = by_sub[k]
            if idx < len(arr):
                selected_demo.append(arr[idx])
                cursors[k] = idx + 1
                progressed = True
        if not progressed:
            break

    # Görsel dizini (tekil fotoğraf ID listesi -> JS boyutunu küçük tutmak için indeksli)
    all_img_ids = []
    img_index_map = {}
    for cat_imgs in VERIFIED_IMAGES.values():
        for pid in cat_imgs:
            if pid not in img_index_map:
                img_index_map[pid] = len(all_img_ids)
                all_img_ids.append(pid)

    products_db = []
    offers_db = []
    history_by_offer_idx = []

    used_ids = set()

    # 1) Önce 5 gerçek doğrulanmış tohum ürün
    for s in REAL_SEEDS:
        pid = s["id"]
        used_ids.add(pid)
        cat_imgs = VERIFIED_IMAGES[s["category"]]
        img_id = cat_imgs[md5_int(pid) % len(cat_imgs)]
        img_url = f"https://images.unsplash.com/photo-{img_id}?auto=format&fit=crop&w=480&q=75"
        norm_t = normalize_tr(f"{s['name']} {s['brand']} {s['category']} {s['sub']} {s['model']} {s['spec']} {s['color']}")
        products_db.append((
            pid, s["name"], s["brand"], s["category"], s["sub"], s["model"], s["spec"],
            s["official_url"], s["color"], img_url, norm_t, "verified_page",
            "Kaynak ürün sayfası kontrol edildi (2026-11-14); anlık canlı stok/fiyat beslemesi değildir."
        ))
        offers_db.append((
            pid, s["store"], s["price"], None, "TRY",
            s["official_url"], s["observed_at"], "reference_snapshot"
        ))
        # V6'daki boş history hatası giderildi: gerçek tohum kaydının ilk tarihli gözlemi eklendi
        history_by_offer_idx.append([(s["observed_at"], s["price"])])

    # 2) 7.000 etiketli DEMO ürün
    for seq, (cat, sub, brand, ser, var, (lo, hi), spec) in enumerate(selected_demo, start=1):
        full_name = f"{ser} — {var}"
        base_slug = slug(f"{brand}-{ser}-{var}")[:58]
        pid = base_slug if base_slug not in used_ids else f"{base_slug}-{seq}"
        used_ids.add(pid)

        hval = md5_int(pid)
        model_code = f"AF-{slug(brand)[:3].upper()}-{10000 + (hval % 89999)}"
        color = COLORS[hval % len(COLORS)]
        cat_imgs = VERIFIED_IMAGES[cat]
        img_id = cat_imgs[hval % len(cat_imgs)]
        img_url = f"https://images.unsplash.com/photo-{img_id}?auto=format&fit=crop&w=480&q=75"
        official_url = BRAND_URLS.get(brand, "")
        norm_t = normalize_tr(f"{full_name} {brand} {cat} {sub} {model_code} {spec} {color}")

        products_db.append((
            pid, full_name, brand, cat, sub, model_code, spec,
            official_url, color, img_url, norm_t, "demo_catalog",
            "DEMO kayıt: Ürün varyantı, görsel eşleşmesi ve fiyat geçmişi proje gösterimi için üretilmiştir; canlı mağaza fiyatı değildir."
        ))

        base_price = lo + (hval % max(50, (hi - lo)))
        base_price = round(base_price / 10) * 10 + 9.90

        n_offers = 2 + (hval % 3)  # 2, 3 veya 4 mağaza karşılaştırması
        chosen_stores = pick_stores_for_category(cat, hval, n_offers)

        for k, st_name in enumerate(chosen_stores):
            st_hash = md5_int(pid + st_name)
            factor = [0.96, 1.0, 1.035, 1.07, 0.985][st_hash % 5]
            curr_price = max(49.90, round((base_price * factor) / 10) * 10 + 9.90)
            # Kargo şeffaflığı: 0.0 = Ücretsiz kargo, 49.90 / 69.90 = Ücretli, None = Kargo mağazada görülür
            shipping = [0.0, 0.0, 49.90, 69.90, None][st_hash % 5]
            offer_url = STORE_MAP[st_name] + quote(f"{brand} {ser}")

            offers_db.append((
                pid, st_name, curr_price, shipping, "TRY",
                offer_url, "2026-12-13", "demo_snapshot"
            ))

            hist = []
            for d_idx, day in enumerate(DATES):
                if d_idx == len(DATES) - 1:
                    p_val = curr_price
                else:
                    delta_pct = (((st_hash >> (d_idx * 3)) & 15) - 6) / 100.0
                    p_val = max(49.90, round((curr_price * (1.0 + delta_pct)) / 10) * 10 + 9.90)
                hist.append((day, p_val))
            history_by_offer_idx.append(hist)

    # --- A) SQLITE VERİTABANINA YAZ ---
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    for ext in ("", "-wal", "-shm"):
        f = Path(str(DB_PATH) + ext)
        if f.exists():
            f.unlink()

    con = sqlite3.connect(DB_PATH)
    con.executescript(SCHEMA)
    con.executemany(
        """INSERT INTO products(id,name,brand,category,sub,model,spec,official_url,color,image_url,norm_text,source,verified_note)
           VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        products_db
    )

    cur = con.cursor()
    history_rows = []
    for idx, o in enumerate(offers_db):
        cur.execute(
            """INSERT INTO offers(product_id,store,price,shipping,currency,url,observed_at,source)
               VALUES(?,?,?,?,?,?,?,?)""",
            o
        )
        oid = cur.lastrowid
        for day, val in history_by_offer_idx[idx]:
            history_rows.append((oid, val, day))

    con.executemany("INSERT INTO history(offer_id,price,recorded_at) VALUES(?,?,?)", history_rows)
    con.commit()

    # --- B) ÇİFT TIKLAMAYLA SUNUCUSUZ AÇILAN `public/katalog_veri.js` PAKETİNİ ÜRET ---
    JS_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    brands_list = sorted({p[2] for p in products_db})
    cats_list = list(VERIFIED_IMAGES.keys())
    subs_list = sorted({p[4] for p in products_db})
    stores_list = [s[0] for s in STORES]

    b_idx = {b: i for i, b in enumerate(brands_list)}
    c_idx = {c: i for i, c in enumerate(cats_list)}
    sub_idx = {s: i for i, s in enumerate(subs_list)}
    st_idx = {s: i for i, s in enumerate(stores_list)}

    offers_by_pid = {}
    for idx, o in enumerate(offers_db):
        pid, st_name, price, shipping, _, _, obs_date, src = o
        hist_prices = [val for _, val in history_by_offer_idx[idx]]
        ship_code = -1 if shipping is None else shipping
        offers_by_pid.setdefault(pid, []).append([
            st_idx[st_name],
            round(price, 2),
            ship_code,
            obs_date,
            1 if src == "reference_snapshot" else 0,
            hist_prices,
        ])

    compact_items = []
    for p in products_db:
        pid, name, brand, cat, sub, model, spec, off_url, color, img_url, _, source, _ = p
        # img_id'yi geri çıkar
        photo_id = img_url.split("photo-")[1].split("?")[0]
        compact_items.append([
            pid,
            name,
            b_idx[brand],
            c_idx[cat],
            sub_idx[sub],
            model,
            spec,
            color,
            img_index_map[photo_id],
            1 if source == "verified_page" else 0,
            off_url if source == "verified_page" else "",
            offers_by_pid.get(pid, []),
        ])

    payload = {
        "generatedAt": "2026-12-16",
        "dates": DATES,
        "brands": brands_list,
        "brandUrls": BRAND_URLS,
        "categories": cats_list,
        "subs": subs_list,
        "stores": STORES,
        "images": all_img_ids,
        "items": compact_items,
    }

    js_text = (
        "/* ApexFit Global V7 - Otomatik üretilmiş çift tıklamalık çevrimdışı/hibrit katalog paketi */\n"
        "window.APEXFIT_DATA = "
        + json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        + ";\n"
    )
    JS_DATA_PATH.write_text(js_text, encoding="utf-8")

    # --- C) ÖRNEK CSV (İlk 300 teklif satırı - belgeleme ve içe aktarma testi için) ---
    with CSV_SAMPLE_PATH.open("w", encoding="utf-8-sig", newline="") as f:
        f.write("id,magaza,fiyat,kargo,tarih,url,stok,kaynak,marka,urun,kategori,altkategori,model,ozellik,renk,gorsel\n")
        for p in products_db[:250]:
            first_offer = next(o for o in offers_db if o[0] == p[0])
            sh = "" if first_offer[3] is None else f"{first_offer[3]:.2f}"
            src_tr = "dogrulandi" if p[11] == "verified_page" else "demo"
            row = [
                p[0], first_offer[1], f"{first_offer[2]:.2f}", sh, first_offer[6],
                first_offer[5], "var", src_tr, p[2], p[1], p[3], p[4], p[5], p[6], p[8], p[9]
            ]
            f.write(",".join('"' + str(v).replace('"', '""') + '"' for v in row) + "\n")

    n_p = con.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    n_o = con.execute("SELECT COUNT(*) FROM offers").fetchone()[0]
    n_h = con.execute("SELECT COUNT(*) FROM history").fetchone()[0]
    con.close()

    print(f"Tamamlandı -> Ürün: {n_p} | Teklif: {n_o} | Fiyat Geçmişi: {n_h}")
    print(f"SQLite Boyutu : {DB_PATH.stat().st_size / (1024*1024):.2f} MB")
    print(f"JS Veri Boyutu: {JS_DATA_PATH.stat().st_size / (1024*1024):.2f} MB")


if __name__ == "__main__":
    generate_all()
