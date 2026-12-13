"""Single-solid, flat-bottom miniatures. No Blender scene or assets are read."""
import math
from functools import lru_cache

import manifold3d as m
import numpy as np

from parts import PARTS, GROUPS, shape

M = m.Manifold


def block(x, y, z, w, d, h):
    return M.cube((w,d,h)).translate((x,y,z))


def cyl(x,y,z,r,h,top=None):
    return M.cylinder(h,r,r if top is None else top,24).translate((x,y,z))


def join(items):
    return M.batch_boolean(items, m.OpType.Add)


def loft(x,y,z,w,d,h,top_w,top_d,dx=0,dy=0):
    """A tapered plinth or roof. Full depth and position at the bottom."""
    pts = [(cx+i*a/2,cy+j*b/2,cz)
           for cx,cy,a,b,cz in [(x+w/2,y+d/2,w,d,z),
                                (x+w/2+dx,y+d/2+dy,top_w,top_d,z+h)]
           for i in (-1,1) for j in (-1,1)]
    return M.hull_points(np.array(pts,dtype=float))


def shed(x,y,z,w,d,h):
    return loft(x,y,z,w,d,h,w,.8,0,(d-.8)/2)


def housing(i,w,d,h):
    if i.startswith("D_"):
        return loft(0,0,3.5,w,d,1.5,.85,d if i=="D_gable" else 2.1) + block(0,0,0,w,d,3.5)
    if i.startswith("R"):
        count=int(i[1])
        roof = [block(0,0,0,w,d,4.65)]
        for k in range(count):
            if i.endswith("_gable"):
                roof.append(loft(k*3,0,4.65,3,d,1.35,.78,d))
            else:
                # Narrow scored joint at the roof, but solid below it.
                x=k*3+(.36 if k else 0)
                right=(k+1)*3-(.36 if k+1<count else 0)
                roof.append(shed(x,0,4.65,right-x,d,1.35))
        return join(roof)
    # Ten broad floor bands cut into a continuous solid. Each bevel supports the next.
    parts=[]
    for n in range(10):
        z=2.4*n
        parts += [block(0,0,z,w,d,1.55),
                  loft(0,0,z+1.55,w,d,.425,w-.7,d-.7),
                  loft(.35,.35,z+1.975,w-.7,d-.7,.425,w,d)]
    return join(parts+[block(2,2,24,6,4,1)])


def tower(i,w,d,h):
    if i.startswith("O"):
        # Public lobby, a tall recessed front and an offset mechanical penthouse.
        body=join([block(0,0,0,w,d,3.2),
                   block(.45,1,3,w-.9,d-1.45,h-5.2),
                   block(1,.2,2.9,2.2,2,h-4.3),block(w-3.2,.2,2.9,2.2,2,h-4.3),
                   block(3,3,h-2.4,w-6,d-5,2.4)])
        return body
    if i.startswith("H"):
        return join([block(0,0,0,w,d,3.2),
                     block(.55,.55,3,w-1.1,d-1.1,h-5),block(3,0,2.9,4,2,h-3.9),
                     loft(.55,.55,h-2,w-1.1,d-1.1,2,w-4,2.4)])
    if i.startswith("M"):
        return block(0,0,0,w,d,6.3)+shed(0,0,6.3,w,d,1.7)
    if i=="B1":
        return join([block(0,0,0,w,d,6.5), block(1,3,6,24,16,2.1),
                     *[loft(2+8*k,4,8,6,14,2,1.8,12) for k in range(3)]])
    if i=="B2":
        return join([block(0,0,0,w,d,6),block(1,2,5,12,19,24),block(3,4,28,8,15,3),
                     block(15,5,5,13,17,30),block(17,7,34,9,13,4),block(19,9,37,4,8,3)])
    if i=="B3":
        return join([block(0,0,0,w,d,6),
                     *[loft(5*k,0,6,5,d,4,1,d,2,0) for k in range(4)]])
    # Rail terminal with three arched bays approximated by broad roof facets.
    return join([block(0,0,0,w,d,3),
                 *[loft(1+20*k,1,3,18,12,3,17,4) for k in range(3)],
                 block(25,1,2.9,10,11,4.6),loft(25,1,7.5,10,11,2.5,1.5,9)])


