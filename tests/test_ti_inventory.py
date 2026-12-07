from contextlib import closing
import concurrent.futures
import io
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from openpyxl import load_workbook
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pc'))
from hub import Service,Server,digest
from backup_config import server_backup,read_backup

class TIInventoryTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.service=Service(self.temp.name);self.store=self.service.ti
        self.actor='admin@example.test';self.service.create_owner(self.actor,'1234')
        self.store.add_catalog({'catalog':'brands','name':'Marca de prueba'})
        self.catalog=self.store.catalogs();self.brand=self.catalog['brands'][0]['id']
        self.model=self.store.add_catalog({'catalog':'models','brand_id':self.brand,'name':'Modelo 1','specifications':'DDR4 / SSD'})['id']
        self.category=self.catalog['categories'][0]['id']
        self.equipment=next(t for t in self.catalog['types'] if t['category_id']==self.category)
        self.branch=self.catalog['branches'][0]['id'];self.other_branch=self.catalog['branches'][1]['id']
        self.base=dict(category_id=self.category,type_id=self.equipment['id'],brand_id=self.brand,model_id=self.model,
            kind='Activo inventariable',connection='USB',state='Operativo',cost='10.25',branch_id=self.branch,
            specifications='Prueba',area='TI',location='Piso 1',responsible='Responsable inicial',
            purchase_date='2025-01-01',warranty_until='2027-01-01')

    def create(self,**changes):return self.store.create(dict(self.base,**changes),self.actor)['ids'][0]
    def asset(self,ident):return self.store.detail(ident)['asset']

    def test_taxonomy_and_idempotent_additive_migration(self):
        self.assertEqual(len(self.catalog['categories']),12);self.assertEqual(len(self.catalog['types']),122)
        for item in self.catalog['categories']+self.catalog['types']:self.assertRegex(item['code'],r'^[A-Z]{3}$')
        pc=self.service.register_pc('PC fixture',['Epson']);ident=self.create(serial_number='ABC')
        again=Service(self.temp.name)
        self.assertEqual(again.ti.detail(ident)['asset']['serial_number'],'ABC')
        self.assertEqual(len(again.ti.catalogs()['types']),122)
        with again.db() as db:self.assertEqual(db.execute('SELECT name FROM devices WHERE id=?',(pc['id'],)).fetchone()[0],'PC fixture')

    def test_bulk_units_unique_skus_tags_and_serial_normalization(self):
        result=self.store.create(dict(self.base,units=[{'serial_number':'AA-1'},{'serial_number':'AA-2'}]),self.actor)
        a,b=map(self.asset,result['ids']);self.assertNotEqual(a['sku'],b['sku']);self.assertNotEqual(a['patrimonial_id'],b['patrimonial_id'])
        self.assertTrue(a['sku'].endswith('-0001'));self.assertTrue(b['sku'].endswith('-0002'))
        with self.assertRaises(ValueError):self.create(serial_number=' aa 1 ')
        with self.assertRaises(ValueError):self.create(patrimonial_id=a['patrimonial_id'].lower())
        self.assertEqual(self.store.listing({})['total'],2)

    def test_atomic_batch_failure_does_not_consume_sequence(self):
        with self.assertRaises(ValueError):self.store.create(dict(self.base,units=[{'serial_number':'SAME'},{'serial_number':'same'}]),self.actor)
        self.assertEqual(self.store.listing({})['total'],0)
        self.assertTrue(self.asset(self.create())['sku'].endswith('-0001'))

    def test_concurrent_registration_has_no_duplicate_or_lost_sequence(self):
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:ids=list(pool.map(lambda i:self.create(serial_number='SER-'+str(i)),range(12)))
        skus={self.asset(i)['sku'] for i in ids};self.assertEqual(len(skus),12)
        self.assertEqual(sorted(int(s.rsplit('-',1)[1]) for s in skus),list(range(1,13)))

    def test_catalog_relations_custom_codes_and_duplicate_names(self):
        category=self.store.add_catalog({'catalog':'categories','name':'Nueva categoría','code':'NUE'})['id']
        sub=self.store.add_catalog({'catalog':'types','name':'Nuevo tipo','code':'NTP','category_id':category})['id']
        ident=self.create(category_id=category,type_id=sub);self.assertEqual(self.asset(ident)['sku'],'TI-NUE-NTP-0001')
        for value in [{'catalog':'categories','name':'Otra','code':'NUE'},{'catalog':'categories','name':' nueva categoría ','code':'OTR'},{'catalog':'types','name':'Inválido','code':'AB','category_id':category}]:
            with self.assertRaises(ValueError):self.store.add_catalog(value)
        brand2=self.store.add_catalog({'catalog':'brands','name':'Otra marca'})['id']
        with self.assertRaises(ValueError):self.create(brand_id=brand2)
        with self.assertRaises(ValueError):self.create(type_id=sub)
        with self.assertRaises(ValueError):self.store.add_catalog({'catalog':'models','name':'Fantasma','brand_id':999999})

    def test_edit_preserves_sku_and_checks_version(self):
        ident=self.create();old=self.asset(ident);body=dict(self.base,id=ident,version=old['version'],patrimonial_id=old['patrimonial_id'],reason='Corrección',responsible='Ana')
        self.store.edit(body,self.actor);current=self.asset(ident)
        self.assertEqual(current['sku'],old['sku']);self.assertEqual(current['responsible'],'Ana')
        with self.assertRaises(ValueError):self.store.edit(body,self.actor)
        changed=self.store.detail(ident)['events'][0];self.assertEqual(changed['before']['responsible'],'Responsable inicial');self.assertEqual(changed['after']['responsible'],'Ana')

    def test_assignment_transfer_retirement_and_immutable_history(self):
        ident=self.create();a=self.asset(ident)
        self.store.move(dict(id=ident,version=a['version'],action='Asignación',branch_id=self.branch,area='Ventas',location='Oficina',responsible='Ana',reason='Entrega'),self.actor)
        a=self.asset(ident)
        self.store.move(dict(id=ident,version=a['version'],action='Transferencia',branch_id=self.other_branch,area='Almacén',responsible='Luis',reason='Cambio de sucursal'),self.actor)
        a=self.asset(ident);self.assertEqual(a['branch_id'],self.other_branch)
        self.store.move(dict(id=ident,version=a['version'],action='Baja',reason='Daño irreparable'),self.actor)
        a=self.asset(ident);self.assertEqual(a['state'],'Baja');self.assertTrue(a['retired_at'])
        with self.assertRaises(ValueError):self.store.move(dict(id=ident,version=a['version'],action='Asignación',reason='Reabrir',branch_id=self.branch,responsible='Ana'),self.actor)
        self.assertEqual([e['action'] for e in self.store.detail(ident)['events']],['Baja','Transferencia','Asignación','Alta'])

    def test_maintenance_history_dates_cost_and_next_review(self):
        ident=self.create();a=self.asset(ident)
        self.store.maintain(dict(id=ident,version=a['version'],kind='Preventivo',service_date='2025-06-01',description='Limpieza',provider='Técnico',cost='25.80',next_review='2027-06-01'),self.actor)
        detail=self.store.detail(ident);self.assertEqual(detail['maintenance'][0]['cost_cents'],2580);self.assertEqual(detail['asset']['next_review'],'2027-06-01')
        with self.assertRaises(ValueError):self.store.maintain(dict(id=ident,version=detail['asset']['version'],kind='Correctivo',service_date='2025-06-01',description='Ajuste',provider='Técnico',cost='1',next_review='2024-01-01'),self.actor)
        self.assertEqual(len(self.store.detail(ident)['maintenance']),1)

    def test_validation_rejects_invalid_cost_dates_states_and_placeholders(self):
        for changes in [dict(cost='NaN'),dict(cost='-1'),dict(cost='1.001'),dict(purchase_date='2025-02-30'),dict(warranty_until='2020-01-01'),dict(state='Baja'),dict(state='Desconocido'),dict(serial_number='N/A'),dict(responsible=None),dict(kind='Consumibles')]:
            with self.subTest(changes=changes),self.assertRaises(ValueError):self.create(**changes)
        self.assertEqual(self.store.listing({})['total'],0)

    def test_filters_reports_and_excel_escape_formula_cells(self):
        ident=self.create(serial_number='XYZ',description='=HYPERLINK("https://example.test")',responsible='Ana')
        self.create(branch_id=self.other_branch,state='En reparación',cost='20',responsible='Luis')
        f={'branch_id':str(self.branch),'responsible':'Ana','category_id':str(self.category),'brand_id':str(self.brand),'state':'Operativo'}
        self.assertEqual(self.store.listing(f)['total'],1);self.assertEqual(self.store.reports(f)['cost_cents'],1025)
        self.assertEqual(self.store.listing({'q':'XYZ'})['total'],1);self.assertEqual(self.store.listing({'q':"%' OR 1=1 --"})['total'],0)
        wb=load_workbook(io.BytesIO(self.store.excel(f)));self.assertEqual(wb.sheetnames,['Inventario TI','Mantenimientos','Movimientos','Reportes'])
        ws=wb['Inventario TI'];self.assertEqual(ws.max_row,2);headers=[c.value for c in ws[1]];cell=ws.cell(2,headers.index('Nombre del equipo')+1);self.assertEqual(cell.data_type,'s');self.assertTrue(cell.value.startswith('='))
        self.assertEqual(wb['Movimientos'].max_row,2)

    def test_selection_includes_all_filtered_pages_and_empty_matches(self):
        ids=self.store.create(dict(self.base,units=[{'serial_number':'FILTER-'+str(i)} for i in range(53)]),self.actor)['ids']
        other=self.create(serial_number='OTHER',branch_id=self.other_branch)
        selection=self.store.selection({'q':'FILTER-','branch_id':str(self.branch)})
        self.assertEqual(selection['total'],53);self.assertEqual({i['id'] for i in selection['items']},set(ids))
        self.assertEqual(len(self.store.listing({'q':'FILTER-'})['items']),50)
        self.assertEqual(self.store.selection({})['total'],54)
        self.assertEqual(self.store.selection({'q':'NO-MATCH'})['items'],[])
        self.assertNotIn(other,{i['id'] for i in selection['items']})

    def test_backup_contains_assets_and_history(self):
        ident=self.create();data=read_backup(server_backup(Path(self.temp.name)))
        snapshot=Path(self.temp.name)/'snapshot.sqlite3';snapshot.write_bytes(data)
        with closing(sqlite3.connect(snapshot)) as db:
            self.assertEqual(db.execute('SELECT id FROM ti_assets').fetchone()[0],ident);self.assertEqual(db.execute('SELECT count(*) FROM ti_events').fetchone()[0],1)

class TIHttpTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.service=Service(self.tmp.name);self.service.create_owner('admin@example.test','1234')
        with self.service.db() as db:db.execute('INSERT INTO sessions VALUES(?,?)',(digest('admin-fixture'),time.time()+120))
        self.server=Server(('127.0.0.1',0),self.service);self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.root='http://127.0.0.1:'+str(self.server.server_port)
    def tearDown(self):self.server.shutdown();self.server.server_close();self.thread.join(3);self.tmp.cleanup()
    def request(self,path,token='',body=None):
        req=urllib.request.Request(self.root+path,data=json.dumps(body).encode() if body is not None else None,headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'})
        try:
            with urllib.request.urlopen(req,timeout=10) as r:return r.status,r.read(),r.headers
        except urllib.error.HTTPError as e:return e.code,e.read(),e.headers
    def test_all_inventory_endpoints_require_admin_and_static_assets_work(self):
        pc=self.service.register_pc('Fixture PC',[])
        for token in ['',pc['token']]:
            for endpoint in ['catalogs','assets','asset?id=unknown','reports','export.xlsx','audits','qr-settings','selection']:
                self.assertEqual(self.request('/api/admin/ti/'+endpoint,token)[0],403)
            for endpoint in ['catalog','create','edit','move','maintenance','labels','qr-settings','sync-audits']:self.assertEqual(self.request('/api/admin/ti/'+endpoint,token,{})[0],403)
        for path in ['/ti','/ti.css','/ti.js']:
            status,body,headers=self.request(path);self.assertEqual(status,200);self.assertIn("script-src 'self'",headers['Content-Security-Policy']);self.assertTrue(body)
        for endpoint in ['catalogs','assets','reports','export.xlsx']:self.assertEqual(self.request('/api/admin/ti/'+endpoint,'admin-fixture')[0],200)
        self.assertEqual(self.request('/api/admin/ti/catalog','admin-fixture',{'catalog':'brands','name':'Marca HTTP'})[0],200)
        self.assertEqual(self.request('/api/admin/ti/assets?page=-1','admin-fixture')[0],400)
        self.assertEqual(self.request('/api/admin/ti/assets?state=Operativo&state=Baja','admin-fixture')[0],400)

if __name__=='__main__':unittest.main()
