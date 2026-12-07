import unittest
import test_ti_inventory as fixtures
from peripherals import normalize_peripherals

class PeripheralTest(unittest.TestCase):
    setUp=fixtures.TIInventoryTest.setUp
    def test_real_edid_serial_virtual_filter_and_pnp_not_serial(self):
        report=normalize_peripherals({'monitors':[{'UserFriendlyName':[68,69,76,76,0],'SerialNumberID':[65,66,49,50,0],'InstanceName':'DISPLAY/1'}],'mice':[{'Name':'HID mouse','PNPDeviceID':'HID/123'}],'attached_printers':[{'Name':'Microsoft Print to PDF'},{'Name':'bixo','PortName':'USB001','DriverName':'BIXOLON'}]})
        self.assertEqual(len(report),3);self.assertEqual(report[0]['serial_number'],'AB12');self.assertEqual(report[1]['serial_number'],'');self.assertEqual(report[2]['kind'],'Impresora')
    def test_auto_copy_is_idempotent_and_preserves_manual_responsible(self):
        pc=self.service.register_pc('PC prueba',[]);report={'platform':'Windows','summary':{'manufacturer':'Dell','model':'PC'},'components':[],'peripherals':[{'kind':'Mouse','name':'Mouse USB','hardware_id':'HID/123','connection':'USB'}]}
        self.service.save_inventory(pc['id'],report);self.service.save_inventory(pc['id'],report)
        items=self.store.listing({})['items'];self.assertEqual(len(items),2);child=next(a for a in items if a['type_code']=='MOU')
        self.assertFalse(child['serial_number']);self.assertTrue(child['sku'].startswith('TI-PER-MOU-'))
        with self.service.db() as db:db.execute('UPDATE ti_assets SET responsible=? WHERE id=?',('Responsable manual',child['id']))
        self.service.save_inventory(pc['id'],report);self.assertEqual(self.store.detail(child['id'])['asset']['responsible'],'Responsable manual');self.assertEqual(self.store.listing({})['total'],2)
