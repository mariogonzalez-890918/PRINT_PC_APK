import io
import json
import unittest
from openpyxl import load_workbook
import test_ti_inventory as fixtures
from access_control import save_user,login
from ti_qr import labels
from ti_qr_lifecycle import login as qr_login,manage,public_data

class AssetStateTest(unittest.TestCase):
    setUp=fixtures.TIHttpTest.setUp
    tearDown=fixtures.TIHttpTest.tearDown
    request=fixtures.TIHttpTest.request
    def setup_asset(self):
        store=self.service.ti;cat=store.catalogs();typ=cat['types'][0]
        brand=store.add_catalog({'catalog':'brands','name':'Estado Marca'})['id'];model=store.add_catalog({'catalog':'models','name':'Estado Modelo','brand_id':brand})['id']
        return store.create(dict(category_id=typ['category_id'],type_id=typ['id'],brand_id=brand,model_id=model,kind='Activo inventariable',connection='USB',state='Inactivo',description='Equipo oculto al auditor',cost='0'),'admin@example.test')['ids'][0]
    def staff(self,role):
        email=role+'@example.test';save_user(self.service,dict(email=email,name=role,role=role,password='1234'))
        return login(self.service,email,'1234')['token']
    def test_inactive_hidden_in_lists_detail_reports_and_excel_and_admin_activation(self):
        ident=self.setup_asset();auditor=self.staff('auditor');systems=self.staff('sistemas');admin=self.staff('administrador_ti')
        for path in ('assets','assets?state=Inactivo&_hide_inactive=0','selection'):
            status,raw,_=self.request('/api/admin/ti/'+path,auditor);self.assertEqual(status,200);data=json.loads(raw);self.assertEqual(data.get('total',len(data.get('items',[]))),0)
        self.assertEqual(self.request('/api/admin/ti/asset?id='+ident,auditor)[0],403)
        status,raw,_=self.request('/api/admin/ti/export.xlsx',auditor);self.assertEqual(status,200);wb=load_workbook(io.BytesIO(raw));self.assertEqual(wb['Inventario TI'].max_row,1)
        self.assertEqual(self.request('/api/admin/ti/asset-status',systems,dict(id=ident,version=1,state='Activo'))[0],403)
        self.assertEqual(self.request('/api/admin/ti/asset-status',admin,dict(id=ident,version=1,state='Activo'))[0],200)
        self.assertEqual(json.loads(self.request('/api/admin/ti/assets',auditor)[1])['total'],1)
    def test_qr_activation_admin_only_and_release_keeps_asset(self):
        ident=self.setup_asset();store=self.service.ti;token=labels(store,{'ids':[ident],'base_url':'http://10.0.0.1:8765'})['labels'][0]['url'].split('/')[-1]
        self.assertEqual(public_data(store,token)['status'],'inactive');self.assertIsNone(public_data(store,token)['asset'])
        for role in ('auditor','sistemas'):
            self.staff(role)
            with self.assertRaises(PermissionError):qr_login(store,token,dict(email=role+'@example.test',password='1234'))
        admin=self.staff('administrador_ti');scope=qr_login(store,token,dict(email='administrador_ti@example.test',password='1234'))['scope']
        with self.assertRaises(ValueError):manage(store,token,scope,dict(action='activate',revision=1))
        manage(store,token,scope,dict(action='activate',revision=1,reactivate_asset=True));self.assertEqual(store.detail(ident)['asset']['state'],'Activo')
        version=store.detail(ident)['asset']['version'];self.assertEqual(self.request('/api/admin/ti/qr-release',admin,dict(id=ident,version=version))[0],200)
        with self.service.db() as db:self.assertIsNone(db.execute('SELECT asset_id FROM ti_qr_tokens WHERE token=?',(token,)).fetchone()[0])
        self.assertEqual(public_data(store,token)['status'],'suspended');self.assertEqual(store.listing({})['total'],1)
    def test_excel_template_and_roundtrip_include_new_states(self):
        from ti_import import template,process
        ident=self.setup_asset();store=self.service.ti
        wb=load_workbook(io.BytesIO(template(store)));values=[c.value for row in wb['Catalogos'] for c in row];self.assertIn('Activo',values);self.assertIn('Inactivo',values)
        wb=load_workbook(io.BytesIO(store.excel({})));ws=wb['Inventario TI'];cols={c.value:c.column for c in ws[1]};self.assertEqual(ws.cell(2,cols['Estado']).value,'Inactivo');ws.cell(2,cols['Estado'],'Activo');out=io.BytesIO();wb.save(out)
        preview=process(store,out.getvalue(),'admin@example.test');self.assertTrue(preview['valid']);process(store,out.getvalue(),'admin@example.test',True,preview['sha256']);self.assertEqual(store.detail(ident)['asset']['state'],'Activo')
    def test_inactive_audit_hidden_from_both_audit_endpoints_and_legacy_excel(self):
        pc=self.service.register_pc('AUDIT INACTIVO PRIVADO',[]);self.service.save_inventory(pc['id'],{'platform':'Windows','summary':{},'components':[]})
        with self.service.db() as db:ident=db.execute('SELECT asset_id FROM ti_audit_links WHERE device=?',(pc['id'],)).fetchone()[0]
        status,_,_=self.request('/api/admin/ti/asset-status','admin-fixture',dict(id=ident,version=1,state='Inactivo'));self.assertEqual(status,200)
        auditor=self.staff('auditor')
        for path in ('/api/admin/ti/audits','/api/admin/inventory'):
            status,raw,_=self.request(path,auditor);self.assertEqual(status,200);self.assertEqual(json.loads(raw)['devices'],[])
        status,raw,_=self.request('/api/admin/inventory.xlsx',auditor);self.assertEqual(status,200);wb=load_workbook(io.BytesIO(raw))
        self.assertNotIn('AUDIT INACTIVO PRIVADO',[c.value for sheet in wb for row in sheet for c in row])
