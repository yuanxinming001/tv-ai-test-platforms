from pathlib import Path
import subprocess
import re

def summarize(data):
    repo=Path(str(data.get('repo','')).strip())
    if not repo.is_absolute() or str(repo).startswith(('\\\\','//')) or not (repo/'.git').exists():raise ValueError('请填写服务器上已克隆仓库的完整路径')
    def git(*args):
        result=subprocess.run(['git','-c','core.fsmonitor=false','-c','safe.directory='+str(repo.resolve()),'--no-pager','-C',str(repo),*args],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=20)
        if result.returncode:raise ValueError('无法读取仓库或提交，请确认路径和提交号')
        return result.stdout.strip()
    def resolve(value):
        if not value or value.startswith('-') or len(value)>200:raise ValueError('请填写有效提交或标签')
        return git('rev-parse','--verify','--end-of-options',value+'^{commit}')
    current=resolve(str(data.get('current','HEAD')).strip() or 'HEAD')
    base=resolve(str(data.get('base','')).strip())
    paths=git('diff','--no-ext-diff','--no-textconv','--name-only',base,current).splitlines()
    stat=git('diff','--no-ext-diff','--no-textconv','--shortstat',base,current)
    commits=git('log','-20','--format=%h %s',base+'..'+current)
    rules=[('首页与推荐',r'home|feed|banner|carousel','首页加载、轮播切换、首次预览及返回恢复'),('网络恢复',r'network|retry|connect','弱网、断网恢复、首次加载失败重试与错误提示'),('账号与会员',r'auth|login|membership|session','登录退出、凭据清理、会员状态和会话一致性'),('播放',r'playback|player|video','起播、暂停续播、切换内容及播放失败恢复'),('启动与生命周期',r'launch|bootstrap|appdelegate|styles.xml','冷启动、启动页、前后台切换及启动异常'),('订单',r'order|purchase|billing','订单列表、状态展示及异常提示，不执行真实支付'),('多语言',r'locale|localization|l10n','语言切换、文案完整性、长文本截断及布局适配')]
    lines=['对比范围：'+base[:8]+' → '+current[:8],'改动规模：'+(stat or '无文件差异'),'','提交说明：',commits or '该范围无新增提交（仍按文件差异检查）','','测试关注点（根据变更文件推断，尚未执行验证）：']
    found=False
    for name,pattern,scenarios in rules:
        affected=[x for x in paths if re.search(pattern,x,re.I)]
        if affected:found=True;lines.append('- '+name+'：'+scenarios+'。涉及：'+'、'.join(affected[:3]))
    if paths and not found:lines.append('- 对变更文件对应入口进行基础回归：启动、页面展示、主要操作与异常提示。')
    if not paths:lines.append('- 无代码差异，请核对所选提交与基线。')
    lines+=['','验证限制：APK与本次提交的对应关系尚未确认；上述为建议测试范围，不代表测试已通过。']
    return {'summary':'\n'.join(lines),'current':current,'base':base,'files':len(paths)}


def repository_defaults(value):
    repo=Path(str(value).strip())
    if not repo.is_absolute() or str(repo).startswith(('\\\\','//')) or not (repo/'.git').exists():raise ValueError('请填写服务器本地仓库完整路径；远程地址请先克隆到服务器')
    def read(ref):
        result=subprocess.run(['git','-c','core.fsmonitor=false','-c','safe.directory='+str(repo.resolve()),'-C',str(repo),'rev-parse','--verify',ref],capture_output=True,text=True,timeout=15)
        return result.stdout.strip() if result.returncode==0 else ''
    current=read('HEAD^{commit}')
    if not current:raise ValueError('仓库没有可读取的提交')
    return {'current':current,'base':read('HEAD^1^{commit}')}
