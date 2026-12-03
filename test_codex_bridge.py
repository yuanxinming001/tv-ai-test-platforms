import json
from pathlib import Path
import unittest
from unittest.mock import patch
import codex_bridge as b
class BridgeTests(unittest.TestCase):
 def test_image_and_action_contract(self):
  class Process:
   returncode=0
   def __init__(self, command, **kwargs):
    assert '--image' in command and 'read-only' in command
    Path(command[command.index('--output-last-message')+1]).write_text(json.dumps({'action':'WAIT','reason':'observed'}),encoding='utf-8')
   def poll(self): return 0
  with patch.object(b,'executable',return_value='codex'),patch.object(b.subprocess,'Popen',Process):
   self.assertEqual(b.decide({},'test',[],b'png')['action'],'WAIT')
 def test_rejects_shell_action(self):
  class Process:
   returncode=0
   def __init__(self, command, **kwargs):
    Path(command[command.index('--output-last-message')+1]).write_text(json.dumps({'action':'SHELL','reason':'bad'}),encoding='utf-8')
   def poll(self): return 0
  with patch.object(b,'executable',return_value='codex'),patch.object(b.subprocess,'Popen',Process):
   with self.assertRaises(ValueError): b.decide({},'test',[],b'png')

class SessionTests(unittest.TestCase):
 def test_task_reuses_exact_session(self):
  commands=[];session={}
  class Process:
   returncode=0
   def __init__(self, command, **kwargs):
    commands.append(command)
    kwargs['stdout'].write(b'{"type":"thread.started","thread_id":"11111111-1111-1111-1111-111111111111"}\n')
    kwargs['stdout'].flush()
    Path(command[command.index('--output-last-message')+1]).write_text(json.dumps({'action':'WAIT','reason':'ok'}),encoding='utf-8')
   def poll(self):return 0
  try:
   with patch.object(b,'executable',return_value='codex'),patch.object(b.subprocess,'Popen',Process):
    b.decide({'session':session},'goal',[],b'png');b.decide({'session':session},'goal',[],b'png')
   self.assertNotIn('resume',commands[0]);self.assertIn('resume',commands[1]);self.assertIn(session['id'],commands[1]);self.assertNotIn('--ephemeral',commands[0])
  finally:
   if session.get('workspace'):session['workspace'].cleanup()
