#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ApexFit Global V8 — 10 Yetkili Mağaza Resmî XML Katalog Birleştirici ve Üretici
- Yerel olarak indirilmiş resmî gelir ortaklığı (Affiliate) XML ürün beslemelerini okur.
- Güvenlik Kuralı: Özel XML besleme token adresleri bu dosyada veya üretilen hiçbir çıktıda YER ALMAZ.
- Beden varyantlarını (40, 41, 42 / S, M, L) tek model kartında birleştirir.
- Mağazalar arası ortak barkod (GTIN), üretici model kodu (MPN) ve normalize ürün adına göre
  aynı ürünü farklı mağazalarda eşleştirerek gerçek fiyat karşılaştırması üretir.
- Hem SQLite (`data/apexfit.sqlite3`) hem de çift tıklamayla çalışan `public/katalog_veri.js` dosyasını senkron üretir.
"""

import argparse
import hashlib
import html
import json
import re
import sqlite3
import unicodedata
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "apexfit.sqlite3"
JS_DATA_PATH = ROOT / "public" / "katalog_veri.js"
CSV_SAMPLE_PATH = ROOT / "gercek_katalog_ornek.csv"

FEED_DATE = "2026-12-22"
# Sınır kaldırıldı: 10 mağazadaki stokta olan tüm gerçek spor ürünleri (%100) dahil edilir
TARGET_PRODUCT_COUNT = None

STORE_ORDER = [
    ("sportive", "Sportive"),
    ("sporthink", "Sporthink"),
    ("supplementler", "Supplementler.com"),
    ("vitaminler", "Vitaminler.com"),
    ("fitmoda", "Fitmoda"),
    ("puma", "Puma"),
    ("columbia", "Columbia"),
    ("slazenger", "Slazenger"),
    ("flo", "Flo"),
    ("ayakkabi_dunyasi", "Ayakkabı Dünyası"),
]
STORE_NAMES = dict(STORE_ORDER)

CATEGORIES_ORDER = [
    "Supplement",
    "Sporcu Vitaminleri",
    "Koşu",
    "Futbol",
    "Basketbol & Voleybol",
    "Fitness & Kondisyon",
    "Raket & Kort Sporları",
    "Yüzme & Su Sporları",
    "Outdoor & Kamp",
    "Spor Ayakkabı & Sneaker",
    "Spor Giyim",
    "Spor Çanta & Aksesuar",
]

# Tüm özel spor ekipmanı, takviye ve vitamin kategorilerinin %100'ü korunur
KEEP_ALL_CATEGORIES = {
    "Supplement",
    "Sporcu Vitaminleri",
    "Futbol",
    "Basketbol & Voleybol",
    "Fitness & Kondisyon",
    "Raket & Kort Sporları",
    "Yüzme & Su Sporları",
}

BRAND_CANON = {
    "adidas": "Adidas", "adidas performance": "Adidas", "adidas originals": "Adidas",
    "nike": "Nike", "puma": "Puma", "reebok": "Reebok", "asics": "Asics",
    "new balance": "New Balance", "under armour": "Under Armour", "skechers": "Skechers",
    "columbia": "Columbia", "the north face": "The North Face", "salomon": "Salomon",
    "merrell": "Merrell", "hummel": "Hummel", "slazenger": "Slazenger",
    "kinetix": "Kinetix", "lumberjack": "Lumberjack", "lotto": "Lotto",
    "kappa": "Kappa", "fila": "Fila", "vans": "Vans", "converse": "Converse",
    "arena": "Arena", "speedo": "Speedo", "voit": "Voit", "wilson": "Wilson",
    "spalding": "Spalding", "molten": "Molten", "mikasa": "Mikasa",
    "head": "Head", "babolat": "Babolat", "dunlop": "Dunlop", "dynamic": "Dynamic",
    "andoutdoor": "Andoutdoor", "stanley": "Stanley", "jack wolfskin": "Jack Wolfskin",
    "helly hansen": "Helly Hansen", "champion": "Champion", "umbro": "Umbro",
    "mizuno": "Mizuno", "saucony": "Saucony", "hoka": "Hoka", "brooks": "Brooks",
    "jordan": "Jordan", "crocs": "Crocs", "timberland": "Timberland",
    "kingsize nutrition": "Kingsize Nutrition", "kingsize": "Kingsize Nutrition",
    "supplementler": "Supplementler", "nature's supreme": "Nature's Supreme",
    "natures supreme": "Nature's Supreme", "hardline": "Hardline",
    "hardline nutrition": "Hardline", "bigjoy": "Bigjoy Sports", "bigjoy sports": "Bigjoy Sports",
    "big joy": "Bigjoy Sports", "multipower": "Multipower", "weider": "Weider",
    "optimum nutrition": "Optimum Nutrition", "muscletech": "MuscleTech",
    "dymatize": "Dymatize", "bsn": "BSN", "olimp": "Olimp",
    "scitec": "Scitec Nutrition", "scitec nutrition": "Scitec Nutrition",
    "grenade": "Grenade", "barebells": "Barebells", "zefir": "Zefir",
    "musclecloth": "MuscleCloth", "harbinger": "Harbinger", "solgar": "Solgar",
    "venatura": "Venatura", "ocean": "Orzax Ocean", "orzax": "Orzax Ocean",
    "supradyn": "Supradyn", "redoxon": "Redoxon", "nutraxin": "Nutraxin",
    "zade vital": "Zade Vital", "suda collagen": "Suda Collagen", "suda": "Suda Collagen",
    "dynavit": "Dynavit", "youplus": "Youplus", "new life": "New Life",
    "voonka": "Voonka", "flava": "Flava", "mysupplement": "MySupplement",
    "efor": "Efor", "eclipse sport": "Eclipse Sport", "2as": "2AS",
}

SPORTS_BRANDS = {
    "Adidas", "Nike", "Puma", "Reebok", "Asics", "New Balance", "Under Armour",
    "Skechers", "Columbia", "The North Face", "Salomon", "Merrell", "Hummel",
    "Slazenger", "Kinetix", "Lumberjack", "Lotto", "Kappa", "Fila", "Vans",
    "Converse", "Arena", "Speedo", "Voit", "Wilson", "Spalding", "Molten",
    "Mikasa", "Head", "Babolat", "Dunlop", "Dynamic", "Andoutdoor", "Stanley",
    "Jack Wolfskin", "Helly Hansen", "Champion", "Umbro", "Mizuno", "Saucony",
    "Hoka", "Brooks", "Jordan", "MuscleCloth", "Harbinger", "Eclipse Sport", "2AS",
}

NON_SPORT_EXACT = [
    "topuklu", "stiletto", "abiye", "babet", "loafer", "makosen", "oxford",
    "klasik ayakkabi", "kosele", "panduf", "ev terligi", "ev ayakkabisi",
    "cuzdan", "kartlik", "valiz", "bavul", "parfum", "deodorant", "kozmetik",
    "ayakkabi boyasi", "temizleme spreyi", "temizleme kopugu", "temizleme sungeri",
    "ayakkabi bagcigi", "bagcik", "ic camasir", "boxer", "kulot",
    "pet vitamin", "kedi vitamin", "kopek vitamin", "kedi mamasi", "kopek mamasi",
    "aromaterapi", "ucucu yag", "glutensiz un", "tatlandirici", "dis macunu",
    "sampuan", "sac kremi", "yuz kremi", "goz kremi", "gunes kremi", "makyaj",
    "bebek bez", "emzik", "biberon",
]

VITAMIN_KEEP_KW = [
    "omega", "balik yagi", "krill", "magnezyum", "magnesium", "multivitamin",
    "multi vitamin", "kolajen", "collagen", "glukozamin", "glucosamine", "kondroitin",
    "msm", "eklem", "vitamin d", "d3", "k2", "vitamin c", "ester-c", "b12",
    "b kompleks", "b-complex", "vitamin b", "zma", "cinko", "zinc", "demir", "iron",
    "kalsiyum", "calcium", "selenyum", "koenzim", "coq10", "ubikinol", "probiyotik",
    "probiotic", "elektrolit", "kreatin", "creatine", "protein", "whey", "bcaa",
    "amino", "glutamin", "karnitin", "carnitine", "arjinin", "arginine", "bar",
    "atistirmalik", "ginseng", "ashwagandha", "rhodiola", "tribulus", "maca",
    "spirulina", "chlorella", "alfa lipoik", "alpha lipoic", "lutein", "astaksantin",
    "enerji", "performans", "spor", "kafein", "beta alanin", "sitrulin",
]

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
 source TEXT NOT NULL DEFAULT 'authorized_feed',
 verified_note TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS offers (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 product_id TEXT NOT NULL REFERENCES products(id),
 store TEXT NOT NULL,
 price REAL NOT NULL CHECK (price >= 0),
 list_price REAL,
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

CREATE TABLE IF NOT EXISTS users (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 name TEXT DEFAULT '',
 email TEXT NOT NULL,
 phone TEXT NOT NULL,
 notify_email INTEGER NOT NULL DEFAULT 1,
 notify_sms INTEGER NOT NULL DEFAULT 1,
 notify_push INTEGER NOT NULL DEFAULT 1,
 created_at TEXT NOT NULL,
 UNIQUE(email, phone)
);
CREATE TABLE IF NOT EXISTS price_alerts (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
 product_id TEXT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
 initial_price REAL NOT NULL,
 target_price REAL NOT NULL,
 any_drop INTEGER NOT NULL DEFAULT 0,
 triggered INTEGER NOT NULL DEFAULT 0,
 triggered_price REAL,
 triggered_store TEXT,
 triggered_at TEXT,
 created_at TEXT NOT NULL,
 UNIQUE(user_id, product_id)
);
CREATE INDEX IF NOT EXISTS idx_alerts_user ON price_alerts(user_id);
CREATE INDEX IF NOT EXISTS idx_alerts_prod ON price_alerts(product_id);
"""


