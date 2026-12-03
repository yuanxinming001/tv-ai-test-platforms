import tempfile
import threading
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
import unittest
import regression as r
class RegressionTests(unittest.TestCase):
 def test_drafts_require_actual_execution(self):
  run=dict(id='a'*12,kind='ai',normalized_start=True,package='com.test',steps=[dict(step=1,action='OK',reason='首页',image='/evidence/'+ 'a'*12+'/1.png'),dict(step=2,action='DONE',reason='详情页',image='/evidence/'+'a'*12+'/2.png')])
  self.assertEqual(r.drafts(run,None),[])
  run['steps'][0]['executed']=True
  case=r.drafts(run,None)[0]
  self.assertEqual(len(case['path']),1);self.assertEqual(case['image'],run['steps'][1]['image']);self.assertFalse(case['confirmed'])
 def test_mismatch_prevents_confirmation_key_and_embeds_report(self):
  with tempfile.TemporaryDirectory() as temp:
   root=Path(temp);source=root/('a'*12);source.mkdir();(source/'1.png').write_bytes(b'png')
   baseline='/evidence/'+'a'*12+'/1.png'
   case=dict(name='打开详情',expected='详情',image=baseline,path=[dict(action='OK',expected='首页焦点',image=baseline)])
   run=dict(id='b'*12,device='mock',package='com.test',cases=[case],minutes=1,steps=[],status='执行中',result='待确认')
   c=SimpleNamespace(core=SimpleNamespace(DATA=root,adb=Mock()),shot=Mock(return_value=b'png'),key=Mock(),persist=Mock(),decide=Mock(return_value=dict(action='WAIT',reason='<bad>',result='失败')),LOCK=threading.RLock(),ACTIVE=None)
   event=threading.Event()
   with patch.object(event,'wait',return_value=False):r.execute(run,{},event,c)
   c.key.assert_not_called();self.assertEqual(run['result'],'失败')
   body=(root/run['id']/'report.html').read_text(encoding='utf-8')
   self.assertIn('data:image/png;base64,',body);self.assertIn('&lt;bad&gt;',body)
 def test_unsafe_evidence_path_rejected(self):
  with self.assertRaises(ValueError):r.evidence(None,'/evidence/../../secret')

class LearningSummaryTests(unittest.TestCase):
 def test_unique_features_and_unknown_total(self):
  with tempfile.TemporaryDirectory() as temp:
   c=SimpleNamespace(core=SimpleNamespace(DATA=Path(temp)),RUNS={},write_json_atomic=Mock())
   self.assertEqual(r.learning_summary(c),[])
   c.RUNS={'a':dict(id='a'*12,kind='ai',package='com.test',status='已完成',steps=[],coverage={'首页':{'status':'已验证','actual':'正常'},'设置':{'status':'未执行'}}),'b':dict(id='b'*12,kind='ai',package='com.test',status='已完成',steps=[],coverage={'首页':{'status':'已验证'}})}
   app=r.learning_summary(c)[0]
   self.assertEqual(app['discovered'],2);self.assertEqual(app['coverage_percent'],50);self.assertEqual(len(app['records']),2)

class AutomaticBaselineTests(unittest.TestCase):
 def test_only_successful_replay_becomes_available(self):
  import uuid
  source=dict(id='a'*12,device='mock',package='com.test',exploration={'minutes':1})
  cases={str(i):dict(id=str(i),source=source['id']) for i in range(2)}
  c=SimpleNamespace(core=SimpleNamespace(uuid=uuid,DATA=Path('.')),RUNS={},persist=Mock(),write_json_atomic=Mock())
  def execute(run,config,cancel,context):
   self.assertTrue(config['preserve_active'])
   run['case_results']=[{'status':'通过'},{'status':'待确认'}]
  with patch.object(r,'sync',return_value=cases),patch.object(r,'load',return_value=cases),patch.object(r,'execute',side_effect=execute):
   r.auto_validate(source,{},threading.Event(),c)
  self.assertTrue(cases['0']['auto_validated']);self.assertFalse(cases['1']['auto_validated'])
  self.assertEqual(cases['1']['validation_status'],'待复核')
 def test_cancel_does_not_start_replay(self):
  event=threading.Event();event.set()
  with patch.object(r,'sync') as sync:r.auto_validate({}, {},event,None)
  sync.assert_not_called()

