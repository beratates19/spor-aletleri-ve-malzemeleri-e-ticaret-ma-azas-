#!/usr/bin/env python3
"""ApexFit prototype: local-only standard-library server, persistent SQLite."""
import csv, datetime as dt, json, os, re, sqlite3, sys, threading, unicodedata
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse, parse_qs

ROOT = Path(__file__).resolve().parent
DB = ROOT / 'data' / 'apexfit.sqlite3'
PUBLIC = ROOT / 'public'
LOCK = threading.RLock()

SEED = [
 ('adidas-JS0349','Predator Club Çim Saha/Çoklu Zemin Kramponu','Adidas','Futbol','JS0349','https://www.adidas.com.tr/tr/predator-club-cim-saha-coklu-zemin-kramponu/JS0349.html','Kırmızı / Siyah / Beyaz'),
 ('adidas-HM4976','Pro 3.0 Resmi Maç Topu','Adidas','Basketbol','HM4976','https://www.adidas.com.tr/tr/pro-3.0-resmi-mac-topu/HM4976.html','Turuncu / Siyah'),
 ('artengo-8600512','Tenis Topu 3 Adet Sarı TB160','Artengo','Tenis','8600512','https://www.decathlon.com.tr/p/tenis-topu-3-adet-sari-tb160/_/R-p-327414','Sarı'),
 ('artengo-8588569','Tenis Topu 3 Adet Turuncu TB110','Artengo','Tenis','8588569','https://www.decathlon.com.tr/p/tenis-topu-3-adet-turuncu-tb110/_/R-p-325854','Turuncu'),
 ('kiprun-8901351','Koşu Çorabı Orta Boy Konçlu Run900','Kiprun','Spor Giyim','8901351','https://www.decathlon.com.tr/p/kosu-corabi-run900/_/R-p-352967','Beyaz'),
]
# Reference price snapshots from retrieved store pages, NOT live price feeds.
# No shipping price supplied; compare no offers until a validated live feed exists.

SCHEMA = '''
CREATE TABLE IF NOT EXISTS products (
 id TEXT PRIMARY KEY, name TEXT NOT NULL, brand TEXT NOT NULL,
 category TEXT NOT NULL, model TEXT, official_url TEXT,
 color TEXT, image_url TEXT, source TEXT NOT NULL DEFAULT 'verified_page',
 verified_note TEXT DEFAULT 'Ürün sayfası kontrol edildi; canlı stok/fiyat doğrulanmadı.'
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
'''

def connect():
 c=sqlite3.connect(DB,timeout=15)
 c.row_factory=sqlite3.Row
 c.execute('PRAGMA foreign_keys=ON')
 c.execute('PRAGMA journal_mode=WAL')
 return c

def init():
 DB.parent.mkdir(parents=True,exist_ok=True)
 with LOCK,connect() as c:
  c.executescript(SCHEMA)
  for p in SEED:
   c.execute('''INSERT OR IGNORE INTO products(id,name,brand,category,model,official_url,color) VALUES(?,?,?,?,?,?,?)''',p)
  # Reference prices collected from visible retailer pages, not live offers.
  reference_prices = [
    ('adidas-JS0349', 'Adidas Türkiye', 2339.0, 'https://www.adidas.com.tr/tr/predator-club-cim-saha-coklu-zemin-kramponu/JS0349.html'),
    ('adidas-HM4976', 'Adidas Türkiye', 4449.0, 'https://www.adidas.com.tr/tr/pro-3.0-resmi-mac-topu/HM4976.html'),
    ('artengo-8600512', 'Decathlon Türkiye', 250.0, 'https://www.decathlon.com.tr/p/tenis-topu-3-adet-sari-tb160/_/R-p-327414'),
    ('artengo-8588569', 'Decathlon Türkiye', 225.0, 'https://www.decathlon.com.tr/p/tenis-topu-3-adet-turuncu-tb110/_/R-p-325854'),
    ('kiprun-8901351', 'Decathlon Türkiye', 395.0, 'https://www.decathlon.com.tr/p/kosu-corabi-run900/_/R-p-352967'),
  ]
  for pid,store,price,url in reference_prices:
    c.execute("""INSERT OR IGNORE INTO offers(product_id,store,price,shipping,currency,url,observed_at,source)
    VALUES(?,?,?,?,?,?,?,?)""", (pid,store,price,None,'TRY',url,'2026-11-14 (kaynak sayfası; canlı değil)','reference_snapshot'))
  c.commit()

