"""Incremental exploration memory, scoped to application and version."""
import re

def version(c,device,package):
    try:
        text=c.core.adb('-s',device,'shell','dumpsys','package',package,timeout=10)
        found=re.search(r'versionCode=(\S+).*',text)
        return found.group(1) if found else 'unknown'
    except Exception:return 'unknown'

def memory(c,run):
    if run['exploration'].get('learning_mode','continue')=='full':return {'features':[], 'routes':[], 'reason':'用户选择重新完整学习'}
    features={};sources=[]
    for old in c.RUNS.values():
        if old['id']==run['id']:break
        if old.get('kind')!='ai' or old['package']!=run['package']:continue
        if old.get('app_version') not in [None,'unknown',run.get('app_version')]:continue
        if old.get('exploration',{}).get('learning_mode')=='full':features={};sources=[]
        sources.append(old['id'])
        for name,value in old.get('coverage',{}).items():features[name]={'feature':name,'status':value.get('status','未执行'),'content':str(value.get('actual') or value.get('reason',''))[:250]}
    from regression import load
    routes=[]
    for case in load(c).values():
        if case['source'] in sources and case.get('auto_validated') and run.get('app_version')!='unknown' and case.get('app_version')==run.get('app_version'):
            routes.append({'feature':case.get('feature',case['name']),'actions':[x['action'] for x in case['path']], 'expected':case['expected'][:350]})
    items=list(features.values());items.sort(key=lambda x:x['status']=='已验证')
    return {'features':items[:250],'routes':sorted(routes,key=lambda x:len(x['actions']))[:20], 'historical_records':len(sources),'reason':'历史仅供导航；先检查当前页面，路径不一致则重新识别，不盲目回放'}

INCREMENTAL='''增量学习规则：历史已验证功能优先作为导航，不重复验收；优先未执行、待确认及失败入口，并寻找新入口。利用已校验历史短路径规划导航，但一次仍只返回一个动作，确认前必须核对当前焦点。页面变化或路径不一致时重新识别，不把历史状态当本次验证结果。保持历史功能名称一致，新分支使用完整页面路径名称，避免同一功能改名重复建档。若未完成入口受条件限制，说明条件；不要绕圈重复旧入口。'''
