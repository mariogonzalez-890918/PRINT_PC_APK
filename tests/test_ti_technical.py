import io
import json
from pathlib import Path
import sys
import unittest
from openpyxl import load_workbook
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tests'))
import test_ti_inventory as fixtures
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pc'))
from hub import Service
from ti_technical import split_legacy

SPECS='''CPU: 12th Gen Intel(R) Core(TM) i9-12900H
Tipo RAM: LPDDR5
Tipo disco: No disponible, SSD
Conexión disco: NVMe, USB, Virtual
Sistema: Microsoft Windows 11 Home Single Language
Versión SO: 10.0.26300
Antivirus: Kaspersky Small Office Security; Microsoft Defender Antivirus; Bitdefender Antivirus
Office: Microsoft 365 Familia
Versión Office: Microsoft 365 Familia: 16.0.20625.20174
RAM GB: 15.73
Almacenamiento GB: 968.54'''
class TechnicalTest(unittest.TestCase):
    setUp=fixtures.TIInventoryTest.setUp
    create=fixtures.TIInventoryTest.create
    asset=fixtures.TIInventoryTest.asset
    def test_split_fields_numeric_excel_and_removed_financial_warranty_columns(self):
        ident=self.create(specifications=SPECS,warranty_notes='Garantía privada',cost='345.67')
        a=self.asset(ident);self.assertEqual(a['cpu'],'12th Gen Intel(R) Core(TM) i9-12900H');self.assertEqual(a['ram_type'],'LPDDR5');self.assertEqual(a['ram_gb'],15.73);self.assertEqual(a['storage_gb'],968.54);self.assertEqual(a['specifications'],'')
        wb=load_workbook(io.BytesIO(self.store.excel({})));headers=[c.value for c in wb['Inventario TI'][1]];values=[c.value for c in wb['Inventario TI'][2]]
        self.assertIn('CPU',headers);self.assertIn('Tipo RAM',headers);self.assertEqual(values[headers.index('RAM GB')],15.73);self.assertEqual(values[headers.index('Versión Office')],'Microsoft 365 Familia: 16.0.20625.20174')
        for sheet in wb:
            for cell in sheet[1]:self.assertFalse(any(word in str(cell.value) for word in ('Proveedor','Costo','Garantía','Condiciones')))
        history=wb['Movimientos'];self.assertNotIn('cost_cents',history.cell(2,7).value);self.assertNotIn('warranty_notes',history.cell(2,7).value)
        self.assertEqual(a['cost_cents'],34567);self.assertEqual(a['warranty_notes'],'Garantía privada')
    def test_migration_old_text_keeps_notes_and_is_idempotent(self):
        ident=self.create(specifications='Observación manual')
        with self.service.db() as db:
            db.execute('UPDATE ti_assets SET specifications=? WHERE id=?',(SPECS+'\nObservación manual',ident));db.execute("DELETE FROM ti_module_migrations WHERE key='technical_v1'")
        again=Service(self.temp.name);a=again.ti.detail(ident)['asset'];self.assertEqual(a['ram_type'],'LPDDR5');self.assertEqual(a['specifications'],'Observación manual');self.assertEqual(a['storage_gb'],968.54)
        version=a['version'];self.assertEqual(Service(self.temp.name).ti.detail(ident)['asset']['version'],version)
    def test_name_search_stock_and_edit_without_reason_preserve_technical_fields(self):
        ident=self.create(description='CAJA-EJIDOS-01',specifications=SPECS,state='En stock por asignarse');a=self.asset(ident)
        self.assertEqual(self.store.listing({'q':'caja-ejidos-01'})['items'][0]['id'],ident)
        b=dict(self.base,id=ident,version=a['version'],patrimonial_id=a['patrimonial_id'],description='Nuevo nombre',state='En stock por asignarse')
        self.store.edit(b,self.actor);a=self.asset(ident);self.assertEqual(a['ram_type'],'LPDDR5');self.assertEqual(self.store.detail(ident)['events'][0]['reason'],'Edición de datos del equipo')
    def test_manual_technical_corrections_survive_audit_updates(self):
        pc=self.service.register_pc('Fixture PC',[]);report={'platform':'Windows','summary':{'cpu':'CPU reportada','ram_types':'DDR4','ram_bytes':8589934592},'components':[]};self.service.save_inventory(pc['id'],report);a=self.store.listing({})['items'][0]
        b=dict(self.base,id=a['id'],version=a['version'],patrimonial_id=a['patrimonial_id'],category_id=a['category_id'],type_id=a['type_id'],brand_id=a['brand_id'],model_id=a['model_id'],cpu='CPU manual',ram_gb='32')
        self.store.edit(b,self.actor);report['summary']['cpu']='CPU nueva';report['summary']['ram_types']='DDR5';self.service.save_inventory(pc['id'],report);a=self.asset(a['id']);self.assertEqual(a['cpu'],'CPU manual');self.assertEqual(a['ram_gb'],32);self.assertEqual(a['ram_type'],'DDR5')

if __name__=='__main__':unittest.main()
