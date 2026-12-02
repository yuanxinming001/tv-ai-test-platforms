"""Bounded navigation plans and optional Android hierarchy hints."""
import xml.etree.ElementTree as ET
DIRECTIONS={'UP','DOWN','LEFT','RIGHT','WAIT'}
def plan(action):
    proposed=action.get('next_actions',[])
    if action.get('action') not in DIRECTIONS or not isinstance(proposed,list):return []
    if len(proposed)>2 or any(not isinstance(x,str) or x not in DIRECTIONS for x in proposed):return []
    return proposed

def hierarchy(c,device):
    try:
        raw=c.core.adb('-s',device,'shell','uiautomator','dump','/dev/tty',timeout=5)
        start=raw.find('<?xml');start=raw.find('<hierarchy') if start<0 else start
        end=raw.rfind('</hierarchy>')
        if start<0 or end<0:return []
        root=ET.fromstring(raw[start:end+12]);items=[]
        for node in root.iter('node'):
            item={key:node.get(key,'') for key in ['text','content-desc','resource-id','focused','clickable','bounds']}
            if item['text'] or item['content-desc'] or item['focused']=='true':items.append(item)
        return items[:80]
    except Exception:return []
