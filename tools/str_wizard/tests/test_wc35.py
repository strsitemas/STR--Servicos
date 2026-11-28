from pathlib import Path
import sys,unittest
# unittest discovery inicia outro processo; não herda o sys.path do run.py.
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from str_wizard.wc35_hml import CadastroHML
from str_wizard.core import Blocked
class CadastroTest(unittest.TestCase):
 def test_fixture_identity(self):
  b=CadastroHML.__new__(CadastroHML);f=b.new_fixture();b.validate_fixture(f)
  f['accounts'][1]['email']='real@example.com'
  with self.assertRaises(Blocked):b.validate_fixture(f)
 def test_distinct_identifiers(self):
  b=CadastroHML.__new__(CadastroHML);f=b.new_fixture();f['accounts'][1]['profile']=f['accounts'][0]['id']
  with self.assertRaises(Blocked):b.validate_fixture(f)
 def test_foreign_role(self):
  b=CadastroHML.__new__(CadastroHML);f=b.new_fixture();f['accounts'][2]['role']='CLIENTE'
  with self.assertRaises(Blocked):b.validate_fixture(f)
if __name__=='__main__':unittest.main()
