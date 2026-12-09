"""Local Codex screenshot adapter; no credential extraction."""
from contextlib import nullcontext
import re
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

def executable():
    found = shutil.which('codex')
    fallback = Path(os.environ.get('LOCALAPPDATA', '')) / 'Programs/OpenAI/Codex/bin/codex.exe'
    if found:
        return found
    if fallback.is_file():
        return str(fallback)
    raise ValueError('未找到本机 Codex，请安装并使用 ChatGPT 登录')

def decide(config, goal, history, png):
    from exploration import POLICY
    cancel = config.get('cancel')
    timeout = config.get('request_timeout', 60)
    session=config.get('session')
    if session is not None and 'workspace' not in session:
        session['workspace']=tempfile.TemporaryDirectory(prefix='tv-codex-session-')
    context=nullcontext(session['workspace'].name) if session is not None else tempfile.TemporaryDirectory(prefix='tv-codex-')
    with context as directory:
        root = Path(directory)
        image = root/'screen.png'; image.write_bytes(png) if png is not None else None
        output = root/'answer.json'
        resumed=bool(session and session.get('id'))
        prompt = config.get('policy', POLICY) + '\n仅分析附图并返回JSON，不调用工具、不执行命令，不读取其他文件。遥控动作由外部平台执行。\n' + json.dumps({'goal':goal,'history':history},ensure_ascii=False)
        if resumed:
            prompt='继续同一测试任务，只分析新截图；遵守原安全规则与JSON协议，不调用工具。历史新增：'+json.dumps({'goal':goal if config.get('baseline_png') else '继续原目标，优先未覆盖入口','history':history[-4:]},ensure_ascii=False)
        if config.get('task_title_context'):
            from task_titles import PROMPT
            prompt += '\n'+PROMPT+'\n任务摘要：'+json.dumps(config['task_title_context'],ensure_ascii=False)
        (root/'prompt.txt').write_text(prompt,encoding='utf-8')
        command = [executable(), 'exec', '--ignore-user-config', '--ephemeral', '--skip-git-repo-check', '--sandbox', 'read-only', '-c', 'features.apps=false', '-c', 'features.plugins=false', '-C', directory, '--image', str(image), '--output-last-message', str(output), '-']
        if png is None:
            pos=command.index('--image');del command[pos:pos+2]
        if session is not None:
            command.remove('--ephemeral')
            command.insert(2,'--json')
            if resumed:
                insert=command.index('--image')
                command.remove('--json')
                insert=command.index('--image')
                command[insert:insert]=['resume','--json']
                command[-1:-1]=[session['id']]
        if config.get('baseline_png'):
            baseline = root/'baseline.png'; baseline.write_bytes(config['baseline_png'])
            command[-1:-1] = ['--image', str(baseline)]
        env = dict(os.environ)
        env.pop('OPENAI_API_KEY', None)
        # Windows desktop proxy settings are not automatically used by every CLI transport.
        if os.name == 'nt' and not env.get('HTTPS_PROXY'):
            import winreg
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\Windows\CurrentVersion\Internet Settings') as registry:
                    enabled = winreg.QueryValueEx(registry, 'ProxyEnable')[0]
                    server = winreg.QueryValueEx(registry, 'ProxyServer')[0]
                if enabled and server:
                    parts = dict(part.split('=', 1) for part in server.split(';') if '=' in part)
                    proxy = parts.get('https', parts.get('http', server))
                    if '=' not in proxy:
                        proxy = proxy if '://' in proxy else 'http://' + proxy
                        env['HTTPS_PROXY'] = proxy
                        env['HTTP_PROXY'] = proxy
            except OSError:
                pass
        with (root/'prompt.txt').open('rb') as source, (root/'events.log').open('wb') as log:
            process = subprocess.Popen(command, stdin=source, stdout=log, stderr=log, env=env, creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            deadline = time.monotonic()+timeout
            last_update = 0
            try:
                while process.poll() is None:
                    if cancel is not None and cancel.is_set():
                        raise ValueError('用户已停止 Codex 分析')
                    if time.monotonic() >= deadline:
                        raise ValueError('Codex 分析超时，请检查服务器电脑是否能连接 ChatGPT，并检查 Codex 登录与订阅额度')
                    now = time.monotonic()
                    callback = config.get('status_callback')
                    if callback and now-last_update >= 2:
                        callback('等待本机 Codex 分析截图，已等待 ' + str(round(timeout-(deadline-now))) + ' 秒（网络异常时会自动重连）')
                        last_update = now
                    time.sleep(.2)
            finally:
                if process.poll() is None:
                    process.kill(); process.wait()
        if process.returncode or not output.exists():
            raise ValueError('本机 Codex 执行失败，请在服务所在账号下运行 codex login status 检查登录和额度')
        if session is not None:
            for line in (root/'events.log').read_text(encoding='utf-8',errors='replace').splitlines():
                try:
                    event=json.loads(line)
                    if event.get('type')=='thread.started' and re.fullmatch(r'[0-9a-fA-F-]{36}',str(event.get('thread_id',''))): session['id']=event['thread_id']
                except (ValueError,TypeError):pass
        raw = output.read_text(encoding='utf-8').strip()
        if raw.startswith('```'):
            raw='\n'.join(raw.splitlines()[1:-1])
        result = json.loads(raw)
        if not isinstance(result,dict) or result.get('action') not in ['UP','DOWN','LEFT','RIGHT','OK','BACK','WAIT','DONE','BLOCKED'] or not isinstance(result.get('reason'),str):
            raise ValueError('Codex 返回的动作格式无效，已停止')
        return result
