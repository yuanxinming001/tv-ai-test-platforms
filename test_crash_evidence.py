import unittest
from reporting.crash_evidence import extract
class CrashEvidenceTests(unittest.TestCase):
 def test_startprocess_is_not_crash(self):
  self.assertEqual(extract('ActivityManager: startProcess: name=com.test app=null','com.test'),[])
 def test_java_stack_and_anr(self):
  logs='AndroidRuntime: FATAL EXCEPTION: main\nAndroidRuntime: Process: com.test, PID: 12\nAndroidRuntime: java.lang.Exception: example\nActivityManager: ANR in com.test\nam_crash: [0,12,com.other]'
  events=extract(logs,'com.test');self.assertEqual(len(events),2);self.assertIn('java.lang.Exception',events[0]['context'])
