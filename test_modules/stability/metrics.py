"""Best-effort device metrics; missing metrics never become zero."""
import re

def parse(memory, cpu, battery, package):
    values = {}
    pss = re.search(r'TOTAL PSS:\s*(\d+)|^\s*TOTAL\s+(\d+)', memory, re.M)
    if pss:
        values['pss_mb'] = int(next(v for v in pss.groups() if v)) / 1024
    cpu_rows = re.findall(r'^\s*([\d.]+)%\s+\d+/([^:]+):', cpu, re.M)
    matches = [float(value) for value, name in cpu_rows if name == package or name.startswith(package + ':')]
    if matches:
        values['cpu_percent'] = sum(matches)
    if re.search(r'present:\s*true', battery, re.I):
        def number(key):
            match = re.search(r'^\s*' + key + r':\s*(-?\d+)', battery, re.M)
            return int(match.group(1)) if match else None
        level, scale = number('level'), number('scale')
        if level is not None and scale and 0 <= level <= scale:
            values['battery_percent'] = level / scale * 100
        temperature = number('temperature')
        if temperature is not None:
            values['battery_temp_c'] = temperature / 10
        values['charging'] = bool(re.search(r'(?:AC|USB|Wireless) powered:\s*true', battery, re.I))
    return values

def collect(adb, device, package, memory):
    errors = []
    def query(*args):
        try:
            return adb('-s', device, 'shell', *args, timeout=5)
        except Exception as exc:
            errors.append(' '.join(args) + ': ' + str(exc))
            return ''
    cpu = query('top', '-b', '-n', '2', '-d', '1')
    battery = query('dumpsys', 'battery')
    metrics = parse(memory, '', battery, package)
    try:
        value = parse_top(cpu, package)
        if value is not None:
            metrics['cpu_percent'] = value
        else:
            errors.append('CPU未采集：缺少第二次采样、无法识别表头或未找到目标进程')
    except Exception as exc:
        errors.append('CPU解析失败（测试继续）：' + str(exc))
    return {'metrics': metrics, 'cpu_source': 'top_second_sample', 'cpuinfo': cpu, 'battery': battery, 'metric_errors': errors}

def parse_top(output, package):
    lines = re.sub(r'\x1b\[[0-9;]*[A-Za-z]', '', output).splitlines()
    aliases = {'%CPU', 'CPU%', '%CPU[S]'}
    headers = []
    for i, line in enumerate(lines):
        fields = line.replace('[', ' ').replace(']', ' ').split()
        if 'PID' in fields and any(field.upper() in aliases for field in fields):
            headers.append((i, fields))
    if len(headers) < 2:
        return None
    start, header = headers[-1]
    index = next(i for i, field in enumerate(header) if field.upper() in aliases)
    pid_index = header.index('PID')
    values = []
    for line in lines[start+1:]:
        fields = line.split()
        if len(fields) <= max(index, pid_index) or not fields[pid_index].isdigit():
            continue
        if not any(word == package or word.startswith(package + ':') for word in fields):
            continue
        try:
            values.append(float(fields[index].rstrip('%')))
        except ValueError:
            continue
    return sum(values) if values else None
