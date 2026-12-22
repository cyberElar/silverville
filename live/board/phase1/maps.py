"""Print the same vector artwork as a full plan, two centered A2 sheets or 12 A4 tiles."""
from pathlib import Path
import math
import pypdfium2 as pdfium
import rampsheet
import noisescreen
from shapely import get_parts
from shapely.geometry import Polygon,Point,LineString,box
from network import frontage_walks, slope_masks
from drawing import paper, INK, TEAL, MUTE, WHITE, RUST, BLUE, fit, ruler, arrow, mix
from supplies import part_name
from plan import (PARK_PADS,ARTERIALS,BAYS,NAME, DATA, W,H, TEMP, OUT, AREA, PARTS,CAT,ISLAND,CHANNEL,BRIDGES,RESERVE, MICRO,FARMS,
                  WIND, PITCHES, ROADS, ROAD,FOOT,DECKS,GRID,BUS,TRAILS,STOPS,RIVER_HOMES,outline,
                  bank,banks,loop,side,local,prepare)

PDF=OUT/'pdf'
PDF.mkdir(parents=True,exist_ok=True)
PAPER='#EFEDE3'
GRASS='#B7CE96'
RIVER='#65B8C3'
STREET='#A1AAAA'
CARD='#DCA571'
LEVEL='#215A80'
SLOPE='#AD5021'
BANK_EXIT='#064D42'

def cross(p,x,y,size,c):
    p.rect(x-size/2,y-size/7,size,size/3.5,c)
    p.rect(x-size/7,y-size/2,size/3.5,size,c)

def pitch(p,poly):
    x,y,X,Y=poly.bounds
    w,d=X-x,Y-y
    p.rect(x-2,y-2,w+4,d+4,'#6A9C77')
    for j in range(0,8,2):p.rect(x+j*w/8,y,w/8,d,'#609574')
    p.rect(x,y,w,d,None,WHITE,.48)
    p.line([((x+X)/2,y),((x+X)/2,Y)],WHITE,.46)
    p.dot((x+X)/2,(y+Y)/2,6.3,None,WHITE,.43)
    p.dot((x+X)/2,(y+Y)/2,.53,WHITE)
    for left in (x,X-14):p.rect(left,y+12,14,d-24,None,WHITE,.42)

def distribution(p,line):
    p.line(line,'#C36729',.65,[1.6,1.3])

def transport(p,*,projection=False,model=False):
    for line in GRID:distribution(p,line)
    for x,y in DATA['nodes']:p.dot(x,y,1.2,WHITE,'#C36729',.5)
    p.c.saveState()
    if projection or model:
        # U1/U3 pass above the local T junctions. Don't paint a through bus
        # lane on the lower road or underneath the ramp meshes.
        mask=p.c.beginPath()
        mask.rect(0,0,W,H)
        for b in ARTERIALS:
            ends=[a['points'][2 if model else 1][0] for a in DATA['approaches'] if a['bridge']==b['id']]
            mask.rect(min(ends),b['y']-7.5,max(ends)-min(ends),15)
        p.c.clipPath(mask,stroke=0,fill=0,fillMode=0)
    for line in BUS:
        p.line(line,'#FFFDEF',1.72)
        p.line(line,'#007F77',.9)
    p.c.restoreState()
    for x,y in STOPS:
        p.dot(x,y,1.6,WHITE,'#007F77',.7)

def lanes(p,x,y,w):
    # 18 m overall. Four 3.3 m traffic lanes, two 0.6 m buffers and 1.8 m footways.
    p.rect(x,y-7.5,w,15,'#F3E6C8')
    p.rect(x,y-6,w,12,'#94B4A7')
    p.rect(x,y-5.5,w,11,'#697F83')
    for n in [-1,1]:
        p.line([(x,y+n*.19),(x+w,y+n*.19)],'#FFD18A',.21)
        p.line([(x,y+n*2.75),(x+w,y+n*2.75)],WHITE,.24,[3,1.8])
        p.line([(x,y+n*5.41),(x+w,y+n*5.41)],WHITE,.22)

