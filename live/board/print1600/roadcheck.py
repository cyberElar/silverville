"""Physical and planning checks of the installed bridge approaches.

Run after fabricate.py. The default uses the actual 3MF and STL collection.
--trial writes a separate set of plate-08 test files under scratch first.
No drafting/export routines or screen approximations supply the contacts.
"""
from itertools import permutations
import json
import sys
import numpy as np
import manifold3d as mf
import trimesh
import shapely as sh
from shapely import Polygon,LineString,Point,box
from shapely.ops import substring
from math import atan2,copysign,tan
from longboard import ROOT,OUT,TMP,PATHS,ARMS,K,FOOT,xy,warp,convert
import network
import roadfix
from manufacture import stl,plate,csvbytes
from inspect_kit import load

WORK=ROOT/'tmp/scratch/river-fix/roads'
CAR_WIDTH=2.10
CAR_LENGTH=4.80
RADIUS=6.0
M=1.60                # metres represented by one mm


def right(v):
    return np.array([-v[1],v[0]])


def crossing(a):
    """Reconstruct every individual 1.29 mm solver stripe from paint_arm."""
    w=a['w']
    n=max(5,round((w-.36)/.51));step=(w-.36)/n
    def pt(u,v):
        return xy(a['x']+u*a['dx']-v*a['dy'],a['y']+u*a['dy']+v*a['dx'])
    bars=[]
    for i in range(n):
        t=-w*.5+.18+(i+.21)*step
        bars.append(Polygon([pt(u,v)for u,v in [(-.645,t),(.645,t),(.645,t+step*.58),(-.645,t+step*.58)]]))
    return sh.union_all(bars)


def below(m,z):
    result=Polygon()
    for ring in m.trim_by_plane((0,0,-1),-z).project().to_polygons():
        result=result.symmetric_difference(Polygon(ring))
    return result


def physical(trial):
    """Measure actual low triangles and the XY envelope up to the soffit."""
    rows=json.loads((TMP/'rows.json').read_text(encoding='utf8'))
    rows={r['id']:r for r in rows}
    contacts={};obstacles={};arms={}
    for key in ARMS:
        r=rows[key]
        if trial:
            from bridges import ramp
            r=roadfix.revise_ramp(convert(ramp(key)))
            a=WORK/(key+'.3mf');b=WORK/(key+'.stl')
            a.write_bytes(plate('RAMP_'+key,[(r,6.,6.)],scale=1600))
            b.write_bytes(stl(r['solid'],key,scale=1600))
        else:
            a=OUT/'Single_3MF'/r['fileGroup']/(key+'.3mf')
            b=OUT/'Single_STL'/r['fileGroup']/(key+'.stl')
        tris=[v[f]for _,v,f in load(a.read_bytes())[key]]
        triangles=np.concatenate(tris)
        at_grade=triangles[triangles[:,:,2].max(axis=1)<.04,:,:2]
        polies=sh.polygons(at_grade)
        base=sh.union_all(polies[sh.area(polies)>1e-8])
        contacts[key]=roadfix.to_board(r,base)
        mesh=trimesh.load_mesh(b,process=True)
        assert mesh.is_volume and mesh.is_watertight and mesh.is_winding_consistent,key
        assert np.allclose(mesh.extents,r['dims'],atol=.0001)
        m=mf.Manifold(mf.Mesh64(np.ascontiguousarray(mesh.vertices,dtype='f8'),np.ascontiguousarray(mesh.faces,dtype='u8')))
        assert m.status()==mf.Error.NoError and len(m.decompose())==1,key
        # All traversable headroom up to the new deck can be checked against
        # the single projected clipping of the installed, watertight STL.
        obs=roadfix.to_board(r,below(m,roadfix.UNDER-.001))
        assert obs.symmetric_difference(contacts[key]).area<.01,key
        obstacles[key]=obs
        arms[key]=roadfix.to_board(r,below(m,7.00))
        # Support cleanup smooths a few bottom edge facets by < .01 mm.
        assert sh.hausdorff_distance(arms[key],ARMS[key])<.015,key
        assert arms[key].symmetric_difference(ARMS[key]).area<.06,key
    return contacts,obstacles,arms


def axis(a):
    origin=np.array(xy(a['x'],a['y']))
    return (np.array(xy(a['x']+a['dx'],a['y']+a['dy']))-origin)/K


