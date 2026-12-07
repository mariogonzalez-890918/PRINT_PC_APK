from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tests'))
import test_ti_inventory as fixtures
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pc'))
from access_control import save_user,login,principal
from hub import digest
import json

class RolesTest(unittest.TestCase):
    setUp=fixtures.TIHttpTest.setUp
    tearDown=fixtures.TIHttpTest.tearDown
    request=fixtures.TIHttpTest.request
    def staff(self,role,email=None):
        email=email or role+'@example.test';save_user(self.service,dict(email=email,name='Usuario '+role,role=role,password='1234',enabled=True))
        return login(self.service,email,'1234')['token']
    def asset(self):
        store=self.service.ti;c=store.catalogs();typ=c['types'][0]
        brand=store.add_catalog({'catalog':'brands','name':'Fixture'})['id'];model=store.add_catalog({'catalog':'models','brand_id':brand,'name':'Fixture'})['id']
        body=dict(category_id=typ['category_id'],type_id=typ['id'],brand_id=brand,model_id=model,kind='Activo inventariable',connection='USB',state='Operativo',description='Nombre buscable',cost='0')
        ident=store.create(body,'admin@example.test')['ids'][0];return store.detail(ident)['asset'],body
    def test_auditor_can_read_inventory_and_reports_but_no_mutations_or_console(self):
        a,_=self.asset();token=self.staff('auditor')
        for path in ['me','ti/catalogs','ti/assets','ti/selection','ti/asset?id='+a['id'],'ti/reports','ti/audits','ti/export.xlsx','inventory','inventory.xlsx']:
            self.assertEqual(self.request('/api/admin/'+path,token)[0],200,path)
        for path in ['state','backup.zip','users','network-addresses','ti/qr-settings','updates','ti/import-template.xlsx']:
            self.assertEqual(self.request('/api/admin/'+path,token)[0],403,path)
        for path in ['ti/create','ti/edit','ti/catalog','ti/move','ti/maintenance','ti/labels','ti/sync-audits','ti/qr-settings','device/delete','device','code','grants','printer-sharing','inventory/request','users/save','password','quick-assignment','updates/schedule','ti/import-preview','ti/import-commit']:
            self.assertEqual(self.request('/api/admin/'+path,token,{})[0],403,path)
        self.assertFalse(self.service.admin(token))
    def test_systems_edits_stock_without_reason_and_actor_is_its_own_email(self):
        a,body=self.asset();token=self.staff('sistemas')
        body.update(id=a['id'],version=a['version'],patrimonial_id=a['patrimonial_id'],state='En stock por asignarse',description='Nuevo nombre')
        status,data,_=self.request('/api/admin/ti/edit',token,body);self.assertEqual(status,200,data)
        detail=self.service.ti.detail(a['id']);self.assertEqual(detail['asset']['state'],'En stock por asignarse');self.assertEqual(detail['asset']['description'],'Nuevo nombre')
        self.assertEqual(detail['events'][0]['actor'],'sistemas@example.test');self.assertEqual(detail['events'][0]['reason'],'Edición de datos del equipo')
        self.assertEqual(self.request('/api/admin/state',token)[0],200)
        self.assertEqual(self.request('/api/admin/updates',token)[0],200)
        self.assertEqual(self.request('/api/admin/updates/schedule',token,{})[0],403)
        self.assertEqual(self.request('/api/admin/ti/import-template.xlsx',token)[0],200)
    def test_systems_cannot_delete_retire_disable_reset_or_manage_users(self):
        a,body=self.asset();token=self.staff('sistemas');pc=self.service.register_pc('Fixture PC',[])
        for path,b in [('device/delete',{'id':pc['id'],'confirmation':pc['id']}),('device',{'id':pc['id'],'enabled':False}),('ti/move',{'id':a['id'],'version':a['version'],'action':'Baja','reason':'No permitido'}),('logo/reset',{}),('icon/reset',{}),('users/save',{}),('password',{}),('service-url',{}),('ti/qr-settings',{})]:
            self.assertEqual(self.request('/api/admin/'+path,token,b)[0],403,path)
        for path in ['backup.zip','users']:self.assertEqual(self.request('/api/admin/'+path,token)[0],403)
        body.update(id=a['id'],version=a['version'],patrimonial_id=a['patrimonial_id'],state='Baja')
        self.assertEqual(self.request('/api/admin/ti/edit',token,body)[0],400)
        self.assertEqual(self.service.ti.detail(a['id'])['asset']['state'],'Operativo')
        with self.service.db() as db:self.assertEqual(db.execute('SELECT enabled FROM devices WHERE id=?',(pc['id'],)).fetchone()[0],1)
    def test_user_admin_endpoint_create_profiles_and_no_password_hash_leaks(self):
        b=dict(email='new@example.test',name='Nuevo',role='auditor',password='1234',enabled=True)
        status,data,_=self.request('/api/admin/users/save','admin-fixture',b);self.assertEqual(status,200,data)
        status,data,_=self.request('/api/admin/users','admin-fixture');self.assertEqual(status,200);users=json.loads(data)['users'];self.assertEqual(users[0]['role'],'auditor');self.assertNotIn('password',users[0]);self.assertNotIn('salt',users[0])
        self.assertEqual(self.request('/api/admin/users/save','admin-fixture',b)[0],400)
        b.update(email='admin@example.test');self.assertEqual(self.request('/api/admin/users/save','admin-fixture',b)[0],400)
        b.update(email='admin2@example.test',role='administrador');self.assertEqual(self.request('/api/admin/users/save','admin-fixture',b)[0],400)
    def test_role_change_disable_and_password_reset_revoke_existing_sessions(self):
        token=self.staff('sistemas');email='sistemas@example.test'
        save_user(self.service,dict(operation='update',email=email,name='Nuevo nombre',role='auditor',password='',enabled=True))
        self.assertIsNone(principal(self.service,token));new=login(self.service,email,'1234')['token'];self.assertEqual(principal(self.service,new)['role'],'auditor')
        save_user(self.service,dict(operation='update',email=email,name='Nuevo',role='auditor',password='5678',enabled=True));self.assertIsNone(principal(self.service,new))
        with self.assertRaises(PermissionError):login(self.service,email,'1234')
        new=login(self.service,email,'5678')['token'];save_user(self.service,dict(operation='update',email=email,name='Nuevo',role='auditor',enabled=False,password=''));self.assertIsNone(principal(self.service,new))
        with self.assertRaises(PermissionError):login(self.service,email,'5678')
    def test_old_owner_sessions_still_work_and_orphan_staff_mapping_is_not_admin(self):
        self.assertTrue(self.service.admin('admin-fixture'));token=self.staff('auditor')
        with self.service.db() as db:db.execute('DELETE FROM staff_users WHERE email=?',('auditor@example.test',))
        self.assertIsNone(principal(self.service,token));self.assertFalse(self.service.admin(token));self.assertTrue(self.service.admin('admin-fixture'))

if __name__=='__main__':unittest.main()
