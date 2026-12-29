#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ApexFit Global V7 — Yerel Python + SQLite Sunucusu (http://127.0.0.1:8848)
Not: Arayüz `public/katalog_veri.js` sayesinde sunucu olmadan doğrudan çift tıklamayla da çalışır.
Sunucu çalıştırıldığında ise aramalar ve ürün detayları doğrudan SQLite (`data/apexfit.sqlite3`) üzerinden sunulur.
"""

import csv
import datetime as dt
import json
import sqlite3
import sys
import threading
import unicodedata
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent
DB = ROOT / "data" / "apexfit.sqlite3"
PUBLIC = ROOT / "public"
LOCK = threading.RLock()

STORE_ALIASES = {
    "decathlon turkiye": "Decathlon",
    "decathlon": "Decathlon",
    "amazon tr": "Amazon Türkiye",
    "amazon turkiye": "Amazon Türkiye",
    "trendyol": "Trendyol",
    "hepsiburada": "Hepsiburada",
    "supplementler.com": "Supplementler.com",
    "sporthink": "Sporthink",
    "boyner": "Boyner",
    "adidas turkiye": "Adidas Türkiye",
}

SYNONYMS = {
    "kreatin": "creatine",
    "creatine": "kreatin",
    "protein": "whey",
    "whey": "protein",
}


def normalize(s: str) -> str:
    s = str(s or "").casefold().translate(
        str.maketrans({"ı": "i", "İ": "i", "ş": "s", "ğ": "g", "ü": "u", "ö": "o", "ç": "c"})
    )
    return "".join(ch for ch in unicodedata.normalize("NFKD", s) if not unicodedata.combining(ch))


def canonical_store(name: str) -> str:
    raw = (name or "").strip()
    return STORE_ALIASES.get(normalize(raw), raw)


def connect():
    c = sqlite3.connect(DB, timeout=15)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    c.execute("PRAGMA journal_mode=WAL")
    return c


def token_variants(tok: str):
    out = {tok}
    if tok in SYNONYMS:
        out.add(SYNONYMS[tok])
    # Türkçe ünsüz yumuşaması: çorap/çorabı, bant/bandı, raket/raketi
    soft = {"p": "b", "t": "d", "k": "g"}
    if tok and tok[-1] in soft:
        out.add(tok[:-1] + soft[tok[-1]])
    return sorted(out)


def parse_optional_float(val: str):
    if val is None or str(val).strip() == "":
        return None, True
    try:
        num = float(str(val).replace(",", "."))
        return (num, True) if num >= 0 else (None, False)
    except ValueError:
        return None, False


def search(query="", category="", sub="", brand="", minprice="", maxprice="", sort="feat", only_real="", page=1):
    min_val, min_ok = parse_optional_float(minprice)
    max_val, max_ok = parse_optional_float(maxprice)
    if not min_ok or not max_ok:
        return {
            "items": [], "total": 0, "page": 1, "pages": 1,
            "categories": [], "subs": [], "brands": [], "store_count": 0,
            "error": "Geçersiz fiyat aralığı değeri."
        }

    where = []
    params = []

    if category:
        where.append("p.category = ?")
        params.append(category)
    if sub:
        where.append("p.sub = ?")
        params.append(sub)
    if brand:
        where.append("p.brand = ?")
        params.append(brand)
    if only_real == "1":
        where.append("p.source = 'verified_page'")

    tokens = [normalize(x) for x in query.split() if x.strip()]
    for tok in tokens:
        vars_list = token_variants(tok)
        clause = " OR ".join(["p.norm_text LIKE ?"] * len(vars_list))
        where.append(f"({clause})")
        for v in vars_list:
            params.append(f"%{v}%")

    where_sql = ("WHERE " + " AND ".join(where)) if where else ""

    having = []
    having_params = []
    if min_val is not None:
        having.append("best_price IS NOT NULL AND best_price >= ?")
        having_params.append(min_val)
    if max_val is not None:
        having.append("best_price IS NOT NULL AND best_price <= ?")
        having_params.append(max_val)
    having_sql = ("HAVING " + " AND ".join(having)) if having else ""

    order_map = {
        "feat": "offer_count DESC, p.source = 'verified_page' DESC, p.name ASC",
        "low": "best_price IS NULL ASC, best_price ASC, p.name ASC",
        "high": "best_price IS NULL ASC, best_price DESC, p.name ASC",
        "az": "p.name COLLATE NOCASE ASC",
    }
    order_sql = order_map.get(sort, order_map["feat"])

    base_sql = f"""
        FROM products p
        LEFT JOIN offers o ON o.product_id = p.id
        {where_sql}
        GROUP BY p.id
        {having_sql}
    """

    page_size = 24
    with connect() as c:
        count_row = c.execute(
            f"SELECT COUNT(*) FROM (SELECT p.id, MIN(CASE WHEN o.currency='TRY' THEN o.price END) AS best_price {base_sql})",
            params + having_params,
        ).fetchone()
        total = count_row[0] if count_row else 0
        pages = max(1, (total + page_size - 1) // page_size)
        # V6'daki sayfa taşması sorunu giderildi: sayfa numarası [1, pages] aralığına sabitlenir
        page = max(1, min(pages, page))
        offset = (page - 1) * page_size

        rows = [
            dict(r)
            for r in c.execute(
                f"""
                SELECT p.*,
                       MIN(CASE WHEN o.currency='TRY' THEN o.price END) AS best_price,
                       MAX(CASE WHEN o.currency='TRY' THEN o.price END) AS max_price,
                       COUNT(o.id) AS offer_count
                {base_sql}
                ORDER BY {order_sql}
                LIMIT ? OFFSET ?
                """,
                params + having_params + [page_size, offset],
            )
        ]

        cats = [r[0] for r in c.execute("SELECT DISTINCT category FROM products ORDER BY category")]
        if category:
            subs = [r[0] for r in c.execute("SELECT DISTINCT sub FROM products WHERE category=? ORDER BY sub", (category,))]
        else:
            subs = [r[0] for r in c.execute("SELECT DISTINCT sub FROM products ORDER BY sub")]
        brands = [r[0] for r in c.execute("SELECT DISTINCT brand FROM products ORDER BY brand")]
        stores = c.execute("SELECT COUNT(DISTINCT store) FROM offers").fetchone()[0]

    return {
        "items": rows,
        "total": total,
        "page": page,
        "pages": pages,
        "categories": cats,
        "subs": subs,
        "brands": brands,
        "store_count": stores,
    }


def details(pid: str):
    with connect() as c:
        p = c.execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone()
        if p is None:
            return None
        # Kargo ücreti bilinmeyen (NULL) teklif 0 TL kargolu gibi yanıltıcı öne geçirilmez; çıplak fiyata göre sıralanır
        offers = [
            dict(r)
            for r in c.execute(
                """SELECT * FROM offers
                   WHERE product_id=?
                   ORDER BY price ASC, CASE WHEN shipping IS NULL THEN 1 ELSE 0 END ASC, COALESCE(shipping, 0) ASC""",
                (pid,),
            )
        ]
        for o in offers:
            o["history"] = [
                dict(r)
                for r in c.execute(
                    "SELECT price, recorded_at FROM history WHERE offer_id=? ORDER BY recorded_at ASC",
                    (o["id"],),
                )
            ]
        similar = [
            dict(r)
            for r in c.execute(
                """SELECT p.id, p.name, p.brand, p.category, p.sub, p.image_url, p.source,
                          MIN(o.price) AS best_price, COUNT(o.id) AS offer_count
                   FROM products p LEFT JOIN offers o ON o.product_id = p.id
                   WHERE p.sub = ? AND p.id != ?
                   GROUP BY p.id LIMIT 4""",
                (p["sub"], pid),
            )
        ]
        return {"product": dict(p), "offers": offers, "similar": similar}


def safe_url(s: str) -> bool:
    try:
        p = urlparse(s)
        return p.scheme in ("https", "http") and bool(p.hostname) and not p.username and not p.password
    except Exception:
        return False


def load_csv(filename: str) -> int:
    """İzinli CSV fiyat/ürün akışı içe aktarma; CSV'deki gözlem tarihi korunur."""
    count = 0
    today_iso = dt.date.today().isoformat()
    with open(filename, newline="", encoding="utf-8-sig") as f, LOCK, connect() as c:
        reader = csv.DictReader(f)
        fields = set(reader.fieldnames or [])
        for r in reader:
            pid = (r.get("id") or "").strip()
            name = (r.get("name") or r.get("urun") or "").strip()
            brand = (r.get("brand") or r.get("marka") or "").strip()
            cat = (r.get("category") or r.get("kategori") or "").strip()
            sub = (r.get("sub") or r.get("altkategori") or cat).strip()
            model = (r.get("model") or "").strip()
            spec = (r.get("spec") or r.get("ozellik") or "").strip()
            color = (r.get("color") or r.get("renk") or "").strip()
            prod_url = (r.get("product_url") or r.get("url") or "").strip()
            store = canonical_store(r.get("store") or r.get("magaza") or "")
            offer_url = (r.get("offer_url") or r.get("url") or prod_url).strip()
            img_url = (r.get("image_url") or r.get("gorsel") or "").strip()
            raw_price = (r.get("price") or r.get("fiyat") or "").strip()

            if not (pid and store and raw_price and offer_url and safe_url(offer_url)):
                continue
            if img_url and not safe_url(img_url):
                img_url = ""

            try:
                price = float(raw_price.replace(",", "."))
            except ValueError:
                continue
            if not (0 <= price <= 100_000_000):
                continue

            raw_ship = (r.get("shipping") or r.get("kargo") or "").strip()
            shipping = float(raw_ship.replace(",", ".")) if raw_ship else None
            obs_date = (r.get("observed_at") or r.get("tarih") or today_iso).strip()[:10]
            src_raw = normalize(r.get("source") or r.get("kaynak") or "authorized_feed")
            prod_src = "verified_page" if src_raw in ("dogrulandi", "verified_page", "authorized_feed") else "demo_catalog"
            off_src = "authorized_feed" if prod_src == "verified_page" else "demo_snapshot"

            if name and brand and cat:
                norm_t = normalize(f"{name} {brand} {cat} {sub} {model} {spec} {color}")
                c.execute(
                    """INSERT INTO products(id,name,brand,category,sub,model,spec,official_url,color,image_url,norm_text,source,verified_note)
                       VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)
                       ON CONFLICT(id) DO UPDATE SET
                         name=excluded.name, brand=excluded.brand, category=excluded.category,
                         sub=excluded.sub, model=excluded.model, spec=excluded.spec,
                         color=excluded.color,
                         image_url=CASE WHEN excluded.image_url<>'' THEN excluded.image_url ELSE products.image_url END,
                         norm_text=excluded.norm_text""",
                    (pid, name, brand, cat, sub, model, spec, prod_url, color, img_url, norm_t, prod_src,
                     "CSV ile içe aktarılan kayıt; güncelliği veri kaynağına bağlıdır.")
                )

            existing = c.execute(
                "SELECT id, price FROM offers WHERE product_id=? AND store=? AND url=?",
                (pid, store, offer_url),
            ).fetchone()
            if existing:
                oid = existing["id"]
                c.execute(
                    "UPDATE offers SET price=?, shipping=?, observed_at=?, source=? WHERE id=?",
                    (price, shipping, obs_date, off_src, oid),
                )
            else:
                cur = c.execute(
                    """INSERT INTO offers(product_id,store,price,shipping,currency,url,observed_at,source)
                       VALUES(?,?,?,?,?,?,?,?)""",
                    (pid, store, price, shipping, "TRY", offer_url, obs_date, off_src),
                )
                oid = cur.lastrowid

            has_day = c.execute(
                "SELECT 1 FROM history WHERE offer_id=? AND recorded_at=?",
                (oid, obs_date),
            ).fetchone()
            if not has_day:
                c.execute(
                    "INSERT INTO history(offer_id,price,recorded_at) VALUES(?,?,?)",
                    (oid, price, obs_date),
                )
            count += 1
        c.commit()
    return count


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(PUBLIC), **kwargs)

    def _json(self, obj, status=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/health":
            self._json({"ok": True, "mode": "sqlite_server"})
            return
        if parsed.path == "/api/search":
            q = parse_qs(parsed.query)
            pick = lambda k: (q.get(k) or [""])[0]
            try:
                page = int(pick("page") or 1)
            except ValueError:
                page = 1
            res = search(
                query=pick("q"),
                category=pick("category"),
                sub=pick("sub"),
                brand=pick("brand"),
                minprice=pick("min"),
                maxprice=pick("max"),
                sort=pick("sort") or "feat",
                only_real=pick("real"),
                page=page,
            )
            self._json(res, 200)
            return
        if parsed.path.startswith("/api/product/"):
            pid = parsed.path.rsplit("/", 1)[-1].strip()
            if not pid:
                self._json({"error": "Ürün kimliği belirtilmedi"}, 404)
                return
            d = details(pid)
            self._json(d if d else {"error": "Ürün bulunamadı"}, 200 if d else 404)
            return
        if parsed.path == "/":
            self.path = "/index.html"
        return super().do_GET()

    def do_POST(self):
        self._json({"error": "Bu sürümde uzaktan yazma API kapalıdır."}, 405)


if __name__ == "__main__":
    if not DB.exists():
        print("Veritabanı bulunamadı, önce katalog üretiliyor...")
        from tools.gen_demo_catalog import generate_all
        generate_all()
    if len(sys.argv) > 1 and sys.argv[1] == "import":
        if len(sys.argv) < 3:
            raise SystemExit("Kullanım: python server.py import dosya.csv")
        print("İçe aktarılan teklif satırı:", load_csv(sys.argv[2]))
        sys.exit(0)
    print("ApexFit Global V7 hazır: http://127.0.0.1:8848")
    ThreadingHTTPServer(("127.0.0.1", 8848), Handler).serve_forever()
