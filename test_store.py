import unittest,tempfile
from pathlib import Path
from datetime import datetime,timedelta
import store as s

class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.old=s.DB; s.DB=Path(self.temp.name)/'test.db'; s.init(); self.t=datetime(2026,12,9,10,0,tzinfo=s.IST); self.slot=self.t+timedelta(minutes=15)
    def tearDown(self): s.DB=self.old; self.temp.cleanup()
    def stock(self): return s.rows('SELECT stock FROM products WHERE id=1')[0]['stock']
    def book(self,q=2): return s.reserve('demo',1,{1:q},self.slot,self.t)
    def test_radius(self): self.assertEqual([r['id'] for r in s.nearby(*s.DEMO_CENTER)],[1,2,3,4]); self.assertEqual(len(s.nearby(*s.DEMO_CENTER,'milk')),2)
    def test_reserve_collect(self):
        k=self.book(); self.assertEqual(self.stock(),13); s.action(k,'accept',shop=1,clock=self.t); s.action(k,'ready',shop=1,clock=self.t); s.action(k,'collect',shop=1,clock=self.slot); self.assertEqual(self.stock(),13); self.assertEqual(s.orders(customer='demo')[0]['status'],'Collected')
    def test_expire_ready(self):
        k=self.book(); s.action(k,'accept',shop=1,clock=self.t); s.action(k,'ready',shop=1,clock=self.t); s.expire(self.slot+timedelta(minutes=10)); self.assertEqual(self.stock(),13); s.expire(self.slot+timedelta(minutes=11)); s.expire(self.slot+timedelta(minutes=12)); self.assertEqual(self.stock(),15); self.assertIn('forfeited',s.orders(customer='demo')[0]['status'])
    def test_expire_unready(self): self.book(); s.expire(self.slot+timedelta(minutes=11)); self.assertEqual(self.stock(),15); self.assertIn('refunded',s.orders(customer='demo')[0]['status'])
    def test_capacity(self):
        for i in range(3): self.book(1)
        with self.assertRaises(ValueError): self.book(1)
        self.assertEqual(self.stock(),12)
    def test_stock_atomic(self):
        with self.assertRaises(ValueError): self.book(16)
        self.assertEqual(self.stock(),15)
    def test_cancel(self):
        k=self.book(); s.action(k,'customer_cancel',customer='demo',clock=self.t); self.assertEqual(self.stock(),15)
    def test_wrong_vendor(self):
        k=self.book()
        with self.assertRaises(ValueError): s.action(k,'ready',shop=2,clock=self.t)
    def test_vendor_cancel(self):
        k=self.book(); s.action(k,'vendor_cancel',shop=1,clock=self.t); self.assertEqual(self.stock(),15)
    def test_inventory(self): s.update_stock(1,1,4); self.assertEqual(self.stock(),4); s.add_product(1,'Tea',25,5); self.assertEqual(len(s.nearby(*s.DEMO_CENTER,'Tea')),1)

    def test_pending_accept(self):
        k=self.book(); self.assertEqual(s.orders(customer='demo')[0]['status'],'Pending'); self.assertEqual(self.stock(),13)
        with self.assertRaises(ValueError): s.action(k,'ready',shop=1,clock=self.t)
        s.action(k,'accept',shop=1,clock=self.t); self.assertEqual(s.orders(customer='demo')[0]['status'],'Accepted'); self.assertEqual(self.stock(),13)
        with self.assertRaises(ValueError): s.action(k,'accept',shop=1,clock=self.t)
    def test_rejection(self):
        k=self.book(); s.action(k,'reject',shop=1,clock=self.t); self.assertEqual(self.stock(),15); self.assertEqual(s.slot_count(1,self.slot),0); self.assertIn('Rejected',s.orders(customer='demo')[0]['status'])
        with self.assertRaises(ValueError): s.action(k,'reject',shop=1,clock=self.t)
        self.assertEqual(self.stock(),15)
    def test_pending_timeout(self):
        k=self.book(); s.expire(self.slot); self.assertEqual(self.stock(),15); self.assertIn('not accepted',s.orders(customer='demo')[0]['status'])
        with self.assertRaises(ValueError): s.action(k,'accept',shop=1,clock=self.slot)
    def test_accepted_timeout(self):
        k=self.book(); s.action(k,'accept',shop=1,clock=self.t); s.expire(self.slot+timedelta(minutes=11)); self.assertEqual(self.stock(),15); self.assertIn('refunded',s.orders(customer='demo')[0]['status'])
    def test_wrong_shop_accept_reject(self):
        k=self.book()
        for a in ('accept','reject'):
            with self.assertRaises(ValueError): s.action(k,a,shop=2,clock=self.t)
        self.assertEqual(self.stock(),13)
    def test_reject_after_accept(self):
        k=self.book(); s.action(k,'accept',shop=1,clock=self.t)
        with self.assertRaises(ValueError): s.action(k,'reject',shop=1,clock=self.t)
        self.assertEqual(self.stock(),13)
    def test_legacy_migration(self):
        k=self.book()
        with s.connect() as c: c.execute("UPDATE orders SET status='Reserved' WHERE code=?",(k,))
        s.init(); self.assertEqual(s.orders(customer='demo')[0]['status'],'Accepted'); self.assertEqual(self.stock(),13)

if __name__=='__main__': unittest.main()
