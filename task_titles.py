"""Concise task labels without an additional model round trip."""
import re
PROMPT='在动作JSON中额外返回task_title字段：用12至24个中文字简述本次任务要检查的页面或场景，不包含时间、状态、密钥，不宣称测试已通过，不编造未指定功能。'
def initialize(run, aliases=None):
    app=(aliases or {}).get(run.get('package'),run.get('package','应用'))
    mode='提测审查' if run.get('kind')=='review' else '界面巡检' if run.get('kind')=='ai' else '快速回归' if run.get('fast_mode') else '回归测试' if run.get('kind')=='regression' else '稳定性测试'
    content=run.get('exploration',{}).get('target','').strip()
    if not content and run.get('cases'):content='、'.join(x.get('name','') for x in run['cases'][:2])
    run.setdefault('title',app+'｜'+mode+(' · '+content[:40] if content else ''))
    run.setdefault('title_source','规则')
    return {'task':mode,'application':app,'scope':content[:250],'cases':len(run.get('cases',[]))}
def accept(run,answer):
    if run.get('title_source')=='AI':return
    title=answer.get('task_title')
    if not isinstance(title,str):return
    title=re.sub(r'[\x00-\x1f\x7f]+',' ',title).strip()
    if not 4<=len(title)<=60:return
    app=run.get('title','').split('｜')[0]
    run.update(title=app+'｜'+title,title_source='AI')
