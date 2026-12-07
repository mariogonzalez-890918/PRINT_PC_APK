import io
import json
from pathlib import Path
import sys
import time
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tests'))
import test_ti_inventory as fixtures
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pc'))
from hub import Service
from ti_qr import labels,public_page,valid_base

class AuditCopyTest(unittest.TestCase):
    create=fixtures.TIInventoryTest.create
    asset=fixtures.TIInventoryTest.asset
    def setUp(self):
        fixtures.TIInventoryTest.setUp(self);self.pc=self.service.register_pc('PC de prueba',[])
        self.service.assign_branch([self.pc['id']],'EJIDOS','TI','Ana de auditoría')
        self.report={'platform':'Windows','schema_version':2,'summary':{'manufacturer':'Dell','model':'Latitude prueba','serial_number':'AUD-001','cpu':'CPU prueba','ram_bytes':8589934592,'ram_types':'DDR4','office_type':'Office de prueba'},'components':[]}

    def test_new_audit_copies_editable_asset_and_preserves_manual_fields(self):
        self.service.save_inventory(self.pc['id'],self.report)
        assets=self.store.listing({});self.assertEqual(assets['total'],1);a=assets['items'][0]
        self.assertEqual(a['serial_number'],'AUD-001');self.assertEqual(a['responsible'],'Ana de auditoría');self.assertEqual(a['branch'],'EJIDOS');self.assertEqual(a['ram_type'],'DDR4')
        body=dict(self.base,id=a['id'],version=a['version'],category_id=a['category_id'],type_id=a['type_id'],brand_id=a['brand_id'],model_id=a['model_id'],patrimonial_id=a['patrimonial_id'],serial_number=a['serial_number'],reason='Corrección manual',responsible='Responsable corregido',specifications='RAM corregida manualmente')
        self.store.edit(body,self.actor)
        newer=json.loads(json.dumps(self.report));newer['summary']['cpu']='CPU nueva';newer['summary']['model']='Modelo actualizado'
        self.service.save_inventory(self.pc['id'],newer)
        a=self.asset(a['id']);self.assertEqual(a['responsible'],'Responsable corregido');self.assertEqual(a['specifications'],'RAM corregida manualmente');self.assertEqual(a['model'],'Modelo actualizado')
        self.assertEqual(self.store.listing({})['total'],1);self.assertEqual(self.store.detail(a['id'])['sources'][0]['inventory']['summary']['cpu'],'CPU nueva')

    def test_placeholder_serials_do_not_merge_distinct_devices(self):
        report=json.loads(json.dumps(self.report));report['summary']['serial_number']='00000000'
        second=self.service.register_pc('Otra PC sin serie',[])
        self.service.save_inventory(self.pc['id'],report);self.service.save_inventory(second['id'],report)
        self.assertEqual(self.store.listing({})['total'],2)
        self.assertTrue(all(not a['serial_number'] for a in self.store.listing({})['items']))

    def test_copy_failure_preserves_audit_and_can_be_retried(self):
        with self.service.db() as db:
            typ=db.execute("SELECT t.id FROM ti_types t JOIN ti_categories c ON c.id=t.category_id WHERE c.code='COM' AND t.code='ESC'").fetchone()[0]
            db.execute('INSERT OR REPLACE INTO ti_sequences VALUES(?,?)',('sku:'+str(typ),9999))
        self.service.save_inventory(self.pc['id'],self.report)
        self.assertEqual(self.store.listing({})['total'],0);self.assertTrue(self.store.audits()['devices'][0]['copy_error'])
        self.assertEqual(self.service.inventory_list()[0]['inventory']['summary']['serial_number'],'AUD-001')
        with self.service.db() as db:db.execute('UPDATE ti_sequences SET value=0 WHERE key=?',('sku:'+str(typ),))
        from ti_audits import sync
        sync(self.store);self.assertEqual(self.store.listing({})['total'],1);self.assertFalse(self.store.audits()['devices'][0]['copy_error'])

    def test_upgrade_backfills_existing_audits_idempotently(self):
        with self.service.db() as db:db.execute('INSERT INTO inventories VALUES(?,?,?)',(self.pc['id'],time.time(),json.dumps(self.report)))
        again=Service(self.temp.name);self.assertEqual(again.ti.listing({})['total'],1)
        ident=again.ti.listing({})['items'][0]['id']
        self.assertEqual(Service(self.temp.name).ti.listing({})['items'][0]['id'],ident)

    def test_existing_serial_links_without_duplicate_or_overwriting_manual_asset(self):
        ident=self.create(serial_number='AUD001',responsible='Responsable manual')
        self.service.save_inventory(self.pc['id'],self.report)
        self.assertEqual(self.store.listing({})['total'],1);self.assertEqual(self.asset(ident)['responsible'],'Responsable manual')
        self.assertEqual(self.store.audits()['devices'][0]['asset_id'],ident)

    def test_reclassification_keeps_old_sku_search_and_qr_target(self):
        self.service.save_inventory(self.pc['id'],self.report);a=self.store.listing({})['items'][0]
        q=labels(self.store,{'ids':[a['id']],'base_url':'http://192.168.50.10:8765'})['labels'][0]
        laptop=next(t for t in self.catalog['types'] if t['code']=='LAP')
        body=dict(self.base,id=a['id'],version=a['version'],category_id=laptop['category_id'],type_id=laptop['id'],brand_id=a['brand_id'],model_id=a['model_id'],patrimonial_id=a['patrimonial_id'],serial_number=a['serial_number'],reason='Clasificar como laptop')
        self.store.edit(body,self.actor);new=self.asset(a['id']);self.assertNotEqual(new['sku'],a['sku']);self.assertTrue(new['sku'].startswith('TI-COM-LAP-'))
        self.assertEqual(self.store.listing({'q':a['sku']})['items'][0]['id'],a['id'])
        token=q['url'].rsplit('/',1)[1];page=public_page(self.store,token).decode();self.assertIn(new['sku'],page);self.assertIn('Laptop',page)
        self.assertEqual(labels(self.store,{'ids':[a['id']],'base_url':'http://10.82.1.2:8765'})['labels'][0]['url'].rsplit('/',1)[1],token)

    def test_qr_has_quiet_zone_read_only_fields_and_live_updates(self):
        ident=self.create(serial_number='PRIVATE-SERIAL',description='<script>alert(1)</script>',responsible='Responsable visible')
        data=labels(self.store,{'ids':[ident],'base_url':'http://10.82.1.2:8765'})['labels'][0]
        matrix=data['matrix'];self.assertGreater(len(matrix),21)
        for row in matrix[:4]+matrix[-4:]:self.assertFalse(any(row))
        for row in matrix:self.assertFalse(any(row[:4]+row[-4:]))
        page=public_page(self.store,data['url'].rsplit('/',1)[1]).decode()
        self.assertIn('&lt;script&gt;',page);self.assertNotIn('<script>alert',page)
        for private in ('PRIVATE-SERIAL','PAT-','cost_cents','admin@example.test','href="/"','Entrar','Iniciar sesión','Editar datos'):
            self.assertNotIn(private,page)
        self.assertIn('Usuario responsable',page);self.assertIn('Responsable visible',page)
        self.assertIn('Día de actualización',page);self.assertIsNone(public_page(self.store,'invalid-token'))
        for address in ('http://localhost:8765','http://127.0.0.1:8765','http://0.0.0.0:8765','http://169.254.1.1:8765'):
            with self.assertRaises(ValueError):valid_base(address)
        self.assertEqual(valid_base('http://26.18.148.82:8765'),'http://26.18.148.82:8765')

    def test_retired_and_deleted_sources_keep_asset_and_public_qr(self):
        self.service.save_inventory(self.pc['id'],self.report);a=self.store.listing({})['items'][0]
        token=labels(self.store,{'ids':[a['id']],'base_url':'http://10.1.1.1:8765'})['labels'][0]['url'].rsplit('/',1)[1]
        self.store.move({'id':a['id'],'version':a['version'],'action':'Baja','reason':'Retirado'},self.actor)
        newer=json.loads(json.dumps(self.report));newer['summary']['model']='No debe reemplazar la baja';self.service.save_inventory(self.pc['id'],newer)
        self.assertEqual(self.asset(a['id'])['state'],'Baja');self.assertNotEqual(self.asset(a['id'])['model'],'No debe reemplazar la baja')
        with self.service.db() as db:db.execute('UPDATE devices SET enabled=0 WHERE id=?',(self.pc['id'],))
        self.service.delete_device(self.pc['id'],self.pc['id']);self.assertIn('Suspendido',public_page(self.store,token).decode());self.assertEqual(len(self.store.detail(a['id'])['sources']),1)

