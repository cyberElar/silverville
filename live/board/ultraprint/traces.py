"""Audit coordinates of positive path segments. No machine instructions published."""
from pathlib import Path
from collections import defaultdict
from zipfile import ZipFile
import hashlib
import json
import re

from bambu import CLI,read,NAMES
from layout import OUT


def audit(folder):
    spec=read(folder/'review.json')
    assert hashlib.sha256((folder/(folder.name+'.3mf')).read_bytes()).hexdigest()==spec['sha256']
    assert not spec['warning'],spec['warning']
    entries=spec['entries']
    with ZipFile(folder/(folder.name+'.3mf'))as project:
        settings=json.loads(project.read('Metadata/project_settings.config'))
        offset,=settings['extruder_offset']
        ox,oy=map(float,offset.split('x'))
    tool=None
    layer=0
    key=0
    feature=None
    traces=[defaultdict(set) for _ in entries]
    pass_feature=False
    move=re.compile(rb'^G[123] X(-?[0-9.]+) Y(-?[0-9.]+).*? E([0-9.]+)')
    action=re.compile(rb'^[ \t]*(?:M620 S(\d+)A|T(\d+)\s*(?:;|$))')
    with (folder/'plate_1.gcode').open('rb')as f:
        for line in f:
            if line[:1]in(b'T',b'M',b' ',b'\t'):
                m=action.match(line)
                if m:
                    active=int(m[1]or m[2])
                    if active<len(spec['colors']):
                        tool=spec['colors'][active]
                        key=0
                continue
            if line.startswith(b';'):
                if line.startswith(b'; OBJECT_ID:'):key=int(line.split()[2])
                elif line.startswith(b'; CHANGE_LAYER'):
                    layer+=1
                    key=0
                elif line.startswith(b'; FEATURE:'):
                    feature=line.split(b': ',1)[1].strip()
                    pass_feature=feature not in (b'Custom',b'Prime tower',b'Skirt',b'Brim',b'Support',b'Support interface')
                continue
            if not key or not pass_feature or not line.startswith(b'G')or b' E'not in line:continue
            m=move.match(line)
            if not m or float(m[3])<=0:continue
            r=entries[key-1]
            w,d,h=r['dims']
            u,v=float(m[1])+ox-r['x'],float(m[2])+oy-r['y']
            if -.08<=u<=w+.08 and -.08<=v<=d+.08:
                traces[key-1][tool].add(layer)
    assert layer==spec['layers']
    bad=[]; all_rows={}
    for r,by in zip(entries,traces):
        layers=set().union(*by.values())
        missing=set(r['colors'])-set(by)
        gaps=[] if not layers else sorted(set(range(1,max(layers)+1))-layers)
        height=0 if not layers else .1*max(layers)+(.1 if spec['nozzle']=='0.4'else 0)
        if missing or not layers or 1 not in layers or gaps or abs(height-r['dims'][2])>.18:
            bad.append([r['id'],list(missing),len(gaps),round(height,2),r['dims'][2],list(by)])
        all_rows[r['id']]={k:[min(v),max(v),len(v)]for k,v in by.items()}
    result=dict(name=folder.name,objects=len(entries),failed=bad,paths=all_rows)
    (folder/'paths.json').write_text(json.dumps(result,ensure_ascii=False),encoding='utf8')
    return bad


def main():
    issues=0
    for nozzle in ['0.2','0.4']:
        for k,name in NAMES.items():
            folder=CLI/nozzle/f'{k:02}_{name}'
            defects=audit(folder)
            print(nozzle,k,'OK'if not defects else (len(defects),defects[:2]),flush=True)
            issues+=len(defects)
    assert not issues,issues


if __name__=='__main__':main()
