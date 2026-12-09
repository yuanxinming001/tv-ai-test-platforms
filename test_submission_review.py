import tempfile,threading,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,patch
import submission_review as s
class SubmissionReviewTests(unittest.TestCase):
 def test_risk_report_and_mismatched_apk_never_installs(self):
  with tempfile.TemporaryDirectory() as temp:
   run=dict(id='a'*12,review={'repo':temp},apk_path='test.apk',device_test=True,device='mock',status='执行中')
   c=SimpleNamespace(core=SimpleNamespace(DATA=Path(temp),adb=Mock()),persist=Mock())
   apk=Mock();apk.get_package.return_value='com.other';apk.get_androidversion_name.return_value='1'
   with patch.object(s,'inspect_apk',return_value={'name':'test.apk'}),patch.object(s,'summarize',return_value={'base':'a','current':'b','summary':'test'}),patch('androguard.core.apk.APK',return_value=apk),patch.object(s.subprocess,'run',return_value=SimpleNamespace(returncode=0,stdout=b'applicationId = "com.source"')),patch('codex_bridge.decide',return_value={'action':'WAIT','reason':'test','findings':[{'title':'<risk>','risk':'high'}]}):
    s.execute(run,{},threading.Event(),c)
   c.core.adb.assert_not_called();self.assertEqual(run['status'],'执行失败')
   body=(Path(temp)/run['id']/'report.html').read_text(encoding='utf-8')
   self.assertIn('&lt;risk&gt;',body);self.assertIn('未复现',body)