class QRHttpTest(unittest.TestCase):
    setUp=fixtures.TIHttpTest.setUp
    tearDown=fixtures.TIHttpTest.tearDown
    request=fixtures.TIHttpTest.request
    def test_qr_route_no_login_no_admin_and_unknown_tokens(self):
        s=self.service.ti;brand=s.add_catalog({'catalog':'brands','name':'QR Brand'})['id'];model=s.add_catalog({'catalog':'models','brand_id':brand,'name':'QR Model'})['id'];cat=s.catalogs();typ=cat['types'][0]
        ident=s.create(dict(category_id=typ['category_id'],type_id=typ['id'],brand_id=brand,model_id=model,kind='Activo inventariable',connection='USB',state='Operativo',responsible='Ana pública',description='Descripción pública',branch_id=cat['branches'][0]['id']), 'admin@example.test')['ids'][0]
        body={'ids':[ident],'base_url':'http://10.1.1.1:8765'}
        self.assertEqual(self.request('/api/admin/ti/labels','',body)[0],403)
        status,data,_=self.request('/api/admin/ti/labels','admin-fixture',body);self.assertEqual(status,200)
        token=json.loads(data)['labels'][0]['url'].rsplit('/',1)[1]
        status,content,_=self.request('/q/'+token);self.assertEqual(status,200);self.assertIn('Descripción pública',content.decode());self.assertIn(cat['branches'][0]['name'],content.decode());self.assertIn('Ana pública',content.decode());self.assertNotIn('PAT-',content.decode());self.assertNotIn('loginForm',content.decode())
        self.assertEqual(self.request('/q/does-not-exist')[0],404)
        self.assertEqual(self.request('/api/admin/ti/assets')[0],403)

if __name__=='__main__':unittest.main()
