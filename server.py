#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ApexFit Global V8 — Yerel Python + SQLite Sunucusu (http://127.0.0.1:8848)
10 yetkili mağazanın resmî XML ürün beslemesinden oluşturulan SQLite (`data/apexfit.sqlite3`)
veritabanını HTTP JSON API üzerinden sunar. Arayüz ayrıca `public/katalog_veri.js` sayesinde
sunucu çalıştırılmadan doğrudan çift tıklamayla da açılabilir.
"""

import csv
import datetime as dt
import json
import os
import re
import smtplib
import sqlite3
import sys
import threading
import unicodedata
from email.message import EmailMessage
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent
DB = ROOT / "data" / "apexfit.sqlite3"
PUBLIC = ROOT / "public"
LOCK = threading.RLock()

STORE_ALIASES = {
    "sportive": "Sportive",
    "sporthink": "Sporthink",
    "supplementler": "Supplementler.com",
    "supplementler.com": "Supplementler.com",
    "vitaminler": "Vitaminler.com",
    "vitaminler.com": "Vitaminler.com",
    "fitmoda": "Fitmoda",
    "puma": "Puma",
    "columbia": "Columbia",
    "slazenger": "Slazenger",
    "flo": "Flo",
    "ayakkabi dunyasi": "Ayakkabı Dünyası",
    "amazon tr": "Amazon Türkiye",
    "amazon turkiye": "Amazon Türkiye",
}

SYNONYMS = {
    "kreatin": "creatine",
    "creatine": "kreatin",
    "protein": "whey",
    "whey": "protein",
    "kolajen": "collagen",
    "collagen": "kolajen",
    "magnezyum": "magnesium",
    "magnesium": "magnezyum",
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


def ensure_user_tables():
    with LOCK, connect() as c:
        c.executescript("""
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
        """)
        c.commit()


EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def clean_phone(raw: str) -> str:
    digits = re.sub(r"\D", "", str(raw or ""))
    if digits.startswith("90") and len(digits) == 12:
        digits = "0" + digits[2:]
    elif len(digits) == 10 and digits.startswith("5"):
        digits = "0" + digits
    return digits


def try_send_smtp_email(to_email: str, subject: str, body_text: str) -> bool:
    """APEXFIT_SMTP_USER ve APEXFIT_SMTP_PASS ortam değişkenleri tanımlıysa gerçek e-posta gönderir."""
    smtp_user = os.environ.get("APEXFIT_SMTP_USER", "").strip()
    smtp_pass = os.environ.get("APEXFIT_SMTP_PASS", "").strip()
    smtp_host = os.environ.get("APEXFIT_SMTP_HOST", "smtp.gmail.com").strip()
    smtp_port = int(os.environ.get("APEXFIT_SMTP_PORT", "465"))
    if not (smtp_user and smtp_pass):
        return False
    try:
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = f"ApexFit Fiyat Alarmı <{smtp_user}>"
        msg["To"] = to_email
        msg.set_content(body_text)
        with smtplib.SMTP_SSL(smtp_host, smtp_port, timeout=10) as s:
            s.login(smtp_user, smtp_pass)
            s.send_message(msg)
        return True
    except Exception:
        return False


def check_and_trigger_alerts(c: sqlite3.Connection, pid: str = None):
    """Ürünlerin güncel en düşük fiyatını aktif alarmlarla karşılaştırır ve düşüş varsa tetikler."""
    now_iso = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    where_pid = "AND a.product_id = ?" if pid else ""
    params = (pid,) if pid else ()
    rows = c.execute(
        f"""
        SELECT a.id, a.target_price, a.initial_price, a.any_drop,
               u.email, u.phone, u.notify_email,
               p.name, p.brand,
               MIN(o.price) AS best_price
        FROM price_alerts a
        JOIN users u ON u.id = a.user_id
        JOIN products p ON p.id = a.product_id
        JOIN offers o ON o.product_id = p.id
        WHERE a.triggered = 0 {where_pid}
        GROUP BY a.id
        """,
        params,
    ).fetchall()

    triggered_count = 0
    for r in rows:
        best = r["best_price"]
        if best is None:
            continue
        hit = (best < r["initial_price"] - 0.01) if r["any_drop"] else (best <= r["target_price"] + 0.01)
        if hit:
            st_row = c.execute(
                "SELECT store, url FROM offers WHERE product_id=(SELECT product_id FROM price_alerts WHERE id=?) ORDER BY price ASC LIMIT 1",
                (r["id"],),
            ).fetchone()
            st_name = st_row["store"] if st_row else ""
            st_url = st_row["url"] if st_row else ""
            c.execute(
                """UPDATE price_alerts
                   SET triggered=1, triggered_price=?, triggered_store=?, triggered_at=?
                   WHERE id=?""",
                (best, st_name, now_iso, r["id"]),
            )
            triggered_count += 1
            if r["notify_email"]:
                try_send_smtp_email(
                    r["email"],
                    f"🔔 ApexFit Fiyat Düştü: {r['brand']} {r['name']} -> {best:.2f} TL",
                    f"Merhaba,\n\nTakip ettiğiniz {r['brand']} {r['name']} ürünü hedef fiyatınıza ulaştı!\n"
                    f"Önceki Fiyat: {r['initial_price']:.2f} TL\n"
                    f"Güncel En Uygun Fiyat: {best:.2f} TL ({st_name})\n"
                    f"Mağaza Bağlantısı: {st_url}\n\n— ApexFit Fiyat Karşılaştırma Platformu",
                )
    return triggered_count


def token_variants(tok: str):
    out = {tok}
    if tok in SYNONYMS:
        out.add(SYNONYMS[tok])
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


def search(query="", category="", sub="", brand="", store="", minprice="", maxprice="", sort="feat", multi_only="", page=1):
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
    if store:
        where.append("EXISTS (SELECT 1 FROM offers ox WHERE ox.product_id = p.id AND ox.store = ?)")
        params.append(store)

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
    if multi_only == "1":
        having.append("COUNT(o.id) >= 2")
    having_sql = ("HAVING " + " AND ".join(having)) if having else ""

    order_map = {
        "feat": "offer_count DESC, p.name ASC",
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
            f"SELECT COUNT(*) FROM (SELECT p.id, MIN(o.price) AS best_price {base_sql})",
            params + having_params,
        ).fetchone()
        total = count_row[0] if count_row else 0
        pages = max(1, (total + page_size - 1) // page_size)
        page = max(1, min(pages, page))
        offset = (page - 1) * page_size

        rows = [
            dict(r)
            for r in c.execute(
                f"""
                SELECT p.*,
                       MIN(o.price) AS best_price,
                       MAX(o.price) AS max_price,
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
    count = 0
    today_iso = dt.date.today().isoformat()
    with open(filename, newline="", encoding="utf-8-sig") as f, LOCK, connect() as c:
        reader = csv.DictReader(f)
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

            raw_lp = (r.get("list_price") or r.get("liste_fiyati") or "").strip()
            list_price = float(raw_lp.replace(",", ".")) if raw_lp else price
            obs_date = (r.get("observed_at") or r.get("tarih") or today_iso).strip()[:10]

            if name and brand and cat:
                norm_t = normalize(f"{name} {brand} {cat} {sub} {model} {spec} {color} {store}")
                c.execute(
                    """INSERT INTO products(id,name,brand,category,sub,model,spec,official_url,color,image_url,norm_text,source,verified_note)
                       VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)
                       ON CONFLICT(id) DO UPDATE SET
                         name=excluded.name, brand=excluded.brand, category=excluded.category,
                         sub=excluded.sub, model=excluded.model, spec=excluded.spec,
                         color=excluded.color,
                         image_url=CASE WHEN excluded.image_url<>'' THEN excluded.image_url ELSE products.image_url END,
                         norm_text=excluded.norm_text""",
                    (pid, name, brand, cat, sub, model, spec, prod_url, color, img_url, norm_t, "authorized_feed",
                     "CSV ile içe aktarılan tarihli kayıt.")
                )

            existing = c.execute(
                "SELECT id FROM offers WHERE product_id=? AND store=?",
                (pid, store),
            ).fetchone()
            if existing:
                oid = existing["id"]
                c.execute(
                    "UPDATE offers SET price=?, list_price=?, url=?, observed_at=?, source='authorized_feed' WHERE id=?",
                    (price, list_price, offer_url, obs_date, oid),
                )
            else:
                cur = c.execute(
                    """INSERT INTO offers(product_id,store,price,list_price,shipping,currency,url,observed_at,source)
                       VALUES(?,?,?,?,?,?,?,?,?)""",
                    (pid, store, price, list_price, None, "TRY", offer_url, obs_date, "authorized_feed"),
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
        check_and_trigger_alerts(c)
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
            with connect() as c:
                cnt = c.execute("SELECT COUNT(*) FROM products").fetchone()[0]
            self._json({"ok": True, "mode": "sqlite_server", "products": cnt})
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
                store=pick("store"),
                minprice=pick("min"),
                maxprice=pick("max"),
                sort=pick("sort") or "feat",
                multi_only=pick("multi"),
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
        if parsed.path == "/api/alerts":
            q = parse_qs(parsed.query)
            uid = (q.get("user_id") or [""])[0].strip()
            if not uid.isdigit():
                self._json({"error": "Geçerli user_id gerekli."}, 400)
                return
            with connect() as c:
                check_and_trigger_alerts(c)
                c.commit()
                items = [
                    dict(r)
                    for r in c.execute(
                        """SELECT a.*, p.name, p.brand, p.image_url, MIN(o.price) AS current_best
                           FROM price_alerts a
                           JOIN products p ON p.id = a.product_id
                           LEFT JOIN offers o ON o.product_id = p.id
                           WHERE a.user_id = ?
                           GROUP BY a.id
                           ORDER BY a.triggered DESC, a.id DESC""",
                        (int(uid),),
                    )
                ]
            self._json({"alerts": items}, 200)
            return
        if parsed.path == "/":
            self.path = "/index.html"
        return super().do_GET()

    def _read_json(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0 or length > 65536:
            return None
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except Exception:
            return None

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/auth/login":
            data = self._read_json() or {}
            name = str(data.get("name") or "").strip()[:80]
            email = str(data.get("email") or "").strip().lower()
            phone = clean_phone(data.get("phone") or "")
            n_email = 1 if data.get("notify_email", True) else 0
            n_sms = 1 if data.get("notify_sms", True) else 0
            n_push = 1 if data.get("notify_push", True) else 0
            if not EMAIL_RE.match(email):
                self._json({"error": "Geçerli bir e-posta adresi giriniz."}, 400)
                return
            if not (len(phone) == 11 and phone.startswith("05")):
                self._json({"error": "Geçerli bir cep telefonu numarası giriniz (05XX XXX XX XX)."}, 400)
                return
            now_iso = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
            with LOCK, connect() as c:
                c.execute(
                    """INSERT INTO users(name,email,phone,notify_email,notify_sms,notify_push,created_at)
                       VALUES(?,?,?,?,?,?,?)
                       ON CONFLICT(email,phone) DO UPDATE SET
                         name=CASE WHEN excluded.name<>'' THEN excluded.name ELSE users.name END,
                         notify_email=excluded.notify_email,
                         notify_sms=excluded.notify_sms,
                         notify_push=excluded.notify_push""",
                    (name, email, phone, n_email, n_sms, n_push, now_iso),
                )
                c.commit()
                u = dict(c.execute("SELECT * FROM users WHERE email=? AND phone=?", (email, phone)).fetchone())
            self._json({"ok": True, "user": u, "smtp_ready": bool(os.environ.get("APEXFIT_SMTP_USER"))}, 200)
            return

        if parsed.path == "/api/alerts":
            data = self._read_json() or {}
            uid = data.get("user_id")
            pid = str(data.get("product_id") or "").strip()
            any_drop = 1 if data.get("any_drop") else 0
            try:
                uid = int(uid)
                target_p = float(data.get("target_price") or 0)
            except (TypeError, ValueError):
                self._json({"error": "Geçersiz alarm verisi."}, 400)
                return
            if not (uid > 0 and pid and target_p > 0):
                self._json({"error": "Eksik ürün veya hedef fiyat."}, 400)
                return
            now_iso = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
            with LOCK, connect() as c:
                row = c.execute("SELECT MIN(price) AS best FROM offers WHERE product_id=?", (pid,)).fetchone()
                if not row or row["best"] is None:
                    self._json({"error": "Ürün bulunamadı."}, 404)
                    return
                init_p = float(row["best"])
                c.execute(
                    """INSERT INTO price_alerts(user_id,product_id,initial_price,target_price,any_drop,triggered,created_at)
                       VALUES(?,?,?,?,?,0,?)
                       ON CONFLICT(user_id,product_id) DO UPDATE SET
                         initial_price=excluded.initial_price,
                         target_price=excluded.target_price,
                         any_drop=excluded.any_drop,
                         triggered=0, triggered_price=NULL, triggered_store=NULL, triggered_at=NULL""",
                    (uid, pid, init_p, target_p, any_drop, now_iso),
                )
                check_and_trigger_alerts(c, pid)
                c.commit()
            self._json({"ok": True}, 200)
            return

        if parsed.path == "/api/alerts/delete":
            data = self._read_json() or {}
            uid = int(data.get("user_id") or 0)
            pid = str(data.get("product_id") or "").strip()
            with LOCK, connect() as c:
                c.execute("DELETE FROM price_alerts WHERE user_id=? AND product_id=?", (uid, pid))
                c.commit()
            self._json({"ok": True}, 200)
            return

        self._json({"error": "Bilinmeyen API ucu."}, 404)


if __name__ == "__main__":
    if not DB.exists():
        print("SQLite veritabanı ilk çalıştırma için katalog paketinden oluşturuluyor...")
        from tools.rebuild_sqlite_from_js import rebuild_db
        rebuild_db()
    ensure_user_tables()
    if len(sys.argv) > 1 and sys.argv[1] == "import":
        if len(sys.argv) < 3:
            raise SystemExit("Kullanım: python server.py import dosya.csv")
        print("İçe aktarılan teklif satırı:", load_csv(sys.argv[2]))
        sys.exit(0)
    print("ApexFit Global V8 hazır: http://127.0.0.1:8848")
    ThreadingHTTPServer(("127.0.0.1", 8848), Handler).serve_forever()
