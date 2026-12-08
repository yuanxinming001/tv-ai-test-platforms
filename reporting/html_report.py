"""Standalone escaped HTML stability report with categorized evidence."""
import html
import json
import re
from datetime import datetime

def generate(run, folder):
    esc = lambda v: html.escape(str(v))
    groups = {name: [] for name in ['ANR', '闪退', '超时', '其他异常']}
    log = folder / 'logcat.txt'
    package = re.compile(r'(?<![\w.])' + re.escape(run['package']) + r'(?![\w.])')
    if log.exists():
        with log.open(encoding='utf-8', errors='replace') as stream:
            for line in stream:
                if not package.search(line):
                    continue
                category = 'ANR' if re.search(r'am_anr|ANR in',line) else '闪退' if re.search(r'am_crash|Process:.*PID:',line) else '超时' if re.search(r'timeout|timed out',line,re.I) else None
                if category:
                    groups[category].append(line.strip())
    from reporting.crash_evidence import extract
    events=extract(log.read_text(encoding='utf-8',errors='replace') if log.exists() else '',run['package'])
    groups['ANR']=[x['marker'] for x in events if x['category']=='ANR']
    groups['闪退']=[x['marker'] for x in events if x['category']!='ANR']
    error = run.get('error')
    if error:
        category = '超时' if 'TimeoutExpired' in error.get('raw','') or '超时' in error.get('reason','') or '未返回' in error.get('reason','') else '其他异常'
        groups[category].append(error.get('summary',error.get('raw','')))
    config_file = folder / 'config.json'
    config = json.loads(config_file.read_text(encoding='utf-8')) if config_file.exists() else run.get('config',{})
    samples=[]
    file = folder / 'samples.jsonl'
    if file.exists():
        for line in file.read_text(encoding='utf-8').splitlines():
            try:
                item=json.loads(line); match=re.search(r'TOTAL PSS:\s*(\d+)|^\s*TOTAL\s+(\d+)',item.get('meminfo',''),re.M)
                samples.append((item.get('elapsed_seconds',0),int(next(x for x in match.groups() if x)) / 1024 if match else None))
            except (ValueError,TypeError):
                pass
    sections=''
    for name, items in groups.items():
        sections += ('<section class="error-section"><h2>' if items else '<section><h2>')+esc(name)+' <small>'+str(len(items))+' 条证据</small></h2>' + ('<pre>'+esc('\n'.join(items[:200]))+'</pre>' if items else '<p>未检出关联证据，不代表该类异常一定未发生。</p>')+'</section>'
    table=''.join('<tr><td>'+esc(t)+' 秒</td><td>'+('%.1f MB'%v if v is not None else '未读取到')+'</td></tr>' for t,v in samples)
    body='<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>稳定性测试报告</title><style>body{font:15px system-ui;background:#f3f6fa;color:#20324d;max-width:1100px;margin:32px auto;padding:20px}section,header{background:white;border-radius:14px;padding:24px;margin-bottom:18px}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f6f8fc;padding:16px}small,p{color:#718098}table{border-collapse:collapse;width:100%}td,th{text-align:left;border-bottom:1px solid #e6ebf3;padding:9px}.cards{display:flex;gap:16px;flex-wrap:wrap}.cards div{padding:16px;background:#edf3fc;border-radius:10px}</style>'
    body += '<style>.error-section h2,.error-section h2 small,.error-section pre,.cards .error-card,.error-conclusion{color:#c6283b!important}.error-section{border-left:4px solid #c6283b}.cards .error-card{background:#fff0f2}.error-conclusion{font-weight:600}</style>'
    body += '<header><small>TV APPLICATION TEST REPORT</small><h1>稳定性测试报告</h1><h2>'+esc(run['status'])+(' · '+esc(run['result']) if run.get('result') and run['result'] != '待确认' else '')+'</h2><p>任务 '+esc(run['id'])+' · '+esc(datetime.now().isoformat(timespec='seconds'))+'</p><p>设备：'+esc(run['device'])+'<br>应用：'+esc(run['package'])+'</p></header>'
    body+='<section><h2>崩溃 / ANR 专项日志</h2><p>以下为关联异常标记及前后文，多个标记可能对应同一故障；不等于独立故障次数。</p>'
    if not events:body+='<p>未检出明确关联标记。普通 startProcess 日志不算崩溃或 ANR。</p>'
    for event in events[:100]:
        body+='<article><h3>'+esc(event['category'])+' · 日志第 '+str(event['line'])+' 行</h3><pre>'+esc(event['marker'])+'</pre><details><summary>查看堆栈与前后文</summary><pre>'+esc(event['context'])+'</pre></details></article>'
    body+='</section>'
    from .performance import render
    body += render(folder, run)
    body += '<section><h2>测试配置与结论</h2><pre>'+esc(json.dumps(config,ensure_ascii=False,indent=2))+'</pre>'+('<pre class="error-conclusion">' if run.get('error') or run.get('result') == '失败' or run.get('status') == '执行失败' else '<pre>')+esc(run.get('report',''))+'</pre><p>以下按关联日志行分类计数，不等于独立故障次数。超时日志不直接等于ANR；无证据不能等同于全面通过。</p></section><div class="cards">'+''.join(('<div class="error-card">' if v else '<div>')+esc(k)+'<h2>'+str(len(v))+'</h2>条证据</div>' for k,v in groups.items())+'</div>'+sections
    body += '<section><h2>内存采样</h2><p>采样 '+str(len(samples))+' 次；PSS 数据用于观察，尚未自动判定内存泄漏。</p><details><summary>查看采样数据</summary><table><tr><th>已运行</th><th>总 PSS</th></tr>'+table+'</table></details></section></html>'
    (folder / 'report.html').write_text(body,encoding='utf-8')
    return '/reports/'+run['id']+'.html'
