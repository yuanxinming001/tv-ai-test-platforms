import unittest,tempfile,zipfile
from pathlib import Path
from apk_local import inspect_apk
class LocalApkTests(unittest.TestCase):
 def test_valid_file_metadata(self):
  with tempfile.TemporaryDirectory() as temp:
   path=Path(temp)/'test.apk'
   with zipfile.ZipFile(path,'w') as z:z.writestr('AndroidManifest.xml',b'test')
   data=inspect_apk(str(path));self.assertEqual(data['name'],'test.apk');self.assertEqual(len(data['sha256']),64)
 def test_reject_non_apk_and_relative_paths(self):
  for value in ['test.apk','C:\\missing.txt']:
   with self.assertRaises(ValueError):inspect_apk(value)
