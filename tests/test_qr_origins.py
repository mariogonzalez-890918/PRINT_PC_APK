import unittest
import test_ti_inventory as fixtures
from ti_qr import labels,blank_labels,save_settings,public_page
from qr_network import for_token

class OriginsTest(unittest.TestCase):
    setUp=fixtures.TIInventoryTest.setUp
    create=fixtures.TIInventoryTest.create
    def test_new_routes_never_change_old_url_matrix_state_or_assignment(self):
        old_base='http://192.178.0.220:8765';new_base='http://10.82.173.226:8765'
        ident=self.create();old=labels(self.store,dict(ids=[ident],base_url=old_base))['labels'][0];token=old['url'].split('/')[-1]
        with self.service.db() as db:before=dict(db.execute('SELECT * FROM ti_qr_tokens WHERE token=?',(token,)).fetchone())
        routes=[old_base,'http://26.18.148.82:8765',new_base];save_settings(self.store,dict(base_url=new_base,network=dict(enabled=True,routes=routes,include_existing=False)))
        again=labels(self.store,dict(ids=[ident],base_url=new_base))['labels'][0]
        self.assertEqual(again['url'],old['url']);self.assertEqual(again['matrix'],old['matrix']);self.assertIsNone(for_token(self.store,token));self.assertNotIn('data-qr-network',public_page(self.store,token).decode())
        with self.service.db() as db:self.assertEqual(dict(db.execute('SELECT * FROM ti_qr_tokens WHERE token=?',(token,)).fetchone()),before)
        new=blank_labels(self.store,dict(count=1,base_url=new_base))['labels'][0];new_token=new['url'].split('/')[-1];self.assertTrue(new['url'].startswith(new_base));self.assertEqual(for_token(self.store,new_token)['routes'],routes)
        save_settings(self.store,dict(base_url=old_base,network=dict(enabled=False,include_existing=False,routes=[])))
        self.assertEqual(for_token(self.store,new_token)['routes'],routes)
    def test_historical_qr_frozen_using_previous_saved_address(self):
        ident=self.create();old='http://192.178.0.220:8765';new='http://10.82.173.226:8765'
        tag=labels(self.store,dict(ids=[ident],base_url=old))['labels'][0];token=tag['url'].split('/')[-1]
        with self.service.db() as db:
            db.execute('DELETE FROM ti_qr_origins');db.execute("INSERT INTO branding VALUES('ti_qr_url',?)",(old,))
        save_settings(self.store,dict(base_url=new));again=labels(self.store,dict(ids=[ident],base_url=new))['labels'][0];self.assertEqual(again['url'],tag['url']);self.assertIsNone(for_token(self.store,token))
    def test_unknown_historical_address_requires_explicit_confirmation(self):
        ident=self.create();old='http://192.178.0.220:8765';tag=labels(self.store,dict(ids=[ident],base_url=old))['labels'][0]
        with self.service.db() as db:db.execute('DELETE FROM ti_qr_origins')
        with self.assertRaises(ValueError):save_settings(self.store,dict(base_url='http://10.82.173.226:8765'))
        save_settings(self.store,dict(base_url='http://10.82.173.226:8765',legacy_base_url=old));self.assertEqual(labels(self.store,dict(ids=[ident],base_url='http://26.18.148.82:8765'))['labels'][0]['url'],tag['url'])

    def test_existing_can_opt_into_current_routes_without_changing_qr(self):
        ident=self.create();base='http://192.178.0.220:8765';old=labels(self.store,dict(ids=[ident],base_url=base))['labels'][0];token=old['url'].split('/')[-1]
        with self.service.db() as db:before=dict(db.execute('SELECT * FROM ti_qr_tokens WHERE token=?',(token,)).fetchone())
        routes=[base,'http://26.18.148.82:8765','http://10.82.173.226:8765'];save_settings(self.store,dict(base_url=routes[-1],network=dict(enabled=True,include_existing=True,routes=routes)))
        self.assertEqual(for_token(self.store,token)['routes'],routes);self.assertEqual(for_token(self.store,token)['order'],[0,2,1]);self.assertIn('data-qr-network',public_page(self.store,token).decode());again=labels(self.store,dict(ids=[ident],base_url=routes[-1]))['labels'][0]
        self.assertEqual(old['url'],again['url']);self.assertEqual(old['matrix'],again['matrix'])
        with self.service.db() as db:self.assertEqual(before,dict(db.execute('SELECT * FROM ti_qr_tokens WHERE token=?',(token,)).fetchone()))

    def test_new_and_existing_have_separate_vpn_fallback_order(self):
        base='http://192.178.0.220:8765';old=blank_labels(self.store,dict(count=1,base_url=base))['labels'][0]['url'].split('/')[-1]
        routes=[base,'http://26.18.148.82:8765','http://10.82.173.226:8765'];save_settings(self.store,dict(base_url=base,network=dict(enabled=True,include_existing=True,routes=routes)))
        new=blank_labels(self.store,dict(count=1,base_url=base))['labels'][0]['url'].split('/')[-1]
        self.assertEqual(for_token(self.store,old)['order'],[0,2,1]);self.assertEqual(for_token(self.store,new)['order'],[0,1,2])

    def test_upgrade_existing_configuration_keeps_old_and_new_orders(self):
        import json
        base='http://192.178.0.220:8765';old=blank_labels(self.store,dict(count=1,base_url=base))['labels'][0]['url'].split('/')[-1]
        routes=[base,'http://26.18.148.82:8765','http://10.82.173.226:8765']
        with self.service.db() as db:db.execute("INSERT INTO branding VALUES('qr_network',?)",(json.dumps(dict(enabled=True,routes=routes)),))
        self.assertEqual(for_token(self.store,old)['order'],[0,2,1])
        new=blank_labels(self.store,dict(count=1,base_url=base))['labels'][0]['url'].split('/')[-1];self.assertEqual(for_token(self.store,new)['order'],[0,1,2]);self.assertEqual(for_token(self.store,old)['order'],[0,2,1])
