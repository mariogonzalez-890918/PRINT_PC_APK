import json
import unittest
import test_ti_inventory as fixtures
from hub import Service
from ti_qr import labels,blank_labels,public_page
from ti_qr_lifecycle import login,authenticated,manage,public_data
from ti_delete import delete
from access_control import save_user

class LifecycleTest(unittest.TestCase):
    setUp=fixtures.TIInventoryTest.setUp
    create=fixtures.TIInventoryTest.create
    def token(self,ident=None):
        body={'base_url':'http://10.82.1.2:8765'}
        data=labels(self.store,dict(body,ids=[ident])) if ident else blank_labels(self.store,dict(body,count=1))
        return data['labels'][0]['url'].split('/')[-1]
    def scope(self,token,role='administrador'):
        email=self.actor
        if role!='administrador':
            email=role+'@example.test';save_user(self.service,dict(email=email,name=role,role=role,password='1234'))
        return login(self.store,token,dict(email=email,password='1234'))['scope']
    def apply(self,token,scope,action,**body):
        rev=authenticated(self.store,token,scope,'state')['revision']
        return manage(self.store,token,scope,dict(action=action,revision=rev,**body))
    def test_public_fields_and_privacy(self):
        ident=self.create(description='Equipo QR',serial_number='PRIVATE-SERIAL');token=self.token(ident);page=public_page(self.store,token).decode()
        for name in ['SKU','Tipo de equipo','Marca','Modelo','Nombre del equipo','Sucursal','Área','Estado','Usuario responsable']:self.assertIn(name,page)
        for private in ['PRIVATE-SERIAL','cost_cents','admin@example.test']:self.assertNotIn(private,page)
    def test_deleted_qr_stays_suspended_then_reassigns_same_url(self):
        old=self.create(description='Anterior');new=self.create(description='Destino');token=self.token(old)
        delete(self.store,dict(ids=[old],confirm=True),self.actor);data=public_data(self.store,token);self.assertEqual(data['status'],'suspended');self.assertIsNone(data['asset'])
        scope=self.scope(token,'administrador_ti');self.apply(token,scope,'bind',asset_id=new)
        self.assertEqual(public_data(self.store,token)['asset']['description'],'Destino');self.assertEqual(Service(self.temp.name).ti.detail(new)['asset']['id'],new)
    def test_baja_requires_explicit_asset_reactivation_and_role(self):
        ident=self.create();token=self.token(ident);self.store.move(dict(id=ident,version=1,action='Baja',reason='Retiro'),self.actor)
        self.assertEqual(public_data(self.store,token)['status'],'suspended');scope=self.scope(token,'administrador_ti')
        with self.assertRaises(ValueError):self.apply(token,scope,'activate')
        self.apply(token,scope,'activate',reactivate_asset=True);self.assertEqual(self.store.detail(ident)['asset']['state'],'Operativo');self.assertEqual(public_data(self.store,token)['status'],'active')
    def test_pending_blank_creates_new_asset_atomically_with_new_brand_model(self):
        token=self.token();scope=self.scope(token,'administrador_ti');self.assertEqual(public_data(self.store,token)['status'],'inactive')
        body=dict(category_id=self.category,type_id=self.equipment['id'],brand='Nueva QR',model='Modelo QR',description='Equipo nuevo desde QR',branch_id=self.branch,area='Caja',state='En stock por asignarse',serial_number='QR-001')
        result=self.apply(token,scope,'create',asset=body);self.assertEqual(result['asset']['brand'],'Nueva QR');self.assertEqual(result['asset']['area'],'Caja');self.assertEqual(self.store.listing({})['total'],1)
        self.apply(token,scope,'inactive');self.assertIsNone(public_data(self.store,token)['asset']);self.assertEqual(public_data(self.store,token)['status_label'],'Inactivo');self.apply(token,scope,'activate');self.assertEqual(public_data(self.store,token)['asset']['description'],body['description'])
    def test_create_duplicate_and_stale_revision_do_not_leave_orphans(self):
        self.create(serial_number='QR-001');token=self.token();scope=self.scope(token);before=self.store.catalogs()
        body=dict(category_id=self.category,type_id=self.equipment['id'],brand='Rollback brand',model='Rollback model',description='Duplicate',state='Operativo',serial_number='qr 001')
        with self.assertRaises(ValueError):self.apply(token,scope,'create',asset=body)
        self.assertEqual(self.store.catalogs(),before);self.assertEqual(self.store.listing({})['total'],1)
        with self.assertRaises(ValueError):manage(self.store,token,scope,dict(action='create',revision=999,asset=body))
        self.assertEqual(self.store.listing({})['total'],1)
    def test_scope_is_not_console_login_is_bound_to_qr_and_revoked_on_role_change(self):
        first=self.token();other=self.token();scope=self.scope(first,'administrador_ti');self.assertFalse(self.service.admin(scope))
        with self.assertRaises(PermissionError):authenticated(self.store,other,scope,'state')
        save_user(self.service,dict(operation='update',email='administrador_ti@example.test',name='Changed',role='auditor',enabled=True,password=''))
        with self.assertRaises(PermissionError):self.apply(first,scope,'suspend')
    def test_expiry_and_password_change_revoke_scoped_access(self):
        token=self.token();scope=self.scope(token,'administrador_ti')
        with self.service.db() as db:db.execute('UPDATE ti_qr_sessions SET expires=0')
        with self.assertRaises(PermissionError):authenticated(self.store,token,scope,'state')
        scope=login(self.store,token,dict(email='administrador_ti@example.test',password='1234'))['scope']
        save_user(self.service,dict(operation='update',email='administrador_ti@example.test',name='Changed',role='administrador_ti',enabled=True,password='5678'))
        with self.assertRaises(PermissionError):authenticated(self.store,token,scope,'state')
    def test_auditor_and_wrong_password_cannot_register_or_manage_qr(self):
        token='A'*16;before=self.store.listing({})['total'];self.assertIn('Por activar',public_page(self.store,token).decode())
        with self.assertRaises(PermissionError):self.scope(token,'auditor')
        with self.assertRaises(PermissionError):login(self.store,token,dict(email=self.actor,password='wrong'))
        with self.assertRaises(PermissionError):manage(self.store,token,'',dict(action='bind',revision=0,asset_id='x'))
        with self.service.db() as db:self.assertIsNone(db.execute('SELECT token FROM ti_qr_tokens WHERE token=?',(token,)).fetchone())
        self.assertEqual(self.store.listing({})['total'],before)
    def test_legacy_token_migration_preserves_printed_url_and_suspends_baja(self):
        ident=self.create();token='B'*16
        with self.service.db() as db:
            db.execute('DROP TABLE ti_qr_origins');db.execute('DROP TABLE ti_qr_tokens');db.execute('CREATE TABLE ti_qr_tokens(token TEXT PRIMARY KEY,asset_id TEXT NOT NULL UNIQUE REFERENCES ti_assets(id))');db.execute('INSERT INTO ti_qr_tokens VALUES(?,?)',(token,ident));db.execute("UPDATE ti_assets SET state='Baja' WHERE id=?",(ident,))
        migrated=Service(self.temp.name);self.assertEqual(public_data(migrated.ti,token)['status'],'suspended')
        with migrated.db() as db:self.assertEqual(db.execute('SELECT token FROM ti_qr_tokens').fetchone()[0],token)

class LifecycleHttpTest(unittest.TestCase):
    setUp=fixtures.TIHttpTest.setUp
    tearDown=fixtures.TIHttpTest.tearDown
    request=fixtures.TIHttpTest.request
    def test_public_route_credentials_new_and_existing_without_console_session(self):
        token='C'*16;self.assertEqual(self.request('/q/'+token)[0],200)
        path='/api/qr/'+token+'/'
        self.assertEqual(self.request(path+'catalogs')[0],403)
        status,raw,_=self.request(path+'login','',dict(email='admin@example.test',password='1234'));self.assertEqual(status,200);scope=json.loads(raw)['scope']
        self.assertEqual(self.request(path+'catalogs',scope)[0],200);self.assertEqual(self.request('/api/admin/ti/assets',scope)[0],403)
        state=json.loads(self.request(path+'state',scope)[1]);self.assertEqual(state['status'],'inactive')
        self.assertEqual(self.request(path+'manage',scope,{'action':'logout'})[0],200);self.assertEqual(self.request(path+'state',scope)[0],403)
