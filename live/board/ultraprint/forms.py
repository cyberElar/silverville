"""Shared solid primitives for the 1:2000 Ultra tabletop kit. Dimensions in mm."""
import manifold3d as m

M=m.Manifold


def box(x,y,z,w,d,h):
    """Lower (x,y,z) corner and positive dimensions."""
    assert min(w,d,h)>0
    return M.cube((w,d,h)).translate((x,y,z))


def cyl(x,y,z,r,h,top=None,n=32):
    return M.cylinder(h,r,r if top is None else top,n).translate((x,y,z))


def union(items):
    return M.batch_boolean(list(items),m.OpType.Add)


def loft(x,y,z,w,d,h,tw,td,dx=0,dy=0):
    """Rectangular base -> top with size tw,td and optional centre shift."""
    return M.hull_points([(cx+u*b/2,cy+v*t/2,zz)
        for cx,cy,zz,b,t in ((x+w/2,y+d/2,z,w,d),(x+w/2+dx,y+d/2+dy,z+h,tw,td))
        for u in (-1,1) for v in (-1,1)])


def recess(x,z,w,h,depth=.4,y=0):
    """Tool that cuts the front wall, looking along +Y."""
    return box(x,y-.25,z,w,.25+depth,h)
