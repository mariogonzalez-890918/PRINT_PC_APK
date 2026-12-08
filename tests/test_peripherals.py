import unittest
import json
import test_ti_inventory as fixtures
from peripherals import normalize_peripherals

class PeripheralTest(unittest.TestCase):
    setUp=fixtures.TIInventoryTest.setUp
    def test_preview_approval_ignored_and_repeated_audits(self):
        from peripheral_review import listing,decide
        from ti_delete import delete
        pc=self.service.register_pc('PC revisión',[])
        report={'platform':'Windows','summary':{},'components':[],'peripherals':[{'kind':'Mouse','name':'Mouse','hardware_id':'USB/1'},{'kind':'Teclado','name':'Teclado','hardware_id':'USB/2'}]}
        self.service.save_inventory(pc['id'],report);self.assertEqual(self.store.listing({})['total'],1)
        pending=listing(self.store)['items'];self.assertEqual(len(pending),2)
        def decision(item,action):return decide(self.store,{'items':[{'source':item['source'],'fingerprint':item['fingerprint']}],'decision':action},self.actor)
        decision(pending[0],'approved');decision(pending[1],'ignored');self.assertEqual(self.store.listing({})['total'],2)
        with self.assertRaises(ValueError):decision(pending[0],'approved')
        self.service.save_inventory(pc['id'],report);self.assertEqual(self.store.listing({})['total'],2)
        child=next(a for a in self.store.listing({})['items'] if a['category_code']=='PER')
        delete(self.store,{'ids':[child['id']],'confirm':True},self.actor);self.service.save_inventory(pc['id'],report)
        self.assertEqual(self.store.listing({})['total'],1);self.assertIn('blocked',[r['decision'] for r in listing(self.store)['items']])
    def test_changed_preview_and_failed_batch_are_atomic(self):
        from peripheral_review import listing,decide
        pc=self.service.register_pc('PC revisión',[]);report={'platform':'Windows','summary':{},'components':[],'peripherals':[{'kind':'Mouse','name':'Mouse','hardware_id':'USB/1'}]}
        self.service.save_inventory(pc['id'],report);r=listing(self.store)['items'][0]
        report['peripherals'][0]['name']='Otro nombre';self.service.save_inventory(pc['id'],report)
        with self.assertRaises(ValueError):decide(self.store,{'decision':'approved','items':[r]},self.actor)
        self.assertEqual(listing(self.store)['items'][0]['decision'],'pending');self.assertEqual(self.store.listing({})['total'],1)
    def test_real_edid_serial_virtual_filter_and_pnp_not_serial(self):
        report=normalize_peripherals({'monitors':[{'UserFriendlyName':[68,69,76,76,0],'SerialNumberID':[65,66,49,50,0],'InstanceName':'DISPLAY/1'}],'mice':[{'Name':'HID mouse','PNPDeviceID':'HID/123'}],'attached_printers':[{'Name':'Microsoft Print to PDF'},{'Name':'bixo','PortName':'USB001','DriverName':'BIXOLON'}]})
        self.assertEqual(len(report),3);self.assertEqual(report[0]['serial_number'],'AB12');self.assertEqual(report[1]['serial_number'],'');self.assertEqual(report[2]['kind'],'Impresora')
    def test_auto_copy_is_idempotent_and_preserves_manual_responsible(self):
        pc=self.service.register_pc('PC prueba',[]);report={'platform':'Windows','summary':{'manufacturer':'Dell','model':'PC'},'components':[],'peripherals':[{'kind':'Mouse','name':'Mouse USB','hardware_id':'HID/123','connection':'USB'}]}
        self.service.save_inventory(pc['id'],report);from peripheral_review import listing,decide;pending=listing(self.store)['items'];decide(self.store,{'decision':'approved','items':[{'source':r['source'],'fingerprint':r['fingerprint']} for r in pending if r['decision']=='pending']},self.actor);self.service.save_inventory(pc['id'],report)
        items=self.store.listing({})['items'];self.assertEqual(len(items),2);child=next(a for a in items if a['type_code']=='MOU')
        self.assertFalse(child['serial_number']);self.assertTrue(child['sku'].startswith('TI-PER-MOU-'))
        with self.service.db() as db:db.execute('UPDATE ti_assets SET responsible=? WHERE id=?',('Responsable manual',child['id']))
        self.service.save_inventory(pc['id'],report);self.assertEqual(self.store.detail(child['id'])['asset']['responsible'],'Responsable manual');self.assertEqual(self.store.listing({})['total'],2)

class PeripheralReviewAccessTest(unittest.TestCase):
    setUp=fixtures.TIHttpTest.setUp
    tearDown=fixtures.TIHttpTest.tearDown
    request=fixtures.TIHttpTest.request
    def test_auditor_reads_but_cannot_approve_systems_can_approve(self):
        from access_control import save_user,login
        pc=self.service.register_pc('PC permisos',[])
        self.service.save_inventory(pc['id'],{'platform':'Windows','summary':{},'components':[],'peripherals':[{'kind':'Mouse','name':'Mouse permisos','hardware_id':'HID/roles'}]})
        for role in ('auditor','sistemas'):
            email=role+'@example.test';save_user(self.service,dict(email=email,name=role,role=role,password='1234'));token=login(self.service,email,'1234')['token']
            status,raw,_=self.request('/api/admin/ti/peripheral-preview',token);self.assertEqual(status,200);preview=json.loads(raw)
            status,_,_=self.request('/api/admin/ti/peripheral-approve',token,{'decision':'approved','items':preview['items']});self.assertEqual(status,403 if role=='auditor' else 200)
        self.assertEqual(self.service.ti.listing({})['total'],2)
