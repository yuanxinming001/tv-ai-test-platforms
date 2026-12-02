import sys, tempfile, threading, unittest
from pathlib import Path
from unittest.mock import patch

import console as c
import exploration as e
class ExplorationTests(unittest.TestCase):
 def test_validation(self):
  for data in [{'scope':'specific'}, {'checks':[]}, {'minutes':0}, {'max_steps':501}]:
   with self.assertRaises(ValueError): e.validate(data)
 def execute_run(self, action):
  temp=tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
  run=dict(id='e'*12,device='mock',package='com.test.app',kind='ai',goal='explore',steps=[],status='执行中',exploration=e.validate({'max_steps':1}),coverage={})
  event=threading.Event()
  with patch.object(c.core,'DATA',Path(temp.name)),patch.object(c,'persist'),patch.object(c.core,'adb'),patch.object(c,'shot',return_value=b'png'),patch.object(c,'decide',return_value=action),patch.object(c,'key') as key,patch.object(event,'wait',return_value=False):
   e.execute(run,{},event,c)
  return run,Path(temp.name),key
 def test_budget_and_escaped_standalone_report(self):
  run,folder,key=self.execute_run(dict(action='WAIT',reason='<script>bad</script>',coverage=[dict(feature='帮助',status='已验证',expected='可读',actual='可读',reason='截图')]))
  self.assertEqual(run['status'],'待人工处理')
  body=(folder/run['id']/'report.html').read_text(encoding='utf-8')
  self.assertIn('data:image/png;base64,',body);self.assertNotIn('<script>bad</script>',body)
  self.assertEqual(run['result'],'待确认')
 def test_forbidden_home_is_not_executed(self):
  run,_,key=self.execute_run(dict(action='HOME',reason='leave'))
  key.assert_not_called();self.assertEqual(run['status'],'执行失败')
if __name__ == '__main__': unittest.main()