def norm_tr(s: str) -> str:
    s = str(s or "").casefold().translate(
        str.maketrans({"ı": "i", "İ": "i", "ş": "s", "ğ": "g", "ü": "u", "ö": "o", "ç": "c"})
    )
    return "".join(ch for ch in unicodedata.normalize("NFKD", s) if not unicodedata.combining(ch))


def slug(text: str) -> str:
    t = norm_tr(text)
    out = []
    for ch in t:
        if ch.isalnum():
            out.append(ch)
        elif out and out[-1] != "-":
            out.append("-")
    return "".join(out).strip("-")


def md5_int(text: str) -> int:
    return int(hashlib.md5(text.encode("utf-8")).hexdigest()[:12], 16)


def canon_brand(raw: str) -> str:
    b = html.unescape(raw or "").strip()
    if not b:
        return "Diğer"
    if "," in b and len(b.split(",")[0].strip()) >= 2:
        b = b.split(",")[0].strip()
    nb = norm_tr(b)
    if nb in BRAND_CANON:
        return BRAND_CANON[nb]
    return b.title() if b.isupper() or b.islower() else b


def parse_price(s: str):
    if not s:
        return None
    m = re.search(r"([0-9]+(?:[.,][0-9]+)?)", s.replace(" ", ""))
    if not m:
        return None
    val = float(m.group(1).replace(",", "."))
    return round(val, 2) if val > 0 else None


def strip_ns(tag: str) -> str:
    return tag.split("}", 1)[1] if "}" in tag else tag


