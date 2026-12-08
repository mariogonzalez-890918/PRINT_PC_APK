import unittest
import test_ti_inventory as fixtures
from hub import Service
from ti_delete import delete
from ti_qr import labels,public_page

class DeleteTest(unittest.TestCase):
    setUp=fixtures.TIInventoryTest.setUp
    create=fixtures.TIInventoryTest.create
    def test_delete_no_reason_removes_dependencies_and_qr_but_keeps_other_assets(self):
        ident=self.create(serial_number='DELETE-1');other=self.create(serial_number='KEEP-1')
        self.store.maintain(dict(id=ident,version=1,kind='Preventivo',service_date='2026-01-01',description='Limpieza',provider='TI',cost='0'),self.actor)
        token=labels(self.store,{'ids':[ident],'base_url':'http://10.0.0.1:8765'})['labels'][0]['url'].split('/')[-1]
        result=delete(self.store,{'ids':[ident],'confirm':True},self.actor);self.assertEqual(result['deleted'],1);self.assertIn('Suspendido',public_page(self.store,token).decode());self.assertEqual(self.store.listing({})['items'][0]['id'],other)
        with self.service.db() as db:
            for table in ('ti_events','ti_maintenance','ti_audit_links','ti_sku_aliases','ti_qr_tokens'):self.assertEqual(db.execute('SELECT count(*) FROM '+table+' WHERE asset_id=?',(ident,)).fetchone()[0],0)
            self.assertEqual(db.execute('SELECT actor FROM ti_deletions WHERE asset_id=?',(ident,)).fetchone()[0],self.actor)
    def test_confirm_and_atomic_invalid_selection(self):
        ident=self.create()
        with self.assertRaises(ValueError):delete(self.store,{'ids':[ident]},self.actor)
        with self.assertRaises(ValueError):delete(self.store,{'ids':[ident,'00000000-0000-0000-0000-000000000000'],'confirm':True},self.actor)
        self.assertEqual(self.store.listing({})['total'],1)
    def test_deleted_detected_peripheral_does_not_reappear_after_audit_or_restart(self):
        pc=self.service.register_pc('PC',[]);report={'platform':'Windows','summary':{'os':'Windows'},'components':[],'peripherals':[{'kind':'Mouse','name':'Mouse','hardware_id':'HID/test'}]}
        self.service.save_inventory(pc['id'],report);from peripheral_review import listing,decide;pending=listing(self.store)['items'];decide(self.store,{'decision':'approved','items':[{'source':r['source'],'fingerprint':r['fingerprint']} for r in pending if r['decision']=='pending']},self.actor);items=self.store.listing({})['items'];child=next(a for a in items if a['type_code']=='MOU')
        delete(self.store,{'ids':[child['id']],'confirm':True},self.actor);self.service.save_inventory(pc['id'],report);self.assertEqual(self.store.listing({})['total'],1)
        self.assertEqual(Service(self.temp.name).ti.listing({})['total'],1)
        parent=self.store.listing({})['items'][0];delete(self.store,{'ids':[parent['id']],'confirm':True},self.actor);self.service.save_inventory(pc['id'],report);self.assertEqual(Service(self.temp.name).ti.listing({})['total'],0)

class DeleteAccessTest(unittest.TestCase):
    setUp=fixtures.TIHttpTest.setUp
    tearDown=fixtures.TIHttpTest.tearDown
    request=fixtures.TIHttpTest.request
    def test_systems_and_auditor_are_denied(self):
        from access_control import save_user,login
        for role in ('sistemas','auditor'):
            email=role+'@example.test';save_user(self.service,dict(email=email,name=role,role=role,password='1234'));token=login(self.service,email,'1234')['token']
            self.assertEqual(self.request('/api/admin/ti/delete',token,{'ids':[],'confirm':True})[0],403)
        self.assertEqual(self.request('/api/admin/ti/delete','admin-fixture',{'ids':[],'confirm':True})[0],400)
