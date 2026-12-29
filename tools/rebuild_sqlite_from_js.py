#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Depoyu GitHub'dan klonlayan kullanıcılar için `public/katalog_veri.js` içerisindeki
30.077 gerçek spor ürününü ve 32.845 mağaza teklifini 1-2 saniye içinde yerel
`data/apexfit.sqlite3` veritabanına dönüştürür (60 MB ikili dosyayı Git'te taşımaya gerek bırakmaz).
`python server.py` çalıştırıldığında veritabanı yoksa otomatik olarak çağrılır.
"""

import json
import sqlite3
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JS_PATH = ROOT / "public" / "katalog_veri.js"
DB_PATH = ROOT / "data" / "apexfit.sqlite3"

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
CREATE INDEX IF NOT EXISTS idx_prod_cat ON products(category, sub);
CREATE INDEX IF NOT EXISTS idx_prod_brand ON products(brand);
CREATE INDEX IF NOT EXISTS idx_offer_product ON offers(product_id);
CREATE INDEX IF NOT EXISTS idx_history_offer ON history(offer_id, recorded_at);
CREATE INDEX IF NOT EXISTS idx_alerts_user ON price_alerts(user_id);
CREATE INDEX IF NOT EXISTS idx_alerts_prod ON price_alerts(product_id);
"""


def norm_tr(s: str) -> str:
    s = str(s or "").casefold().translate(
        str.maketrans({"ı": "i", "İ": "i", "ş": "s", "ğ": "g", "ü": "u", "ö": "o", "ç": "c"})
    )
    return "".join(ch for ch in unicodedata.normalize("NFKD", s) if not unicodedata.combining(ch))


def expand(pair, table):
    if not isinstance(pair, list):
        return str(pair or "")
    idx, rest = pair
    return (table[idx] + rest) if (idx >= 0 and idx < len(table)) else rest


def rebuild_db():
    raw = JS_PATH.read_text(encoding="utf-8")
    json_str = raw.split("window.APEXFIT_DATA = ", 1)[1].rsplit(";", 1)[0]
    D = json.loads(json_str)

    feed_date = D.get("feedDate", "2026-12-22")
    brands = D["brands"]
    cats = D["categories"]
    subs = D["subs"]
    colors = D.get("colors", [])
    stores = D["stores"]
    img_prefs = D.get("imgPrefixes", [])
    aff_prefs = D.get("affPrefixes", [])

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()

    con = sqlite3.connect(DB_PATH)
    con.executescript(SCHEMA)

    prod_rows = []
    offer_rows = []
    for item in D["items"]:
        pid, name, b_i, c_i, s_i, model, spec, col_v, img_p, raw_offers = item
        brand = brands[b_i]
        cat = cats[c_i]
        sub = subs[s_i]
        color = colors[col_v] if isinstance(col_v, int) and col_v < len(colors) else str(col_v or "Standart")
        img_url = expand(img_p, img_prefs)

        st_names = []
        best_link = ""
        for idx, o in enumerate(raw_offers):
            st_i, price, list_p, aff_p = o
            st_name = stores[st_i]
            st_names.append(st_name)
            url = expand(aff_p, aff_prefs)
            if idx == 0:
                best_link = url
            lp = list_p if (list_p and list_p > price) else price
            offer_rows.append((pid, st_name, price, lp, None, "TRY", url, feed_date, "authorized_feed"))

        norm_t = norm_tr(f"{name} {brand} {cat} {sub} {model} {color} {' '.join(st_names)}")
        prod_rows.append((
            pid, name, brand, cat, sub, model, spec, best_link, color, img_url, norm_t,
            "authorized_feed", f"Resmî gelir ortaklığı XML ürün beslemesi ({feed_date})."
        ))

    con.executemany(
        "INSERT INTO products VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
        prod_rows,
    )
    cur = con.cursor()
    hist_rows = []
    for o in offer_rows:
        cur.execute(
            "INSERT INTO offers(product_id,store,price,list_price,shipping,currency,url,observed_at,source) VALUES (?,?,?,?,?,?,?,?,?)",
            o,
        )
        hist_rows.append((cur.lastrowid, o[2], o[7]))
    con.executemany("INSERT INTO history(offer_id,price,recorded_at) VALUES (?,?,?)", hist_rows)
    con.commit()
    con.close()
    print(f"SQLite veritabanı hazırlandı: {DB_PATH} ({len(prod_rows)} ürün, {len(offer_rows)} teklif)")


if __name__ == "__main__":
    rebuild_db()
