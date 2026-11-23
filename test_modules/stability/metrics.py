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
    # Last header belongs to the second top sample, measured over a new interval.
    lines = cpu.splitlines()
    headers = [i for i, line in enumerate(lines) if re.search(r'\bPID\b', line) and '%CPU' in line]
    if len(headers) >= 2:
        header = lines[headers[-1]].replace('[', '').replace(']', '').split()
        index = header.index('%CPU')
        values = []
        for line in lines[headers[-1]+1:]:
            fields = line.split()
            if len(fields) > index and fields[0].isdigit() and any(word == package or word.startswith(package + ':') for word in fields):
                try:
                    values.append(float(fields[index].rstrip('%')))
                except ValueError:
                    pass
        if values:
            metrics['cpu_percent'] = sum(values)
    return {'metrics': metrics, 'cpu_source': 'top_second_sample', 'cpuinfo': cpu, 'battery': battery, 'metric_errors': errors}
