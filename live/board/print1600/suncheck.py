"""Run inside the re-opened .blend. No scene is saved. Compare the same 35 sky directions."""
from pathlib import Path
from math import sin,cos,radians,atan2,degrees
import csv,json
from collections import Counter
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

BASE=Path(__file__).resolve().parents[3]
OUT=BASE/'output/Silverville-Print-1600/Planning'
OUT.mkdir(exist_ok=True)
scene=bpy.context.scene
items={o['part']:o for o in scene.objects if 'part'in o}
assert len(items)==337
theta=radians(94.5)
N=Vector((-sin(theta),cos(theta),0))
E=Vector((cos(theta),sin(theta),0))

def world(obj):return [obj.matrix_world@v.co for v in obj.data.vertices]

def sky(exclude):
    points=[];tri=[];ids=[]
    for k,o in items.items():
        if k==exclude:continue
        offset=len(points)
        points+=world(o)
        for f in o.data.polygons:
            tri.append(tuple(offset+j for j in f.vertices));ids.append(k)
    return BVHTree.FromPolygons(points,tri,all_triangles=True),ids

def panels(key):
    obj=items[key]
    mesh=world(obj);tris=[]
    for f in obj.data.polygons:
        if obj.data.materials[f.material_index].get('Palette')!='Solar':continue
        a,b,c=[mesh[j]for j in f.vertices]
        n=(b-a).cross(c-a)
        if n.normalized().z>.8:tris.append((a,b,c,n.z*.5))
    surface=sum(q[3]for q in tris)
    assert abs(surface*2.56-{'E2':784.08,'S2':144.}[key])<.02
    return tris,surface

def sample(tris,area,n):
    pts=[]
    for a,b,c,s in tris:
        for i in range(n):
            for j in range(n):
                u,v=(i+.271)/n,(j+.517)/n
                if u+v>1:u,v=1-u,1-v
                pts.append((a*(1-u-v)+b*u+c*v,s*100/(n*n*area)))
    return pts

def exposure(key):
    bvh,names=sky(key);polys,area=panels(key);data={}
    for n in (22,42):
        grid=sample(polys,area,n)
        values=[]
        for alt in [15,25,35,45,60]:
            for az in [135,150,165,180,195,210,225]:
                d,h=radians(az),radians(alt)
                sun=(N*cos(d)+E*sin(d))*cos(h)+Vector((0,0,sin(h)))
                hits=Counter()
                for p,w in grid:
                    _,_,j,_=bvh.ray_cast(p,sun,1500.)
                    if j is not None:hits[names[j]]+=w
                values.append(dict(alt=alt,az=az,shade=round(sum(hits.values()),4),
                              blockers={k:round(t,3)for k,t in hits.most_common()}))
        data[n]=values
    delta=max(abs(a['shade']-b['shade'])for a,b in zip(data[22],data[42]))
    low=[t['shade']for t in data[42]]
    worst=max(data[42],key=lambda q:q['shade'])
    return dict(meanPct=round(sum(low)/35,4),maxPct=worst['shade'],peakSun=[worst['az'],worst['alt']],
               maxSampleDiffPct=round(delta,4),panelProjectionM2=round(area*2.56,2),samples=data[42])

def run():
    results={}
    for key,(x,y)in {'E1':(52,36),'E2':(76,27.5)}.items():
        o=items[key]
        assert (o.location-Vector((x-380,285-y,0))).length<.0003 and abs(o.rotation_euler.z-theta)<1e-5
        front=o.matrix_world.to_3x3()@Vector((0,-1,0))
        assert front.normalized().dot(-N)>.9999
    for label,key in [('E2','E2'),('S2','S2'),('former-E2','E2')]:
        if label=='former-E2':
            for k,x,y in [('E1',66.789,28.4643),('E2',49.6149,41.0193)]:
                items[k].location=(x-380,285-y,0.)
                items[k].rotation_euler.z=radians(327.5277)
            bpy.context.view_layer.update()
        r=results[label]=exposure(key)
        print(label,r['meanPct'],r['maxPct'],r['maxSampleDiffPct'],flush=True)
    assert results['E2']['meanPct']<results['former-E2']['meanPct']
    with (OUT/'Sunlight.csv').open('w',encoding='utf-8-sig',newline='') as file:
        out=csv.writer(file)
        out.writerow(['测试面','太阳高度角','太阳方位角','其他模型遮挡投影_百分比','遮挡物及分项百分比'])
        for key,q in results.items():
            for v in q['samples']:out.writerow([key,v['alt'],v['az'],v['shade'],' / '.join(k+' '+str(s)for k,s in v['blockers'].items())])
    results['limits']='Other printed objects only. Equal-weight sky directions, fixed blades, no self-shading, vegetation, weather or annual yield.'
    (OUT/'Sunlight.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf8')

if __name__=='__main__':run()
