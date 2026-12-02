import unittest
from unittest.mock import Mock
from types import SimpleNamespace
from fast_navigation import plan,hierarchy
class FastNavigationTests(unittest.TestCase):
 def test_never_batches_confirmation_or_back(self):
  self.assertEqual(plan({'action':'RIGHT','next_actions':['RIGHT','OK']}),[])
  self.assertEqual(plan({'action':'OK','next_actions':['RIGHT']}),[])
  self.assertEqual(plan({'action':'RIGHT','next_actions':['RIGHT','RIGHT']}),['RIGHT','RIGHT'])
 def test_hierarchy_fallback_and_extraction(self):
  c=SimpleNamespace(core=SimpleNamespace(adb=Mock(return_value='<hierarchy><node text="Settings" focused="true" /></hierarchy>')))
  self.assertEqual(hierarchy(c,'box')[0]['text'],'Settings')
  c.core.adb.side_effect=TimeoutError()
  self.assertEqual(hierarchy(c,'box'),[])
