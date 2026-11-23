"""Turn execution errors into actionable, evidence-based diagnostics."""
import subprocess

def describe_failure(exc, command):
    raw = str(exc)
    lower = raw.lower()
    args = list(command)
    stage = '执行测试'
    if 'keyevent' in args:
        stage = '发送遥控器按键'
    elif 'resolve-activity' in args or 'start' in args or 'monkey' in args:
        stage = '启动测试应用'
    elif 'meminfo' in args:
        stage = '采集内存数据'
    elif 'pidof' in args:
        stage = '检查应用进程'
    elif 'logcat' in args:
        stage = '采集设备日志'
    reason, advice = raw, '查看下方原始错误和命令，检查设备后重试。'
    if isinstance(exc, PermissionError):
        stage = '保存测试记录'
        reason = '本地数据文件被占用或无写入权限；这不是遥控器按键失败。'
        advice = '关闭重复启动的服务和占用data目录文件的程序，检查写入权限后重试。'
        args = []
    elif isinstance(exc, subprocess.TimeoutExpired):
        reason = f'设备命令超过 {exc.timeout:g} 秒未返回，当前步骤未完成。'
        advice = '检查设备是否卡死、网络是否正常及 ADB 是否可响应，再重新连接测试。'
    elif 'unauthorized' in lower:
        reason, advice = '盒子尚未授权 ADB 调试。', '在盒子上确认允许调试，然后重新连接。'
    elif 'offline' in lower or 'device not found' in lower or 'no devices' in lower:
        reason, advice = '设备已离线或 ADB 找不到目标设备。', '确认盒子已开机，检查网络和调试开关，返回第一步重新连接。'
    elif '没有可启动' in raw:
        stage = '启动测试应用'
        reason = '所选应用没有独立桌面启动入口，且未检测到运行进程。'
        advice = '先在盒子上进入对应业务，或选择具有桌面入口的应用后重试。'
    elif 'permission denial' in lower or 'securityexception' in lower:
        reason, advice = '系统拒绝执行该操作，当前调试权限不足或目标组件禁止外部启动。', '检查调试权限及目标应用组件是否允许启动。'
    elif '日志' in raw:
        stage = '采集设备日志'
        advice = '检查 logcat 读取权限及设备连接。日志不完整时不能判断测试通过。'
    return {'stage': stage, 'reason': reason, 'advice': advice,
            'summary': f'失败阶段：{stage}\n原因：{reason}\n处理建议：{advice}\n结论：测试未完成，不能判定应用稳定性通过或失败。',
            'raw': raw, 'command': subprocess.list2cmdline(['adb', *args]) if args else ''}
