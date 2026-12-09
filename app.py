"""PickLocal demo server. Python standard library only."""
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from datetime import timedelta, datetime
import json, webbrowser, threading, argparse
import store as db
ROOT=Path(__file__).parent
CUSTOMER='demo-customer'
DEMO_OFFSET=0
CLOCK_LOCK=threading.Lock()

def clock():
    with CLOCK_LOCK:
        return db.now()+timedelta(minutes=DEMO_OFFSET)

def advance_clock(delta):
    global DEMO_OFFSET
    if type(delta) is not int: raise ValueError('Use whole minutes.')
    with CLOCK_LOCK:
        # Keep simulated time monotonic so existing deadlines cannot move backwards.
        if delta<0: raise ValueError('Restart with fresh demo data to reset the clock.')
        DEMO_OFFSET=min(1440,DEMO_OFFSET+delta)
        return DEMO_OFFSET

def decorate_order(o,t):
    o['lines']=db.rows('SELECT * FROM lines WHERE code=?',(o['code'],))
    o['response_deadline']=(datetime.fromisoformat(o['created'])+timedelta(minutes=db.RESPONSE_LIMIT)).isoformat()
    o['response_overdue']=o['status']=='Pending' and t>=datetime.fromisoformat(o['response_deadline'])
    o['late_deadline']=(datetime.fromisoformat(o['deadline'])+timedelta(minutes=db.LATE_WAIT)).isoformat() if o['deadline'] else None
    return o

def snapshot(lat,lon):
    if not (-90<=lat<=90 and -180<=lon<=180): raise ValueError('Invalid coordinates.')
    t=clock(); db.expire(t)
    shops=db.nearby(lat,lon)
    for s in shops: s['travel_minutes']=db.travel_minutes(s['distance'])
    orders=[decorate_order(o,t) for o in db.orders(customer=CUSTOMER)]
    vendors=db.rows('SELECT * FROM shops ORDER BY id')
    for v in vendors:
        v['products']=db.rows('SELECT * FROM products WHERE shop=? ORDER BY name',(v['id'],))
        v['orders']=[decorate_order(o,t) for o in db.orders(shop=v['id'])]
    return {'shops':shops,'orders':orders,'vendors':vendors,'clock':t.isoformat(),'late_rate':db.LATE_RATE,'grace':db.GRACE,'late_wait':db.LATE_WAIT,'response_limit':db.RESPONSE_LIMIT,'demo_offset':DEMO_OFFSET,'version':'9.0'}

class Handler(BaseHTTPRequestHandler):
    def send(self, data, status=200, mime='application/json; charset=utf-8'):
        b=data if isinstance(data,bytes) else json.dumps(data).encode()
        self.send_response(status); self.send_header('Content-Type',mime); self.send_header('Content-Length',str(len(b))); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        url=urlparse(self.path)
        try:
            if url.path=='/': return self.send((ROOT/'index.html').read_bytes(),mime='text/html; charset=utf-8')
            if url.path=='/sw.js': return self.send((ROOT/'sw.js').read_bytes(),mime='text/javascript; charset=utf-8')
            if url.path=='/api/state':
                q=parse_qs(url.query); return self.send(snapshot(float(q.get('lat',[db.DEMO_CENTER[0]])[0]),float(q.get('lon',[db.DEMO_CENTER[1]])[0])))
            self.send({'error':'Not found'},404)
        except (ValueError,TypeError) as e: self.send({'error':str(e)},400)
        except Exception: self.send({'error':'Unexpected server error. See terminal.'},500); raise
    def do_POST(self):
        try:
            length=int(self.headers.get('Content-Length',0))
            if length>100000: raise ValueError('Request too large.')
            d=json.loads(self.rfile.read(length)); t=clock()
            if self.path=='/api/demo-clock':
                self.send({'offset':advance_clock(d['delta'])})
            elif self.path in ('/api/reserve','/api/reserve-many'):
                if d.get('consent') is not True: raise ValueError('Accept the simulated late-fee policy first.')
                lat=float(d['lat']); lon=float(d['lon'])
                if not (-90<=lat<=90 and -180<=lon<=180): raise ValueError('Invalid coordinates.')
                nearby={s['id']:s for s in db.nearby(lat,lon)}
                raw=[d] if self.path=='/api/reserve' else d['groups']
                if not isinstance(raw,list) or not raw: raise ValueError('Choose at least one store.')
                groups=[]
                for entry in raw:
                    sid=int(entry['shop']); shop=nearby.get(sid)
                    if not shop: raise ValueError('Shop is outside the current 5 km area.')
                    groups.append((sid,{int(k):v for k,v in entry['basket'].items()},shop['distance']))
                cancel=d.get('cancel_pending',[])
                if not isinstance(cancel,list) or any(not isinstance(k,str) for k in cancel): raise ValueError('Invalid cancellation confirmation.')
                codes=db.reserve_many(CUSTOMER,groups,t,cancel_pending=cancel)
                self.send({'code':codes[0]} if self.path=='/api/reserve' else {'codes':codes})
            elif self.path=='/api/action':
                a=d['action']; db.action(d['code'],a,customer=CUSTOMER if a=='customer_cancel' else None,shop=int(d['shop']) if a!='customer_cancel' else None,clock=t); self.send({'ok':True})
            elif self.path=='/api/stock':
                db.update_stock(int(d['shop']),int(d['product']),d['qty']); self.send({'ok':True})
            elif self.path=='/api/product':
                db.add_product(int(d['shop']),d['name'],int(d['price']),int(d['qty'])); self.send({'ok':True})
            else: self.send({'error':'Not found'},404)
        except (ValueError,TypeError,KeyError,AttributeError) as e: self.send({'error':str(e)},400)
        except Exception: self.send({'error':'Unexpected server error. See terminal.'},500); raise

def main():
    p=argparse.ArgumentParser(); p.add_argument('--port',type=int,default=8501); p.add_argument('--no-browser',action='store_true'); p.add_argument('--host',default='127.0.0.1',help='Use 0.0.0.0 only on a trusted demo network'); args=p.parse_args(); db.init()
    server=ThreadingHTTPServer((args.host,args.port),Handler); url=f'http://localhost:{args.port}'
    print(f'PickLocal is ready: {url}\nKeep this terminal open. Ctrl+C to stop.',flush=True)
    if not args.no_browser: threading.Timer(.4,lambda:webbrowser.open(url)).start()
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()
if __name__=='__main__': main()
