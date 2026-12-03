import unittest
from senior_tester import BRAIN,findings
from exploration import validate
class SeniorTesterTests(unittest.TestCase):
 def test_role_validation(self):
  self.assertEqual(validate({'persona':'senior_tester'})['persona'],'senior_tester')
  with self.assertRaises(ValueError):validate({'persona':'admin'})
 def test_unsubstantiated_observations_are_not_confirmed_bugs(self):
  self.assertEqual(findings({'findings':[{'title':'bad'}]},1),[])
  data={'title':'焦点丢失','feature':'列表','expected':'焦点可见','actual':'不可见','reproduced':True}
  result=findings({'findings':[data]},3)[0]
  self.assertEqual(result['status'],'疑似问题');self.assertEqual(result['step'],3)
  self.assertIn('不得支付',BRAIN)
