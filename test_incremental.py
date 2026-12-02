import unittest
from unittest.mock import patch
from types import SimpleNamespace
import incremental as m
class IncrementalTests(unittest.TestCase):
 def test_pending_priority_and_version_isolation(self):
  old=dict(id='old',kind='ai',package='com.test',app_version='1',coverage={'首页':{'status':'已验证'},'设置':{'status':'未执行'}})
  run=dict(id='new',package='com.test',app_version='1',exploration={'learning_mode':'continue'})
  c=SimpleNamespace(RUNS={'old':old,'new':run})
  with patch('regression.load',return_value={}):
   result=m.memory(c,run);self.assertEqual(result['features'][0]['feature'],'设置')
   run['app_version']='2';self.assertEqual(m.memory(c,run)['features'],[])
 def test_full_learning_does_not_load_history(self):
  run=dict(exploration={'learning_mode':'full'})
  self.assertEqual(m.memory(None,run)['features'],[])
