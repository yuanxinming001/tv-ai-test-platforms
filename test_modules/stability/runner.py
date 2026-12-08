"""ADB stability smoke runner: monitoring or seeded randomized remote-key execution."""
import json
import math
import random
import secrets
import re
import subprocess
import time

def validate(data):
    duration = float(data.get('duration', 30))
    interval = float(data.get('interval', 5))
    mode = data.get('mode', 'monitor')
    key_interval = float(data.get('key_interval', 0.3))
    if key_interval not in [0.3, 0.4, 0.5, 0.6, 0.7]:
        raise ValueError('按键间隔应为0.3、0.4、0.5、0.6或0.7秒')
    if not math.isfinite(duration) or not 1 <= duration <= 1440:
        raise ValueError('运行时长应为1至1440分钟')
    if not math.isfinite(interval) or not 0.5 <= interval <= 3600:
        raise ValueError('采样间隔应为0.5至3600秒')
    if mode not in ['monitor', 'random', 'directional', 'custom', 'mobile']:
        raise ValueError('未知稳定性场景')
    steps = []
    if mode == 'custom':
        raw = str(data.get('steps', '')).strip()
        steps = [x for x in re.split(r'[、,，\s→]+', raw) if x]
        if not 1 <= len(steps) <= 100:
            raise ValueError('请填写1至100个操作步骤')
        if any(x not in ['上', '下', '左', '右', '确认', '返回', '菜单'] for x in steps):
            raise ValueError('步骤仅支持：上、下、左、右、确认、返回、菜单')
    seed = int(data.get('seed') or secrets.randbits(32))
    return dict(duration=duration, interval=interval, mode='random' if mode == 'directional' else mode, seed=seed, steps=steps, key_interval=key_interval)

def launch_application(adb, device, package):
    for category in ['android.intent.category.LEANBACK_LAUNCHER', 'android.intent.category.LAUNCHER']:
        output = adb('-s', device, 'shell', 'cmd', 'package', 'resolve-activity', '--brief', '-a', 'android.intent.action.MAIN', '-c', category, package, timeout=10)
        component = next((line.strip() for line in output.splitlines() if re.fullmatch(re.escape(package) + r'/[A-Za-z0-9_.$]+', line.strip())), None)
        if not component:
            continue
        result = adb('-s', device, 'shell', 'am', 'start', '-W', '-n', component, timeout=10)
        if re.search(r'(?im)^\s*(Error|Exception)|SecurityException', result):
            raise RuntimeError('应用启动失败：' + result.strip())
        return '应用已启动'
    try:
        pid = adb('-s', device, 'shell', 'pidof', package, timeout=10).strip()
    except RuntimeError:
        pid = ''
    if pid:
        return '无独立启动入口，继续监控已运行的应用'
    raise RuntimeError('所选应用没有可启动的桌面入口，且当前未运行。请在盒子上进入该业务后使用持续监控，或返回第二步选择可独立启动的应用。')

