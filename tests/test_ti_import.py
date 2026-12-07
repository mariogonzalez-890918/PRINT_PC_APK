import hashlib
import io
import unittest
from openpyxl import load_workbook
import test_ti_inventory as fixtures
from ti_import import template,process,read_rows,COLUMNS

class ImportTest(unittest.TestCase):
    setUp=fixtures.TIInventoryTest.setUp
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
