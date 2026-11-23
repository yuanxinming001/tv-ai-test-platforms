import unittest, tempfile, threading
from pathlib import Path
from unittest.mock import patch
import console as c
class ConsoleTests(unittest.TestCase):
 def test_actions_are_allowlisted(self):
  with self.assertRaises(ValueError): c.key('box','SHELL')
 def test_agent_done_has_evidence(self):
  with tempfile.TemporaryDirectory() as tmp:
   r=dict(id='a'*12,device='box',package='com.test.app',goal='open',status='执行中',result='待确认',report='',steps=[])
   with patch.object(c.core,'DATA',Path(tmp)), patch.object(c,'RUN_FILE',Path(tmp)/'runs.json'), patch.object(c.core,'adb',return_value='ok'), patch.object(c,'shot',return_value=b'png'), patch.object(c,'decide',return_value={'action':'DONE','reason':'首页已出现','result':'通过'}):
    c.RUNS[r['id']]=r
    c.worker(r,{},threading.Event())
    self.assertEqual(r['status'],'已完成');self.assertEqual(len(r['steps']),1)
    self.assertTrue((Path(tmp)/r['id']/'1.png').exists())
 def test_cancel_prevents_actions(self):
  with tempfile.TemporaryDirectory() as tmp:
   r=dict(id='b'*12,status='执行中',result='待确认',report='',steps=[])
   ev=threading.Event();ev.set()
   with patch.object(c.core,'DATA',Path(tmp)),patch.object(c,'RUN_FILE',Path(tmp)/'runs.json'),patch.object(c.core,'adb') as adb:
    c.RUNS[r['id']]=r;c.worker(r,{},ev);adb.assert_not_called();self.assertEqual(r['status'],'已停止')
if __name__=='__main__':unittest.main()
