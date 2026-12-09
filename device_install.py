"""Installation-only PIN assistance; no credentials in records or adb arguments."""
import queue
import re
import threading
import time
import xml.etree.ElementTree as ET
from device_credentials import read_pin

INSTALLERS={'com.android.packageinstaller','com.google.android.packageinstaller','com.hihonor.securityserver','com.hihonor.systemmanager','com.huawei.systemmanager'}

def consent_tap(xml, foreground):
    """Recognize explicit installation consent only; never change protection settings."""
    if foreground not in INSTALLERS:return None
    try:root=ET.fromstring(xml[xml.index('<hierarchy'):xml.rindex('</hierarchy>')+12])
    except (ValueError,ET.ParseError):return None
    nodes=list(root.iter('node'))
    if not any(n.get('package')==foreground for n in nodes):return None
    labels=' '.join(n.get('text','')+' '+n.get('content-desc','') for n in nodes)
    if not re.search(r'安装|未上架|未经.*审核',labels):return None
    if not re.search(r'风险|安全|未上架|未经.*审核|来历不明',labels):return None
    def point(n):
        if n.get('enabled')!='true' or n.get('clickable')!='true':return None
        match=re.fullmatch(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]',n.get('bounds',''))
        if not match:return None
        l,t,r,b=map(int,match.groups())
        return ((l+r)//2,(t+b)//2) if r>l and b>t else None
    # Honor exposes its inline consent span as a non-clickable TextView.
    for n in nodes:
        if n.get('resource-id')=='com.android.packageinstaller:id/risk_desc' and '允许本次安装' in n.get('text',''):
            match=re.fullmatch(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]',n.get('bounds',''))
            if match:
                l,t,r,b=map(int,match.groups())
                if r>l and b>t:return (l+(r-l)*5//6,t+(b-t)//4)
    for n in nodes:
        label=(n.get('text','') or n.get('content-desc','')).strip()
        if n.get('checkable')=='true' and n.get('checked')=='false' and re.search(r'风险|仍要安装|继续安装',label):
            return point(n)
    for n in nodes:
        label=(n.get('text','') or n.get('content-desc','')).strip()
        if label in {'继续','继续安装','仍要安装','坚持安装','允许本次安装','无视风险安装'}:
            p=point(n)
            if p:return p
    return None

def pin_taps(xml,foreground,pin):
    if foreground not in INSTALLERS|{'com.android.systemui'}:return []
    try:root=ET.fromstring(xml[xml.index('<hierarchy'):xml.rindex('</hierarchy>')+12])
    except (ValueError,ET.ParseError):return []
    nodes=list(root.iter('node'))
    if not any(n.get('package') in INSTALLERS for n in nodes):return []
    labels=' '.join((n.get('text','')+' '+n.get('content-desc','')) for n in nodes)
    if not re.search(r'输入.{0,8}密码|验证.{0,8}密码|身份验证|安装验证',labels):return []
    digits={}
    for node in nodes:
        label=node.get('text','').strip() or node.get('content-desc','').strip()
        if label not in '0123456789' or len(label)!=1 or node.get('enabled')=='false':continue
        bounds=re.fullmatch(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]',node.get('bounds',''))
        if bounds:
            left,top,right,bottom=map(int,bounds.groups())
            if right>left and bottom>top:digits[label]=((left+right)//2,(top+bottom)//2)
    if len(digits)!=10:return []
    if not re.fullmatch(r'[0-9]{4,12}',pin or ''):return []
    return [digits[d] for d in pin]

def install_apk(c,device,path,cancel,status):
    # Core adb bounds the install even if a device doesn't expose its secure UI.
    result=queue.Queue()
    def install():
        try:result.put((True,c.core.adb('-s',device,'install','-r',path,timeout=180)))
        except Exception as exc:result.put((False,str(exc)))
    try:pin=read_pin(device)
    except RuntimeError:pin=None
    worker=threading.Thread(target=install,daemon=True);worker.start();attempted=False;attempt_time=0
    consent_seen=set()
    while worker.is_alive():
        if cancel.wait(2):raise InterruptedError('已停止；已提交给手机的安装无法撤回')
        try:
            window=c.core.adb('-s',device,'shell','dumpsys','window',timeout=5)
            match=re.search(r'mCurrentFocus=.*?\s([\w.]+)/',window)
            foreground=match.group(1) if match else ''
            if foreground not in INSTALLERS|{'com.android.systemui'}:continue
            c.core.adb('-s',device,'shell','uiautomator','dump','/sdcard/window_install.xml',timeout=5)
            xml=c.core.adb('-s',device,'shell','cat','/sdcard/window_install.xml',timeout=5)
            tap=consent_tap(xml,foreground)
            if tap and (foreground,tap) not in consent_seen and len(consent_seen)<6:
                consent_seen.add((foreground,tap))
                status('正在确认已授权测试APK的单次安装风险提示')
                if cancel.is_set():raise InterruptedError('用户停止')
                c.core.adb('-s',device,'shell','input','tap',str(tap[0]),str(tap[1]),timeout=5)
                continue
            if not pin:continue
            taps=pin_taps(xml,foreground,pin)
        except Exception:continue
        if not taps:continue
        if attempted:
            if time.monotonic()-attempt_time>10:raise RuntimeError('安装身份验证未通过，已停止自动输入，避免重复密码尝试')
            continue
        status('正在完成已授权设备的安装身份验证')
        attempted=True;attempt_time=time.monotonic()
        try:
            for x,y in taps:
                if cancel.is_set():raise InterruptedError('用户停止')
                c.core.adb('-s',device,'shell','input','tap',str(x),str(y),timeout=5)
                if cancel.wait(.15):raise InterruptedError('用户停止')
        except InterruptedError:raise
        except Exception:raise RuntimeError('安装身份验证输入未完成，已停止自动尝试') from None
    ok,value=result.get()
    if not ok:raise RuntimeError(value)
    return value
