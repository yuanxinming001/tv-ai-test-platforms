"""Application-scoped crash/ANR markers with log context."""
import re

def extract(logs,package):
    lines=logs.splitlines();match=re.compile(r'(?<![\w.])'+re.escape(package)+r'(?![\w.])');events=[]
    for index,line in enumerate(lines):
        if not match.search(line):continue
        category=None
        if re.search(r'\bam_anr\s*:|\bANR in\s+',line):category='ANR'
        elif re.search(r'\bam_crash\s*:',line):category='崩溃'
        elif re.search(r'AndroidRuntime\s*:\s*Process:\s*'+re.escape(package)+r'(?:[,:\s])',line) and re.search(r'FATAL EXCEPTION', '\n'.join(lines[max(0,index-8):index+1])):category='崩溃'
        elif '>>>' in line and '<<<' in line and re.search(r'Fatal signal|signal \d+|Abort message', '\n'.join(lines[max(0,index-12):index+12]),re.I):category='原生崩溃'
        if category:events.append({'category':category,'line':index+1,'marker':line.strip(),'context':'\n'.join(lines[max(0,index-6):index+41])})
    return events