def classify_item(store_key: str, brand: str, title: str, pt: str):
    blob = norm_tr(f"{title} | {pt}")
    pt_n = norm_tr(pt)
    t_n = norm_tr(title)

    for bad in NON_SPORT_EXACT:
        if bad in blob:
            return None

    if any(w in pt_n for w in ["> jean", "jean", "kot pantolon"]):
        return None
    if ("elbise" in pt_n or "etek" in pt_n) and "tenis" not in blob and "spor" not in blob:
        return None
    if "gomlek" in pt_n and store_key != "columbia" and "outdoor" not in blob and "teknik" not in blob:
        return None
    if "> kemer" in pt_n and "agirlik" not in blob and "kosu" not in blob:
        return None
    if ("sutyen" in blob) and not any(k in blob for k in ["spor", "bra", "fitness", "antrenman", "kosu", "training"]):
        return None

    # 1) Vitaminler.com
    if store_key == "vitaminler":
        if not any(k in blob for k in VITAMIN_KEEP_KW):
            return None
        if any(k in blob for k in ["protein", "whey", "kreatin", "creatine", "bcaa", "amino", "glutamin", "karnitin", "carnitine"]):
            if "bar" in blob or "atistirmalik" in blob:
                return ("Supplement", "Protein Bar & Sağlıklı Atıştırmalık")
            if "kreatin" in blob or "creatine" in blob:
                return ("Supplement", "Kreatin")
            if any(k in blob for k in ["bcaa", "amino", "glutamin"]):
                return ("Supplement", "BCAA, EAA & Amino Asit")
            return ("Supplement", "Whey & Protein Tozu")
        if "bar" in blob or "atistirmalik" in blob:
            return ("Supplement", "Protein Bar & Sağlıklı Atıştırmalık")
        if any(k in blob for k in ["omega", "balik yagi", "krill"]):
            return ("Sporcu Vitaminleri", "Omega 3 & Balık Yağı")
        if any(k in blob for k in ["magnezyum", "magnesium", "zma"]):
            return ("Sporcu Vitaminleri", "Magnezyum & ZMA")
        if any(k in blob for k in ["kolajen", "collagen", "glukozamin", "glucosamine", "kondroitin", "msm", "eklem"]):
            return ("Sporcu Vitaminleri", "Kolajen & Eklem Sağlığı")
        if any(k in blob for k in ["multivitamin", "multi vitamin", "supradyn"]):
            return ("Sporcu Vitaminleri", "Multivitamin & Günlük Destek")
        if any(k in blob for k in ["probiyotik", "probiotic", "ginseng", "ashwagandha", "rhodiola", "tribulus", "maca", "spirulina", "koenzim", "coq10", "ubikinol"]):
            return ("Sporcu Vitaminleri", "Probiyotik, Q10 & Bitkisel Performans")
        return ("Sporcu Vitaminleri", "Vitamin D3, C, B & Mineraller")

    # 2) Supplementler.com & Fitmoda
    if store_key in ("supplementler", "fitmoda"):
        if any(k in blob for k in ["whey", "protein tozu", "izole protein", "kazein", "kompleks protein", "bitkisel protein", "beef protein"]):
            return ("Supplement", "Whey & Protein Tozu")
        if any(k in blob for k in ["kreatin", "creatine", "creapure"]):
            return ("Supplement", "Kreatin")
        if any(k in blob for k in ["bcaa", "eaa", "amino asit", "glutamin", "glutamine", "arjinin", "arginine", "aol"]):
            return ("Supplement", "BCAA, EAA & Amino Asit")
        if any(k in blob for k in ["kilo ve hacim", "gainer", "mass", "karbonhidrat tozu"]):
            return ("Supplement", "Kilo & Hacim (Gainer)")
        if any(k in blob for k in ["pre-workout", "pre workout", "karnitin", "carnitine", "cla", "termojenik", "beta alanin", "sitrulin", "elektrolit", "enerji", "performans ve guc", "kafein"]):
            return ("Supplement", "Pre-Workout, Enerji & Karnitin")
        if any(k in blob for k in ["protein bar", "atistirmalik", "fistik ezmesi", "proteinli", "bar "]):
            return ("Supplement", "Protein Bar & Sağlıklı Atıştırmalık")
        if any(k in blob for k in ["sporcu vitamin", "omega", "balik yagi", "magnezyum", "magnesium", "zma", "kolajen", "collagen", "glukozamin", "multivitamin", "vitamin", "cinko", "demir", "probiyotik", "antioksidan", "koenzim", "tribulus"]):
            if any(k in blob for k in ["omega", "balik yagi"]):
                return ("Sporcu Vitaminleri", "Omega 3 & Balık Yağı")
            if any(k in blob for k in ["magnezyum", "magnesium", "zma"]):
                return ("Sporcu Vitaminleri", "Magnezyum & ZMA")
            if any(k in blob for k in ["kolajen", "collagen", "glukozamin"]):
                return ("Sporcu Vitaminleri", "Kolajen & Eklem Sağlığı")
            if "multivitamin" in blob:
                return ("Sporcu Vitaminleri", "Multivitamin & Günlük Destek")
            return ("Sporcu Vitaminleri", "Vitamin D3, C, B & Mineraller")

    # 3) Fitness & Kondisyon
    if any(k in blob for k in ["dambil", "dumbbell", "kettlebell", "agirlik set", "el & ayak agirligi", "bilek agirligi", "barfiks", "sinav"]):
        return ("Fitness & Kondisyon", "Dambıl, Kettlebell & Ağırlık")
    if any(k in blob for k in ["pilates", "yoga mat", "egzersiz minder", "egitim mati", "direnc lastigi", "direnc bandi", "esneme ban", "atlama ipi", "foam roller", "masaj topu", "gymball"]):
        return ("Fitness & Kondisyon", "Pilates, Yoga Matı & Direnç Bandı")
    if any(k in blob for k in ["agirlik kemeri", "lifting strap", "strap (", "fitness eldiven", "body eldiven"]):
        return ("Fitness & Kondisyon", "Ağırlık Eldiveni, Kemer & Strap")
    if any(k in blob for k in ["diz bandaji", "knee wrap", "dizlik", "dirseklik", "ayak bilekligi", "kafa koruma"]) and "voleybol" not in blob:
        return ("Fitness & Kondisyon", "Dizlik, Bandaj & Koruyucu")
    if any(k in blob for k in ["shaker", "pillbox", "saklama kabi"]):
        return ("Fitness & Kondisyon", "Shaker & Spor Matara")
    if "fitness ayakkabi" in blob or "antrenman ayakkabi" in blob:
        return ("Fitness & Kondisyon", "Fitness & Antrenman Ayakkabısı")

    # 4) Futbol
    if any(k in blob for k in ["krampon", "hali saha"]) or ("futbol" in pt_n and "ayakkabi" in pt_n):
        return ("Futbol", "Krampon & Halı Saha Ayakkabısı")
    if "futbol topu" in blob:
        return ("Futbol", "Futbol Topu")
    if any(k in blob for k in ["kaleci eldiven", "tekmelik"]):
        return ("Futbol", "Kaleci Eldiveni & Tekmelik")
    if any(k in blob for k in ["futbol", "galatasaray", "fenerbahce", "besiktas", "trabzonspor", "milli takim", "tozluk", "konc", "kaleci formasi", "mac gunu"]):
        return ("Futbol", "Futbol Forma, Şort & Tozluk")

    # 5) Basketbol & Voleybol
    if "basketbol ayakkabi" in blob or ("basketbol" in pt_n and "ayakkabi" in blob):
        return ("Basketbol & Voleybol", "Basketbol Ayakkabısı")
    if "basketbol topu" in blob:
        return ("Basketbol & Voleybol", "Basketbol Topu")
    if any(k in blob for k in ["voleybol", "kneepad"]):
        return ("Basketbol & Voleybol", "Voleybol Topu, Dizlik & Ekipman")
    if "basketbol" in blob or "nba " in t_n:
        return ("Basketbol & Voleybol", "Basketbol Forma & Ekipman")

    # 6) Raket & Kort Sporları
    if "masa tenisi" in blob or "raket" in blob:
        return ("Raket & Kort Sporları", "Masa Tenisi Raketi & Seti")
    if "tenis ayakkabi" in blob or ("tenis" in pt_n and "ayakkabi" in blob):
        return ("Raket & Kort Sporları", "Tenis & Kort Ayakkabısı")
    if "tenis" in blob:
        return ("Raket & Kort Sporları", "Tenis Giyim & Kort Aksesuarı")

    # 7) Yüzme & Su Sporları
    if any(k in blob for k in ["yuzucu gozlu", "yuzme gozlu", "goggle", "antifog", "yuzucu bone"]) or ("> bone" in pt_n):
        return ("Yüzme & Su Sporları", "Yüzücü Gözlüğü & Bone")
    if any(k in blob for k in ["palet", "yuzme tahtasi", "snorkel", "kulak tikaci"]):
        return ("Yüzme & Su Sporları", "Palet, Şnorkel & Havuz Ekipmanı")
    if any(k in blob for k in ["mayo", "bikini", "yuzme sort", "deniz sort", "boardshort"]):
        return ("Yüzme & Su Sporları", "Yüzücü Mayosu & Deniz Şortu")
    if "yuzme" in pt_n and ("terlik" in blob or "sandalet" in blob):
        return ("Yüzme & Su Sporları", "Havuz & Spor Terlik")

    # 8) Koşu & Yürüyüş
    if "trail" in blob and "ayakkabi" in blob:
        return ("Koşu", "Patika (Trail) Koşu Ayakkabısı")
    if "kosu ayakkabi" in blob or ("kosu" in pt_n and "ayakkabi" in blob):
        return ("Koşu", "Yol Koşu Ayakkabısı")
    if "yuruyus ayakkabi" in blob:
        return ("Koşu", "Yürüyüş Ayakkabısı")
    if "kosu" in pt_n or "trail" in pt_n or any(k in t_n for k in ["kosu ", "running"]):
        return ("Koşu", "Koşu Giyim & Aksesuar")

    # 9) Outdoor & Kamp
    if any(k in blob for k in ["cadir", "kamp ekipman", "yemek seti", "uyku tulum", "termos"]):
        return ("Outdoor & Kamp", "Çadır, Termos & Kamp Ekipmanı")
    if any(k in blob for k in ["trekking", "outdoor bot", "kar botu", "hiking"]) or (store_key == "columbia" and ("bot" in blob or "ayakkabi" in blob)):
        return ("Outdoor & Kamp", "Trekking & Outdoor Bot / Ayakkabı")
    if "outdoor ayakkabi" in blob:
        return ("Outdoor & Kamp", "Trekking & Outdoor Bot / Ayakkabı")
    if store_key == "columbia" or "outdoor giyim" in pt_n or "kis sporlari" in pt_n or "kayak" in blob or "polar" in blob:
        if any(k in blob for k in ["canta", "bere", "sapka", "eldiven"]):
            return ("Spor Çanta & Aksesuar", "Şapka, Bere & Antrenman Aksesuarı")
        return ("Outdoor & Kamp", "Outdoor Mont, Polar & Teknik Giyim")

    if store_key in ("flo", "ayakkabi_dunyasi") and brand not in SPORTS_BRANDS:
        if not any(k in pt_n for k in ["spor ayakkabi", "sneaker", "esofman", "sweatshirt", "sirt cantasi", "spor canta"]):
            return None

    if any(k in blob for k in ["matara", "suluk", "bottle"]):
        return ("Fitness & Kondisyon", "Shaker & Spor Matara")

    if any(k in blob for k in ["sirt cantasi", "spor canta", "antrenman canta", "bel cantasi", "duffle", "gym sack", "torba canta"]):
        return ("Spor Çanta & Aksesuar", "Sırt & Antrenman Çantası")
    if "corap" in blob:
        return ("Spor Çanta & Aksesuar", "Spor Çorap")
    if any(k in blob for k in ["sapka", "bere", "boyunluk", "havlu", "bileklik", "kafa bandi", "eldiven"]):
        if "canta" not in pt_n:
            return ("Spor Çanta & Aksesuar", "Şapka, Bere & Antrenman Aksesuarı")

    if "motor sporlari" in blob or "motorsport" in blob:
        return ("Spor Ayakkabı & Sneaker", "Motor Sporları Ayakkabı & Giyim")

    if any(k in pt_n for k in ["sneaker", "spor ayakkabi", "gunluk ayakkabi", "ayakkabi"]):
        if any(k in pt_n for k in ["topuk", "klasik", "ev ", "terlik", "sandalet", "bot", "cizme"]):
            if ("terlik" in pt_n or "sandalet" in pt_n) and brand in SPORTS_BRANDS:
                return ("Yüzme & Su Sporları", "Havuz & Spor Terlik")
            return None
        if "cocuk" in pt_n or "junior" in pt_n or "genc" in pt_n:
            return ("Spor Ayakkabı & Sneaker", "Çocuk & Genç Spor Ayakkabı")
        if "kadin" in pt_n:
            return ("Spor Ayakkabı & Sneaker", "Kadın Spor Sneaker")
        return ("Spor Ayakkabı & Sneaker", "Erkek & Unisex Spor Sneaker")

    if any(k in blob for k in ["tisort", "t-shirt", "atlet", "polo"]):
        return ("Spor Giyim", "Antrenman Tişörtü & Atlet")
    if any(k in blob for k in ["sweatshirt", "hoodie", "kapusonlu"]):
        return ("Spor Giyim", "Sweatshirt & Hoodie")
    if any(k in blob for k in ["esofman", "jogger", "tracksuit"]):
        return ("Spor Giyim", "Eşofman Altı & Eşofman Takımı")
    if any(k in blob for k in ["sort", "tayt", "sporcu sutyeni", "bra"]):
        return ("Spor Giyim", "Spor Şort, Tayt & Bra")
    if any(k in blob for k in ["mont", "ceket", "ruzgarlik", "yagmurluk", "yelek"]):
        return ("Spor Giyim", "Spor Mont & Rüzgarlık")

    return None