def execute(device, package, config, cancel, adb, emit, folder):
    """Dependencies injected so tests do not require a physical device."""
    started = time.monotonic()
    deadline = started + config['duration'] * 60
    samples, failures, actions = 0, 0, 0
    seed = config.get('seed', secrets.randbits(32))
    rng = random.Random(seed)
    keys = [('上', 19), ('下', 20), ('左', 21), ('右', 22), ('确认', 23), ('返回', 4), ('菜单', 82)]
    (folder / 'config.json').write_text(json.dumps({**config, 'seed': seed}, ensure_ascii=False), encoding='utf-8')
    log_file = (folder / 'logcat.txt').open('wb')
    collector = None
    try:
        if cancel.is_set():
            return {'result': '待确认', 'report': '任务已停止'}
        baseline = adb('-s', device, 'logcat', '-b', 'all', '-v', 'epoch', '-d', '-t', '1', timeout=10)
        timestamp = re.search(r'(?m)^\s*(\d{10}\.\d+)', baseline)
        if not timestamp:
            raise RuntimeError('无法建立日志起点，无法可靠监测异常')
        import shutil
        collector = subprocess.Popen([shutil.which('adb') or 'adb', '-s', device, 'logcat', '-b', 'all', '-v', 'epoch', '-T', timestamp.group(1)], stdout=log_file, stderr=subprocess.DEVNULL)
        emit('准备设备', '唤醒设备并按 Home，退出屏保后再启动测试应用', 0)
        adb('-s', device, 'shell', 'input', 'keyevent', '224', timeout=10)
        if cancel.is_set():
            return {'result': '待确认', 'report': '任务已停止'}
        adb('-s', device, 'shell', 'input', 'keyevent', '3', timeout=10)
        if cancel.wait(2):
            return {'result': '待确认', 'report': '任务已停止'}
        launch_message = launch_application(adb, device, package)
        emit(launch_message, '开始采集；模式：' + config['mode'], 0)
        while not cancel.is_set() and time.monotonic() < deadline:
            if collector.poll() is not None:
                raise RuntimeError('日志采集已中断，测试证据不完整')
            if config['mode'] in ['random', 'directional', 'custom', 'mobile']:
                window = adb('-s', device, 'shell', 'dumpsys', 'window', 'windows', timeout=10)
                focus = re.search(r'mCurrentFocus=.*?\s([\w.]+)/', window)
                if focus and focus.group(1) != package:
                    emit('恢复测试应用', '当前前台：' + focus.group(1) + '，重新打开目标应用；离开前台本身不算崩溃', min(99, int((time.monotonic()-started)/(config['duration']*60)*100)))
                    launch_application(adb, device, package)
            pid = adb('-s', device, 'shell', 'pidof', package, timeout=10).strip()
            elapsed = time.monotonic() - started
            samples += 1
            if not pid:
                failures += 1
                emit('进程异常', '未检测到应用主进程，停止测试并保留日志', min(99, int(elapsed / (config['duration'] * 60) * 100)))
                break
            memory = adb('-s', device, 'shell', 'dumpsys', 'meminfo', package, timeout=10)
            from .metrics import collect
            performance = collect(adb, device, package, memory)
            with (folder / 'samples.jsonl').open('a', encoding='utf-8') as f:
                f.write(json.dumps({'elapsed_seconds': round(elapsed, 1), 'pid': pid, 'meminfo': memory, **performance}, ensure_ascii=False) + '\n')
            def send_action():
                nonlocal actions
                actions += 1
                if cancel.is_set():
                    return
                if config['mode']=='mobile':
                    remaining=deadline-time.monotonic()
                    throttle=round(config.get('key_interval',0.3)*1000)
                    count=min(10,int(remaining/(throttle/1000+0.1)))
                    if count<1:return
                    command=['monkey','-p',package,'-s',str(rng.randrange(1,2147483647)),'--throttle',str(throttle),'--pct-syskeys','0','--pct-appswitch','0','-v',str(count)]
                    action={'sequence':actions,'elapsed_seconds':round(time.monotonic()-started,2),'command':command,'status':'planned'}
                    def mobile_record():
                        with (folder/'actions.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(action,ensure_ascii=False)+'\n')
                    mobile_record()
                    try:
                        output=adb('-s',device,'shell',*command,timeout=15)
                        with (folder/'monkey.log').open('a',encoding='utf-8') as f:f.write(output+'\n')
                        if re.search(r'Monkey aborted|CRASH:|ANR|No activities found|Error:',output,re.I):raise RuntimeError('Monkey异常终止，详见monkey.log')
                        action['status']='sent'
                    except Exception:
                        action['status']='failed';mobile_record();raise
                    mobile_record();emit('手机Monkey压力测试','第'+str(actions)+'批：'+str(count)+'个事件',min(99,int(elapsed/(config['duration']*60)*100)))
                    return
                if config['mode'] == 'custom':
                    name = config['steps'][(actions - 1) % len(config['steps'])]
                    code = dict(keys)[name]
                else:
                    name, code = rng.choice(keys)
                action = {'sequence': actions, 'elapsed_seconds': round(time.monotonic()-started, 2), 'key': name, 'keycode': code, 'seed': seed, 'status': 'planned'}
                def record():
                    with (folder / 'actions.jsonl').open('a', encoding='utf-8') as f:
                        f.write(json.dumps(action, ensure_ascii=False) + '\n')
                record()
                try:
                    adb('-s', device, 'shell', 'input', 'keyevent', str(code), timeout=10)
                    action['status'] = 'sent'
                except Exception:
                    action['status'] = 'failed'
                    record()
                    raise
                record()
                emit('指定步骤' if config['mode'] == 'custom' else '随机按键', f'第{actions}次：{name}（keycode {code}）', min(99, int(elapsed/(config['duration']*60)*100)))
            emit('运行中', f'已运行 {int(elapsed)} 秒，采样 {samples} 次，进程正常', min(99, int(elapsed / (config['duration'] * 60) * 100)))
            next_sample = min(deadline, time.monotonic() + config['interval'])
            if config['mode'] in ['random', 'directional', 'custom', 'mobile']:
                while not cancel.is_set() and time.monotonic() < next_sample:
                    tick = time.monotonic()
                    send_action()
                    cancel.wait(max(0, min(config.get('key_interval', 0.3) - (time.monotonic() - tick), next_sample - time.monotonic())))
            else:
                cancel.wait(max(0, next_sample - time.monotonic()))
    finally:
        if collector:
            collector.terminate()
            try:
                collector.wait(timeout=3)
            except subprocess.TimeoutExpired:
                collector.kill()
                collector.wait()
        log_file.close()
    logs = (folder / 'logcat.txt').read_text(encoding='utf-8', errors='replace')
    from reporting.crash_evidence import extract
    events=[item['marker'] for item in extract(logs,package)]
    result = '失败' if failures or events else '待确认'
    report = f'采样次数：{samples}\n进程缺失：{failures}\n疑似崩溃/ANR日志：{len(events)}\n日志与内存原始数据已保存。\n' + '\n'.join(events[:20])
    if not failures and not events:
        report += '\n监测范围内未发现上述异常；未验证播放质量、界面响应或内存泄漏，结果待确认。'
    return dict(result=result, report=report)
