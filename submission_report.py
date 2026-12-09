import html,json,base64

def generate(run,folder):
 esc=lambda value:html.escape(str(value))
 review=run.get('review_result',{});raw=review.get('findings',[])
 items=[x for x in raw if isinstance(x,dict)] if isinstance(raw,list) else []
 def istest(item):return str(item.get('file','')).startswith(('test/','tests/','ios/RunnerTests/'))
 items.sort(key=lambda x:(istest(x),{'critical':0,'high':1,'medium':2,'low':3}.get(str(x.get('severity','')).lower(),4)))
 product=sum(not istest(x) for x in items);tests=len(items)-product
 body='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>提测审查报告</title><style>body{font:14px/1.7 "Segoe UI","Microsoft YaHei",sans-serif;background:#f4f7fb;color:#24334a;max-width:1120px;margin:32px auto;padding:20px}header,section{background:white;border:1px solid #e1e7f0;padding:24px;border-radius:12px;margin-bottom:18px}h1{font-size:26px;margin:0 0 8px}h2{font-size:19px;margin-top:0}h3{font-size:17px}p{white-space:pre-wrap;overflow-wrap:anywhere}.muted,small{color:#7c899c}.stats{display:flex;gap:14px;margin:18px 0}.stats div{background:#f5f8fd;padding:14px 22px;border-radius:10px}.stats b{display:block;font-size:26px}.tag{display:inline-block;padding:3px 10px;border-radius:5px;background:#fff4df;color:#996500;font-size:12px}.finding{border-left:4px solid #f0ad4e}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f7f9fc;padding:14px}a{color:#2563eb}table{border-collapse:collapse;width:100%}td,th{padding:10px;border-bottom:1px solid #eee;text-align:left}img{max-width:100%}.limitation{font-size:12px;color:#7c899c}code{overflow-wrap:anywhere}</style>'''
 body+='<header><small>RELEASE REVIEW</small><h1>'+esc(run.get('title') or '提测审查报告')+'</h1><p class="muted">'+esc(run.get('started_at',''))+' · '+esc(run.get('apk_package',run.get('package','')))+' · '+esc(run.get('status',''))+'</p><div class="stats"><div>产品代码疑点<b>'+str(product)+'</b></div><div>测试代码疑点<b>'+str(tests)+'</b></div><div>已执行真机检查<b>'+str(len(run.get('checks',[])))+'</b></div></div><h2>本次审查重点</h2><p>'+esc(review.get('reason') or run.get('report','未生成审查结论'))+'</p><p class="limitation">以下均为未复现的静态审查疑点，不等于已确认Bug。APK与提交版本未确认；基础冒烟不等于功能回归。</p></header>'
 for name,test in [('优先验证：产品行为风险',False),('其次处理：测试代码可靠性',True)]:
  group=[x for x in items if istest(x)==test]
  if not group:continue
  body+='<h2>'+name+'</h2>'
  for number,item in enumerate(group,1):
   severity=item.get('severity','待分级')
   if severity not in ['critical','high','medium','low','高','中','低','严重']:severity='待分级'
   body+='<section class="finding"><span class="tag">疑似风险 · '+esc(severity)+'</span><h3>'+str(number)+'. '+esc(item.get('title','未命名问题'))+'</h3><p><code>'+esc(item.get('file','未提供位置'))+'</code></p>'
   for label,key,fallback in [('可能影响','impact',item.get('risk','尚未说明')),('触发条件','trigger','尚未明确，需验证'),('建议验证','verification','按触发条件复现，对照预期与实际结果')]:body+='<strong>'+label+'</strong><p>'+esc(item.get(key,fallback))+'</p>'
   steps=item.get('test_steps')
   explicit=isinstance(steps,list) and any(isinstance(x,str) and x.strip() for x in steps)
   if not explicit:
    context=' '.join(str(item.get(key,'')) for key in ['title','trigger','impact','risk'])
    if '网络' in context and ('预览' in context or '轮播' in context):
     steps=['联网冷启动应用，进入首页，准备观察首条预览。','在首页内容加载后、首条预览起播前断开网络；该时序需要可控网络条件，必要时重复尝试。','观察并记录首条预览是否失败，等待应用的自动重试行为。','恢复网络，保持当前页面不手动重试，观察预览是否自动恢复。','若仍处于错误态，点击手动重试并记录差异，保存录屏与日志。']
    else:steps=['进入该风险对应页面或测试环境（具体入口以实际应用为准）。','建立以下触发条件：'+str(item.get('trigger','请结合代码依据确认触发条件。')),'执行相关操作，记录界面状态、提示及日志。','对照正常预期与疑似影响，重复一次确认是否稳定出现。']
   body+='<div style="background:#f3f7ff;padding:16px;border-radius:8px;margin:14px 0"><strong>建议测试复现步骤</strong><p class="limitation">'+('AI建议，尚未执行。' if explicit else '根据已有风险描述推导，入口和触发时序待确认，尚未执行。')+'</p>'
   if item.get('test_preconditions'):body+='<p>前置条件：'+esc(item['test_preconditions'])+'</p>'
   body+='<ol>'+''.join('<li>'+esc(step)+'</li>' for step in steps[:12] if isinstance(step,str))+'</ol><p><strong>预期观察：</strong>'+esc(item.get('test_expected','检查操作后是否满足正常预期；若出现上述疑似影响，保留截图、录屏与日志，不能仅凭建议判定缺陷。'))+'</p></div><strong>修复建议</strong><p>'+esc(item.get('suggestion','未提供'))+'</p>'
   body+='<details><summary>查看代码依据</summary><pre>'+esc(item.get('evidence','未提供'))+'</pre></details></section>'
 if not items:body+='<section><h2>未产出具体风险项</h2><p>不代表无缺陷；请查看任务状态、审查范围与未验证事项。</p></section>'
 body+='<section><h2>真机验证</h2>'
 if not run.get('checks'):body+='<p class="muted">未执行或未完成真机验证，不能据此判断功能通过。</p>'
 else:
  body+='<table><tr><th>检查项</th><th>结果</th></tr>'+''.join('<tr><td>'+esc(x.get('check',''))+'</td><td>'+esc(x.get('result',''))+'</td></tr>' for x in run['checks'])+'</table>'
 if (folder/'1.png').exists():body+='<details><summary>查看真机截图</summary><img src="data:image/png;base64,'+base64.b64encode((folder/'1.png').read_bytes()).decode()+'"></details>'
 body+='</section><section><details><summary>提测信息、改动范围与原始审查数据</summary><pre>'+esc(json.dumps({key:run.get(key) for key in ['id','report','apk','apk_version','summary','review_result']},ensure_ascii=False,indent=2))+'</pre></details></section></html>'
 (folder/'report.html').write_text(body,encoding='utf-8');return '/reports/'+run['id']+'.html'
