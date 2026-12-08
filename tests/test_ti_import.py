import hashlib
import io
import unittest
from openpyxl import load_workbook
import test_ti_inventory as fixtures
from ti_import import template,process,read_rows,COLUMNS

class ImportTest(unittest.TestCase):
    setUp=fixtures.TIInventoryTest.setUp
    create=fixtures.TIInventoryTest.create
    asset=fixtures.TIInventoryTest.asset
    def exported(self,changes):
        wb=load_workbook(io.BytesIO(self.store.excel({})));ws=wb['Inventario TI'];columns={c.value:c.column for c in ws[1]}
        for row,values in changes.items():
            for key,value in values.items():ws.cell(row,columns[key],value)
        out=io.BytesIO();wb.save(out);return out.getvalue()
    def test_roundtrip_updates_without_losing_qr_or_private_fields(self):
        from ti_qr import labels
        ident=self.create(description='Original',serial_number='SER-1');old=self.asset(ident)
        qr=labels(self.store,{'ids':[ident],'base_url':'http://10.0.0.1:8765'})['labels'][0]['url']
        data=self.exported({2:{'Nombre del equipo':'Nombre editado','Responsable':'Otra persona','RAM GB':32}})
        preview=process(self.store,data,self.actor);self.assertTrue(preview['valid'],preview);self.assertEqual(preview['updated'],1);self.assertEqual(self.asset(ident)['description'],'Original')
        done=process(self.store,data,self.actor,True,preview['sha256']);self.assertEqual(done['imported'],1)
        new=self.asset(ident)
        for key in ('sku','patrimonial_id','cost_cents','supplier_id','warranty_until','warranty_notes'):self.assertEqual(old[key],new[key])
        self.assertEqual(new['responsible'],'Otra persona');self.assertEqual(new['ram_gb'],32)
        self.assertEqual(labels(self.store,{'ids':[ident],'base_url':'http://10.0.0.1:8765'})['labels'][0]['url'],qr)
        self.assertFalse(process(self.store,data,self.actor)['valid']) # stale version cannot overwrite
    def test_roundtrip_unchanged_and_atomic_duplicate_or_baja_rejection(self):
        a=self.create(serial_number='ONE');b=self.create(serial_number='TWO')
        self.assertEqual(process(self.store,self.exported({}),self.actor)['unchanged'],2)
        for changes in ({2:{'Nombre del equipo':'Changed'},3:{'Número de serie':'ONE'}},{2:{'Estado':'Baja'}},{2:{'SKU':'TI-FAKE-0001'}}):
            data=self.exported(changes);result=process(self.store,data,self.actor,True,hashlib.sha256(data).hexdigest());self.assertFalse(result['valid']);self.assertEqual(self.asset(a)['version'],1);self.assertEqual(self.asset(b)['serial_number'],'TWO')
    def workbook(self,rows):
        wb=load_workbook(io.BytesIO(template(self.store)));ws=wb['Importar']
        for index,values in enumerate(rows,2):
            data=dict(category=self.catalog['categories'][0]['name'],equipment_type=self.equipment['name'],brand='Nueva marca',model='Nuevo modelo',description='Equipo importado',branch='Sucursal nueva',ram_gb=15.73);data.update(values)
            for col,(key,_) in enumerate(COLUMNS,1):ws.cell(index,col,data.get(key,''))
        out=io.BytesIO();wb.save(out);return out.getvalue()
    def test_template_preview_rollback_and_atomic_commit(self):
        data=self.workbook([{'serial_number':'0000123','state':'En stock por asignarse'}]);before=self.store.catalogs()
        preview=process(self.store,data,self.actor);self.assertTrue(preview['valid']);self.assertEqual(self.store.listing({})['total'],0);self.assertEqual(self.store.catalogs(),before)
        with self.assertRaises(ValueError):process(self.store,data,self.actor,True,'wrong')
        result=process(self.store,data,self.actor,True,preview['sha256']);self.assertEqual(result['imported'],1)
        asset=self.store.listing({})['items'][0];self.assertEqual(asset['serial_number'],'0000123');self.assertEqual(asset['ram_gb'],15.73)
        self.assertFalse(process(self.store,data,self.actor)['valid'])
    def test_duplicate_batch_never_creates_catalogs_or_assets(self):
        data=self.workbook([{'serial_number':'A-1'},{'serial_number':'a 1'}]);before=self.store.catalogs()
        result=process(self.store,data,self.actor,True,hashlib.sha256(data).hexdigest());self.assertFalse(result['valid']);self.assertEqual(self.store.catalogs(),before);self.assertEqual(self.store.listing({})['total'],0)
    def test_formulas_numeric_serial_and_invalid_files_rejected(self):
        for row in [{'description':'=1+1'},{'serial_number':123}]:
            with self.assertRaises(ValueError):read_rows(self.workbook([row]))
        with self.assertRaises(ValueError):read_rows(b'not a workbook')