def roadturn(n,a,b):
    """Right-hand traffic in y-down paper coordinates. No U turns."""
    c=np.array(xy(n['x'],n['y']))
    v=-axis(a);w=axis(b)
    h=right(v);k=right(w)
    entry,exit=c+h*a['w']*K*.25,c+k*b['w']*K*.25
    phi=atan2(w@h,w@v)
    if abs(phi)<.4:
        t=np.linspace(0,1,56)[:,None]
        path=(1-t)**3*(entry-v*10)+3*(1-t)**2*t*(entry-v*10/3)+3*(1-t)*t**2*(exit+w*10/3)+t**3*(exit+w*10)
        return '直行',path
    cross=np.linalg.solve(np.column_stack([v,-w]),exit-entry)[0]*v+entry
    r=RADIUS/M;sign=copysign(1,phi)
    centre=cross-v*r*abs(tan(phi/2))+h*sign*r
    theta=np.linspace(0,phi,65)[:,None]
    pts=centre+(np.sin(theta)*v-np.cos(theta)*h)*sign*r
    return '右转'if phi>0 else'左转',np.vstack([pts[0]-v*2.8,pts,pts[-1]+w*2.8])


def gateturn(g,turn,side):
    """One of four movements between the host lane and the ramp deck."""
    r=RADIUS/M
    o=g['origin'];u=g['u'];v=g['v']
    a,b=(v*turn,u*side) if turn==1 else (-u*side,v*turn)
    x=o+right(v*turn)*1.45+v*network.CHANNEL_OFFSET
    phi=atan2(b@right(a),a@b)
    sign=copysign(1,phi)
    centre=x-a*r+right(a)*sign*r
    theta=np.linspace(0,phi,65)[:,None]
    pts=centre+(np.sin(theta)*a-np.cos(theta)*right(a))*sign*r
    return np.vstack([pts[0]-a*1.90,pts,pts[-1]+b*1.90])


def sweep(points,width=CAR_WIDTH,length=CAR_LENGTH):
    """Conservative connecting hulls of rotated passenger car rectangles."""
    direction=np.gradient(points,axis=0)
    unit=direction/np.linalg.norm(direction,axis=1)[:,None]
    a=(width*.5/M)*np.column_stack([-unit[:,1],unit[:,0]])
    b=(length*.5/M)*unit
    rects=sh.polygons(np.stack([points-a-b,points-a+b,points+a+b,points+a-b],axis=1))
    return sh.union_all(sh.convex_hull(sh.union(rects[:-1],rects[1:])))


def alternate(line,road,gates):
    """Replace four graph-centre stubs with the signed cycle through route."""
    selected=[]
    for g in gates:
        p=Point(g['origin'])
        if road==g['road'] and line.distance(p)<.16:
            selected.append((line.project(p),g['course']))
    parts=[];start=0.
    for s,course in sorted(selected):
        parts.extend([substring(line,start,s-10.58),course])
        start=s+10.58
    parts.append(substring(line,start,line.length))
    return LineString([pt for g in parts for pt in g.coords])


def bridge_projection(foot):
    """Check one open lane in each direction through the lower-deck piers.

    Do not infer four-car capacity from the decorative miniature striping.
    The model deliberately enlarges the structural uprights for printing.
    """
    rows=json.loads((TMP/'rows.json').read_text(encoding='utf8'))
    rows={r['id']:r for r in rows}
    def mesh(k):
        r=rows[k]
        a=OUT/'Single_3MF'/r['fileGroup']/(k+'.3mf')
        return np.concatenate([v for _,v,f in load(a.read_bytes())[k]])
    clearance=[];gaps=[]
    for i,code in [(2,'T2'),(3,'T5')]:
        body=[]
        for z in range(1,5):
            k=code+'P'+str(z);row=rows[k]
            plate=sh.convex_hull(sh.multipoints(mesh(k)[:,:2]))
            body.append(roadfix.to_board(row,plate))
        piers=sh.union_all(body)
        obstacles=sh.union_all([piers,foot,*FOOT.values()])
        top=code+'_U';base=code+'_L'
        high=rows[top]['elevation']+mesh(top)[:,2].min()
        low=rows[base]['elevation']+mesh(base)[:,2].max()
        gaps.append(float(high-low))
        for path,w,sw,j in PATHS:
            if i!=j:continue
            for side in [-1,1]:
                lane=path.offset_curve(side*.25*w).buffer(CAR_WIDTH*.5/M)
                clearance.append(lane.distance(obstacles))
    assert len(clearance)==4 and min(clearance)>.45 and min(gaps)>3.749
    return dict(lowerDeckGapMm=round(min(gaps),3),lowerLaneReserveMm=round(min(clearance),3))


