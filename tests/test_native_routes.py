import sys,unittest,threading
from pathlib import Path
from unittest.mock import patch,MagicMock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pc'))
import native_client
class Routes(unittest.TestCase):
 def test_probes_routes_together_and_closes_sockets(self):
  gate=threading.Barrier(3);opened=[]
  def connect(address,timeout):
   self.assertEqual(timeout,.7);gate.wait(timeout=2)
   if address[0]!='10.82.173.50':raise OSError('offline fixture')
   cm=MagicMock();opened.append(cm);return cm
  with patch.object(native_client.socket,'create_connection',side_effect=connect):
   self.assertEqual('10.82.173.50:21118',native_client.reachable(['192.168.0.2','26.18.148.50','10.82.173.50']))
  opened[0].__exit__.assert_called_once()
 def test_all_routes_fail(self):
  with patch.object(native_client.socket,'create_connection',side_effect=OSError('offline fixture')):
   with self.assertRaises(ValueError):native_client.reachable(['26.18.148.50'])
if __name__=='__main__':unittest.main()
