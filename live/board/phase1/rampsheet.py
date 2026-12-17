"""首期双层桥附属纸件。四条直引道共用一张 A4，纸样与定位均不缩放。"""
import math
from shapely.geometry import LineString, Point

import plan
import rampmarks

CODES=('T2W','T2E','T5W','T5E')

def upper_bus(b):
    """Read the actual through service, never infer it from bridge numbering."""
    assert b['upperConnected'] and b['upperBus'] and b['lowerAccess']=='bank' and b['upperAccess']=='through'
    crossing=LineString([(b['x']+s*b['w']/2,b['y']) for s in (-1,1)])
    matches=[name for (name,_),path in zip(plan.SERVICES,plan.BUS,strict=True)
             if LineString(path).buffer(.001).covers(crossing)]
    assert len(matches)==1,(b['id'],matches)
    return matches[0]


def cut_length(r):
    return round(r['sheetLength'],1)


def routes():
    """Validate the one-fold template against the actual four landings."""
    entries=plan.DATA['approaches']
    assert entries==plan.APPROACHES and len(entries)==4
    by_id={r['id']:r for r in entries}
    assert set(by_id)==set(CODES)
    assert plan.DATA['upperConnected'] and plan.N==1200
    for code in CODES:
        r=by_id[code]
        b=next(b for b in plan.BRIDGES if b['id']==r['bridge'])
        assert b['id']==code[:2] and b['h']==6.6 and b['deckThickness']==.8
        assert (r['flat'],r['run'],r['grade'])==(15,110,.06)
        assert b['approachLength']==r['flat']+r['run'] and b['rampLength']==r['run']
        assert (r['width'],r['lanes'],r['laneWidth'])==(15,4,2.75)
        sign=-1 if code.endswith('W') else 1
        x=b['x']+sign*b['w']/2
        y=b['y']
        end=x+sign*b['approachLength']
        a,f,c=r['points']
        expected=((x,y,b['h']),(x+sign*r['flat'],y,b['h']),(end,y,0))
        assert all(math.dist(got,want)<.001 for got,want in zip((a,f,c),expected)),code
        assert abs(r['sheetLength']-math.dist(a,f)-math.dist(f,c))<.00051 and cut_length(r)==125.2
        assert math.isclose((f[2]-c[2])/r['run'],r['grade'])
        dx,dy,dz=r['padSize']
        support,=r['supports']
        assert (dx,dy,dz)==(2,13,5.8) and support['width']==dy
        assert (support['x'],support['y'],support['z'])==(f[0]-sign*dx/2,y,b['h'])
        assert math.isclose(dz+b['deckThickness'],support['z']) and math.isclose(math.cos(support['a']),sign)
        pad=plan.rect(support['x'],support['y'],dx,dy)
        footprint=plan.rect((x+end)/2,y,b['approachLength'],r['width'])
        assert all(pad.disjoint(poly) for road,poly in zip(plan.ROADS,plan.ROAD_POLYS,strict=True)
                   if road.get('link')!=b['id']),code
        assert all(footprint.distance(Point(*xy))>1.95 for xy in plan.STOPS),code
        assert all(footprint.disjoint(plan.footprint(dict(bay,a=0))) for bay in plan.BAYS),code
        assert 0<min(x,end)<max(x,end)<plan.W and r['width']/2<y<plan.H-r['width']/2
        assert (max(x,end)<plan.SEAM if sign<0 else min(x,end)>plan.SEAM)
        assert any(q.get('link')==b['id'] and LineString(q['points']).distance(Point(c[:2]))<.001
                   for q in plan.ROADS),(code,'坡底未接入板内道路')
        yield r


def _toe_arrows(p,x,y,west,lane_width):
    """坡脚前的分向预告，两岸共用同一组标线，西板转半圈。"""
    from drawing import WHITE,arrow
    p.c.saveState()
    p.c.translate(x,y)
    if west:p.c.rotate(180)
    for path,width,head in rampmarks.arrows(lane_width):
        if len(path)>2:p.line(path[:-1],WHITE,width)
        arrow(p,*path[-2],*path[-1],WHITE,width,head)
    p.c.restoreState()


def strips(p,ramps):
    from drawing import INK,TEAL,RUST,WHITE
    from maps import lanes,directions
    p.section(45,'01   原大下料    /    四条同形','北向上，橙色虚线只压折痕。右侧小框各描一组底垫。')
    x=34
    for j,r in enumerate(ramps):
        y=60+j*24
        west=r['id'].endswith('W')
        cut=cut_length(r)
        width=r['width']
        fold=x+cut-r['flat'] if west else x+r['flat']
        p.text(12,y-.6,r['id'],4,'num',INK)
        p.text(12,y+5,('西板' if west else '东板'),3,'bold',TEAL)
        lanes(p,x,y,cut)
        for u in (x+31,x+cut-31):
            directions(p,dict(r,y=y,lanesPerDeck=r['lanes']),u)
        _toe_arrows(p,x if west else x+cut,y,west,r['laneWidth'])
        p.line([(fold,y-9),(fold,y+9)],WHITE,.48)
        p.line([(fold,y-9),(fold,y+9)],RUST,.31,[1.25,.7])
        p.rect(x,y-width/2,cut,width,None,INK,.16)
        p.text(x,y-8.55,'坡底' if west else '桥端',2.6,'bold',TEAL)
        p.text(x+cut,y-8.55,'桥端' if west else '坡底',2.6,'bold',TEAL,'right')
        # Long edge across the lanes, same orientation as installed.
        dx,dy,_=r['padSize']
        p.rect(172,y-dy/2,dx,dy,'#FFEBD5',INK,.15)
        p.text(178,y-.45,'底垫 '+str(j+1),2.96,'bold',RUST)
        p.text(178,y+4.7,f'{dy} × {dx}',2.95,'num',INK)


