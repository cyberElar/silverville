"""从精细城区规划与研究线位导出上层引道候选，输出到指定的独立目录。"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from math import sin, cos
from pathlib import Path
import runpy
import sys
from types import ModuleType
from unittest.mock import patch

import numpy as np
import shapely as sh
from shapely.geometry import LineString, Point, Polygon, box

from model import Arm, Palette

HERE = Path(__file__).resolve().parent
LIVE = HERE.parents[1]
sys.path.insert(0, str(LIVE/'ue5'))
import gltf
from assemble import self_contained


def require(ok, error):
    if not ok:
        raise ValueError(error)


def footprint(l):
    x, y, a, w, d = (l[k] for k in 'xyawd')
    c, s = cos(a), sin(a)
    return Polygon([(x+u*c-v*s, y+u*s+v*c) for u,v in
                    ((-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2))])


class Check:
    def __init__(self, plan):
        items = Counter(q['type'] for q in plan['lots'])
        require([items[k] for k in ('detached','row','apartment')] == [200,100,6],
                '住宅基线有变化')
        self.lots = [footprint(l) for l in plan['lots']]
        self.roads = {r['name']: LineString(r['points']) for r in plan['roads']}
        self.paved = {r['name']: self.roads[r['name']].buffer(r['w']/2+r['sw'])
                      for r in plan['roads']}
        banks = [[(p[i],p[1]) for p in plan['river']] for i in (0,2)]
        sites = plan['riverfront']
        e = sites['nuclear']
        entrance = (e['x']+.5*e['d']*sin(e['a']), e['y']-.5*e['d']*cos(e['a']))
        self.farms = [Polygon(f['points']) for f in sites['farms']]
        self.fixed = self.lots+self.farms+[
            footprint(e), LineString([entrance,e['entrance']]).buffer(e['driveWidth']/2),
            Polygon(banks[0]+banks[1][::-1]), box(-242,223,-109,271)]
        self.fixed += [Point(x,y).buffer(r) for x,y,r in
                       [(-287,-121,35),(367,72,23),(51,-185,30),(196,199,21),(-177,196,21)]]
        self.walks = [LineString(q).buffer(3.2) for q in plan['riverside']]
        self.walks.append(LineString(plan['walkEnds']).buffer(6))
        for i, name in enumerate(('west bank','east bank')):
            for y in plan['bankLinks'][name]:
                pt = self.roads[name].intersection(LineString([(-1500,y),(1500,y)]))
                self.walks.append(sh.shortest_line(pt,LineString(plan['riverside'][i])).buffer(1.9))
        for q in plan['lots']:
            if q['type'] in ('row', 'detached'):
                path = [(q['x']+sin(q['a'])*d, q['y']-cos(q['a'])*d)
                        for d in (q['d']/2,q['d']/2+8)]
                self.walks.append(LineString(path).buffer(1.04))
        self.rail = LineString(plan['rail']).buffer(8.8)
        self.at_grade = sh.STRtree(self.walks+[self.rail]+list(self.paved.values()))
        self.protected = sh.STRtree(self.fixed)

    def audit(self, code, arm):
        data = arm.data
        target = data['goal']
        L = arm.length
        def outline(a, b):
            ts = arm.run(a,b)
            p = Polygon([arm.pt(t,sign*arm.width(t))[:2] for sign in (1,-1)
                         for t in (ts if sign>0 else reversed(ts))])
            require(p.is_valid, '引道自交 '+code)
            return p
        full = outline(0,L)
        slope = outline(data['start'],data['end'])
        foot = outline(data['start'],L)
        require(not self.protected.query(full, predicate='intersects').size, '占地冲突 '+code)
        require(not self.at_grade.query(slope, predicate='intersects').size, '降坡侵入路面 '+code)
        hits = [k for k,v in self.paved.items() if v.intersects(foot)]
        require(hits == [target] and not sh.intersects(self.walks+[self.rail],foot).any(),
                ('平接位置变化',code,hits))
        require(self.roads[target].distance(Point(arm.pt(L,0)[:2])) < .0001 and
                abs(arm.pt(L,0)[2]-.07)<1e-6, '未接到地面路 '+code)
        centers = []
        for q in data['supports']:
            x,y,z,u,v = arm.frame(q['s'])
            offsets = []
            for a,b in q['pads']:
                centers.append(Point(a,b))
                require(abs((a-x)*v-(b-y)*u)<.03, '支点脱离横梁 '+code)
                offsets.append((a-x)*u+(b-y)*v)
            lo, hi = min(-7,min(offsets)-.63), max(7,max(offsets)+.63)
            beam = Polygon([arm.pt(q['s']+t,d)[:2] for t,d in
                            ((-.57,lo),(.57,lo),(.57,hi),(-.57,hi))])
            require(not self.protected.query(beam,predicate='intersects').size,
                    ('横梁占地',code,q['s']))
        for tree in (self.at_grade, self.protected):
            require(not tree.query(centers,predicate='dwithin',distance=1.08).size,
                    '支点冲突 '+code)
        def gap(areas, obj):
            return round(float(min(sh.distance(areas,obj))), 4)
        grades = []
        for v in (-6,-4.5,-1.5,0,1.5,4.5,6):
            d = np.diff([arm.pt(t,v) for t in arm.ts], axis=0)
            grades.append(max(abs(d[:,2])/np.linalg.norm(d[:,:2],axis=1)))
        return dict(goal=target, bridgeXYZ=arm.pt(0,0), roadXYZ=arm.pt(L,0),
                    lengthM=L, supportSections=len(data['supports']), pads=len(centers),
                    lotGapM=gap(self.lots,full), farmGapM=gap(self.farms,full),
                    slopePavingGapM=gap(list(self.paved.values()),slope),
                    maxSampleGradePercent=round(float(max(grades)*100),3))


def crossing_geometry():
    # 仅调用 crossings 的断面计算，无需在系统 Python 中加载 bpy。
    stub = ModuleType('urban_utils')
    stub.Urban = stub.mat = None
    with patch.dict(sys.modules, urban_utils=stub):
        return runpy.run_path(str(LIVE/'crossings.py'))


def build(src, out):
    raw = src.read_bytes()
    plan = json.loads(raw)
    routes = json.loads((HERE/'routes.json').read_bytes())
    require(set(routes)=={'T2W','T2E','T5W','T5E'}, '需四条引道')
    checks = Check(plan)
    crossing = crossing_geometry()
    report = dict(planSHA256=sha256(raw).hexdigest(), arms={})
    module = gltf.Module(out,'UpperApproaches','connections',Palette())
    module.json['asset'].update(generator='Silverville / Upper approach study', copyright='Silverville')
    for code, data in routes.items():
        spec = plan['riverfront']['bridges'][code[:2]]
        road = next(r for r in plan['roads'] if r['name']==spec['road'])
        deck = crossing['_Deck'](None,None,road,plan['river'],spec)
        require((spec['lanesPerDeck'],spec['laneWidth'],deck.depth,deck.rise,
                 crossing['_EDGE'],crossing['_ROAD']) == (4,3,.96,6.96,6,.07),
                '桥面规格变化')
        arm = Arm(data, deck, -1 if code.endswith('W') else 1)
        report['arms'][code] = info = checks.audit(code,arm)
        arm.body()
        arm.supports()
        arm.markings()
        mesh = module.mesh(code, arm.streams(code))
        module.add(mesh,code)
        node = module.json['nodes'][-1]
        node['name'] = code+'_Approach'
        node['extras'].update(candidate=True, target=data['goal'], lanes=4, **{
            k: info[k] for k in ('bridgeXYZ','roadXYZ')})
        info['triangles'] = module.mesh_counts[-1]
        print(code, info, flush=True)
    require(module.dropped==0, '存在退化面')
    out.mkdir(parents=True,exist_ok=True)
    stats = module.write()
    file = out/(module.name+'.glb')
    self_contained(out/stats['file'],file)
    report.update(file=file.name, sha256=gltf.sha(file), bytes=file.stat().st_size,
                  triangles=stats['storedTriangles'])
    gltf.write_json(out/'audit.json',report,pretty=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    build(args.plan,args.out)
