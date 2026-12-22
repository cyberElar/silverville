"""Audit the street locations in both assemblies, in mm and metres."""
import csv
import math
import json
import gzip
from statistics import median

import shapely as sh
from shapely import LineString,Point,Polygon,box
from shapely.affinity import translate
from layout import (OUT,ROOT,STAGE,ATLAS,WATER,SHAPES,PARTS,OFFICE_MOVES,WATERFRONT,BLOCKS,
                    RAIL,COURTYARD,PLAZA,DRIVE,SEAM_LINE,rect,points,pt,ZONES)
from landscape import DATA,ORIGINAL_DATA,FRAME,PATH_SPACE,RAMPS,PAVEMENT,rounded
from manufacture import csvbytes
from waterfront_site import build as landscape_site


def geom(lot):
    b=dict(x=380+lot['x']/2,y=308.4-lot['y']/2,a=lot['a'],w=lot['w']/2,d=lot['d']/2)
    return rect(b)


def values(ds):
    return dict(min=round(min(ds),2),median=round(median(ds),2),max=round(max(ds),2))


def shade(lots,housing):
    # Same illustrative true solar-time formula as live/studio/research.js.
    # Count affected address footprints, not households or hours of indoor light.
    latitude=math.radians(23)
    result={}
    for h in [10,12,15]:
        east=math.tan((h-12)*math.pi/12)/math.cos(latitude)
        north=math.tan(latitude)
        bands=[]
        for lot in lots:
            height=lot['h']*.5
            a=geom(lot)
            b=translate(a,xoff=height*east,yoff=-height*north)
            bands.append(a.union(b).convex_hull)
        shadow=sh.union_all(bands)
        homes=[name for name,g in housing.items()if shadow.intersection(g).area*4>1]
        result[str(h)]=homes
    return result


