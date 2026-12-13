"""Vector axonometric drawing of the supplied board and real printable solids."""
import math

import numpy as np

from art import paper, INK, TEAL, WHITE, mix
from miniatures import geometry
from parts import CAT, PARTS, shape, polygon
from terrain import INLAYS


def overview(p, x, y, width):
    # Oblique view from the south-east, looking down 39 degrees.
    ca,sa=math.cos(.26),math.sin(.26)
    el=.685
    se,ce=math.sin(el),math.cos(el)
    k=width/(840*ca+594*sa)
    def screen(u,v,z=0):
        return ca*u-sa*v,se*(sa*u+ca*v)-ce*z
    def level(z):
        return [screen(a,b,z) for a,b in ((0,0),(840,0),(840,594),(0,594))]
    p.c.saveState()
    p.c.translate(x+594*sa*k,y)
    p.c.scale(k,k)
    p.polygon([(a+4,b+12) for a,b in level(-1)],"#DADFD7")
    p.polygon([level(0)[j] for j in (1,2,3)]+[level(-8)[j] for j in (3,2,1)],"#879692",INK,.6)
    p.polygon(level(0),"#FAFBF4",INK,.9)
    p.c.saveState()
    p.c.transform(ca,se*sa,-sa,se*ca,0,0)
    paper.ground(p,printed=True)
    for patch in INLAYS:
        p.polygon(patch.poly.exterior.coords[:],"#70BFD9" if patch.kind=="水" else "#82AF64")
    p.line([(420,6),(420,588)],"#849490",.8,[3,3])
    # Cast shadows of the nominal outlines, then draw the actual meshes.
    for b in PARTS.values():
        outline=polygon(b)
        from shapely.affinity import translate
        shade=outline.union(translate(outline,.39*b["h"],.25*b["h"])).convex_hull
        p.polygon(list(shade.exterior.coords),"#B4BFB3")
    p.c.restoreState()
    # Water and park colour is part of the paper. Show a few hand-placed sponge tufts.
    from shapely import Point
    rng=np.random.default_rng(70)
    for patch in INLAYS:
        if patch.kind=="水": continue
        x0,y0,x1,y1=patch.poly.bounds
        n={"V1":10,"V2":6,"V3":1,"V4":1,"V5":2,"V6":2,
           "V7":2,"V8":2,"V9":3,"V10":2,"V11":2,"V12":3}[patch.id]
        placed=[]
        for _ in range(300):
            u,v=rng.uniform([x0,y0],[x1,y1])
            if not patch.poly.covers(Point(u,v)) or any(math.hypot(a-u,b-v)<5 for a,b in placed):
                continue
            placed.append((u,v))
            xx,yy=screen(u,v,1.8)
            p.dot(xx+.62,yy+.61,2.8,"#527B46")
            p.dot(xx,yy,2.48,"#3D7445")
            p.dot(xx-.62,yy-1,1.65,"#63974A")
            if len(placed)==n:break
    light=np.array([-.53,-.38,.75])
    eye=np.array([ce*sa,ce*ca,se])
    for i,b in sorted(PARTS.items(),key=lambda pair:pair[1]["x"]*sa+pair[1]["y"]*ca):
        points,indices=geometry(i,1)
        u,v,z=points.T
        u=u-b["w"]/2
        v=v-b["d"]/2
        # 3MF has +y towards the back. Board paper has +y towards the viewer.
        c,t=math.cos(b["a"]),math.sin(b["a"])
        xx=b["x"]+c*u-t*v
        yy=b["y"]-t*u-c*v
        xyz=np.column_stack([xx,yy,z])
        a=xyz[indices]
        N=np.cross(a[:,2]-a[:,0],a[:,1]-a[:,0])
        N/=np.linalg.norm(N,axis=1)[:,None]
        base=CAT[b["key"]]["color"]
        if shape(b)=="D_hip": base="#DE7644"
        if shape(b).endswith("shed"): base="#178879"
        uv=np.column_stack(screen(xx,yy,z))
        for n in np.argsort(a.mean(axis=1)@eye):
            if N[n]@eye<1e-6:
                continue
            illum=float(N[n]@light)
            color=mix(base,WHITE,illum*.22) if illum>0 else mix(base,INK,-illum*.56)
            p.polygon(uv[indices[n]].tolist(),color,color,.108)
    p.c.restoreState()
    return se*k*(840*sa+594*ca)


if __name__=="__main__":
    from parts import TEMP
    p=paper.Sheet(TEMP/"preview.pdf", 350,200,"Finished board")
    p.begin()
    print(overview(p,7,7,336))
    p.c.showPage()
    p.c.save()
