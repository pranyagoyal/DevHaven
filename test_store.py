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
    def test_pending_expiry(self): self.book(); s.expire(self.t+timedelta(minutes=10)); self.assertEqual(self.stock(),15); self.assertTrue(self.order()['status'].startswith('Expired'))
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
    def test_pending_just_before_limit(self):
        self.book(); s.expire(self.t+timedelta(minutes=9,seconds=59)); self.assertEqual(self.order()['status'],'Pending'); self.assertEqual(self.stock(),13)
    def test_cannot_accept_at_limit(self):
        k=self.book()
        with self.assertRaises(ValueError): s.action(k,'accept',shop=1,clock=self.t+timedelta(minutes=10))
        self.assertTrue(self.order()['status'].startswith('Expired')); self.assertEqual(self.stock(),15); self.assertEqual(self.order()['final_fee'],0)
    def test_switch_after_expiry(self):
        k=self.book(); new=s.reserve('demo',3,{8:1},2,self.t+timedelta(minutes=10)); orders={o['code']:o for o in s.orders(customer='demo')}; self.assertTrue(orders[k]['status'].startswith('Expired')); self.assertEqual(orders[new]['status'],'Pending'); self.assertEqual(self.stock(),15)
    def test_expiry_restores_stock_only_once(self):
        self.book(); s.expire(self.t+timedelta(minutes=10)); s.expire(self.t+timedelta(minutes=11)); self.assertEqual(self.stock(),15)
    def test_cross_shop_duplicate_blocked(self):
        self.book()
        with self.assertRaises(ValueError): s.reserve('demo',3,{8:1},2,self.t)
        self.assertEqual(self.stock(),13)
    def test_atomic_replace(self):
        k=self.book(); new=s.reserve('demo',3,{8:1},2,self.t,cancel_pending=[k]); orders={o['code']:o for o in s.orders(customer='demo')}; self.assertEqual(orders[k]['status'],'Cancelled'); self.assertEqual(orders[new]['status'],'Pending'); self.assertEqual(self.stock(),15)
        with self.assertRaises(ValueError): s.action(k,'accept',shop=1,clock=self.t)
    def test_accepted_cannot_replace(self):
        k=self.book(); self.accept(k)
        with self.assertRaises(ValueError): s.reserve('demo',3,{8:1},2,self.t+timedelta(minutes=6),cancel_pending=[k])
        self.assertEqual(self.order()['status'],'Accepted')
    def test_failed_replacement_keeps_original(self):
        k=self.book()
        with self.assertRaises(ValueError): s.reserve('demo',3,{8:999},2,self.t,cancel_pending=[k])
        self.assertEqual(self.order()['status'],'Pending'); self.assertEqual(self.stock(),13)
    def test_different_products_allowed(self):
        self.book(); s.reserve('demo',2,{5:1},2,self.t); self.assertEqual(len(s.orders(customer='demo')),2)
    def test_other_customer_unaffected(self):
        self.book(); s.reserve('other',3,{8:1},2,self.t); self.assertEqual(self.order()['status'],'Pending')
    def test_late_window_end(self):
        k=self.book(); self.accept(k); d=datetime.fromisoformat(self.order()['deadline'])
        s.expire(d+timedelta(minutes=19,seconds=59)); self.assertEqual(self.order()['status'],'Accepted'); self.assertEqual(self.stock(),13)
        s.expire(d+timedelta(minutes=20)); self.assertEqual(self.order()['status'],'Expired — pickup missed'); self.assertEqual(self.order()['final_fee'],20); self.assertEqual(self.stock(),15)
        s.expire(d+timedelta(minutes=21)); self.assertEqual(self.stock(),15)
    def test_late_fee_cap(self):
        k=self.book(); self.accept(k); d=self.order()['deadline']; self.assertEqual(s.late_fee(d,datetime.fromisoformat(d)+timedelta(minutes=90)),20)
    def test_collect_last_second(self):
        k=self.book(); self.accept(k); d=datetime.fromisoformat(self.order()['deadline']); s.action(k,'collect',shop=1,clock=d+timedelta(minutes=19,seconds=59)); self.assertEqual(self.order()['final_fee'],19); self.assertEqual(self.order()['status'],'Collected'); self.assertEqual(self.stock(),13)
    def test_collect_at_cutoff_blocked(self):
        k=self.book(); self.accept(k); d=datetime.fromisoformat(self.order()['deadline'])
        with self.assertRaises(ValueError): s.action(k,'collect',shop=1,clock=d+timedelta(minutes=20))
        self.assertEqual(self.order()['status'],'Expired — pickup missed'); self.assertEqual(self.stock(),15)
    def test_switch_after_missed_pickup(self):
        k=self.book(); self.accept(k); d=datetime.fromisoformat(self.order()['deadline']); new=s.reserve('demo',3,{8:1},2,d+timedelta(minutes=20)); orders={o['code']:o for o in s.orders(customer='demo')}; self.assertEqual(orders[k]['status'],'Expired — pickup missed'); self.assertEqual(orders[new]['status'],'Pending')
    def test_batch_reservation_and_independent_timers(self):
        a,b=s.reserve_many('demo',[(1,{1:2},1),(2,{5:1},2)],self.t)
        self.assertNotEqual(a,b)
        s.action(a,'accept',shop=1,clock=self.t+timedelta(minutes=1))
        orders={o['code']:o for o in s.orders(customer='demo')}
        self.assertEqual(orders[a]['status'],'Accepted'); self.assertEqual(orders[b]['status'],'Pending')
        self.assertIsNone(orders[b]['deadline'])
        s.action(b,'accept',shop=2,clock=self.t+timedelta(minutes=2))
        orders={o['code']:o for o in s.orders(customer='demo')}
        self.assertEqual(datetime.fromisoformat(orders[a]['deadline']),self.t+timedelta(minutes=26))
        self.assertEqual(datetime.fromisoformat(orders[b]['deadline']),self.t+timedelta(minutes=42))
        s.action(a,'collect',shop=1,clock=self.t+timedelta(minutes=29))
        orders={o['code']:o for o in s.orders(customer='demo')}
        self.assertEqual(orders[a]['final_fee'],3); self.assertEqual(orders[b]['status'],'Accepted')
    def test_batch_stock_failure_atomic(self):
        with self.assertRaises(ValueError): s.reserve_many('demo',[(1,{1:2},1),(2,{5:999},2)],self.t)
        self.assertEqual(s.orders(customer='demo'),[]); self.assertEqual(self.stock(),15)
    def test_batch_duplicate_product_rejected(self):
        with self.assertRaises(ValueError): s.reserve_many('demo',[(1,{1:2},1),(3,{8:1},2)],self.t)
        self.assertEqual(s.orders(customer='demo'),[]); self.assertEqual(self.stock(),15)
    def test_batch_replacement_requires_confirmation(self):
        k=self.book(); groups=[(3,{8:1},2),(2,{5:1},2)]
        with self.assertRaises(ValueError): s.reserve_many('demo',groups,self.t)
        codes=s.reserve_many('demo',groups,self.t,cancel_pending=[k])
        orders={o['code']:o for o in s.orders(customer='demo')}
        self.assertEqual(orders[k]['status'],'Cancelled'); self.assertTrue(all(orders[c]['status']=='Pending' for c in codes)); self.assertEqual(self.stock(),15)
    def test_batch_failed_replace_keeps_original(self):
        k=self.book()
        with self.assertRaises(ValueError): s.reserve_many('demo',[(3,{8:1},2),(2,{5:999},2)],self.t,cancel_pending=[k])
        self.assertEqual(self.order()['status'],'Pending'); self.assertEqual(self.stock(),13)
    def test_batch_acceptance_race_blocks_all(self):
        k=self.book(); self.accept(k)
        with self.assertRaises(ValueError): s.reserve_many('demo',[(3,{8:1},2),(2,{5:1},2)],self.t+timedelta(minutes=6),cancel_pending=[k])
        self.assertEqual(len(s.orders(customer='demo')),1); self.assertEqual(self.order()['status'],'Accepted')
    def test_batch_one_expires_other_stays_active(self):
        a,b=s.reserve_many('demo',[(1,{1:2},1),(2,{5:1},2)],self.t)
        s.action(a,'accept',shop=1,clock=self.t+timedelta(minutes=1)); s.expire(self.t+timedelta(minutes=10))
        orders={o['code']:o for o in s.orders(customer='demo')}
        self.assertEqual(orders[a]['status'],'Accepted'); self.assertEqual(orders[b]['status'],'Expired — no response')
        self.assertEqual(s.rows('SELECT stock FROM products WHERE id=5')[0]['stock'],12)
    def test_batch_multiple_items_same_shop(self):
        codes=s.reserve_many('demo',[(1,{1:2,2:1},1),(2,{5:1},2)],self.t)
        self.assertEqual(len(codes),2); self.assertEqual(len(s.rows('SELECT * FROM lines WHERE code=?',(codes[0],))),2)
if __name__=='__main__': unittest.main()
