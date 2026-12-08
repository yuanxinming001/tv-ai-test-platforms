"""Page-oriented learning records with exact-state loop removal."""
def page_cases(run):
    path=[];states={};pages={}
    for step in run.get('steps',[]):
        digest=step.get('screen_hash')
        if digest and digest in states:
            path=path[:states[digest]]
            states={k:v for k,v in states.items() if v<=len(path)}
        if digest:states[digest]=len(path)
        page=step.get('page')
        if isinstance(page,dict) and isinstance(page.get('name'),str) and page['name'].strip() and page.get('status')=='正常' and path:
            name=page['name'][:200]
            item=dict(id=run['id']+'-'+str(step['step']),source=run['id'],package=run['package'],app_version=run.get('app_version','unknown'),feature=name,name='界面巡检 · '+name,expected='页面为'+name+'；无可见空白、错误提示、明显遮挡或截断。'+str(page.get('expected',''))[:800],image=step['image'],path=list(path),confirmed=False,visual_only=True,precondition='相同应用、账号和网络条件，从重新启动应用开始。仅检查界面可见异常。')
            if name not in pages or len(path)<len(pages[name]['path']):pages[name]=item
        if step.get('executed') and step.get('action') in ['UP','DOWN','LEFT','RIGHT','OK','BACK','WAIT']:
            path.append({k:step[k] for k in ['action','image','step']}|{'expected':step.get('reason','')})
        elif step.get('action') not in ['DONE','BLOCKED']:
            break
    return list(pages.values())

PAGE_POLICY='''本任务以快速界面巡检为目标，不做完整业务验收。优先进入不同页面，每页稳定后观察一次空白、错误弹窗、文字截断、遮挡、布局错乱及焦点是否可见；只看到焦点移动不等于新页面。不反复检查每个按钮和所有列表条目，同类详情优先抽样，快速返回寻找新页面。出现疑似异常可再截图确认一次。JSON增加page对象：name为稳定的页面路径名称（同页焦点变化保持名称一致），status为正常/疑似异常/未稳定，expected为可见布局预期，actual为当前观察。只有真实看到的页面才能记录。正常只表示截图未发现可见异常，不代表功能通过。发现新页面及可见异常仍更新coverage。安全规则不变。'''
