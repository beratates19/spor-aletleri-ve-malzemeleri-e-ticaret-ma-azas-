
import json
import sqlite3
import unicodedata
from pathlib import Path
from datetime import datetime, timezone
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

ROOT = Path(__file__).resolve().parent
DB = ROOT / "apexfit.db"

# Başlangıç kataloğu: marka ve model bilgileri bulunan ürünler.
# Fiyatlar canlı API'ye bağlı değildir.
PRODUCTS = [
    (
        "JS0349",
        "Adidas Predator Club Çim Saha Kramponu",
        "Adidas",
        "Futbol",
        "JS0349",
        "https://www.adidas.com.tr/tr/predator-club-cim-saha-coklu-zemin-kramponu/JS0349.html"
    ),
    (
        "HM4976",
        "Adidas Pro 3.0 Resmî Maç Topu",
        "Adidas",
        "Basketbol",
        "HM4976",
        "https://www.adidas.com.tr/tr/pro-3.0-resmi-mac-topu/HM4976.html"
    ),
    (
        "8600512",
        "Artengo TB160 Tenis Topu 3 Adet",
        "Artengo",
        "Tenis",
        "8600512",
        "https://www.decathlon.com.tr/p/tenis-topu-3-adet-sari-tb160/_/R-p-327414"
    ),
    (
        "8588569",
        "Artengo TB110 Turuncu Tenis Topu 3 Adet",
        "Artengo",
        "Tenis",
        "8588569",
        "https://www.decathlon.com.tr/p/tenis-topu-3-adet-turuncu-tb110/_/R-p-325854"
    ),
    (
        "8901351",
        "Kiprun Run900 Koşu Çorabı",
        "Kiprun",
        "Spor Giyim",
        "8901351",
        "https://www.decathlon.com.tr/p/kosu-corabi-run900/_/R-p-352967"
    )
]

def connect():
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    return db

def setup():
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS products (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            brand TEXT NOT NULL,
            category TEXT NOT NULL,
            model TEXT NOT NULL,
            image_url TEXT,
            official_url TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS offers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id TEXT NOT NULL,
            store TEXT NOT NULL,
            price REAL NOT NULL,
            shipping REAL,
            currency TEXT NOT NULL DEFAULT 'TRY',
            url TEXT NOT NULL,
            observed_at TEXT NOT NULL,
            FOREIGN KEY(product_id) REFERENCES products(id)
        );

        CREATE TABLE IF NOT EXISTS price_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            offer_id INTEGER NOT NULL,
            price REAL NOT NULL,
            recorded_at TEXT NOT NULL,
            FOREIGN KEY(offer_id) REFERENCES offers(id)
        );

        CREATE INDEX IF NOT EXISTS idx_offer_product
        ON offers(product_id);

        CREATE INDEX IF NOT EXISTS idx_history_offer
        ON price_history(offer_id, recorded_at);
        """)

        db.executemany("""
            INSERT OR IGNORE INTO products
            (id,name,brand,category,model,official_url)
            VALUES (?,?,?,?,?,?)
        """, PRODUCTS)

def normalize(value):
    text = str(value or "").casefold()
    text = text.replace("ı", "i")
    return "".join(
        c for c in unicodedata.normalize("NFKD", text)
        if not unicodedata.combining(c)
    )

def search_products(query="", category="", page=1):
    page = max(1, page)

    with connect() as db:
        rows = db.execute("""
            SELECT p.*,
                   (SELECT MIN(o.price)
                    FROM offers o
                    WHERE o.product_id=p.id
                      AND o.currency='TRY') AS best_price
            FROM products p
            ORDER BY p.name
        """).fetchall()

        categories = [
            r[0] for r in db.execute(
                "SELECT DISTINCT category FROM products ORDER BY category"
            )
        ]

    words = normalize(query).split()

    results = []

    for row in rows:
        p = dict(row)

        searchable = normalize(
            p["name"] + " " +
            p["brand"] + " " +
            p["category"] + " " +
            p["model"]
        )

        if words and not all(word in searchable for word in words):
            continue

        if category and p["category"] != category:
            continue

        results.append(p)

    page_size = 24
    start = (page - 1) * page_size

    return {
        "items": results[start:start + page_size],
        "total": len(results),
        "page": page,
        "pages": max(1, (len(results) + page_size - 1) // page_size),
        "categories": categories
    }

def get_product(product_id):
    with connect() as db:
        row = db.execute(
            "SELECT * FROM products WHERE id=?",
            (product_id,)
        ).fetchone()

        if not row:
            return None

        offers = [
            dict(o) for o in db.execute("""
                SELECT * FROM offers
                WHERE product_id=?
                ORDER BY price ASC
            """, (product_id,))
        ]

        for offer in offers:
            offer["history"] = [
                dict(h) for h in db.execute("""
                    SELECT price, recorded_at
                    FROM price_history
                    WHERE offer_id=?
                    ORDER BY recorded_at
                """, (offer["id"],))
            ]

        return {"product": dict(row), "offers": offers}

class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def send_json(self, data, status=200):
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")

        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        parsed = urlparse(self.path)

        if parsed.path == "/api/products":
            args = parse_qs(parsed.query)

            def param(key):
                return args.get(key, [""])[0]

            try:
                page = int(param("page") or "1")
            except ValueError:
                page = 1

            self.send_json(search_products(
                query=param("q"),
                category=param("category"),
                page=page
            ))
            return

        if parsed.path.startswith("/api/product/"):
            product_id = parsed.path.split("/")[-1]
            product = get_product(product_id)

            if product:
                self.send_json(product)
            else:
                self.send_json({"error": "Ürün bulunamadı"}, 404)
            return

        if parsed.path == "/":
            self.path = "/index.html"

        super().do_GET()

    def do_POST(self):
        self.send_json(
            {"error": "Yönetim API'si henüz açık değil."},
            405
        )

if __name__ == "__main__":
    setup()
    print("ApexFit çalışıyor: http://127.0.0.1:8848")
    HTTPServer(("127.0.0.1", 8848), Handler).serve_forever()
