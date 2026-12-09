"""PickLocal demo: persistent inventory and reservation rules (no payments)."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from datetime import datetime, timedelta, timezone
from math import radians, sin, cos, asin, sqrt
import secrets

IST = timezone(timedelta(hours=5, minutes=30))
DB = Path(__file__).with_name('picklocal.sqlite3')
DEPOSIT = 5
CAPACITY = 3
GRACE = 10
DEMO_CENTER = (28.545, 77.273)

def now():
    return datetime.now(IST)

def distance(a,b,c,d):
    x,y = radians(c-a), radians(d-b)
    h = sin(x/2)**2 + cos(radians(a))*cos(radians(c))*sin(y/2)**2
    return 6371*2*asin(sqrt(min(1,h)))

@contextmanager
def connect():
    con = sqlite3.connect(DB, timeout=10)
    con.row_factory = sqlite3.Row
    con.execute('PRAGMA foreign_keys=ON')
    try:
        with con:
            yield con
    finally:
        con.close()

def init():
    with connect() as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS shops(id INTEGER PRIMARY KEY, name TEXT, category TEXT, lat REAL, lon REAL);
        CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY, shop INTEGER REFERENCES shops(id), name TEXT, price INTEGER CHECK(price>=0), stock INTEGER CHECK(stock>=0));
        CREATE TABLE IF NOT EXISTS orders(code TEXT PRIMARY KEY, customer TEXT, shop INTEGER REFERENCES shops(id), slot TEXT, total INTEGER, deposit INTEGER, status TEXT, created TEXT);
        CREATE TABLE IF NOT EXISTS lines(code TEXT REFERENCES orders(code), product INTEGER REFERENCES products(id), name TEXT, qty INTEGER, price INTEGER, PRIMARY KEY(code,product));
        ''')
        c.execute('BEGIN IMMEDIATE')
        # Existing v2 reservations were already confirmed.
        c.execute("UPDATE orders SET status='Accepted' WHERE status='Reserved'")
        if c.execute('SELECT COUNT(*) FROM shops').fetchone()[0]: return
        c.executemany('INSERT INTO shops VALUES(?,?,?,?,?)', [(1,'Sunrise Kirana','Groceries',28.549,77.277),(2,'Paper & Pen','Stationery',28.556,77.265),(3,'Daily Basket','Groceries',28.535,77.291),(4,'Fresh Crust','Bakery',28.570,77.269),(5,'Faraway Mart','Groceries',28.640,77.300)])
        c.executemany('INSERT INTO products VALUES(?,?,?,?,?)', [(1,1,'Milk (500 ml)',30,15),(2,1,'Bread',45,8),(3,1,'Biscuits',20,20),(4,1,'Rice (1 kg)',75,10),(5,2,'Notebook',45,12),(6,2,'Pen',10,30),(7,2,'Pencil',5,25),(8,3,'Milk (500 ml)',28,9),(9,3,'Bread',42,6),(10,3,'Biscuits',22,15),(11,4,'Bread',50,8),(12,4,'Muffin',35,12),(13,5,'Milk (500 ml)',26,15)])

def expire_locked(c, clock):
    for r in c.execute("SELECT * FROM orders WHERE status IN ('Pending','Accepted','Ready')").fetchall():
        if r['status']=='Pending' and clock >= datetime.fromisoformat(r['slot']):
            finish_locked(c,r['code'],'Expired — not accepted; deposit refunded')
        elif clock > datetime.fromisoformat(r['slot'])+timedelta(minutes=GRACE):
            # If vendor never marked it ready, refund rather than penalize customer.
            finish_locked(c,r['code'],'Expired — deposit forfeited' if r['status']=='Ready' else 'Expired — deposit refunded')

def finish_locked(c, code, status):
    for line in c.execute('SELECT * FROM lines WHERE code=?',(code,)).fetchall():
        c.execute('UPDATE products SET stock=stock+? WHERE id=?',(line['qty'],line['product']))
    c.execute('UPDATE orders SET status=? WHERE code=?',(status,code))

def expire(clock=None):
    with connect() as c:
        c.execute('BEGIN IMMEDIATE')
        expire_locked(c,clock or now())

def rows(sql, params=()):
    with connect() as c: return [dict(r) for r in c.execute(sql,params).fetchall()]

def nearby(lat,lon,query='',category='All categories'):
    results=[]
    for s in rows('SELECT * FROM shops'):
        d=distance(lat,lon,s['lat'],s['lon'])
        if d>5 or (category!='All categories' and s['category']!=category): continue
        products=rows('SELECT * FROM products WHERE shop=? ORDER BY name',(s['id'],))
        if query.strip():
            q=query.strip().lower()
            products=[p for p in products if q in p['name'].lower() or q in s['name'].lower()]
        if products: results.append(dict(s, distance=d, products=products))
    return sorted(results,key=lambda s:s['distance'])

def slots(clock=None):
    t=clock or now()
    start=t.replace(second=0,microsecond=0)+timedelta(minutes=15-t.minute%15)
    return [start+timedelta(minutes=15*i) for i in range(12)]

def slot_count(shop,slot):
    return rows("SELECT COUNT(*) AS n FROM orders WHERE shop=? AND slot=? AND status IN ('Pending','Accepted','Ready','Collected')",(shop,slot.isoformat()))[0]['n']

def reserve(customer,shop,basket,slot,clock=None):
    clock=clock or now()
    if not basket or any(type(q)!=int or q<=0 for q in basket.values()): raise ValueError('Choose at least one valid item.')
    if slot<=clock or slot.minute%15 or slot.second or slot.microsecond: raise ValueError('Choose a future pickup slot.')
    # Commit expiry independently, even if a new booking is rejected.
    expire(clock)
    with connect() as c:
        c.execute('BEGIN IMMEDIATE')
        n=c.execute("SELECT COUNT(*) FROM orders WHERE shop=? AND slot=? AND status IN ('Pending','Accepted','Ready','Collected')",(shop,slot.isoformat())).fetchone()[0]
        if n>=CAPACITY: raise ValueError('This slot is full. Select another.')
        items=[]
        for pid,q in basket.items():
            p=c.execute('SELECT * FROM products WHERE id=? AND shop=?',(pid,shop)).fetchone()
            if not p or p['stock']<q: raise ValueError('Stock changed. Refresh and try again.')
            items.append((p,q))
        total=sum(p['price']*q for p,q in items)
        code=secrets.token_hex(3).upper()
        c.execute('INSERT INTO orders VALUES(?,?,?,?,?,?,?,?)',(code,customer,shop,slot.isoformat(),total,min(DEPOSIT,total),'Pending',clock.isoformat()))
        for p,q in items:
            c.execute('UPDATE products SET stock=stock-? WHERE id=?',(q,p['id']))
            c.execute('INSERT INTO lines VALUES(?,?,?,?,?)',(code,p['id'],p['name'],q,p['price']))
        return code

def orders(customer=None,shop=None):
    sql='SELECT o.*, s.name AS shop_name FROM orders o JOIN shops s ON s.id=o.shop'
    if customer is not None: sql+=' WHERE customer=?'; params=(customer,)
    elif shop is not None: sql+=' WHERE shop=?'; params=(shop,)
    else: params=()
    return rows(sql+' ORDER BY created DESC',params)

def action(code,act,customer=None,shop=None,clock=None):
    clock=clock or now()
    expire(clock)
    with connect() as c:
        c.execute('BEGIN IMMEDIATE')
        r=c.execute('SELECT * FROM orders WHERE code=?',(code,)).fetchone()
        if not r or r['status'] not in ('Pending','Accepted','Ready'): raise ValueError('Reservation is no longer active.')
        if act=='customer_cancel':
            if r['customer']!=customer: raise ValueError('Not your reservation.')
            if clock>=datetime.fromisoformat(r['slot']): raise ValueError('The pickup window has started; contact the vendor.')
            finish_locked(c,code,'Cancelled — deposit refunded')
        else:
            if r['shop']!=shop: raise ValueError('Wrong shop or pickup code.')
            if act=='accept' and r['status']=='Pending': c.execute("UPDATE orders SET status='Accepted' WHERE code=?",(code,))
            elif act=='reject' and r['status']=='Pending': finish_locked(c,code,'Rejected — deposit refunded')
            elif act=='ready' and r['status']=='Accepted': c.execute("UPDATE orders SET status='Ready' WHERE code=?",(code,))
            elif act=='collect' and r['status']=='Ready': c.execute("UPDATE orders SET status='Collected' WHERE code=?",(code,))
            elif act=='vendor_cancel': finish_locked(c,code,'Vendor cancelled — deposit refunded')
            else: raise ValueError('Action not allowed for this order status. Accept before marking ready; mark ready before collecting.')

def update_stock(shop,pid,qty):
    if type(qty)!=int or qty<0: raise ValueError('Stock must be nonnegative.')
    with connect() as c: c.execute('UPDATE products SET stock=? WHERE id=? AND shop=?',(qty,pid,shop))

def add_product(shop,name,price,qty):
    if not name.strip() or price<=0 or qty<0: raise ValueError('Enter a name, positive price and nonnegative stock.')
    with connect() as c:
        if c.execute('SELECT 1 FROM products WHERE shop=? AND lower(name)=lower(?)',(shop,name.strip())).fetchone(): raise ValueError('Product already exists; update stock instead.')
        c.execute('INSERT INTO products(shop,name,price,stock) VALUES(?,?,?,?)',(shop,name.strip(),price,qty))
