import unittest
from device_install import pin_taps
class InstallPinTests(unittest.TestCase):
 def xml(self,package='com.android.packageinstaller'):
  nodes='<node package="'+package+'" text="请输入验证密码"/>'
  for i in range(10):nodes+='<node package="'+package+'" text="'+str(i)+'" enabled="true" bounds="['+str(i*20)+',0]['+str(i*20+20)+',20]"/>'
  return '<hierarchy>'+nodes+'</hierarchy>'
 def test_only_installation_context(self):
  self.assertEqual(len(pin_taps(self.xml(),'com.android.packageinstaller','000000')),6)
  self.assertEqual(pin_taps(self.xml('com.example.app'),'com.example.app','000000'),[])
  self.assertEqual(pin_taps(self.xml('com.android.systemui'),'com.android.systemui','000000'),[])
 def test_unknown_or_incomplete_keypad_is_not_clicked(self):
  self.assertEqual(pin_taps('<hierarchy/>','com.android.packageinstaller','000000'),[])
  self.assertEqual(pin_taps(self.xml(),'com.android.packageinstaller','invalid'),[])