class BatchReviewTests(unittest.TestCase):
 def test_review_promotes_only_passed_cases(self):
  store={'a':{},'b':{},'c':{}}
  run={'id':'review','cases':[{'id':'a'},{'id':'b'},{'id':'c'}],'case_results':[{'status':'通过'},{'status':'失败'}]}
  r.apply_review_results(store,run)
  self.assertTrue(store['a']['auto_validated'])
  self.assertFalse(store['b']['auto_validated']);self.assertFalse(store['c']['auto_validated'])
  self.assertEqual(store['c']['validation_result'],'未执行')

class SharedPathTests(unittest.TestCase):
 def test_verified_prefix_reused_but_failure_restarts(self):
  for result,expected_launches in [('通过',1),('失败',2)]:
   with self.subTest(result=result),tempfile.TemporaryDirectory() as temp:
    root=Path(temp);source=root/('a'*12);source.mkdir();(source/'1.png').write_bytes(b'png')
    url='/evidence/'+'a'*12+'/1.png';action=dict(action='WAIT',expected='页面',image=url)
    cases=[dict(name='one',source='source',expected='目标',image=url,path=[action]),dict(name='two',source='source',expected='目标',image=url,path=[action,action])]
    run=dict(id='b'*12,device='mock',package='com.test',cases=cases,minutes=1,steps=[],status='执行中',result='待确认')
    c=SimpleNamespace(core=SimpleNamespace(DATA=root,adb=Mock()),shot=Mock(return_value=b'png'),key=Mock(),persist=Mock(),decide=Mock(return_value=dict(action='WAIT',reason='compared',result=result)),LOCK=threading.RLock(),ACTIVE=None)
    event=threading.Event()
    with patch.object(event,'wait',return_value=False):r.execute(run,{},event,c)
    launches=sum('force-stop' in call.args for call in c.core.adb.call_args_list)
    self.assertEqual(launches,expected_launches)
    self.assertEqual(run['performance']['reused_navigation_steps'],1 if result=='通过' else 0)
    self.assertEqual(c.decide.call_count,1 if result=='通过' else 2)

class BudgetCompletionTests(unittest.TestCase):
 def test_time_budget_completes_without_passing_unexecuted_cases(self):
  with tempfile.TemporaryDirectory() as temp:
   run=dict(id='b'*12,device='mock',package='com.test',cases=[dict(name='case',path=[])],minutes=0,steps=[],status='执行中',result='待确认')
   c=SimpleNamespace(core=SimpleNamespace(DATA=Path(temp),adb=Mock()),persist=Mock(),LOCK=threading.RLock(),ACTIVE=None)
   r.execute(run,{},threading.Event(),c)
   self.assertEqual(run['status'],'已完成');self.assertEqual(run['result'],'待确认')
   self.assertEqual(run['case_results'][0]['status'],'未执行');c.core.adb.assert_not_called()

class FastRegressionTests(unittest.TestCase):
 def test_only_terminal_checkpoint_calls_model(self):
  with tempfile.TemporaryDirectory() as temp:
   root=Path(temp);source=root/('a'*12);source.mkdir();(source/'1.png').write_bytes(b'png');url='/evidence/'+'a'*12+'/1.png'
   case=dict(name='详情',expected='详情',image=url,path=[dict(action='OK',expected='首页',image=url),dict(action='OK',expected='条目',image=url)])
   run=dict(id='b'*12,device='mock',package='com.test',cases=[case],minutes=1,steps=[],status='执行中',result='待确认',fast_mode=True)
   c=SimpleNamespace(core=SimpleNamespace(DATA=root,adb=Mock()),shot=Mock(return_value=b'png'),key=Mock(),persist=Mock(),decide=Mock(return_value=dict(action='WAIT',reason='compared',result='通过')),LOCK=threading.RLock(),ACTIVE=None)
   event=threading.Event()
   with patch.object(event,'wait',return_value=False):r.execute(run,{},event,c)
   self.assertEqual(c.decide.call_count,1);self.assertEqual(c.key.call_count,2);self.assertEqual(run['result'],'通过')
 def test_sensitive_path_is_rejected(self):
  with self.assertRaises(ValueError):r.validate_fast_cases([dict(name='支付',expected='done',path=[])])
