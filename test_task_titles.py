import unittest
from task_titles import initialize,accept
class TaskTitleTests(unittest.TestCase):
 def test_fallback_and_single_ai_title(self):
  run={'kind':'ai','package':'com.test','exploration':{'target':'问题详情'}}
  initialize(run,{'com.test':'帮助与反馈'});self.assertIn('问题详情',run['title'])
  accept(run,{'task_title':'常见问题详情与返回检查'});title=run['title']
  accept(run,{'task_title':'另外一个页面检查'});self.assertEqual(run['title'],title)
 def test_invalid_title_keeps_fallback(self):
  run={'package':'com.test'};initialize(run);title=run['title']
  accept(run,{'task_title':{}});self.assertEqual(run['title'],title)
