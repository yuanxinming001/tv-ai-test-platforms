"""Offline SVG charts and explicit descriptive performance analysis."""
import html
import json
import math
from test_modules.stability.metrics import parse

SPECS = [('pss_mb', '应用内存 PSS', 'MB'), ('cpu_percent', '应用 CPU', '%'), ('battery_percent', '电量', '%'), ('battery_temp_c', '电池温度', '°C')]

def load(folder, package):
    records = []
    file = folder / 'samples.jsonl'
    if file.exists():
        for line in file.read_text(encoding='utf-8').splitlines():
            try:
                row = json.loads(line)
                metrics = row.get('metrics') or parse(row.get('meminfo', ''), row.get('cpuinfo', ''), row.get('battery', ''), package)
                if row.get('cpu_source') != 'top_second_sample':
                    metrics.pop('cpu_percent', None)
                records.append({'time': float(row.get('elapsed_seconds', 0)), **metrics})
            except (ValueError, TypeError):
                continue
    return records

def points(records, key):
    return [(r['time'], float(r[key])) for r in records if isinstance(r.get(key), (float, int)) and math.isfinite(r[key])]

def chart(data, title, unit):
    esc = html.escape
    if not data:
        return '<div class="metric-chart"><h3>' + esc(title) + '</h3><p>无有效数据：设备可能不支持或该版本任务尚未采集。</p></div>'
    maximum_time = max(t for t, _ in data) or 1
    low, high = min(v for _, v in data), max(v for _, v in data)
    padding = max((high-low)*.15, 1)
    low, high = max(0, low-padding), high+padding
    def xy(t,v):
        return 60+620*t/maximum_time, 190-155*(v-low)/(high-low)
    svg = '<svg viewBox="0 0 720 230" role="img" aria-label="'+esc(title)+'趋势图">'
    for fraction in [0,.5,1]:
        y = 190-155*fraction
        svg += f'<line x1="60" y1="{y}" x2="680" y2="{y}" stroke="#e5ebf3"/><text x="52" y="{y+4}" text-anchor="end" fill="#7a8aa2" font-size="11">{low+(high-low)*fraction:.1f}</text>'
    svg += '<polyline fill="none" stroke="#3373e6" stroke-width="2.5" points="'+' '.join(f'{xy(t,v)[0]:.2f},{xy(t,v)[1]:.2f}' for t,v in data)+'"/>'
    # Hover evidence for every sample, including single-sample runs.
    for t,v in data:
        x,y=xy(t,v)
        svg += f'<circle cx="{x:.2f}" cy="{y:.2f}" r="3" fill="#3373e6"><title>{t:.1f}秒 · {v:.2f} {esc(unit)}</title></circle>'
    svg += f'<text x="60" y="216" fill="#7a8aa2" font-size="11">0 秒</text><text x="680" y="216" text-anchor="end" fill="#7a8aa2" font-size="11">{maximum_time:.0f} 秒</text></svg>'
    values=[v for _,v in data]
    return '<div class="metric-chart"><h3>'+esc(title)+' <small>'+esc(unit)+'</small></h3>'+svg+f'<p>起始 {values[0]:.2f} · 结束 {values[-1]:.2f} · 均值 {sum(values)/len(values):.2f} · 峰值 {max(values):.2f} · 有效采样 {len(values)}</p></div>'

