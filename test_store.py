import unittest,tempfile
from pathlib import Path
from datetime import datetime,timedelta
import store as s
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.old=s.DB; s.DB=Path(self.tmp.name)/'test.db'; s.init(); self.t=datetime(2026,12,9,10,0,tzinfo=s.IST)
    def tearDown(self): s.DB=self.old; self.tmp.cleanup()
    def book(self): return s.reserve('demo',1,{1:2},1.0,self.t)
    def stock(self): return s.rows('SELECT stock FROM products WHERE id=1')[0]['stock']
    def order(self): return s.orders(customer='demo')[0]
    def accept(self,k): s.action(k,'accept',shop=1,clock=self.t+timedelta(minutes=5))
    def test_radius(self): self.assertEqual([r['id'] for r in s.nearby(*s.DEMO_CENTER)],[1,2,3,4])
    def test_travel(self): self.assertEqual(s.travel_minutes(1),15); self.assertEqual(s.travel_minutes(0),1)
    def test_pending(self): self.book(); self.assertIsNone(self.order()['deadline']); self.assertEqual(self.stock(),13)
    def test_deadline(self): k=self.book(); self.accept(k); self.assertEqual(datetime.fromisoformat(self.order()['deadline']),self.t+timedelta(minutes=30))
    def test_reject(self): k=self.book(); s.action(k,'reject',shop=1,clock=self.t); self.assertEqual(self.stock(),15); self.assertEqual(self.order()['status'],'Rejected')
    def test_pending_expiry(self): self.book(); s.expire(self.t+timedelta(minutes=30)); self.assertEqual(self.stock(),15); self.assertTrue(self.order()['status'].startswith('Expired'))
    def test_late_fee(self): k=self.book(); self.accept(k); d=self.order()['deadline']; self.assertEqual(s.late_fee(d,self.t+timedelta(minutes=35,seconds=59)),5); self.assertEqual(s.late_fee(d,self.t+timedelta(minutes=30)),0)
    def test_collect(self): k=self.book(); self.accept(k); s.action(k,'collect',shop=1,clock=self.t+timedelta(minutes=37)); self.assertEqual(self.order()['final_fee'],7); self.assertEqual(self.order()['status'],'Collected'); self.assertEqual(self.stock(),13)
    def test_on_time(self): k=self.book(); self.accept(k); s.action(k,'collect',shop=1,clock=self.t+timedelta(minutes=25)); self.assertEqual(self.order()['final_fee'],0)
    def test_cancel(self): k=self.book(); self.accept(k); s.action(k,'vendor_cancel',shop=1,clock=self.t+timedelta(minutes=40)); self.assertEqual(self.stock(),15); self.assertEqual(self.order()['final_fee'],0)
    def test_cannot_collect_pending(self):
        k=self.book()
        with self.assertRaises(ValueError): s.action(k,'collect',shop=1,clock=self.t)
    def test_wrong_shop(self):
        k=self.book()
        with self.assertRaises(ValueError): s.action(k,'accept',shop=2,clock=self.t)
    def test_stock(self):
        with self.assertRaises(ValueError): s.reserve('demo',1,{1:999},1,self.t)
    def test_outside_radius(self):
        with self.assertRaises(ValueError): s.reserve('demo',1,{1:1},6,self.t)
if __name__=='__main__': unittest.main()