def directions(p,b,x):
    # Four lanes in plan. Each deck has the same two lanes per direction.
    for sign in (-1,1):
        for lane in range(b['lanesPerDeck']//2):
            v=b['y']+sign*(lane+.5)*b['laneWidth']
            arrow(p,x-sign*2.3,v,x+sign*2.3,v,WHITE,.34,1.34)

def bridge_sign(p,b,x,y,route):
    n=b['lanesPerDeck']
    assert b['levels']==2 and n==b['lanes']==4 and b['totalLanes']==2*n
    p.rect(x-7.2,y-7,14.4,14,WHITE,INK,.24,.7)
    p.rect(x-7.2,y-7,14.4,3.45,INK)
    p.text(x,y-4.45,b['id']+' 双层桥',2.43,'bold',WHITE,'center')
    p.text(x,y-1.35,f'上层{n}车道',2.23,'bold',RUST,'center')
    p.text(x,y+1.05,route+'  直行公交',2.03,'bold',RUST,'center')
    p.rect(x-7,y+1.63,14,5.15,'#DBEFE7')
    p.text(x,y+3.85,f'下层{n}车道',2.23,'bold',INK,'center')
    p.text(x,y+6.25,'转入滨河路',2.03,'bold',TEAL,'center')

def bridge_key(p):
    # Two separate plan strips in the unused space west of F1. No cut lines.
    arm=DATA['approaches'][0]
    routes=' / '.join(rampsheet.upper_bus(b) for b in ARTERIALS)
    p.rect(109,10,76,43,'#FCFCF4',INK,.24,1.4)
    p.text(113,16,'T2 / T5   每层双向各两车道',3.1,'bold',INK)
    p.text(181,16,'示意',2.4,'cn',MUTE,'right')
    p.line([(121,23),(136,23)],LEVEL,1.8)
    p.line([(114,23),(121,23)],SLOPE,1.8,[1.7,1.2])
    p.line([(136,23),(143,23)],SLOPE,1.8,[1.7,1.2])
    for x in (114,143):p.dot(x,23,1.12,WHITE,SLOPE,.45)
    p.text(148,24,'上层直行   '+routes,2.85,'bold',LEVEL)
    for x in (119,138):p.line([(x,28),(x,36)],STREET,2.6)
    p.line([(119,32),(138,32)],INK,1.45)
    for x in (119,138):
        for s in (-1,1):arrow(p,x,32,x,32+s*3.9,INK,.43,1.45)
    p.text(148,33,'下层转入两岸滨河路',2.85,'bold',INK)
    p.line([(113,38),(181,38)],'#C6D7CC',.23)
    p.text(113,43,f"引道投影    平挑 {arm['flat']:g} mm  +  直坡 {arm['run']:g} mm",2.92,'bold',INK)
    p.rect(113,46,2,3,'#F8DCAC',RUST,.2)
    p.text(117,48.5,'底垫',2.65,'bold',RUST)
    p.line([(132,47.6),(140,47.6)],SLOPE,.38,[1.6,.6,.32,.6])
    p.text(142,48.5,'折线',2.65,'bold',SLOPE)
    p.dot(157,47.6,.9,WHITE,SLOPE,.48)
    p.text(160,48.5,'坡脚接地',2.65,'bold',SLOPE)

def _bank_markings(p,points,width,dist,flat,half,car_half):
    """底图下层丁字口。局部 X 从桥端向坡脚，Y 正向为出桥车的右侧。"""
    bank=LineString(points)
    # 只在平挑下补两处路角，保留底垫、折线和坡旁步道。
    road=bank.buffer(width/2).union(box(0,-car_half,dist,car_half))
    rounded=road.buffer(3.8).buffer(-3.8)
    corners=rounded.difference(road).intersection(box(0,-half+.15,flat,half-.15))
    for part in get_parts(corners):
        if part.geom_type=='Polygon' and part.area>.001:
            p.polygon(outline(part),STREET)
    # 平挑会遮住原有的左右转箭头。在露出的滨河路接收车道上续画方向。
    for turn in (-1,1):
        path=[]
        for offset in (9.30,10.1,10.9,11.7,12.45):
            v=turn*offset
            hit=bank.intersection(LineString([(0,v),(flat,v)]))
            assert hit.geom_type=='Point' and not hit.is_empty
            path.append((hit.x-turn*width/4,v))
        p.line(path[:-1],BANK_EXIT,.43)
        arrow(p,*path[-2],*path[-1],BANK_EXIT,.43,1.32)

def approach(p,a,b,route,printable,model):
    # One flat overhang, one straight slope. The ground plan measures 125 mm,
    # not the developed length of the paper strip.
    (x,y,_),(fold,_,_),(toe,_,_)=a['points']
    s=-1 if a['id'].endswith('W') else 1
    flat,length,half=s*(fold-x),s*(toe-x),a['width']/2
    strip=box(x,y-half,toe,y+half)
    assert strip.disjoint(CHANNEL) and all(strip.disjoint(q) for q in FOOT.values()),a['id']
    pad,=a['supports']
    pw,pd,ph=a['padSize']
    pad_x=s*(pad['x']-x)
    assert pad_x+pw/2==flat and pad['y']==y,a['id']
    assert pd==pad['width'] and ph==b['deckRise'] and b['upperBus'],a['id']
    # Draw in a local frame facing out from the bridge. A half-turn also
    # keeps right-hand traffic correct at the west abutments.
    span=LineString([(x,y),(fold,y)])
    # Follow the actual four-lane links to the outer intersections. A
    # diagonal side street meeting the toe is not the end of that link.
    run=max(s*(u-toe) for r in ROADS if r.get('link')==b['id'] for u,v in r['points'])
    assert run>=0,a['id']
    end=Point(toe+s*run,y)
    crossings=[]
    junction=0
    curbs={}
    for r in ROADS:
        if r['kind']!='road' or r.get('link'):continue
        line=LineString(r['points'])
        hit=span.intersection(line)
        if not hit.is_empty and hit.geom_type=='Point':crossings.append((s*(hit.x-x),r))
        if line.distance(end)<.05:
            junction=max(junction,r['width']/2)
            for side in (-1,1):
                if line.distance(Point(end.x,y+s*side*half))<.05:
                    curbs[side]=r['width']/2
    assert len(crossings)==1,(a['id'],crossings)
    dist,street=crossings[0]
    p.c.saveState()
    p.c.translate(x,y)
    if s<0:p.c.rotate(180)
    # Only the short link beyond the toe is at grade on the outer side.
    car_half=a['lanes']*a['laneWidth']/2
    if printable or model:
        # 两侧横街宽度不同。仅把窄侧路面底色接到路口，分道线仍止于宽侧路缘。
        assert set(curbs)=={-1,1} and run>=junction,a['id']
        for side,curb in curbs.items():
            if curb<junction:
                p.rect(length+run-junction-.03,min(0,side*car_half),
                       junction-curb+.11,car_half,STREET)
    if run>junction:lanes(p,length,0,run-junction)
    # The lower deck ends at the bank street. Restore its curved alignment
    # through the junction and show the left and right turns separately.
    lanes(p,0,0,dist)
    bank_points=[(s*(u-x),s*(v-y)) for u,v in street['points']]
    p.c.saveState()
    p.c.clipPath(p.path([(0,-half),(flat,-half),(flat,half),(0,half),(0,-half)]),stroke=0,fill=0)
    p.line(bank_points,STREET,street['width'])
    p.c.restoreState()
    if printable or model:
        _bank_markings(p,bank_points,street['width'],dist,flat,half,car_half)
    for lane,turn in [(1.375,-1),(4.125,1)]:
        bend=dist-1.7*turn
        p.line([(1,lane),(bend,lane)],INK,.45)
        arrow(p,bend,lane,bend,turn*5.8,INK,.45,1.36)
    for lane in (-1.375,-4.125):arrow(p,5.5,lane,1,lane,WHITE,.33,1.24)
    # No painted upper roadway under the physical or 3-D ramp.
    if not model:
        if printable:
            p.rect(pad_x-pw/2,-pd/2,pw,pd,'#F8DCAC',RUST,.22)
            p.line([(flat,-half),(flat,half)],SLOPE,.32,[1.6,.6,.32,.6])
        else:
            # The overview looks down on the uninterrupted top deck. The
            # registration and model base instead show the turns underneath.
            for k in (-1,1):
                p.line([(dist-4,k*8.1),(dist+4,k*8.1)],'#405857',.95)
            lanes(p,0,0,length)
            for u in (7.5,37,73,99):directions(p,dict(b,y=0),u)
        for k in (-1,1):
            p.line([(0,k*half),(flat,k*half)],LEVEL,.55 if printable else 1,[3,1] if printable else None)
            p.line([(flat,k*half),(length,k*half)],SLOPE,.45 if printable else 1,[1.65,1.1])
            p.dot(length,k*half,.9,WHITE,SLOPE,.48)
        if printable:p.line([(length,-half),(length,half)],SLOPE,.24)
    p.c.restoreState()
    if not model:
        # Inside the strip, away from buildings, the bus line and tile joins.
        cx=toe-10*s
        p.rect(cx-8.6,y-5.1,17.2,3.7,WHITE,SLOPE,.2,.55)
        p.text(cx,y-2.46,a['id']+' 坡脚',2.32,'bold',SLOPE,'center')
        if printable:
            mid=(fold+toe)/2
            p.text(mid,y-2.42,route+'  上层直行',2.46,'bold',TEAL,'center')
            p.text(mid,y+4.31,f"直坡投影 {a['run']:g} mm   /   {a['grade']:.0%}",2.34,'bold',SLOPE,'center')

def loading_bay(p,b):
    # Work in the long direction of the bay. Keep the ID inside its first
    # space, clear of the y=380 tile join that bisects the west bay.
    w,d=b['w'],b['d']
    length,width=max(w,d),min(w,d)
    step=length/b['places']
    p.c.saveState()
    p.c.translate(b['x'],b['y'])
    if d>w:p.c.rotate(90)
    p.c.translate(-length/2,-width/2)
    p.rect(0,0,length,width,'#DAB571',INK,.15)
    for j in range(b['places']):
        p.rect(j*step+.32,.27,step-.64,width-.54,None,WHITE,.19)
    p.text(step/2,width/2+.65,b['id'],1.83,'num',INK,'center')
    p.c.restoreState()

def approaches(p,printable,model):
    # Validate all four plan profiles against the same one-fold template.
    ramps=list(rampsheet.routes())
    for b in ARTERIALS:
        route=rampsheet.upper_bus(b)
        for a in ramps:
            if a['bridge']==b['id']:approach(p,a,b,route,printable,model)
        x,y=(447,151.5) if b['id']=='T2' else (437.5,342)
        sign=box(x-7.2,y-7,x+7.2,y+7)
        assert all(sign.distance(LineString([(s['x1'],s['y']),(s['x2'],s['y'])]))>s['foot']
                   for s in DATA['noiseScreens'])
        assert sign.disjoint(ROAD) and all(sign.disjoint(q) for q in FOOT.values()),b['id']
        assert all(sign.distance(LineString(t))>1.6 for t in TRAILS),b['id']
        bridge_sign(p,b,x,y,route)
    for b in BAYS:loading_bay(p,b)

def deck(p,b):
    x,y,w,d=b['x']-b['w']/2,b['y']-b['d']/2,b['w'],b['d']
    walk=b['id'].startswith('T3')
    p.rect(x,y,w,d,CARD if walk else STREET,INK,.2)
    if b.get('lanes')==4:
        lanes(p,x,b['y'],w)
        return
    if b['id']=='T6':
        for j in range(1,int(w),3):p.rect(x+j,y+.8,1,d-1.6,'#585C5F')
        for j in [2,d-2]:p.rect(x,y+j,w,.6,WHITE)
    elif walk:
        for j in range(1,int(w)):p.line([(x+j,y+.5),(x+j,y+d-.5)],'#AD6B36',.11)
        for v in (y,y+d-.8):p.rect(x,v,w,.8,'#955E38')
    else:p.line([(x,y+d/2),(x+w,y+d/2)],WHITE,.5,[3,3])
    for j in [.5,d-.5]:p.line([(x,y+j),(x+w,y+j)],WHITE,.32)

def pv(p,x,y,w,d):
    p.rect(x,y,w,d,'#AAC693',INK,.2)
    rows=round((d-4)/6.85);cols=2 if w<70 else 3
    step=(d-4)/rows;q=(w-5)/cols
    for row in range(rows):
        for col in range(cols):
            xx=x+3.3+q*col;yy=y+2+step*(row+.18)
            width=q-1.6;depth=.64*step
            p.rect(xx,yy,width,depth,'#335B7D','#183D54',.12)
            for n in range(1,8):
                u=xx+n*width/8;p.line([(u,yy),(u,yy+depth)],'#82B6D2',.16)
            p.line([(xx,yy+depth*.5),(xx+width,yy+depth*.5)],'#C8DFE7',.14)

def registration(p,b):
    i,k,w,d=b['id'],b['key'],b['w'],b['d']
    # The first A4 row ends at Y=190 mm. Keep these labels inside their
    # unrotated footprints on the shared map, without moving any cut lines.
    at_cut=b['a']==0 and abs(b['y']-190)<=1
    p.c.saveState();p.c.translate(b['x'],b['y']);p.c.rotate(-math.degrees(b['a']))
    col=CAT[k]['color']
    p.rect(-w/2,-d/2,w,d,mix(col,WHITE,.81),INK,.18)
    if k=='R':
        for n,member in enumerate(b['members']):
            u=-w/2+n*4.5
            if n:p.line([(u,-d/2),(u,d/2)],TEAL,.14)
            if at_cut and i=='L15':
                # Each 4.5 mm bay has room for a horizontal ID below the join.
                p.text(u+2.25,2.45,member,1.6,'num',INK,'center')
            else:
                p.c.saveState();p.c.translate(u+2.9,1.25);p.c.rotate(-90)
                p.text(0,0,member,1.65,'num',INK,'center');p.c.restoreState()
        p.dot(-w/2+.55,-d/2+.57,.32,INK)
        p.text(0,-1.9,i,1.45,'num',TEAL,'center')
    else:
        if k=='E2':pv(p,-w/2,-d/2,w,d)
        if k in ('D','P8'):
            baseline=2.55 if at_cut and i in ('D108','D109') else .6
            p.text(0,baseline,i,1.94,'num',INK,'center')
            p.line([(-1.05,-2.35),(1.05,-2.35)],col,.38)
        else:
            if k=='E2':p.rect(-17,-6.7,34,13,'#F5FAF6')
            if k=='E1':
                p.text(0,1,i,3.25,'num',INK,'center')
            else:
                baseline=-2.6 if at_cut and i=='O03' else .08
                p.text(0,baseline,i,min(4.2,d*.33),'num',INK,'center')
                fit(p,0,min(4,d*.36),part_name(b),w-1,2.6,'bold',INK,'center',.6)
            if i in RIVER_HOMES:p.line([(-w*.35,-d*.33),(w*.35,-d*.33)],TEAL,.55)
    p.c.restoreState()

def badge(p,x,y,title,w):
    p.rect(x-w/2,y-3.9,w,6.7,'#FAFBF0','#577E68',.22,1)
    fit(p,x,y+.45,title,w-2,2.76,'bold',INK,'center')

def farmland(p):
    # Two perpendicular sets of printed ridges inside each plot. Roads are
    # drawn afterwards, without extending the fields onto the access lanes.
    crops=[('#DBC16E','#AF883C'),('#BACB75','#799749')]
    for f in FARMS:
        plot=Polygon(f['points'])
        x,y,X,Y=plot.bounds
        step=(X-x)/2
        assert plot.equals(box(x,y,X,Y)) and plot.disjoint(ROAD),f['id']
        p.polygon(f['points'],'#F2DFAB','#977839',.36)
        for i,(base,ridge) in enumerate(crops):
            left=x+i*step+1.45
            top=y+1.45
            w,h=step-2.9,Y-y-2.9
            p.rect(left,top,w,h,base,ridge,.32)
            rows=round((h if i%2 else w)/2.65)
            for j in range(rows):
                t=(j+.5)/rows
                if i%2:pts=[(left+1,top+h*t),(left+w-1,top+h*t)]
                else:pts=[(left+w*t,top+1),(left+w*t,top+h-1)]
                p.line(pts,ridge,.86)
        cx,cy=(x+X)/2,(y+Y)/2
        p.rect(cx-15,cy-6,30,12,'#FFFBEC','#836F34',.32,1)
        p.text(cx,cy-1,f['id']+'  上游农田',3.68,'bold',INK,'center')
        p.text(cx,cy+3.68,f"{f['areaM2']:,.1f} m²",3.25,'num','#645328','center')

def water_notes(p):
    # W0 points off the board. The circles mark only the two proposed checks.
    for point in DATA['ecology']['water']:
        i,x,y=point['id'],point['x'],point['y']
        if point['status']=='off_board':
            arrow(p,x,y+5,x,y,BLUE,.55,1.9)
        else:
            p.dot(x,y,1.32,WHITE,BLUE,.55)
        # Keep the words on one side of the seam even at the narrow north end.
        cx=365 if x<DATA['seam'] else 396
        badge(p,cx,y+8.5,i+'  '+point['cn'],26)

def downstream(p,texture):
    x,y,X,Y=MICRO.bounds
    site=FOOT['E3']
    assert MICRO.contains(site) and y>H/2
    p.polygon(outline(MICRO),'#D0D5AA','#647D44',.42)
    if texture:
        # The viewer toggles the full grid separately. Keep the E3–G1 route
        # visible on both textures. Other sheets draw it via transport().
        route,=[line for line in GRID if any(site.contains(Point(q)) for q in (line[0],line[-1]))]
        distribution(p,route)
        p.polygon(outline(site),'#F2F1DB','#647D44',.32)
        p.text(site.centroid.x,site.centroid.y+1.5,'E3',4.5,'num',INK,'center')
    badge(p,(x+X)/2,Y+6.6,'E3  下游微型核电候选地',32)

def gardens(p,printable):
    for g in DATA['ecology']['gardens']:
        x,y=g['x'],g['y']
        for r,c in [(1,'#679C64'),(.83,'#92BB7F'),(.57,'#82B5A4'),(.32,'#9AC4B8')]:
            p.polygon([(x+r*(a-x),y+r*(b-y)) for a,b in g['points']],c)
        for j in range(17):
            a=j*math.tau/17
            p.dot(x+5.2*math.cos(a)+.7*math.sin(2*a),y+10.5*math.sin(a),.46 if j%3 else .68,
                  ['#486D4C','#D1D870','#427153'][j%3])
        if printable:badge(p,x,y,g['id'],10.3)

def bank_detail(p,printed):
    # Keep vegetation, gravel and marked places in plan space. No material
    # is placed in a channel or on the centreline of the bank walks.
    for side in (-1,1):
        for j in range(2,569,3):
            x,y=bank(j,side,1.12+.26*math.sin(.17*j))
            for u,v in [(-.37,-.41),(.11,.19),(.4,-.55)]:
                p.line([(x,y+.45),(x+u,y+v-.2)],'#578559' if j%5 else '#758D51',.22)
            if j%4==0:p.dot(x-.32*side,y-.56,.29,'#F5D784')
    inset=outline(loop(.934))
    for i in range(0,180,2):
        x,y=inset[i]
        if abs(y-267)>4:p.dot(x,y,.42 if i%6 else .62,'#608D4F')
    for e in DATA['ecology']['fittings']:
        x,y=e['x'],e['y']
        if e['kind']=='seat':
            p.polygon(e['points'],'#E5C497',INK,.15)
            p.rect(x-2.6,y+(.49 if e['flip'] else -1.1),5.2,.61,'#884A29')
            p.rect(x-2.6,y-.36,5.2,.66,'#BE7940')
        else:
            pts=e['points'];half=len(pts)//2
            p.polygon(pts,'#7E8277')
            for j in range(half-1):
                corners=[pts[j],pts[j+1],pts[-j-2],pts[-j-1]]
                cx=sum(v[0]for v in corners)/4;cy=sum(v[1]for v in corners)/4
                p.polygon([(cx+(u-cx)*.94,cy+(v-cy)*.91) for u,v in corners],['#B6B3A3','#D3CCB9','#969F96'][j%3],INK,.1)
        if printed:
            if e['kind']=='seat':p.text(x,y+.56,e['id'],1.55,'num',WHITE,'center')
            else:
                j=int(e['id'][2:])
                dx=(6.3 if j%2 else -6.3) if j<7 else 0
                yy=y-5.8 if j>=7 else y
                p.line([(x,y),(x+dx,yy)],INK,.15)
                badge(p,x+dx,yy,e['id'],8.3)
    # Pavement at both landings ends at a zebra crossing and three low bollards.
    for s,x in [(-1,325.31),(1,434.51)]:
        for j in range(5):p.rect(x-2.65+j*1.13,265.25,.57,3.5,WHITE)
        for j in (-1,0,1):
            p.dot(x-s*4.23,267+j*1.49,.37,'#EAD3A3','#715E39',.16)

def ground(p,printable=False,finish=False,*,texture=False,model=False):
    p.c.saveState()
    p.c.clipPath(p.path([(0,0),(W,0),(W,H),(0,H),(0,0)]),stroke=0,fill=0)
    p.rect(0,0,W,H,PAPER)
    # Only texture the open land. No extra building footprints.
    for x,y,w,h,c in [(4,5,305,57,'#CED9B1'),(600,5,155,56,GRASS),
        (3,79,198,48,'#E3E6CD'),(557,81,197,50,'#DBE2C0'),
        (6,151,192,107,'#E2E7CF'),(559,150,196,109,'#DFE7CE'),
        (6,279,192,178,'#DDE6CA'),(559,281,195,175,'#DFE6CA'),
        (210,364,100,80,GRASS),(447,364,104,80,GRASS),(445,469,310,95,GRASS)]:
        p.rect(x,y,w,h,c)
    p.polygon(outline(WIND),GRASS)
    p.polygon(outline(RESERVE),'#9BC184')
    for j in range(1,9,2):p.rect(12+8*j,10,8,81,'#A6C88E')
    p.line(outline(RESERVE)+[outline(RESERVE)[0]],TEAL,.48,[2.4,1.7])
    farmland(p)
    for x,y,w,h in [(294,212,32,19),(278,299,12,26),(188,110,17,12),
                    (480,331,25,21),(511,248,25,17),(592,116,64,12),(244,246,22,16)]:
        p.rect(x-w/2,y-h/2,w,h,GRASS)
        p.line([(x-w/2,y),(x+w/2,y)],'#FBFAE5',1.4)
    for m in ('lane','road'):
        for r in ROADS:
            if r['kind']==m and not r.get('link'):p.line(r['points'],'#D1D0C6',r['width']+2.15)
        for r in ROADS:
            if r['kind']==m and not r.get('link'):p.line(r['points'],STREET if m=='road' else '#B7BCB5',r['width'])
    for line in [[[0,267],[320,267]],[[440,267],[W,267]]]:
        p.line(line,'#FFFDF1',.68,[4.5,4.5])
    for r in ROADS:
        if r['kind']=='road' and 8.4<r['width']<8.5:p.line(r['points'],'#FFFDF1',.68,[4.5,4.5])
    for x in [111,205.33,554.67,648.67]:
        for j in range(-4,5):
            p.rect(x+5.4,267+j*1.4,3.3,.68,WHITE)
    rail=next(b for b in BRIDGES if b['id']=='T6')
    p.rect(0,rail['y']-rail['d']/2,W,rail['d'],'#9C9F95')
    for x in range(1,W,3):p.rect(x,133.2,.85,6.26,'#536065')
    for y in (134,138):p.rect(0,y,W,.62,'#E8E7E2')
    for poly in PITCHES:pitch(p,poly)
    for s in (-1,1):
        pts=banks(s)
        p.polygon(pts+banks(s,7.2)[::-1],'#9BBF80')
        p.line(pts,'#B2976D',.95)
    p.polygon(outline(CHANNEL),RIVER)
    for n in range(10,0,-1):
        for sign in (-1,1):p.line(banks(sign,n*-.57),mix('#A4DAD3',RIVER,n/11),.69)
    for y in range(21,H-7,51):
        x=bank(y,-1,-10)[0]
        arrow(p,x,y-4,x,y+4,'#D1F2EA',.45,1.6)
    p.polygon(outline(ISLAND),'#A5C78B','#A08760',.6)
    p.polygon(outline(loop(.76)),'#C1D599')
    for region in DATA['grass']:
        p.polygon(region['points'],'#A3C285')
    # Use the same exclusions and frontage access as the walking graph.
    masks=slope_masks()
    for j,ln in enumerate(TRAILS):
        for part in get_parts(LineString(ln).difference(masks)):
            if part.geom_type=='LineString':p.line(list(part.coords),'#FDF5D9',3.2 if j<2 else 2.45)
    for _,walk in frontage_walks():
        p.line(walk,'#FFF5D4',.8)
    p.line(TRAILS[9],'#D8C299',3.85)
    p.line(TRAILS[9],'#F7E5BD',3.2)
    for x,y in [(365,270.5),(394,263)]:
        p.rect(x-3.7,y-2.15,7.4,4.3,'#E5CD9F',r=.8)
        p.line([(x,y),(x,264.92 if x<380 else 269.6)],'#F7E5BD',1.85)
    # Short local paths connect the pavilion and overlooks. Never extend
    # the traffic markings or asphalt through the middle of the island.
    for x,y in PARK_PADS:
        p.dot(x,y,5.18,'#CEAC80')
        for j in range(-4,5):
            u=math.sqrt(24-j*j)
            p.line([(x-u,y+j),(x+u,y+j)],'#B58F61',.15)
    gardens(p,printable)
    bank_detail(p,printable)
    if printable:
        for region in DATA['grass']:
            shape=Polygon(region['points'])
            loc=shape.representative_point()
            p.line(region['points']+[region['points'][0]],'#6E9667',.19,[1,1])
            p.text(loc.x,loc.y,region['id'],2.15,'num','#295E39','center')
        for x,y,r in DATA['trees']:p.dot(x,y,.53,'#416C4F')
    approaches(p,printable,texture or model)
    for b in BRIDGES:deck(p,b)
    for screen in DATA['noiseScreens']:
        x,y=screen['x1'],screen['y']
        noisescreen.mark(p,x,y,screen['length'])
        if printable:
            # Keep the IDs on the housing side, clear of the X=570 tile edge.
            label_x=x+screen['length']/2
            p.text(label_x,y+(-1.4 if screen['side']=='N' else 3),
                   screen['id'],2.15,'num',noisescreen.INK_SCREEN,'center')
    if printable or not (texture or model):
        for x in (120,568):
            noisescreen.mark(p,x,126,15)
            p.text(x+18,127,'T6 住宅侧声屏障',3.1,'bold',noisescreen.INK_SCREEN)
    # The separate cut-out templates supply their own arrows and pad marks.
    for b in ARTERIALS:
        for s in (-1,1):
            directions(p,b,b['x']+s*16.5)
            v=b['y']+s*(b['d']/2-.25)
            p.line([(b['x']-b['w']/2,v),(b['x']+b['w']/2,v)],INK,.42)
    downstream(p,texture)
    if not texture:water_notes(p)
    if printable:
        bridge_key(p)
        transport(p,projection=True)
        for b in PARTS.values():registration(p,b)
        for b in BRIDGES:
            x=b['x'] if b['id'].startswith('T3') else b['x']-b['w']/2+12
            if b.get('access')=='walk':
                p.rect(x-3.75,b['y']-1.32,7.5,2.64,WHITE)
                p.text(x,b['y']+.64,b['id'],1.87,'num',INK,'center')
            else:
                p.rect(x-6,b['y']-2.45,12,4.9,WHITE)
                p.text(x,b['y']+.9,b['id'],2.45,'num',INK,'center')
        for x,y,t,w in [(52,60,'P6  发展预留草地',40),(668,24,'P7  北岸绿地',36),
           (364,248,'P1',9),(368,391,'P3 银溪',16),
           (259,409,'P2  西岸球场',34),(500,409,'P2E  东岸球场',35),
           (238,234,'西岸住区',20),(630,221,'东岸住区',20),
           (73,192,'西侧办公',20),(679,234,'东侧办公',20)]:
            badge(p,x,y,t,w)
        p.line([(380,0),(380,H)],INK,.28,[2,2])
    for x in (116,219):
        arrow(p,x,563,x,539,TEAL,1.0,3.4)
    p.text(166,563,'南风向北   S  to  N',3.15,'bold',TEAL,'center')
    arrow(p,728,50,728,28,INK,1.06,3.3)
    p.text(728,24,'N',5,'num',INK,'center')
    p.c.restoreState()

def crop(p,x,y,w,h,ox,oy):
    p.c.saveState()
    p.c.translate(x,y)
    p.c.clipPath(p.path([(0,0),(w,0),(w,h),(0,h),(0,0)]),stroke=0,fill=0)
    p.c.translate(-ox,-oy)
    p.c.doForm('map')
    p.c.restoreState()
    for sx in (-1,1):
        for sy in (-1,1):
            u=x+(w if sx>0 else 0);v=y+(h if sy>0 else 0)
            p.line([(u+sx*.6,v),(u+sx*4,v)],INK,.15)
            p.line([(u,v+sy*.6),(u,v+sy*4)],INK,.15)

def sheets(name,kind):
    w,h={'A2':(420,594),'A4':(210,297),'full':(W,H)}[kind]
    p=paper.Sheet(PDF/(NAME+name+'.pdf'),w,h,'首期定位图 '+kind+' 1:1200')
    p.c.beginForm('map',0,0,W,H)
    ground(p,True)
    p.c.endForm()
    if kind=='full':
        p.begin();p.c.doForm('map');p.c.showPage()
    else:
        tile=kind=='A4'
        for half in range(2):
            title=['西岸  LEFT','东岸  RIGHT'][half]
            for row in range(3 if tile else 1):
                for col in range(2 if tile else 1):
                    p.begin()
                    if tile:
                        tag='WE'[half]+str(row+1)+'AB'[col]
                        p.text(10,14,'SILVERVILLE    /    1:1200',4,'num',TEAL)
                        p.text(10,26,title+'    '+tag,6.7,'bold',INK)
                        p.text(10,34,'每格 190 × 190 mm。按角线裁成正方形，编号朝上，边对边拼接。',3.2,'cn',MUTE)
                        for j in range(6):
                            i=2*row+col==j
                            p.rect(168+j%2*15,9+j//2*11,14,10,TEAL if i else '#E7EFE7')
                            p.text(175+j%2*15,15.6+j//2*11,'WE'[half]+str(j//2+1)+'AB'[j%2],3,'num',WHITE if i else INK,'center')
                        crop(p,10,53.5,190,190,half*380+190*col,190*row)
                        ruler(p,10,260)
                        p.text(70,261,'100% 实际大小，单面。尺长不符请关闭适应纸张。',3,'bold',RUST)
                        p.text(10,273,'从中缝向板外铺图。西岸 B 列和东岸 A 列相接。',3.25,'cn',INK)
                        p.text(10,283,'左上角  X '+str(380*half+col*190)+'   Y '+str(190*row)+' mm',3,'bold',MUTE)
                        p.text(199,283,str(p.c.getPageNumber())+' / 12',3.2,'num',INK,'right')
                    else:
                        crop(p,20,12,380,570,380*half,0)
                        p.c.saveState();p.c.translate(9,544);p.c.rotate(-90)
                        p.text(0,0,title+'     SILVERVILLE     /     1:1200      380 × 570 mm     实际大小 100%   按四角裁线裁切',3.5,'bold')
                        ruler(p,325,0)
                        p.c.restoreState()
                    p.c.showPage()
    p.c.save()

def raster(pdf,target,scale=2):
    doc=pdfium.PdfDocument(pdf)
    page=doc[0]
    bm=page.render(scale=scale)
    bm.to_pil().convert('RGB').save(target)
    bm.close();page.close();doc.close()

def overview():
    # Reduced-scale presentation sheet. Construction IDs remain on the master.
    p=paper.Sheet(TEMP/'overview.pdf',1036,709,'银溪平原 / 首期规划')
    p.begin()
    p.rect(0,0,1036,709,'#F8F8F3')
    p.rect(32,31,8,42,TEAL)
    p.text(53,60,'银溪平原',26,'bold',INK)
    p.text(178,59,'SILVERVILLE',20,'num',TEAL)
    for x,color,dash,title in [(356,LEVEL,None,'平挑跨路'),(450,SLOPE,[3,2],'6% 直坡')]:
        p.line([(x,53),(x+22,53)],color,3.6,dash)
        p.text(x+28,56.5,title,10.3,'bold',color)
    p.dot(552,53,3.8,WHITE,SLOPE,1.5)
    p.text(563,56.5,'坡脚接地',10.3,'bold',INK)
    p.text(1010,52,'首期总图    /    住宅 600 户',15.8,'bold',INK,'right')
    p.text(1010,74,'沙盘比例 1∶1200     ·     实地 912 × 684 米',10.7,'cn',TEAL,'right')
    p.c.saveState();p.c.translate(32,96)
    ground(p);transport(p);bridge_key(p)
    for x,y,r in DATA['trees']:
        p.dot(x+.5,y+.5,r+.7,'#61895A');p.dot(x-.6,y-.75,r*.92,'#92B35C')
    for b in PARTS.values():
        i,k,w,d=b['id'],b['key'],b['w'],b['d']
        p.c.saveState();p.c.translate(b['x'],b['y']);p.c.rotate(-math.degrees(b['a']))
        if k=='E2':pv(p,-w/2,-d/2,w,d)
        elif k=='E1':
            p.rect(-w/2,-d/2,w,d,WHITE,INK,.45)
            p.rect(-1,-22,2,22,WHITE,INK,.45)
            for j in range(3):
                a=math.tau*j/3
                p.line([(0,-22),(8.6*math.sin(a),-22-8.6*math.cos(a))],INK,2.6)
                p.line([(0,-22),(8.6*math.sin(a),-22-8.6*math.cos(a))],WHITE,1.5)
        else:
            p.rect(-w/2+b['h']*.083,-d/2+b['h']*.09,w,d,'#A2A590')
            p.rect(-w/2,-d/2,w,d,WHITE,INK,.42)
            if k=='R':
                for j in range(1,b['units']):p.line([(4.5*j-w/2,-d/2),(4.5*j-w/2,d/2)],TEAL,.3)
            if k=='C4':cross(p,0,0,13,RUST)
            elif k in ('A','B2'):
                p.rect(-w*.42,-d*.38,w*.84,d*.76,TEAL if k=='A' else CAT[k]['color'])
                p.text(0,1.4,i,4,'num',WHITE,'center')
            elif k not in ['D','R','P8']:p.text(0,1.55,i,4.5,'num',INK,'center')
        p.c.restoreState()
    site=PARTS['E3']
    p.line([(site['x']-36,site['y']),(MICRO.bounds[0],site['y'])],INK,.65)
    station=PARTS['T1']
    for num,(x,y) in enumerate([(51,52),local(station,-station['w']/4),(380,241),(485,337),(264,413),
                                 (site['x']-36,site['y']),(159,494),(625,511)],1):
        p.dot(x,y,10,INK,WHITE,.95);p.text(x,y+3,str(num),8,'num',WHITE,'center')
    p.c.restoreState()
    p.rect(32,96,W,H,None,INK,.6)
    topics=[('北部农田与草地',f"上游农田共 {sum(f['areaM2'] for f in FARMS):,.1f} 平方米",'西北预留地先作 0.93 公顷公共草地'),
            ('银溪站与双层桥','上下层各 4 车道，公交走上层','上层直坡接外侧路，下层转入滨河路'),
            ('无车河心公园','约 9,620 平方米，双桥只走人','保留树荫座椅与环岛步道'),
            ('住宅靠河，办公外移','六栋公寓临河，四栋有接驳小路','九栋办公楼中八栋在东西外围'),
            ('学校与球场','校门外分流，南桥连两岸','两座雨水花园试收清洁径流'),
            ('下游微型核电','东南岸 E3 为课堂候选地','供水待核实，拟与邻城联测水质'),
            ('西南风光场','三台小风机面向南风','北侧两片光伏共 1.872 公顷'),
            ('东南光伏场','三片阵列共 3.528 公顷','高中屋顶另有补充光伏')]
    for j,(title,a,b) in enumerate(topics):
        y=112+71*j
        p.text(819,y,'%02d'%(j+1),12,'num',TEAL)
        p.text(844,y,title,13.5,'bold',INK)
        p.text(844,y+19,a,9.3,'cn',INK)
        p.text(844,y+34,b,9.3,'cn','#476460')
        p.line([(819,y+47),(1010,y+47)],'#C8D4CB',.65)
    p.text(32,692,'图例',9.5,'bold',INK)
    for x,c,t in [(74,TEAL,'临河公寓'),(179,'#007F77','公交线'),(268,'#C36729','配电线'),(355,'#92B35C','公共绿地'),(462,'#335B7D','光伏阵列'),(552,CAT['B2']['color'],'办公楼')]:
        if t=='公交线':
            p.line([(x,688),(x+14,688)],c,1.8);p.dot(x+7,688,3,WHITE,c,1.2)
        elif t=='配电线':p.line([(x,688),(x+14,688)],c,1.8,[2.7,1.8])
        else:p.rect(x,684,14,8,c)
        p.text(x+21,692,t,9.4,'cn',INK)
    p.rect(636,686,50,5,INK);p.rect(686,686,50,5,WHITE,INK,.45)
    p.text(745,692,'120 m',9.3,'num',INK)
    p.text(1010,692,'展示用图   /   下料请使用定位图',9.4,'bold',TEAL,'right')
    p.c.showPage();p.c.save()
    raster(TEMP/'overview.pdf',OUT/'Silverville-Overview.png',.94)

def generate():
    sheets('-A2','A2');sheets('-Tiles','A4');sheets('-Master','full')
    noisescreen.generate()
    for name in ['build','finish']:
        pdf=TEMP/(name+'.pdf')
        p=paper.Sheet(pdf,W,H,name)
        p.begin();ground(p,False,name=='finish',texture=True);p.c.showPage();p.c.save()
        raster(pdf,TEMP/(name+'.png'),1.45)
    p=paper.Sheet(TEMP/'blender.pdf',W,H,'Silverville / Blender')
    p.begin();ground(p,model=True);transport(p,model=True);p.c.showPage();p.c.save()
    raster(TEMP/'blender.pdf',TEMP/'blender.png',1.7)
    overview()
    raster(PDF/'Silverville-Master.pdf',OUT/'Silverville-Plan.png',1.1)

if __name__=='__main__':
    prepare();generate()
