"""Clear the lower streets beneath the four 1:1600 bridge approaches.

All XY construction and clearance dimensions below refer to the new board in
mm, from its upper left corner. The 3MF uses local XY, y up. Only the lower
side of plate 08 is altered; the finished road surface and joints are retained.
"""
from functools import lru_cache
from math import sin,cos
import numpy as np
import manifold3d as mf
import shapely as sh
from shapely import Polygon,Point,LineString,box
from shapely.affinity import affine_transform

UNDER = 4.75       # 7.60 m equivalent from the paper
WALK = .94         # 1.50 m clear beside carriageway before the model support
MIN_WALL = .84     # avoid isolated wall ends thinner than two nozzle widths


def to_local(r,shape):
    w,d,_=r['dims']; x,y=r['x'],r['y']
    a=r['angle']; c,s=cos(a),sin(a)
    return affine_transform(shape,[c,-s,-s,-c,w*.5-c*x+s*y,d*.5+s*x+c*y])


def to_board(r,shape):
    w,d,_=r['dims']
    a=r['angle']; c,s=cos(a),sin(a)
    return affine_transform(shape,[c,-s,-s,-c,r['x']-c*w*.5+s*d*.5,r['y']+s*w*.5+c*d*.5])


def section(r,z):
    shape=Polygon()
    for loop in r['solid'].slice(z).to_polygons():
        shape=shape.symmetric_difference(Polygon(loop))
    return to_board(r,shape)


def prism(shape,bottom,top):
    rings=[]
    for g in sh.get_parts(sh.orient_polygons(shape)):
        if g.geom_type=='Polygon'and g.area>1.e-6:
            rings.extend(np.asarray(loop.coords[:-1])for loop in [g.exterior,*g.interiors])
    return mf.CrossSection(rings).extrude(top-bottom).translate((0,0,bottom))


def end_point(key):
    from longboard import original,xy
    row=original.ARMS[key]['sections'][-1]
    return Point(xy(*original.pt(*row[:2])))


@lru_cache(None)
def roadway():
    from longboard import ASPHALT
    # Use the same fillets as the setting-out sheet, in board rather than
    # solver millimetres. This function must not depend on pads() or pieces().
    return ASPHALT.buffer(1.925,quad_segs=4).buffer(-1.925,quad_segs=4)


def revise_ramp(b):
    """Return a replacement plate 08 solid, retaining the source bounding box."""
    assert b.get('ramp') and set(b['colors'])=={'Slate','Ochre'}
    k=b['id']; feet=section(b,.001)
    # Treat the low toe as a T junction, not as a fifth underpass. All lower
    # traffic stays on the far side of that junction (see network.py).
    obstacle=roadway().buffer(WALK,quad_segs=5).difference(end_point(k).buffer(18))
    # The negative offset removes sliced-off spears beside skew crossings.
    frame=feet.envelope.buffer(2,join_style='mitre')
    keep=feet.difference(obstacle).buffer(-MIN_WALL/2,quad_segs=5)
    keep=keep.buffer(MIN_WALL/2,quad_segs=5).simplify(.01)
    keep=sh.union_all([g for g in sh.get_parts(keep)if g.area>1.9])
    # Reconcile the revised cut with the existing deck. Only remove material
    # within a narrow collar, so the far end and the sloping lane are untouched.
    cut=frame.intersection(obstacle.buffer(4)).difference(keep).simplify(.005)
    cutter=prism(to_local(b,cut),-.22,UNDER)
    solid=b['solid']-cutter
    base=b['colors']['Slate']-cutter
    if k=='T2E':
        # The longest newly opened span is T2E. Add a continuous lower rib
        # inside the old void, never below the new clearance plane. It ties
        # the abutments to the slab and thickens its middle from 1.175 to
        # 2 mm without disturbing the yellow inlay or carriageway profile.
        from longboard import original,xy
        centre=LineString([xy(*original.pt(*q[:2])) for q in original.ARMS[k]['sections'][2:107]])
        stiff=centre.simplify(.015).buffer(3.25,cap_style='flat')
        rib=prism(to_local(b,stiff),UNDER,6.05)
        assert (rib ^ b['colors']['Ochre']).volume()<1.e-6
        solid+=rib
        base+=rib
    solid=solid.simplify(.00001)
    base=base.simplify(.00001)
    ochre=b['colors']['Ochre']
    assert np.allclose(solid.bounding_box(),b['solid'].bounding_box(),atol=.00001),k
    assert abs(base.volume()+ochre.volume()-solid.volume())<.0001
    assert (cutter^ochre).volume()<.00001,k
    for m in [base,solid]:
        assert m.status()==mf.Error.NoError and len(m.decompose())==1,k
    return dict(b,solid=solid,colors={'Slate':base,'Ochre':ochre},
                volume=round(solid.volume(),6),triangles=solid.num_tri(),
                dims=[round(q,6)for q in solid.bounding_box()[3:]])
