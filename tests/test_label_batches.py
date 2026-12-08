import json
import unittest
import test_ti_inventory as fixtures
from ti_qr import label_batch,labels,blank_labels
from ti_qr_lifecycle import public_data
from access_control import save_user,login

class LabelBatchTest(unittest.TestCase):
    setUp=fixtures.TIInventoryTest.setUp
    create=fixtures.TIInventoryTest.create
    def test_500_all_unassigned_without_inventory_assets(self):
        result=label_batch(self.store,dict(ids=[],total=500,base_url='http://10.0.0.1:8765'))
        self.assertEqual(result['assigned_count'],0);self.assertEqual(result['pending_count'],500);self.assertEqual(len(result['labels']),500);self.assertEqual(self.store.listing({})['total'],0)
        with self.service.db() as db:self.assertEqual(db.execute("SELECT count(*) FROM ti_qr_tokens WHERE asset_id IS NULL AND status='inactive'").fetchone()[0],500)
    def test_500_mixed_preserves_existing_and_creates_only_unassigned_tags(self):
        ident=self.create(state='Inactivo');base='http://10.82.1.2:8765'
        original=labels(self.store,dict(ids=[ident],base_url=base))['labels'][0]
        result=label_batch(self.store,dict(ids=[ident],total=500,base_url=base))
        self.assertEqual(result['assigned_count'],1);self.assertEqual(result['pending_count'],499);self.assertEqual(len(result['labels']),500);self.assertEqual(result['labels'][0]['url'],original['url'])
        self.assertEqual(len({r['url'] for r in result['labels']}),500);self.assertEqual(self.store.listing({})['total'],1)
        with self.service.db() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM ti_qr_tokens WHERE asset_id IS NULL AND status='inactive'").fetchone()[0],499)
        for item in (result['labels'][1],result['labels'][-1]):
            self.assertNotIn('patrimonial_id',item);self.assertEqual(public_data(self.store,item['url'].split('/')[-1])['status_label'],'Por activar')
        self.assertEqual(self.store.detail(ident)['asset']['state'],'Inactivo')
    def test_atomic_invalid_batch_and_bounds(self):
        ident=self.create();body=dict(ids=[ident,'not-an-asset'],total=5,base_url='http://10.0.0.1:8765')
        with self.assertRaises(ValueError):label_batch(self.store,body)
        with self.service.db() as db:self.assertEqual(db.execute('SELECT count(*) FROM ti_qr_tokens').fetchone()[0],0)
        for total in (0,501,True):
            with self.assertRaises(ValueError):label_batch(self.store,dict(body,total=total))
        with self.assertRaises(ValueError):blank_labels(self.store,dict(count=501,base_url=body['base_url']))
    def test_existing_assets_across_50_boundary_and_new_tags(self):
        ids=self.store.create(dict(self.base,units=[{'serial_number':'BATCH-'+str(i)} for i in range(51)]),self.actor)['ids']
        result=label_batch(self.store,dict(ids=ids,total=55,base_url='http://10.0.0.1:8765'))
        self.assertEqual(result['assigned_count'],51);self.assertEqual(result['pending_count'],4);self.assertEqual(len({r['url'] for r in result['labels']}),55)

class LabelBatchAccessTest(unittest.TestCase):
    setUp=fixtures.TIHttpTest.setUp
    tearDown=fixtures.TIHttpTest.tearDown
    request=fixtures.TIHttpTest.request
    def test_auditor_denied_systems_can_generate_unassigned(self):
        for role in ('auditor','sistemas'):
            email=role+'@example.test';save_user(self.service,dict(email=email,name=role,role=role,password='1234'));token=login(self.service,email,'1234')['token']
            status,raw,_=self.request('/api/admin/ti/label-batch',token,dict(total=2,ids=[],base_url='http://10.0.0.1:8765'))
            self.assertEqual(status,403 if role=='auditor' else 200)
            if status==200:self.assertEqual(json.loads(raw)['pending_count'],2)
