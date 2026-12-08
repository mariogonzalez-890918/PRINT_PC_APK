import unittest
import test_ti_inventory as fixtures
from ti_delete import delete,excluded,authorize
from hub import Service

class DetectionTest(unittest.TestCase):
    setUp=fixtures.TIInventoryTest.setUp
    def prepare(self):
        pc=self.service.register_pc('PC autorización',[]);report={'platform':'Windows','summary':{'os':'Windows'},'components':[],'peripherals':[{'kind':'Mouse','name':'Mouse prueba','hardware_id':'HID/authorization'},{'kind':'Teclado','name':'Teclado prueba','hardware_id':'HID/keyboard'}]};self.service.save_inventory(pc['id'],report);from peripheral_review import listing,decide;pending=listing(self.store)['items'];decide(self.store,{'decision':'approved','items':[{'source':r['source'],'fingerprint':r['fingerprint']} for r in pending if r['decision']=='pending']},self.actor)
        child=next(a for a in self.store.listing({})['items'] if a['type_code']=='MOU');return pc,report,child
    def test_only_explicit_authorization_recreates_with_new_identity(self):
        pc,report,child=self.prepare();delete(self.store,dict(ids=[child['id']],confirm=True),self.actor);self.service.save_inventory(pc['id'],report)
        rows=excluded(self.store)['items'];self.assertEqual(len(rows),1);self.assertEqual(rows[0]['sku'],child['sku']);self.assertEqual(rows[0]['pc_name'],'PC autorización')
        with self.assertRaises(ValueError):authorize(self.store,{'device':rows[0]['device']},self.actor)
        result=authorize(self.store,dict(device=rows[0]['device'],confirm=True),self.actor);self.assertTrue(result['asset_id']);self.assertNotEqual(result['asset_id'],child['id']);self.assertNotEqual(self.store.detail(result['asset_id'])['asset']['sku'],child['sku']);self.assertEqual(excluded(self.store)['items'],[])
        self.assertEqual(Service(self.temp.name).ti.listing({})['total'],3)
        with self.service.db() as db:self.assertEqual(db.execute('SELECT actor FROM ti_detection_authorizations').fetchone()[0],self.actor)
    def test_other_exclusions_preserved_and_parent_authorization_required(self):
        pc,report,child=self.prepare();items=self.store.listing({})['items'];delete(self.store,dict(ids=[a['id'] for a in items],confirm=True),self.actor)
        rows=excluded(self.store)['items'];peripheral=next(r for r in rows if r['sku']==child['sku'])
        with self.assertRaises(ValueError):authorize(self.store,dict(device=peripheral['device'],confirm=True),self.actor)
        authorize(self.store,dict(device=pc['id'],confirm=True),self.actor);self.assertEqual(self.store.listing({})['total'],1);self.assertEqual(len(excluded(self.store)['items']),2)
        authorize(self.store,dict(device=peripheral['device'],confirm=True),self.actor);self.assertEqual(self.store.listing({})['total'],2);self.assertEqual(len(excluded(self.store)['items']),1)
    def test_legacy_exclusions_are_named_and_searchable_by_parent(self):
        pc,report,child=self.prepare();delete(self.store,dict(ids=[child['id']],confirm=True),self.actor)
        with self.service.db() as db:
            db.execute('ALTER TABLE ti_excluded_sources DROP COLUMN asset_name');db.execute('ALTER TABLE ti_excluded_sources DROP COLUMN sku')
        upgraded=Service(self.temp.name)
        row=excluded(upgraded.ti,'PC autorización')['items'][0];self.assertEqual(row['asset_name'],'Mouse · Mouse prueba');self.assertEqual(row['sku'],'')

class DetectionAccessTest(unittest.TestCase):
    setUp=fixtures.TIHttpTest.setUp
    tearDown=fixtures.TIHttpTest.tearDown
    request=fixtures.TIHttpTest.request
    def test_staff_cannot_list_or_authorize(self):
        from access_control import save_user,login
        for role in ('sistemas','auditor'):
            email=role+'@example.test';save_user(self.service,dict(email=email,name=role,role=role,password='1234'));token=login(self.service,email,'1234')['token']
            self.assertEqual(self.request('/api/admin/ti/excluded',token)[0],403);self.assertEqual(self.request('/api/admin/ti/authorize-detection',token,dict(device='test',confirm=True))[0],403)
        self.assertEqual(self.request('/api/admin/ti/excluded','admin-fixture')[0],200)