def setting_out(p,r):
    from drawing import INK,MUTE,TEAL,RUST,WASH,arrow
    x=39
    FLAT,RUN,RISE=r['flat'],r['run'],r['points'][0][2]
    PAD=abs(r['supports'][0]['x']-r['points'][0][0])
    dx,dy,dz=r['padSize']
    p.section(151,'02   定位底样    /    勿剪','以东板为例。西板反向量，底垫位置也跟着翻转。')
    p.rect(x,160,FLAT+RUN,15,WASH,TEAL,.2)
    p.rect(x+PAD-dx/2,167.5-dy/2,dx,dy,'#F7C194',RUST,.18)
    p.line([(x+FLAT,158),(x+FLAT,176)],RUST,.24,[1,.7])
    p.text(x-3,169,'桥端',3.1,'bold',TEAL,'right')
    p.text(x+FLAT+RUN+3,169,'坡底',3.1,'bold',TEAL)
    for left,right,label in [(x,x+FLAT,'15'),(x+FLAT,x+FLAT+RUN,'水平投影 110')]:
        mid=(left+right)/2
        p.text(mid,157.5,label,2.9,'bold',INK,'center')
        arrow(p,mid,168,left+.5,168,TEAL,.25,1.4)
        arrow(p,mid,168,right-.5,168,TEAL,.25,1.4)
    p.text(12,182,'橙框为底垫，中心距桥端 14 mm，长边垂直车道，两侧各退 1 mm。先试摆，勿压滨河路。',3.1,'cn',MUTE)
    p.section(193,'03   侧面    /    一道折痕','水平原大，竖向放大 3 倍    ·    路面高 6.6，坡度 6%')
    base=222
    top=base-3*RISE
    p.line([(x-22,base),(x+FLAT+RUN+14,base)],INK,.28)
    p.rect(x-22,top,22,2.4,INK)
    p.rect(x+PAD-dx/2,base-3*dz,dx,3*dz,'#F7C194',RUST,.16)
    p.polygon([(x,top),(x+FLAT,top),(x+FLAT+RUN,base),(x+FLAT+RUN-12,base),
               (x+FLAT,top+2.4),(x,top+2.4)],TEAL)
    p.text(x-11,200,'上层',3,'bold',INK,'center')
    p.text(x+FLAT,200,'折',3,'bold',RUST,'center')
    p.text(78,202,'斜坡纸长约 110.2 mm',3.15,'bold',TEAL)
    p.text(45.5,217,'岸路',2.65,'bold',MUTE,'center')
    p.text(58,218,'底垫高 5.8',2.95,'bold',RUST)
    p.text(184,218,'贴地接路',3.1,'bold',TEAL,'right')


def generate():
    from drawing import Book,INK,TEAL
    ramps=list(routes())
    path=plan.OUT/'pdf'/'Silverville-Ramps.pdf'
    path.parent.mkdir(parents=True,exist_ok=True)
    p=Book(path,'Silverville 1∶1200 四条上层引道')
    services='，'.join(upper_bus(b)+' 走 '+b['id'] for b in plan.ARTERIALS)
    p.head('双层桥上层引道   /   只折一次',f'每条展开 {cut_length(ramps[0])} × 15 mm，落板长 125 mm。每向两车道。白箭头预告坡脚外路口转向。{services}。',
           'RAMPS','1∶1200    /    原大单面    ·    单位 mm')
    strips(p,ramps)
    setting_out(p,ramps[1])
    for j in (0,2):
        west,east=ramps[j:j+2]
        y=230+7*j/2
        p.text(12,y,west['bridge']+'    Y '+plan.fmt(west['points'][0][1]),3.1,'bold',INK)
        for k,r in enumerate((west,east)):
            xs=' → '.join(plan.fmt(pt[0]) for pt in r['points'])
            p.text(59+71*k,y,f"{r['id']}    X   {xs}",3.06,'cn',TEAL)
    p.text(12,243,'整图从左上角量，X 依次为桥端、折线、坡底。两岸均在板内接地，四条引道都不跨中缝。',3,'cn',INK)
    p.note(249,'贴背卡，从桥端量 15 mm 轻压一道折痕，长段向下弯','纸面加背卡厚约 0.8 mm。底垫用 5 mm 泡沫叠 0.8 mm 卡片，贴在折线靠桥的一侧。桥端对齐上层，用可移胶带搭接。坡底背卡削薄贴平。拆板前揭胶带，引道留在本板。',height=24)
    p.foot('先量 50 mm 校准尺。四条都用纸板，免 3D 打印。',True)
    assert p.c.getPageNumber()==2
    p.c.save()
    return 1


if __name__=='__main__':
    print('Ramps A4',generate())