def proof(plan,features,cross,slips,surface,foot,over):
    """One printable vector reference, kept separate from the setting-out sheet."""
    from boardmap import Draw,INK,TEAL
    from pypdf import PdfReader
    output=WORK/'Road-Proof.pdf'
    p=Draw(output,(420,297));p.c.setTitle('Silverville 1∶1600 R3 · 立交通行核对')
    p.begin()
    white='#FFFFFF';deep='#094F48';green='#B0F4BF';muted='#47645F';rust='#B66430'
    p.label(13,11,'SILVERVILLE   /   LONG RIVER    1 : 1 600    •    R3      /      ROAD CLEARANCE',3.46,TEAL,'No','left')
    p.label(13,24,'四处桥下路口与四处引道接入',7.56,INK,'Bold','left')
    p.label(407,12,'交通核对    /    A3 横印    /    仅供讲解',3.52,muted,'Bold','right')
    for j,(color,title)in enumerate([(rust,'引道接地面'),('#90CDDE','架空桥面投影'),('#607D88','车道'),(deep,'试走中心线')]):
        left=234+44.1*j
        p.rect(left,21,6.1,4.4,color,r=.8)
        p.label(left+8.6,23.1,title,3.24,INK,'HZ','left')
    p.line([(13,32),(407,32)],'#B0C9BF',.25)
    zebra=sh.union_all([sh.geometry.shape(q['geometry'])for q in features if q['properties']['kind']=='crossing'])
    for j,i in enumerate([0,1,2,3,76,77,78,79]):
        node=plan['nodes'][i];x,y=xy(node['x'],node['y'])
        title=f'J{i+1:03}';lower=j<4
        key=node['lower']if lower else node['ramps'][0]
        x0=13+(j%4)*99.55;y0=46+(j//4)*112
        w=95.37;h=74.80
        p.rect(x0,y0-9,15,6.4,TEAL if lower else'#335C78',r=1)
        p.label(x0+7.5,y0-5.82,title,3.63,white,'No')
        p.label(x0+18,y0-5.82,key+'    '+('下层路口'if lower else'引道落地'),4.26,INK,'Bold','left')
        p.label(x0+w,y0-5.82,' / '.join(network.rn(q)for q in node['roads']),3.24,TEAL,'HZ','right')
        p.c.saveState();p.clip(x0,y0,w,h)
        s=2.83 if lower else 3.18
        p.rect(x0,y0,w,h,'#E9F0E3')
        p.c.translate(x0+w*.5-x*s,y0+h*.5-y*s);p.c.scale(s,s)
        clip=box(x-w/s/2-1,y-h/s/2-1,x+w/s/2+1,y+h/s/2+1)
        def fill(g,tone):
            if not g.intersects(clip):return
            path=p.c.beginPath()
            for l in sh.get_parts(g.intersection(clip)):
                if l.geom_type!='Polygon':continue
                for ring in [l.exterior,*l.interiors]:
                    for n,(a,b)in enumerate(ring.coords):
                        (path.lineTo if n else path.moveTo)(a,b)
                    path.close()
            p.shape(tone,None,0)
            p.c.drawPath(path,fillMode=0,fill=1,stroke=0)
        fill(surface.buffer(1.52),'#FBF9ED');fill(surface,'#677F88')
        fill(over,'#9FCEDF');fill(over.intersection(surface),'#477C94')
        fill(zebra,white);fill(foot,rust)
        if lower:
            lines=[LineString(roadturn(node,node['arms'][index],node['arms'][end])[1])for index,end in ((0,2),(1,3),(2,3))]
            for line in lines:
                p.line(list(line.coords),deep,.42)
                p.line(list(line.coords),green,.23)
        else:
            gate=next(g for g in network.portals(plan)if g['key']==key)
            line=gate['course']
            p.c.saveState();p.c.setStrokeAlpha(.58)
            p.line(list(line.coords),deep,1.89)
            p.c.restoreState()
            p.line(list(line.coords),green,.2,[.77,.55])
            flank=1 if right(gate['u'])@gate['v']>0 else -1
            for turn,side in [(-1,flank),(1,-flank)]:
                points=gateturn(gate,turn,side)
                p.line(points.tolist(),deep,.42);p.line(points.tolist(),green,.24)
        p.c.restoreState();p.rect(x0,y0,w,h,None,'#A3BBB0',.22)
        if lower:
            distance=min(t[-1]for t in cross if t[0]==title)
            text=f'最近横道白纹距支承 {distance:.2f} mm'
            detail='下层按信号分向通行。上层车辆不在这里转弯。'
        else:
            line=next(v for v in slips if v[0]==title)
            text=f'共享通道净宽折算 {line[2]:.2f} m'
            detail='主路双向交替，坡道进出分时，行人单独放行。'
        p.label(x0,y0+h+6.15,text,3.98,INK,'Bold','left')
        p.label(x0,y0+h+13.04,detail,3.23,muted,'HZ','left')
    p.line([(13,254),(407,254)],'#B0C9BF',.25)
    bottom=[
      ('下层横道','235 组白纹均无引道接地压纹。12 组位于投影下。','引道桥洞离纸面至少 4.75 mm，双层桥面净距 3.75 mm。'),
      ('低端交替通行','底图白箭头沿主街，黄箭头接坡道。黄色叉号处切勿停留。','短段出口清空再放行。坡面厚度为打印简化，不代表真实高差。'),
      ('测试范围','按 4.8 × 2.1 m 小客车、6 m 转弯半径试走 72 条轨迹。','图上仅示部分路径。未核定货车轨迹、通行能力或工程安全。')]
    for j,(title,a,b)in enumerate(bottom):
        xx=13+j*133.
        p.label(xx,262,title,4.08,TEAL,'Bold','left')
        p.label(xx,270,a,3.25,INK,'HZ','left',127)
        p.label(xx,276.3,b,3.25,INK,'HZ','left',127)
    p.label(13,287,'数据源    /    08 盘独立 3MF 与 STL、底图横道矢量、J001–J004 和 J077–J080 的示意车道。所有图块均放大。',3.17,muted,'HZ','left')
    p.label(407,287,'R3     /     01',3.47,TEAL,'No','right')
    p.end();p.c.save()
    doc=PdfReader(str(output))
    assert len(doc.pages)==1
    assert all(k in doc.pages[0].extract_text()for k in ARMS)


def audit(trial=False):
    WORK.mkdir(parents=True,exist_ok=True)
    plan,_,(_,_,surface),_=network.streets()
    surface=warp(surface.simplify(.042,preserve_topology=True))
    contacts,obstacles,arms=physical(trial)
    foot=sh.union_all(list(contacts.values()))
    block=sh.union_all(list(obstacles.values()))
    over=sh.union_all(list(arms.values()))
    cross=[];arrows=[];motions=[];slips=[]
    features=[]
    def add(kind,id,geom,**props):
        features.append({'type':'Feature','properties':dict(kind=kind,id=id,**props),'geometry':sh.geometry.mapping(geom)})
    for k,g in contacts.items():
        # The low toe is an entry to the carriageway, not a bridge above it.
        dry=surface.difference(roadfix.end_point(k).buffer(18))
        assert obstacles[k].distance(dry)>.87,(k,obstacles[k].distance(dry))
        add('ramp_foot',k,g)
        add('ramp_outline',k,arms[k])
    for i,n in enumerate(plan['nodes']):
        label=f'J{i+1:03}'
        for a in n['arms']:
            if a['crossing']:
                bars=crossing(a);x,y=bars.centroid.coords[0]
                hit=bars.intersection(foot).area
                overlap=bars.intersection(over).area/bars.area
                clear=bars.distance(block)
                assert hit<.00001 and clear>.45,(label,clear)
                cross.append([label,network.rn(a['road']),round(x,4),round(y,4),round(bars.area,5),
                              round(hit,6),round(overlap*100,3),round(clear,4)])
                add('crossing',label,bars,road=a['road'])
        if not n.get('lower'):continue
        assert len(n['arms'])==4
        for j,h in permutations(range(4),2):
            a,b=n['arms'][j],n['arms'][h]
            kind,path=roadturn(n,a,b)
            g=sweep(path)
            assert g.within(surface) and g.distance(block)>.35,(label,j,h)
            motions.append([label,n['lower'],j+1,h+1,kind,round(g.distance(block),3),round(g.distance(surface.boundary),3)])
            add('lower_path',label,LineString(path),route=kind,origin=j+1,destination=h+1)
    gates=list(network.portals(plan))
    assert len(gates)==4 and len(cross)==235 and len(motions)==48
    for gate in gates:
        key=gate['key'];label=gate['id']
        path=gate['course']
        g=sweep(np.array(path.coords))
        assert g.within(surface) and g.distance(block)>.35,label
        for j,h in [(1,2),(2,1)]:
            motions.append([label,key,j,h,'主路交替直行',round(g.distance(block),3),round(g.distance(surface.boundary),3)])
        add('alternate_lane',label,path)
        clear=2*min(path.distance(block),path.distance(surface.boundary))*M
        assert clear>3.2,(label,clear)
        slips.append([label,key,round(clear,3),round(g.distance(block),3),round((path.length-21.16)*M,3)])
        street=surface.union(arms[key])
        for turn,side in [(-1,-1),(-1,1),(1,-1),(1,1)]:
            path=gateturn(gate,turn,side);g=sweep(path)
            assert g.within(street)and g.intersects(arms[key]),label
            j,h=(3,2+min(side,0)) if turn==1 else (2+min(side,0),3)
            kind='下匝道'if turn==1 else'上匝道'
            motions.append([label,key,j,h,kind,'转接坡面',round(g.distance(street.boundary),3)])
            add('ramp_path',label,LineString(path),route=kind,origin=j,destination=h)
    assert len(motions)==72
    traffic=[alternate(g,i,gates)for g,w,sw,i in PATHS]
    centre=sh.union_all(traffic)
    assert centre.distance(block)>1.15,centre.intersection(block)
    for (path,w,sw,index),actual in zip(PATHS,traffic):
        add('street',index,actual)
    for i,(c,h)in enumerate(network.keep_clear(plan)):
        x,y=c;u,v=h
        mark=sh.union_all([LineString([(x-i*.93*u+s*i*.52*v,y-i*.93*v-s*i*.52*u)for i in [-1,1]])for s in [-1,1]]).buffer(.1175)
        assert mark.within(surface) and mark.distance(block)>.5
        add('keep_clear',i+1,mark)
    assert len(plan['short'])==6
    def table(file,head,rows):
        (WORK/file).write_bytes(csvbytes([head,*rows]))
    table('Crossings.csv',['路口','道路','中心X_mm','中心Y_mm','白纹总面积_mm2','接地压纹_mm2','上方投影百分比','至实墙净距_mm'],cross)
    table('Movements.csv',['编号','引道','起点序号','终点序号','走法','距引道实体_mm','距路缘_mm'],motions)
    table('Gates.csv',['路口','接线','最小共享通道_m','车身距实体_mm','偏绕增程_m'],slips)
    table('KeepClear.csv',['路口一','路口二','共用道路','间距_m','处理'],
          [[f"J{e['source']+1:03}",f"J{e['target']+1:03}",network.rn(e['road']),round(e['free_mm']*2,3),'共用横道，出口清空再进入，短段禁停']for e in plan['short']])
    (WORK/'StreetVectors.json').write_text(json.dumps(dict(type='FeatureCollection',features=features),ensure_ascii=False,separators=(',',':')),encoding='utf8')
    result=dict(source='trial'if trial else'export',crossings=len(cross),stripesCoveredMm2=sum(r[5]for r in cross),
         overflown=sum(r[6]>0 for r in cross),closestStripeMm=min(r[7]for r in cross),
         gateMinimumTravelWidthM=min(r[2]for r in slips),lowerMoves=48,rampMoves=24,
         offsetCenterlineOverlapMm=round(centre.intersection(block).length,6),
         minimumUnderpassHeightMm=roadfix.UNDER,minimumFootingDistanceMm=round(min(
           obstacles[k].distance(surface.difference(roadfix.end_point(k).buffer(18)))for k in ARMS),4),
         shortLinks=len(plan['short']),vehicleM=[CAR_WIDTH,CAR_LENGTH],turnRadiusM=RADIUS)
    result.update(bridge_projection(foot))
    proof(plan,features,cross,slips,surface,foot,over)
    (WORK/'RoadCheck.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    if not trial:
        from shutil import copyfile
        copyfile(WORK/'Road-Proof.pdf',OUT/'Maps/Road-Proof.pdf')
        dst=OUT/'Planning'
        dst.mkdir(exist_ok=True)
        for f in ['RoadCheck.json','Crossings.csv','Movements.csv','Gates.csv','KeepClear.csv','StreetVectors.json']:
            copyfile(WORK/f,dst/f)
    print(result)
    return result


if __name__=='__main__':
    audit('--trial'in sys.argv)