MPN_RE = re.compile(
    r"\b([A-Z0-9]{2,6}[-_][A-Z0-9]{2,6}(?:[-_][A-Z0-9]{1,4})?|[A-Z]{2}[0-9]{4,6}|[0-9]{6,8}[-_]?[0-9]{2}|10[0-9]{7})\b"
)


def extract_mpn(title: str, mpn_raw: str, group_id: str, gtin: str):
    """Hem okunabilir model kodunu hem de mağazalar arası eşleştirme için tire/altçizgi temizlenmiş anahtarı döndürür."""
    title_ascii = title.upper().replace("İ", "I").replace("ı", "I")
    for cand in [mpn_raw, group_id]:
        c = (cand or "").strip().upper().replace("İ", "I").replace("_", "-")
        if c and c != gtin and not (c.isdigit() and len(c) >= 12) and not (c.isdigit() and len(c) <= 5):
            c_clean = c.lstrip("0")
            alnum = re.sub(r"[^A-Z0-9]", "", c_clean)
            if len(alnum) >= 6 and any(ch.isdigit() for ch in alnum):
                return c_clean, alnum
    for m in MPN_RE.findall(title_ascii):
        mc = m.replace("_", "-").lstrip("0")
        alnum = re.sub(r"[^A-Z0-9]", "", mc)
        if len(alnum) >= 6 and any(ch.isdigit() for ch in alnum) and alnum not in ("2024", "2025", "2026"):
            return mc, alnum
    return "", ""


