"""Local TV application testing console. Python 3.11+, no dependencies."""
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'
DATA.mkdir(exist_ok=True)
DB = DATA / 'platform.db'
MODULES = ['安装与升级', '启动与生命周期', '遥控器与焦点', '音视频播放', '网络异常', '兼容性', '账号与业务', '长时间运行', '界面检查', '日志与问题取证']

def db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

with db() as conn:
    conn.execute('CREATE TABLE IF NOT EXISTS tasks (id TEXT PRIMARY KEY, goal TEXT, device TEXT, package TEXT, module TEXT, status TEXT, report TEXT)')
    conn.execute("UPDATE tasks SET status='待确认', report='服务重启中断了任务，请重新执行。' WHERE status='执行中'")

def adb(*args, timeout=40):
    executable = shutil.which('adb')
    if not executable:
        raise RuntimeError('未找到 adb，请安装 Android Platform Tools 并加入 PATH。')
    result = subprocess.run([executable, *args], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout)
    if result.returncode:
        raise RuntimeError('\n'.join(x for x in [result.stdout.strip(), result.stderr.strip()] if x) or f'ADB 执行失败，退出码 {result.returncode}')
    return result.stdout

def execute(task):
    report = []
    status = '待确认'
    try:
        serial = task['device']
        report.append('设备状态：' + adb('-s', serial, 'get-state').strip())
        report.append('设备型号：' + adb('-s', serial, 'shell', 'getprop', 'ro.product.model').strip())
        report.append('应用安装信息：\n' + adb('-s', serial, 'shell', 'pm', 'path', task['package']))
        if task['module'] == '启动与生命周期':
            report.append('启动结果：\n' + adb('-s', serial, 'shell', 'monkey', '-p', task['package'], '-c', 'android.intent.category.LAUNCHER', '1'))
        report.append('最近日志：\n' + adb('-s', serial, 'logcat', '-d', '-t', '200'))
        report.append('基础采集完成。尚未接入模型判断，以上数据不能直接作为测试通过结论。')
    except Exception as exc:
        status = '执行失败'
        report.append(str(exc))
    with db() as conn:
        conn.execute('UPDATE tasks SET status=?, report=? WHERE id=?', (status, '\n\n'.join(report), task['id']))

class Handler(BaseHTTPRequestHandler):
    def reply(self, body, status=200, content_type='application/json; charset=utf-8'):
        payload = body.encode() if isinstance(body, str) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate')
        self.send_header('Content-Length', str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        if self.path == '/':
            return self.reply((ROOT / 'index.html').read_text(encoding='utf-8'), content_type='text/html; charset=utf-8')
        if self.path == '/api/modules':
            return self.reply(MODULES)
        if self.path == '/api/tasks':
            with db() as conn:
                return self.reply([dict(row) for row in conn.execute('SELECT * FROM tasks ORDER BY rowid DESC')])
        if self.path == '/api/devices':
            try:
                lines = adb('devices', '-l').splitlines()[1:]
                return self.reply({'devices': [line for line in lines if line.strip()], 'error': None})
            except Exception as exc:
                return self.reply({'devices': [], 'error': str(exc)})
        self.reply({'error': 'Not found'}, 404)

    def do_POST(self):
        if self.path != '/api/tasks':
            return self.reply({'error': 'Not found'}, 404)
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if size > 16384:
                raise ValueError('请求过大')
            task = json.loads(self.rfile.read(size))
            import re
            if not all(isinstance(task.get(key), str) and task[key].strip() for key in ['goal', 'device', 'package', 'module']):
                raise ValueError('请填写目标、设备、包名和模块')
            if not re.fullmatch(r'[A-Za-z0-9_.]+', task['package']):
                raise ValueError('应用包名格式错误')
            if task['module'] not in MODULES:
                raise ValueError('未知模块')
            task['id'] = uuid.uuid4().hex[:12]
            supported = task['module'] in ['启动与生命周期', '日志与问题取证']
            status = '执行中' if supported else '待接入'
            report = '' if supported else '模块已规划，尚未接入执行器。本任务没有执行测试。'
            with db() as conn:
                conn.execute('INSERT INTO tasks VALUES (?,?,?,?,?,?,?)', (task['id'], task['goal'], task['device'], task['package'], task['module'], status, report))
            if supported:
                threading.Thread(target=execute, args=(task,), daemon=True).start()
            self.reply({'id': task['id'], 'status': status}, 201)
        except (ValueError, TypeError) as exc:
            self.reply({'error': str(exc)}, 400)


if __name__ == '__main__':
    from console import Handler
    port = int(os.environ.get('PORT', '8765'))
    print(f'Local: http://127.0.0.1:{port} | LAN: http://<your-PC-IP>:{port}', flush=True)
    ThreadingHTTPServer(('0.0.0.0', port), Handler).serve_forever()