def render(folder, run):
    records = load(folder, run['package'])
    findings=[]
    memory=points(records,'pss_mb')
    if len(memory)>=3:
        delta=memory[-1][1]-memory[0][1]
        rises=sum(b[1]>a[1] for a,b in zip(memory,memory[1:]))
        findings.append(f'内存首尾变化 {delta:+.1f} MB；{rises}/{len(memory)-1} 个采样区间上升。需要结合场景、GC和重复运行判断，不能据此确认内存泄漏。')
    elif memory:
        findings.append('内存有效采样不足3次，不能判断持续增长趋势。')
    cpu=points(records,'cpu_percent')
    if cpu:
        findings.append(f'CPU均值 {sum(v for _,v in cpu)/len(cpu):.1f}%，峰值 {max(v for _,v in cpu):.1f}%。来源为 top 第二次采样窗口，应用与子进程相加；100%代表占满一个CPU核心，多核时可以超过100%，不直接视为性能失败。')
    battery=points(records,'battery_percent')
    if battery:
        delta=battery[-1][1]-battery[0][1]
        charging=any(r.get('charging') for r in records)
        findings.append(f'电量首尾变化 {delta:+.1f} 个百分点。'+('采样期间存在外部供电，不能直接推断耗电速率。' if charging else '电量为粗粒度读数，短时变化不能直接换算能耗。'))
    else:
        findings.append('未采集到有效电池数据；电视盒子通常无电池，不展示虚假的0%电量。')
    reasons=[]
    review=False
    if len(memory)>=3:
        growth=memory[-1][1]-memory[0][1]
        ratio=growth/max(memory[0][1],1)
        rising=sum(b[1]>a[1] for a,b in zip(memory,memory[1:]))/(len(memory)-1)
        if ratio>=.2 and rising>=.8:
            review=True
            reasons.append(f'内存增长{ratio:.1%}，且{rising:.0%}的区间上升，建议延长运行并检查回收；此规则仅提示趋势，不确认泄漏。')
        else:
            reasons.append('内存未达到本报告的持续增长提示条件（首尾增长≥20%，且≥80%的采样区间上升）。')
    if cpu:
        high=sum(v>=80 for _,v in cpu)/len(cpu)
        if high>=.3:
            review=True
            reasons.append(f'{high:.0%}的CPU采样达到单核80%以上，建议结合核心数和场景复核负载；不直接判为性能故障。')
        else:
            reasons.append('CPU未达到本报告的持续负载提示条件（≥30%的采样点达到单核80%）。')
    if run.get('status')!='已完成':
        conclusion='测试未完整结束，无法给出完整性能结论'
        color='#ad6720'
    elif run.get('result')=='失败' or run.get('error'):
        conclusion='检测到异常，测试未通过或未完成，请查看分类日志'
        color='#c6283b'
    elif review:
        conclusion='存在需复核的性能趋势'
        color='#c6283b'
    elif len(memory)<3 or len(cpu)<3:
        conclusion='有效采样不足，性能结论待确认'
        color='#ad6720'
    else:
        conclusion='本次内存与CPU采样未见明显异常趋势'
        color='#187e5f'
    reasons.append('结论范围仅限本次采样和上述提示规则；不等同于全面稳定性通过。无电池数据不影响内存与CPU分析。')
    verdict='<div style="border-left:4px solid '+color+';background:#f7f9fc;padding:16px 20px;border-radius:8px;margin:16px 0"><strong style="color:'+color+'">结论：'+html.escape(conclusion)+'</strong><ul>'+''.join('<li>'+html.escape(x)+'</li>' for x in reasons)+'</ul></div>'

    css='<style>.performance-grid{display:grid;grid-template-columns:1fr 1fr;gap:16px}.metric-chart{padding:18px;border:1px solid #e2e9f3;border-radius:12px;min-width:0}.metric-chart svg{display:block;width:100%}.metric-chart p{font-size:12px;line-height:1.7}.analysis li{margin:12px 0;line-height:1.7}.metric-table{max-height:350px;overflow:auto}@media(max-width:750px){.performance-grid{grid-template-columns:1fr}}</style>'
    table='<table><tr><th>秒</th>'+''.join('<th>'+html.escape(title+' ('+unit+')')+'</th>' for _,title,unit in SPECS)+'</tr>'
    for row in records:
        table+='<tr><td>'+str(round(row['time'],1))+'</td>'+''.join('<td>'+('%.2f'%row[key] if key in row else '未采集')+'</td>' for key,_,_ in SPECS)+'</tr>'
    table+='</table>'
    return css+'<section><h2>性能分析摘要</h2>'+verdict+'<p>总采样 '+str(len(records))+' 次；图表空缺代表未采集或不支持，不能视为正常。</p><ul class="analysis">'+''.join('<li>'+html.escape(f)+'</li>' for f in findings)+'</ul><div class="performance-grid">'+''.join(chart(points(records,key),title,unit) for key,title,unit in SPECS)+'</div><details><summary>展开完整性能采样</summary><div class="metric-table">'+table+'</div></details></section>'