def clean_title(title: str, store_key: str) -> str:
    t = html.unescape(title or "").strip()
    t = re.sub(r"\s+", " ", t)
    t = re.sub(r"\s+\d{2}(?:[.,]5)?\s+Numara\b", "", t, flags=re.IGNORECASE)
    if store_key == "slazenger":
        t = re.sub(r"\s+-\s+[^-]+-\s+(?:STD|\d{2}|XS|S|M|L|XL|2XL|3XL|[0-9/]+)\s*$", "", t, flags=re.IGNORECASE)
    t = re.sub(r"^(PUMA|Puma|adidas|Adidas|Nike|NIKE)\s+\1\b", r"\1", t)
    return t.strip()


def sort_sizes(sizes_set):
    def skey(s):
        order = {"2XS": 1, "XXS": 1, "XS": 2, "S": 3, "M": 4, "L": 5, "XL": 6, "2XL": 7, "XXL": 7, "3XL": 8}
        su = s.upper().strip()
        if su in order:
            return (0, order[su], su)
        m = re.match(r"^(\d+(?:[.,]\d+)?)", su)
        if m:
            return (1, float(m.group(1).replace(",", ".")), su)
        return (2, 0, su)
    return sorted(sizes_set, key=skey)


def compress_with_prefixes(url: str, prefixes: list) -> list:
    for idx, pref in enumerate(prefixes):
        if url.startswith(pref):
            return [idx, url[len(pref):]]
    return [-1, url]


