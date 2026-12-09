"""Standalone authorized-device APK installer and active-install assistant."""
import argparse, subprocess, time, sys, threading
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from device_install import consent_tap, pin_taps
from device_credentials import read_pin

def adb(device,*args):
 r=subprocess.run(['adb','-s',device,*args],capture_output=True,encoding='utf-8',errors='replace',timeout=20)
 if r.returncode:raise RuntimeError(r.stderr or r.stdout)
 return r.stdout

def assist(device,seconds=180):
 import re
 last=None;last_time=0;pin_done=False
 try:pin=read_pin(device)
 except RuntimeError:pin=None
 end=time.monotonic()+seconds
 while time.monotonic()<end:
  window=adb(device,'shell','dumpsys','window')
  m=re.search(r'mCurrentFocus=.*?\s([\w.]+)/',window)
  foreground=m.group(1) if m else ''
  adb(device,'shell','uiautomator','dump','/sdcard/window_install.xml')
  xml=adb(device,'shell','cat','/sdcard/window_install.xml')
  tap=consent_tap(xml,foreground)
  if tap and (tap!=last or time.monotonic()-last_time>8):
   print('Confirm installation:',foreground,tap,flush=True)
   adb(device,'shell','input','tap',str(tap[0]),str(tap[1]));last=tap;last_time=time.monotonic()
  elif pin and not pin_done:
   taps=pin_taps(xml,foreground,pin)
   if taps:
    pin_done=True
    for x,y in taps:adb(device,'shell','input','tap',str(x),str(y))
  print('Foreground:',foreground,flush=True)
  time.sleep(1)

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--device',required=True);parser.add_argument('--apk');parser.add_argument('--seconds',type=int,default=180);a=parser.parse_args()
 if a.apk:
  process=subprocess.Popen(['adb','-s',a.device,'install','-r',str(Path(a.apk).resolve())],stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
  threading.Thread(target=assist,args=(a.device,a.seconds),daemon=True).start()
  try:out=process.communicate(timeout=a.seconds)[0].decode('utf-8',errors='replace')
  except subprocess.TimeoutExpired:process.kill();raise SystemExit('Installation timed out')
  print(out);sys.exit(0 if process.returncode==0 and 'Success' in out else 1)
 else:assist(a.device,a.seconds)
