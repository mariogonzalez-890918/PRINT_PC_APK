import unittest
import test_ti_inventory as fixtures
from quick_assignment import assign

class QuickAssignmentTest(unittest.TestCase):
    setUp=fixtures.TIInventoryTest.setUp
    def test_atomic_additive_multi_device_assignment(self):
        source=self.service.register_pc('Origen',['bixo','Epson']);receiver=self.service.register_pc('Destino',[])
        with self.service.db() as db:
            printers=[r[0] for r in db.execute('SELECT id FROM printers WHERE pc=?',(source['id'],))];db.execute('INSERT INTO grants VALUES(?,?)',(receiver['id'],printers[1]));db.execute('INSERT INTO printer_sharing VALUES(?,0)',(printers[0],))
        body=dict(source=source['id'],printers=[printers[0]],receivers=[receiver['id'],source['id']]);self.assertEqual(assign(self.service,body)['receivers'],2);assign(self.service,body)
        with self.service.db() as db:
            self.assertEqual(db.execute('SELECT count(*) FROM grants').fetchone()[0],3);self.assertEqual(db.execute('SELECT enabled FROM printer_sharing WHERE printer=?',(printers[0],)).fetchone()[0],1)
        with self.assertRaises(ValueError):assign(self.service,dict(body,receivers=[receiver['id'],'bad-device']))
        with self.service.db() as db:self.assertEqual(db.execute('SELECT count(*) FROM grants').fetchone()[0],3)