def build_all(raw_dir: Path):
    if not raw_dir.exists():
        raise SystemExit(f"Hata: XML klasörü bulunamadı: {raw_dir}")

    store_groups = {}
    for store_key, store_label in STORE_ORDER:
        xml_path = raw_dir / f"{store_key}.xml"
        if not xml_path.exists():
            print(f"Uyarı: {xml_path.name} bulunamadı, atlanıyor.")
            continue
        for _, elem in ET.iterparse(str(xml_path), events=("end",)):
            if strip_ns(elem.tag) != "item":
                continue
            d = {strip_ns(c.tag): (c.text or "").strip() for c in elem}
            elem.clear()

            avail = d.get("availability", "").lower().replace("_", " ")
            if "in stock" not in avail:
                continue

            brand = canon_brand(d.get("brand", ""))
            raw_title = d.get("title", "")
            pt = " > ".join([x.strip() for x in re.split(r">|&gt;", d.get("product_type", "")) if x.strip()])
            cat_sub = classify_item(store_key, brand, raw_title, pt)
            if not cat_sub:
                continue

            list_p = parse_price(d.get("price", ""))
            sale_p = parse_price(d.get("sale_price", "")) or list_p
            if not sale_p:
                continue
            if list_p is None or list_p < sale_p:
                list_p = sale_p

            link = d.get("link", "").strip()
            img = d.get("image_link", "").strip()
            if not link or not img or ("feed." + "reklamaction.com") in link or ("feed." + "reklamaction.com") in img:
                continue

            ctitle = clean_title(raw_title, store_key)
            color = html.unescape(d.get("color", "")).strip()
            grp_raw = d.get("item_group_id", "").strip()
            if grp_raw:
                gkey = (store_key, f"grp:{grp_raw}:{norm_tr(color)}")
            else:
                gkey = (store_key, f"ttl:{norm_tr(brand)}:{norm_tr(ctitle)}")

            gtin_raw = d.get("gtin", "").strip()
            gtin = gtin_raw.lstrip("0")
            valid_gtin = gtin if (gtin.isdigit() and 8 <= len(gtin) <= 14) else ""
            mpn_disp, mpn_key = extract_mpn(raw_title, d.get("mpn", ""), grp_raw, gtin_raw)
            size = d.get("size", "").strip()

            if gkey not in store_groups:
                clean_desc = re.sub(r"<[^>]+>", " ", html.unescape(d.get("description", "")))
                clean_desc = re.sub(r"\s+", " ", clean_desc).strip()[:180]
                store_groups[gkey] = {
                    "store_key": store_key,
                    "store": store_label,
                    "brand": brand,
                    "title": ctitle,
                    "cat": cat_sub[0],
                    "sub": cat_sub[1],
                    "color": color,
                    "price": sale_p,
                    "list_price": list_p,
                    "link": link,
                    "img": img,
                    "desc": clean_desc,
                    "gtins": {valid_gtin} if valid_gtin else set(),
                    "mpn": mpn_disp,
                    "mpn_key": mpn_key,
                    "sizes": {size} if size and size.upper() != "STD" else set(),
                }
            else:
                rec = store_groups[gkey]
                if sale_p < rec["price"]:
                    rec["price"] = sale_p
                    rec["list_price"] = max(list_p, sale_p)
                    rec["link"] = link
                elif list_p > rec["list_price"] and sale_p == rec["price"]:
                    rec["list_price"] = list_p
                if valid_gtin:
                    rec["gtins"].add(valid_gtin)
                if not rec["mpn_key"] and mpn_key:
                    rec["mpn"] = mpn_disp
                    rec["mpn_key"] = mpn_key
                if size and size.upper() != "STD":
                    rec["sizes"].add(size)

    # --- MAĞAZALAR ARASI EŞLEŞTİRME (GTIN + Marka/MPN + Normalize Başlık) ---
    groups_list = list(store_groups.values())
    n = len(groups_list)
    parent = list(range(n))
    stores_in_comp = [{g["store_key"]} for g in groups_list]

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def try_union(a, b):
        ra, rb = find(a), find(b)
        if ra == rb:
            return
        if stores_in_comp[ra] & stores_in_comp[rb]:
            return
        parent[rb] = ra
        stores_in_comp[ra] |= stores_in_comp[rb]

    gtin_idx = defaultdict(list)
    for i, g in enumerate(groups_list):
        for gt in g["gtins"]:
            gtin_idx[gt].append(i)
    for idxs in gtin_idx.values():
        if len(idxs) > 1:
            base = idxs[0]
            for other in idxs[1:]:
                try_union(base, other)

    mpn_idx = defaultdict(list)
    for i, g in enumerate(groups_list):
        if g["mpn_key"] and len(g["mpn_key"]) >= 6:
            mpn_idx[(norm_tr(g["brand"]), g["mpn_key"])].append(i)
    for idxs in mpn_idx.values():
        if 1 < len(idxs) <= 12:
            base = idxs[0]
            for other in idxs[1:]:
                try_union(base, other)

    title_idx = defaultdict(list)
    for i, g in enumerate(groups_list):
        nt = re.sub(r"[^a-z0-9]+", " ", norm_tr(g["title"])).strip()
        if len(nt) >= 12:
            title_idx[(norm_tr(g["brand"]), nt)].append(i)
    for idxs in title_idx.values():
        if 1 < len(idxs) <= 12:
            base = idxs[0]
            for other in idxs[1:]:
                try_union(base, other)

    clusters_map = defaultdict(list)
    for i in range(n):
        clusters_map[find(i)].append(groups_list[i])

    all_clusters = list(clusters_map.values())

    # --- TÜM TEKİL SPOR ÜRÜNLERİNİ (%100) AL ---
    if TARGET_PRODUCT_COUNT is None:
        selected_clusters = list(all_clusters)
    else:
        must_keep = []
        pool_by_bucket = defaultdict(list)
        for cl in all_clusters:
            is_multi = len(cl) >= 2
            cat = cl[0]["cat"]
            sub = cl[0]["sub"]
            if is_multi or cat in KEEP_ALL_CATEGORIES or sub == "Çadır, Termos & Kamp Ekipmanı":
                must_keep.append(cl)
            else:
                bucket = (cat, sub, cl[0]["store_key"])
                pool_by_bucket[bucket].append(cl)
        for b in pool_by_bucket:
            pool_by_bucket[b].sort(key=lambda c: md5_int(c[0]["title"] + c[0]["link"]))
        selected_clusters = list(must_keep)
        buckets = sorted(pool_by_bucket.keys())
        cursors = {b: 0 for b in buckets}
        while len(selected_clusters) < TARGET_PRODUCT_COUNT:
            progressed = False
            for b in buckets:
                if len(selected_clusters) >= TARGET_PRODUCT_COUNT:
                    break
                idx = cursors[b]
                arr = pool_by_bucket[b]
                if idx < len(arr):
                    selected_clusters.append(arr[idx])
                    cursors[b] = idx + 1
                    progressed = True
            if not progressed:
                break

    # Sıralama: Çoklu mağaza sayısı yüksek olanlar önce
    store_priority = {s: idx for idx, (s, _) in enumerate(STORE_ORDER)}
    selected_clusters.sort(key=lambda cl: (-len(cl), cl[0]["cat"], cl[0]["brand"], cl[0]["title"]))

    products_db = []
    offers_db = []
    used_ids = set()

    for seq, cl in enumerate(selected_clusters, start=1):
        # En iyi ana bilgiyi seç (öncelikli mağazadan görsel ve temiz başlık)
        cl_sorted_meta = sorted(cl, key=lambda x: store_priority.get(x["store_key"], 99))
        primary = cl_sorted_meta[0]

        brand = primary["brand"]
        name = primary["title"]
        # Başlık markayla başlıyorsa tekrar etmemesi için koru ama temiz tut
        cat = primary["cat"]
        sub = primary["sub"]
        color = next((x["color"] for x in cl_sorted_meta if x["color"]), "") or "Standart"
        model_code = next((x["mpn"] for x in cl_sorted_meta if x["mpn"]), "")
        if not model_code:
            any_gtin = next((next(iter(x["gtins"])) for x in cl_sorted_meta if x["gtins"]), "")
            model_code = any_gtin or f"AF-{seq:05d}"

        all_sizes = set()
        for x in cl:
            all_sizes |= x["sizes"]
        sorted_sz = sort_sizes(all_sizes)
        size_note = f"Beden/Ölçü: {', '.join(sorted_sz[:10])}" + ("…" if len(sorted_sz) > 10 else "") if sorted_sz else ""
        desc = next((x["desc"] for x in cl_sorted_meta if x["desc"]), "")
        # Reklam kalıp cümlelerini temizle
        desc = re.sub(r"kapıda ödeme seçeneği.*$", "", desc, flags=re.IGNORECASE).strip()
        desc = re.sub(r"ürünü incelemek ve sipariş vermek.*$", "", desc, flags=re.IGNORECASE).strip()
        desc = re.sub(r"^ürün açıklaması\s*[•·:-]*\s*", "", desc, flags=re.IGNORECASE).strip()
        spec_parts = [p for p in [size_note, desc] if p]
        spec = " · ".join(spec_parts)[:180] if spec_parts else f"{cat} › {sub}"
        js_spec = size_note if size_note else (desc[:75] if desc else "")

        short_m = slug(model_code)[:16]
        short_b = slug(brand)[:10]
        base_id = f"{short_b}-{short_m}" if short_m else f"{short_b}-{seq}"
        pid = base_id if base_id not in used_ids else f"{base_id}-{seq}"
        used_ids.add(pid)

        # En uygun fiyatlı teklifin bağlantısı ürün yönlendirme yedeği
        cl_by_price = sorted(cl, key=lambda x: x["price"])
        best_offer = cl_by_price[0]
        img_url = primary["img"]

        stores_joined = " ".join(x["store"] for x in cl_by_price)
        norm_t = norm_tr(f"{name} {brand} {cat} {sub} {model_code} {color} {stores_joined}")

        products_db.append((
            pid, name, brand, cat, sub, model_code, spec,
            best_offer["link"], color, img_url, norm_t, "authorized_feed",
            f"Resmî gelir ortaklığı XML ürün beslemesi ({FEED_DATE}).",
            js_spec,
        ))

        for off in cl_by_price:
            offers_db.append((
                pid,
                off["store"],
                off["price"],
                off["list_price"],
                None,
                "TRY",
                off["link"],
                FEED_DATE,
                "authorized_feed",
            ))

    # --- 1) SQLITE VERİTABANINA YAZ ---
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
        [p[:13] for p in products_db],
    )

    cur = con.cursor()
    history_rows = []
    for o in offers_db:
        cur.execute(
            """INSERT INTO offers(product_id,store,price,list_price,shipping,currency,url,observed_at,source)
               VALUES(?,?,?,?,?,?,?,?,?)""",
            o,
        )
        oid = cur.lastrowid
        history_rows.append((oid, o[2], o[7]))

    con.executemany("INSERT INTO history(offer_id,price,recorded_at) VALUES(?,?,?)", history_rows)
    con.commit()

    # --- 2) KOMPAKT JS VERİ PAKETİ (`public/katalog_veri.js`) ---
    JS_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)

    # Sık tekrarlanan görsel ve affiliate URL öneklerini çıkararak dosya boyutunu küçült
    STATIC_IMG_PREFS = [
        "https://sporthink.sm.mncdn.com/mnresize/1080/1080/sporthink/uploads/products/",
        "https://0990b9-sportive.akinoncloudcdn.com/products/",
        "https://floimages.mncdn.com/media/catalog/product/",
        "https://images.puma.com/image/upload/f_auto,q_auto,b_rgb:fafafa,e_sharpen/global/",
        "https://www.slazenger.com.tr/",
        "https://supplementler2.sm.mncdn.com/mnresize/500/-/Assets/Supplementler/Thumbs/",
        "https://vitaminler.mncdn.com/mnresize/500/-/Assets/Supplementler/Thumbs/",
        "https://fitmoda.mncdn.com/mnresize/500/-/Assets/Supplementler/Thumbs/",
        "https://img-phantomcolumbia.mncdn.com/img/assets/base/originals/",
        "https://img-ayakkabidunyasi.mncdn.com/mnresize/400/400/Content/Images/Originals/",
    ]
    aff_pref_counter = Counter()
    for o in offers_db:
        ou = o[6]
        if "%2F" in ou and "&url=" in ou:
            # Yakala: ...&url=https%3A%2F%2Fwww.magaza.com.tr%2F
            m = re.match(r"^(https://ad\.reklm\.com/aff_c\?[^&]+&[^&]+&[^&]+&url=https?%3A%2F%2F[^%]+%2F)", ou)
            if m:
                aff_pref_counter[m.group(1)] += 1
            else:
                aff_pref_counter[ou.split("&url=", 1)[0] + "&url="] += 1

    img_prefixes = STATIC_IMG_PREFS
    aff_prefixes = sorted([k for k, v in aff_pref_counter.most_common(30) if v >= 5], key=len, reverse=True)

    brands_list = sorted({p[2] for p in products_db})
    cats_list = [c for c in CATEGORIES_ORDER if any(p[3] == c for p in products_db)]
    subs_list = sorted({p[4] for p in products_db})
    colors_list = sorted({p[8] for p in products_db})
    stores_list = [label for _, label in STORE_ORDER]

    b_idx = {b: i for i, b in enumerate(brands_list)}
    c_idx = {c: i for i, c in enumerate(cats_list)}
    sub_idx = {s: i for i, s in enumerate(subs_list)}
    col_idx = {c: i for i, c in enumerate(colors_list)}
    st_idx = {s: i for i, s in enumerate(stores_list)}

    offers_by_pid = defaultdict(list)
    for o in offers_db:
        pid, st_name, price, list_price, _, _, url, obs_date, _ = o
        lp_out = round(list_price, 2) if (list_price and list_price > price + 0.5) else 0
        offers_by_pid[pid].append([
            st_idx[st_name],
            round(price, 2),
            lp_out,
            compress_with_prefixes(url, aff_prefixes),
        ])

    compact_items = []
    for p in products_db:
        pid, name, brand, cat, sub, model, _, _, color, img_url, _, _, _, js_spec = p
        compact_items.append([
            pid,
            name,
            b_idx[brand],
            c_idx[cat],
            sub_idx[sub],
            model,
            js_spec,
            col_idx[color],
            compress_with_prefixes(img_url, img_prefixes),
            offers_by_pid[pid],
        ])

    payload = {
        "version": "V8-Full-Authorized-XML",
        "feedDate": FEED_DATE,
        "brands": brands_list,
        "categories": cats_list,
        "subs": subs_list,
        "colors": colors_list,
        "stores": stores_list,
        "imgPrefixes": img_prefixes,
        "affPrefixes": aff_prefixes,
        "items": compact_items,
    }

    js_text = (
        "/* ApexFit Global V8 - 10 Yetkili Magaza Resmi XML Katalog Paketi (2026-12-22) */\n"
        "window.APEXFIT_DATA = "
        + json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        + ";\n"
    )
    assert ("feed." + "reklamaction.com") not in js_text, "GUVENLIK HATASI: Ham feed adresi sizdi!"
    JS_DATA_PATH.write_text(js_text, encoding="utf-8")

    # --- 3) ÖRNEK CSV ---
    with CSV_SAMPLE_PATH.open("w", encoding="utf-8-sig", newline="") as f:
        f.write("id,magaza,fiyat,liste_fiyati,tarih,url,stok,kaynak,marka,urun,kategori,altkategori,model,ozellik,renk,gorsel\n")
        for p in products_db[:200]:
            first_offer = next(o for o in offers_db if o[0] == p[0])
            row = [
                p[0], first_offer[1], f"{first_offer[2]:.2f}", f"{first_offer[3]:.2f}", first_offer[7],
                first_offer[6], "var", "authorized_feed", p[2], p[1], p[3], p[4], p[5], p[6], p[8], p[9],
            ]
            f.write(",".join('"' + str(v).replace('"', '""') + '"' for v in row) + "\n")

    n_p = con.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    n_o = con.execute("SELECT COUNT(*) FROM offers").fetchone()[0]
    n_h = con.execute("SELECT COUNT(*) FROM history").fetchone()[0]
    n_multi = con.execute("SELECT COUNT(*) FROM (SELECT product_id FROM offers GROUP BY product_id HAVING COUNT(*) >= 2)").fetchone()[0]
    n_brands = con.execute("SELECT COUNT(DISTINCT brand) FROM products").fetchone()[0]
    con.close()

    print(f"V8 Gerçek Katalog Hazır -> Ürün: {n_p} | Teklif: {n_o} | Çoklu Mağaza Ürünü: {n_multi} | Marka: {n_brands} | History: {n_h}")
    print(f"SQLite Boyutu : {DB_PATH.stat().st_size / (1024*1024):.2f} MB")
    print(f"JS Veri Boyutu: {JS_DATA_PATH.stat().st_size / (1024*1024):.2f} MB")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--raw-dir",
        default=r"C:\Users\berat\.gemini\antigravity\brain\3a820b77-b4a0-48e7-8d06-bab9b10491ba\scratch\raw_feeds",
    )
    args = ap.parse_args()
    build_all(Path(args.raw_dir))
