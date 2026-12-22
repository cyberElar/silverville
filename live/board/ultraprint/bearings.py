"""Only footprints that touch the two banks or the island go on the ground sheet."""
from functools import lru_cache
from math import degrees
from shapely import LineString, Polygon, box
from shapely.affinity import rotate
from shapely.ops import unary_union

from layout import WATER,ISLAND,SEAM,SHAPES,ARMS,pt,ZONES
from bridges import all_bridges
from elevated import contact_shapes as pier_feet, PIERS, pier_pose
from shelters import contact_shapes as stop_feet, _positions as stop_poses
from riverside import contact_shapes as shore_feet


@lru_cache(None)
def print_contacts():
    """Source XY for the feet is taken directly from the first slice of each part."""
    patches={}
    for part in all_bridges():
        key=part['id']
        if part['elevation']>.001:continue
        w,d,_=part['dims']
        x,y=part['x'],part['y']
        feet=[]
        for ring in part['solid'].slice(.001).to_polygons():
            patch=Polygon([(x+u-w/2,y+d/2-v)for u,v in ring])
            if part['angle']:patch=rotate(patch,-part['angle'],origin=(x,y),use_radians=True)
            feet.append(patch)
        outline=unary_union(feet)
        if key in ('T2_L','T5_L'):
            # The first and last pads touch solid land. All middle span is clear.
            outline=outline.intersection(unary_union([rotate(box(x+offset-1.22,y-d/2+.15,
                        x+offset+1.22,y+d/2-.15),-part['angle'],origin=(x,y),use_radians=True)
                        for offset in (1.47-w/2,w/2-1.47)]))
        if key in ('T3W','T3E'):
            regions=[]
            for sign in (1,-1):
                start=x+sign*(w/2-.68)
                regions.append(box(start-.63,y-d/2+.1,start+.63,y+d/2-.1))
            outline=outline.intersection(unary_union(regions))
        if key in ARMS:
            # Registration patches are deliberately short. Do not paint a
            # continuous ramp on top of the underlying streets.
            sections=ARMS[key]['sections']
            bins=[]
            for ix,dist in [(0,3.45),(-1,3.55),(len(sections)//2,1.66)]:
                x0,y0,*_=sections[ix]
                bins.append(Polygon([pt(x0+dx,y0+dy)for dx,dy in
                    ((-dist,-dist),(dist,-dist),(dist,dist),(-dist,dist))]))
            outline=outline.intersection(unary_union(bins))
        dry=outline.difference(WATER.difference(ISLAND))
        assert dry.area>1,key
        assert dry.intersection(WATER.difference(ISLAND)).area<1.e-6
        assert not dry.intersects(unary_union(list(SHAPES.values()))),key
        patches[key]=dry
    assert set(patches)=={'T2_L','T5_L','T3W','T3E',*ARMS}
    patches.update(pier_feet())
    patches.update(stop_feet())
    patches.update(shore_feet())
    assert len(patches)==62
    wet=WATER-ISLAND
    protected=unary_union(list(SHAPES.values()))
    for k,g in patches.items():
        assert g.disjoint(protected) and g.intersection(wet).area<1e-7,k
    return patches


def mark(p):
    import shapely as sh
    piers={v:k for k,v in PIERS.items()}
    shelters={b['id']:b for b in stop_poses()}
    for key,shape in print_contacts().items():
        if key in piers:
            i=piers[key]
            x,y,angle=pier_pose(i)
            p.polygon(list(shape.exterior.coords),'#FFF5E5','#AD673F',.164)
            p.label(x,y,f'{i:02}',1.73,'#733E27','No',angle=-degrees(angle))
            continue
        if key in shelters:
            b=shelters[key]
            p.c.saveState();p.c.translate(b['x'],b['y']);p.c.rotate(-degrees(b['a']))
            p.rect(-b['w']/2,-b['d']/2,b['w'],b['d'],'#E5F5F0','#126F68',.138)
            p.label(0,0,key,.80,'#144F4C','No',limit=3.55)
            p.line([(-1.25,-b['d']/2),(1.25,-b['d']/2)],'#EB973F',.195)
            p.c.restoreState()
            continue
        if key.startswith('P1-')or key=='Q1':
            p.polygon(list(shape.exterior.coords),'#FFF5E5','#AD673F',.135)
            x,y=shape.centroid.coords[0]
            p.label(x,y,key,1.45 if key=='P1-A' else 1.27,'#783E2A','No',
                    angle=-90 if key!='Q1' else 0,limit=3.72)
            continue
        for q in sh.get_parts(shape):
            if q.area<.035:continue
            p.polygon(list(q.exterior.coords),'#F6F1DF','#AD673F',.15)
            b=q.bounds
            cx,cy=q.centroid.coords[0]
            if key in ARMS and q.area>14:
                p.label(cx,cy,key,1.41,'#4D554B','No',limit=b[2]-b[0]-.35)
            elif min(b[2]-b[0],b[3]-b[1])>=1:
                p.circle(cx,cy,.21,'#A45432')
