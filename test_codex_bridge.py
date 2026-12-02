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