def normalize(s):
 s=str(s or '').casefold().translate(str.maketrans({'ı':'i','İ':'i','ş':'s','ğ':'g','ü':'u','ö':'o','ç':'c'}))
 return ''.join(ch for ch in unicodedata.normalize('NFKD',s) if not unicodedata.combining(ch))

def search(query='',category='',brand='',minprice='',maxprice='',page=1):
 page=max(1,min(100000,page))
 with connect() as c:
  rows=[dict(r) for r in c.execute('''SELECT p.*,MIN(CASE WHEN o.currency='TRY' THEN o.price+COALESCE(o.shipping,0) END) best_price,
  COUNT(o.id) offer_count FROM products p LEFT JOIN offers o ON o.product_id=p.id GROUP BY p.id ORDER BY p.name''')]
  cats=[r[0] for r in c.execute('SELECT DISTINCT category FROM products ORDER BY category')]
  brands=[r[0] for r in c.execute('SELECT DISTINCT brand FROM products ORDER BY brand')]
  stores=c.execute('SELECT COUNT(DISTINCT store) FROM offers').fetchone()[0]
 tokens=[normalize(x) for x in query.split() if x.strip()]
 def variants(token):
  # Common Turkish consonant softening: çorap/çorabı, kitap/kitabı etc.
  alternates={'p':'b','t':'d','k':'g'}
  return (token, token[:-1]+alternates[token[-1]]) if token and token[-1] in alternates else (token,)
 def ok(p):
  haystack=normalize(' '.join(str(p.get(k) or '') for k in ('name','brand','category','model','color')))
  if tokens and not all(any(v in haystack for v in variants(t)) for t in tokens):return False
  if category and p['category']!=category:return False
  if brand and p['brand']!=brand:return False
  if minprice:
   try:
    if p['best_price'] is None or p['best_price']<float(minprice):return False
   except ValueError:return False
  if maxprice:
   try:
    if p['best_price'] is None or p['best_price']>float(maxprice):return False
   except ValueError:return False
  return True
 filtered=[p for p in rows if ok(p)]
 page_size=12
 return {'items':filtered[(page-1)*page_size:page*page_size], 'total':len(filtered),'page':page,'pages':max(1,(len(filtered)+page_size-1)//page_size),'categories':cats,'brands':brands,'store_count':stores}

def details(pid):
 with connect() as c:
  p=c.execute('SELECT * FROM products WHERE id=?',(pid,)).fetchone()
  if p is None:return None
  offers=[dict(r) for r in c.execute('SELECT * FROM offers WHERE product_id=? ORDER BY (price+COALESCE(shipping,0)),observed_at DESC',(pid,))]
  for o in offers:
   o['history']=[dict(r) for r in c.execute('SELECT price,recorded_at FROM history WHERE offer_id=? ORDER BY recorded_at',(o['id'],))]
  return {'product':dict(p),'offers':offers}

def safe_url(s):
 try:
  p=urlparse(s)
  return p.scheme in ('https','http') and bool(p.hostname) and not p.username and not p.password
 except:return False

def load_csv(filename):
 """Import authorized product/offer feed; repeat observations recorded only when price changes."""
 count=0
 with open(filename,newline='',encoding='utf-8-sig') as f, LOCK, connect() as c:
  reader=csv.DictReader(f)
  required={'id','name','brand','category','model','product_url','store','price','offer_url'}
  if not required.issubset(reader.fieldnames or []):
   raise ValueError('CSV sütunları eksik: '+', '.join(sorted(required-set(reader.fieldnames or []))))
  for r in reader:
   if not all((r.get(k) or '').strip() for k in required):continue
   if not safe_url(r['product_url']) or not safe_url(r['offer_url']):continue
   if r.get('image_url') and not safe_url(r['image_url']):continue
   price=float(r['price'].replace(',','.'))
   if not 0<=price<=100000000:continue
   shipping=(r.get('shipping') or '').strip()
   shipping=float(shipping.replace(',','.')) if shipping else None
   if shipping is not None and not 0<=shipping<=100000000:continue
   currency=(r.get('currency') or 'TRY').strip().upper()
   if currency not in ('TRY','USD','EUR','GBP'):continue
   stamp=dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
   c.execute('''INSERT INTO products(id,name,brand,category,model,official_url,color,image_url,source,verified_note)
   VALUES(?,?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET name=excluded.name,brand=excluded.brand,
   category=excluded.category,model=excluded.model,official_url=excluded.official_url,color=excluded.color,
   image_url=excluded.image_url,source=excluded.source,verified_note=excluded.verified_note''',
   (r['id'],r['name'],r['brand'],r['category'],r['model'],r['product_url'],r.get('color',''),r.get('image_url',''),'authorized_feed','İçe aktarılmış kaynak verisi; güncelliği sağlayıcıya bağlı.'))
   existing=c.execute('SELECT id,price FROM offers WHERE product_id=? AND store=? AND url=?',(r['id'],r['store'],r['offer_url'])).fetchone()
   if existing:
    c.execute('UPDATE offers SET price=?,shipping=?,currency=?,observed_at=? WHERE id=?',(price,shipping,currency,stamp,existing['id']))
    oid=existing['id']
    changed=abs(existing['price']-price)>0.001
   else:
    c.execute('INSERT INTO offers(product_id,store,price,shipping,currency,url,observed_at) VALUES(?,?,?,?,?,?,?)',
      (r['id'],r['store'],price,shipping,currency,r['offer_url'],stamp))
    oid=c.execute('SELECT last_insert_rowid()').fetchone()[0]
    changed=True
   if changed:c.execute('INSERT INTO history(offer_id,price,recorded_at) VALUES(?,?,?)',(oid,price,stamp))
   count+=1
  c.commit()
 return count

class Handler(SimpleHTTPRequestHandler):
 def __init__(self,*args,**kwargs):super().__init__(*args,directory=str(PUBLIC),**kwargs)
 def _json(self,obj,status=200):
  body=json.dumps(obj,ensure_ascii=False).encode('utf-8')
  self.send_response(status)
  self.send_header('Content-Type','application/json; charset=utf-8')
  self.send_header('Cache-Control','no-store')
  self.send_header('X-Content-Type-Options','nosniff')
  self.send_header('Content-Length',str(len(body)))
  self.end_headers();self.wfile.write(body)
 def do_GET(self):
  parsed=urlparse(self.path)
  if parsed.path=='/api/search':
   q=parse_qs(parsed.query)
   pick=lambda k:(q.get(k) or [''])[0]
   try:page=int(pick('page') or 1)
   except ValueError:page=1
   self._json(search(pick('q'),pick('category'),pick('brand'),pick('min'),pick('max'),page));return
  if parsed.path.startswith('/api/product/'):
   pid=parsed.path.rsplit('/',1)[-1]
   d=details(pid)
   self._json(d if d else {'error':'Ürün bulunamadı'},200 if d else 404);return
  if parsed.path=='/':self.path='/index.html'
  return super().do_GET()
 def do_POST(self):self._json({'error':'Bu sürümde yönetim API kapalı.'},405)

if __name__=='__main__':
 init()
 if len(sys.argv)>1 and sys.argv[1]=='import':
  if len(sys.argv)<3:raise SystemExit('Kullanım: python server.py import urunler.csv')
  print('İçe aktarılan teklif:',load_csv(sys.argv[2]));sys.exit(0)
 print('ApexFit hazır: http://127.0.0.1:8848')
 ThreadingHTTPServer(('127.0.0.1',8848),Handler).serve_forever()