def audit():
    assert len(DATA['lots'])==len(ORIGINAL_DATA['lots'])==926
    assert DATA['roads']==ORIGINAL_DATA['roads'] and DATA['rail']==ORIGINAL_DATA['rail']
    diff={i for i,(a,b)in enumerate(zip(DATA['lots'],ORIGINAL_DATA['lots']))if a!=b}
    assert diff=={r['source']for r in WATERFRONT['moves']} and len(diff)==27
    assert sum(a!=b for a,b in zip(DATA['trees'],ORIGINAL_DATA['trees']))==46
    homes={k:rect(b)for k,b in BLOCKS.items()if k[0]in 'DRA'}
    assert len(homes)==306
    named={b['id']:b for b in ATLAS['blocks']}
    for k,b in BLOCKS.items():
        if k not in OFFICE_MOVES and k!='C3':
            assert math.dist(pt(named[k]['x'],named[k]['y']),(b['x'],b['y']))<.00001
    assert sum(b['units']for b in PARTS.values())==600
    bodies=[geom(b)for b in DATA['lots']]
    tree=sh.STRtree(bodies)
    green=[Polygon(points(poly))for k in ['P2','P4','P5','P6','P7','F1','F2']for poly in ZONES[k]['lines']]
    excluded=sh.union_all([rounded()[0],RAIL.buffer(4.9),RAMPS,WATER,SEAM_LINE,COURTYARD,PLAZA,
                           DRIVE.buffer(2.6),PATH_SPACE,*green,box(259,172.9,325.5,196.9)])
    ground=sh.multipoints([(380+q[0]/2,308.4-q[1]/2)for q in DATA['trees']])
    gaps=[];nearby=[];road=[];bank=[]
    for m in WATERFRONT['moves']:
        i=m['source']
        b=DATA['lots'][i];g=bodies[i]
        assert all(b[key]==val for key,val in m['new'].items())
        assert all(ORIGINAL_DATA['lots'][i][key]==val for key,val in m['old'].items())
        assert b['type'] in ('spire','tower','office','block','loft')
        assert FRAME.covers(g)
        assert g.disjoint(excluded),(m['id'],g.intersection(excluded).area)
        assert not (set(tree.query(g,predicate='intersects'))-{i})
        assert ground.distance(g)>2.3 or m['id'].startswith('X'),m['id']
        if m['id'].startswith('X'):continue
        id=m['id']
        assert SHAPES[id].within(g)
        c=g.centroid
        assert c.distance(SHAPES[id].centroid)<.0001
        sight=sh.shortest_line(c,WATER)
        # A residential frontage lies between this site and the water in
        # the same 56 m wide band. This is a plan check, not a visibility study.
        assert any(q.intersects(sight.buffer(14,cap_style='flat')) for q in homes.values()),id
        gaps.append(min(q.distance(g)for k,q in enumerate(bodies)if i!=k)*2)
        road.append(g.distance(PAVEMENT)*2)
        bank.append(c.distance(WATER)*2)
        nearby.append(min(q.distance(g)for k,q in enumerate(bodies)if DATA['lots'][k]['type']in('row','apartment','detached'))*2)
    assert min(gaps)>1.46 and min(road)>0 and len(bank)==16 and max(bank)<230
    assert len(nearby)==16 and max(nearby)<72
    for k,g in homes.items():
        if k.startswith('A'):
            sight=sh.shortest_line(g.centroid,WATER)
            assert not any(sight.intersects(bodies[OFFICE_MOVES[o]['source']])for o in OFFICE_MOVES)
    site,context=landscape_site(report=True)
    current=(ROOT/'assets/closeup/waterfront-site.json.gz')
    assert json.loads(gzip.decompress(current.read_bytes()))==site
    assert len(context.stats)==16
    # Each placed part is checked against the same row in the delivery list.
    parts={r['件号']:r for r in csv.DictReader((OUT/'Parts.csv').open(encoding='utf-8-sig'))}
    addresses={r['地址号']:r for r in csv.DictReader((OUT/'Addresses.csv').open(encoding='utf-8-sig'))}
    assert len(parts)==356 and len(addresses)==348
    csvout=[['件号','街道','板面Xmm','板面Ymm','逆时针角度','原距岸m','新距岸m',
             '原最近住宅号','原住宅净距m','新最近住宅号','新住宅净距m','新板面净距mm','楼前入口步道宽m']]
    previous=[];after=[];earlier=[];now=[];lookup={}
    corridors={k:w for k,d,w,f in context.stats}
    for k,m in sorted(OFFICE_MOVES.items()):
        x,y=PARTS[k]['x'],PARTS[k]['y'];angle=math.degrees(m['new']['a'])
        assert math.dist((x,y),[float(parts[k][v])for v in ('图心Xmm','图心Ymm')])<.0001
        assert math.dist((x,y),[float(addresses[k][v])for v in ('图上地址中心Xmm','图上地址中心Ymm')])<.0001
        assert abs(float(parts[k]['图上逆时针角度'])-angle)<.0001
        p=m['old']
        before=rect(dict(PARTS[k],x=380+p['x']/2,y=308.4-p['y']/2,a=p['a']))
        old=2*before.centroid.distance(WATER)
        new=2*SHAPES[k].centroid.distance(WATER)
        dh,h=min((2*before.distance(g),i)for i,g in homes.items())
        nd,n=min((2*SHAPES[k].distance(g),i)for i,g in homes.items())
        assert old>400 and 150<new<230 and nd<80 and nd<dh
        csvout.append([k,m['new']['road'],x,y,round(angle,4),round(old,2),round(new,2),
                       h,round(dh,2),n,round(nd,2),round(nd*.5,2),corridors[k]])
        lookup[k]=dict(shoreM=round(new,1),oldShoreM=round(old,1),housingGapM=round(nd,1),nearest=n,
                       oldHousingGapM=round(dh,1),priorNearest=h)
        previous.append(old);after.append(new);earlier.append(dh);now.append(nd)
    (OUT/'Maps/Office-Moves.csv').write_bytes(csvbytes(csvout))
    projections={}
    for label,city in [('before',ORIGINAL_DATA),('after',DATA)]:
        towers=[city['lots'][m['source']] for m in OFFICE_MOVES.values()]
        addrs={k:geom(city['lots'][BLOCKS[k]['source']])for k in homes}
        projections[label]=shade(towers,addrs)
    result=dict(edition='R2',totalLots=926,relocatedOffices=len(OFFICE_MOVES),backgroundSwaps=11,treesMoved=46,
                streetsRetained=True,apartmentsClearToMainBank=6,homeAddressesFixed=len(homes),
                byShoreMetres={'before':values(previous),'after':values(after)},
                under200m=[sum(v<200 for v in row)for row in (previous,after)],
                footprintGapToNearestHomeM={'before':values(earlier),'after':values(now)},
                detailedLotGapToHomeM=values(nearby),detailLotClearanceM=min(gaps),
                porches=len(context.stats),minDoorPathWidthM=min(corridors.values()),
                projectedAddressIntersections=projections,office=lookup)
    assert result['under200m']==[0,12]
    return result


if __name__=='__main__':
    q=audit()
    file=OUT/'Checks.json'
    checks=json.loads(file.read_text(encoding='utf8'))
    checks['waterfront']=q
    file.write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print({k:v for k,v in q.items()if k!='office'})