def civic(i,w,d,h):
    if i.startswith("S"):
        # Courtyard between the two wings, PV ridges on the high school.
        wings=[block(0,0,0,w,d,1.4), block(0,d*.45,1,w,d*.55,h-2.5)]
        for x in (0,w-4):
            wings.append(block(x,0,1,4,d,h-2.5))
        if i=="S3":
            wings.extend(shed(1+4.6*k,3.5,h-1.5,3.95,3.15,1.5) for k in range(4))
        else:
            wings.append(loft(0,d*.45,h-1.5,w,d*.55,1.5,w,1.15))
        return join(wings)
    if i=="C1":
        return join([block(0,0,0,w,d,7),loft(0,0,7,w,d,2,6,7),
                     block(2,2.5,8,5,5,6.5),loft(2,2.5,14.5,5,5,3.5,1.1,1.1)])
    if i=="C2":
        return join([block(0,0,0,8,8,2),block(.5,1.7,2,7,5.8,6),
                     *[block(x,.75,2,1.2,1.5,6) for x in (.6,3.4,6.2)],
                     loft(.5,.75,8,7,6.75,2,.9,6.75)])
    if i=="C3":
        return join([block(0,0,0,8,8,5.6),block(1.3,1.3,5,5.4,5.4,1.6),
                     *[block(x,y,5,1.9,1.9,3) for x in (0,6.1) for y in (0,6.1)]])
    # Hospital with a raised medical cross.
    return join([block(0,0,0,w,d,4),block(1,5,3,33,12,9),block(9,1,3,17,24,13.6),
                 block(15.5,6,16,4,14,2),block(10.5,11,16,14,4,2)])


def power(i,w,d,h):
    if i=="E1":
        # The front rotor has one downward arm fused to the mast. Two upswept
        # arms grow from the hub and a tapered brace, no free-floating tips.
        pieces=[block(0,0,0,w,d,2.5),loft(3,1.2,2.45,6,5.6,2.9,4,4),
                cyl(6,4,5.3,2,14.2,1.45),loft(4.6,2.6,14.8,2.8,2.8,4.2,5.8,3.3),
                M.cylinder(3.5,1.58,1.58,20).rotate((90,0,0)).translate((6,5.4,19))]
        for sign in (-1,1):
            pieces.append(loft(4.85+sign*1.05,2.4,18.3,2.3,2.45,6.7,
                               1.27,1.7,sign*4.04,.15))
        pieces.append(loft(5.32,1.7,12.8,1.36,1.45,6.3,1.6,1.8))
        return join(pieces)
    if i=="E2":
        return join([block(0,0,0,w,d,.88),
                     *[shed(.5+j*6, .5+k*7, .87, 5.2,6,1.13)
                       for j in range(4) for k in range(2)]])
    if i=="E3":
        # A regional nuclear-energy icon, not an on-site plant footprint.
        return join([block(0,0,0,11,11,1.6),cyl(3.7,6.6,1.5,3.35,3.9,2.12),
                     cyl(3.7,6.6,5.4,2.12,2.6,2.55),cyl(8,3,1.5,2.42,2.2),
                     M.sphere(2.42,24).translate((8,3,3.7))])
    if i=="E4":
        return join([block(0,0,0,w,d,2),block(1,1,1.8,11,10,6),shed(1,1,7.8,11,10,2),
                     cyl(15.45,3.25,1.95,2,13.05,1.34),cyl(15.45,8.75,1.95,2,10.4,1.34)])
    return join([block(0,0,0,w,d,1.5),block(1,1,1.4,7,8,2.9),
                 *[block(x,1.5,4.1,1.2,7,1.9) for x in (1.3,3.9,6.5)]])


@lru_cache(None)
def template(style):
    b=PARTS[GROUPS[style][0]]
    i=b["id"]
    w,d,h=(b[k] for k in "wdh")
    if b["key"] in ("A","R","D"):
        obj=housing(style,w,d,h)
    elif i[0] in "SC":
        obj=civic(i,w,d,h)
    elif i[0] in "EG":
        obj=power(i,w,d,h)
    else:
        obj=tower(i,w,d,h)
    obj=obj.simplify(1e-6)
    assert obj.status()==m.Error.NoError and obj.volume()>0, i
    assert len(obj.decompose())==1,(i,len(obj.decompose()))
    assert np.allclose(obj.bounding_box(),(0,0,0,w,d,h),atol=1e-5), (i,obj.bounding_box())
    raw=obj.to_mesh()
    return np.array(raw.vert_properties[:,:3],dtype=float), np.array(raw.tri_verts,dtype=int)


def geometry(code,s):
    xyz,tri=template(shape(PARTS[code]))
    return np.round(xyz*s,5), tri


if __name__=="__main__":
    for style in sorted(GROUPS):
        print(style, len(template(style)[1]))
