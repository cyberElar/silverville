"""Single-solid, flat-bottom miniatures. No Blender scene or assets are read."""
import math
from functools import lru_cache

import manifold3d as m
import numpy as np

from parkforms import footbridge
from plan import PARTS, GROUPS, BRIDGES, BLOCKS, SEAM, TEMP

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
    return loft(x,y,z,w,d,h,w,.8,0,(.8-d)/2)


def housing(b):
    w,d,h=(b[k] for k in 'wdh')
    if b['key']=='D':
        return block(0,0,0,w,d,h-1.8)+loft(0,0,h-1.8,w,d,1.8,.82,d if b['model']=='D_gable' else d*.52)
    if b['key']=='R':
        row=[block(0,0,0,w,d,h-1.65)]
        for k in range(int(w/4.5)):
            x=k*4.5
            if b['model'].endswith('gable'):
                row.append(loft(x,0,h-1.65,4.5,d,1.65,1,d))
            else:
                lo=x+(.35 if k else 0)
                hi=x+4.5-(.35 if x+4.5<w else 0)
                row.append(shed(lo,0,h-1.65,hi-lo,d,1.65))
        return join(row)
    floors=[]
    for j in range(10):
        z=j*h/10
        floors.extend([block(0,0,z,w,d,h/10-.8),loft(0,0,z+h/10-.8,w,d,.4,w-.6,d-.6),
                       loft(.3,.3,z+h/10-.4,w-.6,d-.6,.4,w,d)])
    return join(floors)


def public(i,w,d,h):
    if i.startswith('S'):
        wings=[block(0,0,0,w,d,1.6),block(0,d*.4,1,w,d*.6,h-2.6),
               block(0,0,1,5,d,h-2.6),block(w-5,0,1,5,d,h-2.6)]
        if i=='S3':
            wings.extend(shed(1+j*5.5,d*.5,h-1.6,5,d*.44,1.6) for j in range(5))
        else:
            wings.append(loft(0,d*.4,h-1.6,w,d*.6,1.6,w,1.2))
        return join(wings)
    if i=='P8':
        return join([block(0,0,0,w,d,.65),block(1,1,.6,w-2,d-2,1.5),loft(0,0,2,w,d,1,w-2,d-2)])
    if i=='E1':
        # Three-blade silhouette. Support the two lower tips when printing.
        rr=w/2
        mast=h-rr
        mid=d/2
        base=block(0,0,0,w,d,1.5)
        stem=loft(rr-1.6,mid-1.3,1.4,3.2,2.6,mast-1.4,1.9,1.8)
        hub=M.cylinder(3,1.6,1.6,24).rotate((90,0,0)).translate((rr,mid+1.5,mast))
        arms=[loft(rr-.9,mid-.74,mast,1.8,1.48,rr,1.14,1.2)]
        for sign in (-1,1):
            # Rising diagonals terminate in the hub.
            origin=0 if sign<0 else w-1.2
            arms.append(loft(origin,mid-.75,mast-5,1.2,1.5,5,1.5,1.4,rr-origin-.75,0))
        return join([base,stem,hub]+arms)
    if i=='E2':
        return join([block(0,0,0,w,d,.8),*[shed(1,1+j*8,.8,w-2,5.6,h-.8) for j in range(int((d-1)/8))]])
    if i=='E3':
        return join([block(0,0,0,w,d,1.5),block(1,1,1,w-2,d-2,9),block(3,3,10,w*.4,d-6,h-10),
                     block(w*.6,5,10,7,d-10,1.5)])
    if i=='E4':
        return join([block(0,0,0,w,d,2),block(1,1,2,w*.55,d-2,h*.58),cyl(.8*w,5,1,2.1,h-1,1.5),
                     cyl(.8*w,d-5,1,2.1,h*.83,1.5)])
    if i=='G1':
        return join([block(0,0,0,w,d,2),block(1,1,2,w-2,d-2,4),
                     *[block(x,2,6,2,d-4,h-6)for x in (1.8,5.7,9.4)]])
    if i=='T1':
        return join([block(0,0,0,w,d,4),block(1,1,3,w-2,d-2,h-6),
                     *[loft(1+j*w/5,1,h-3,w/5-2,d-2,3,w/5-2,3) for j in range(5)]])
    if i=='B3':
        return join([block(0,0,0,w,d,h-3),*[shed(j*w/5,0,h-3,w/5,d,3)for j in range(5)]])
    if i=='B2':
        return join([block(0,0,0,w,d,3),block(1,1,3,w*.55,d-2,h-3),block(w*.59,2,3,w*.39,d-4,h*.55)])
    if i=='B1' or i[0]=='M':
        return join([block(0,0,0,w,d,h-2),loft(0,0,h-2,w,d,2,w-1,d*.4)])
    if i[0] in 'OH':
        return join([block(0,0,0,w,d,3),block(.6,.6,3,w-1.2,d-1.2,h-5),block(2,2,h-2,w-4,d-4,2)])
    # Civic buildings are reused as unit templates, then fitted to the exact footprint.
    return civic(i,w,d,h)


def civic(i,w,d,h):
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


PRINT = PARTS | {b['id']:dict(b,model='Deck_'+b['id'],key='bridge') for b in BRIDGES}
STYLES = {q:[*ls] for q,ls in GROUPS.items()}
for key in PRINT.keys()-PARTS.keys():
    STYLES[PRINT[key]['model']]=[key]


@lru_cache(None)
def solid(model,key,w,d,h):
    if model in ('Deck_T3W', 'Deck_T3E'):
        return footbridge()
    if key in ('A','R','D'):
        obj=housing(dict(key=key,w=w,d=d,h=h,model=model))
    elif key=='bridge':
        obj=block(0,0,0,w,d,h)
    else:
        i=model if model.startswith(('O','M','H','S')) else key
        obj=public(i,w,d,h)
    obj=obj.simplify(1e-6)
    assert obj.status()==m.Error.NoError and obj.volume()>0 and len(obj.decompose())==1,model
    raw=obj.to_mesh()
    vertices=np.array(raw.vert_properties[:,:3],dtype=float)
    vertices-=vertices.min(0)
    vertices*=[w,d,h]/vertices.max(0)
    return np.round(vertices,5),np.array(raw.tri_verts,dtype=int)


def mesh(b):
    return solid(b['model'],b['key'],b['w'],b['d'],b['h'])


def geometry(code,s):
    pts,tris=mesh(PRINT[code])
    return np.round(pts*s,5),tris


def meshes():
    """Keep a local-space copy for the simple Blender scene and a packed WebGL mesh per address."""
    import json,gzip,struct
    from plan import DATA, dump
    shapes={}
    raw=bytearray()
    for b in BLOCKS:
        vs,faces=mesh(b)
        name=b['id']
        if b['model'] not in shapes and b['key']!='R':
            shapes[b['model']]=[vs.tolist(),faces.tolist()]
        x,y,z=vs.T
        c,s=math.cos(b['a']),math.sin(b['a'])
        x=x-b['w']/2
        y=y-b['d']/2
        xyz=np.column_stack([b['x']-SEAM+x*c+y*s,z,b['y']-DATA['height']/2-x*s+y*c])
        q=np.rint(1000*xyz).astype('<i4')
        rgba=np.tile(np.array([244,243,236,0],dtype='u1'),(len(vs),1))
        rgba[z<b['h']*.07,:3]=[197,205,196]
        if b['key']=='C4':rgba[z>b['h']*.93,:3]=[206,91,57]
        if b['key']=='E2':rgba[z>.79,:3]=[46,92,133]
        if b['key']=='S' and name=='S3':rgba[z>b['h']*.94,:3]=[64,107,126]
        label=json.dumps(dict(name=name)).encode()
        label+=b' '*(-len(label)%4)
        raw+=struct.pack('<III',len(label),len(vs),len(faces))+label
        raw+=q.tobytes()+rgba.tobytes()
        raw+=faces[:,[0,2,1]].astype('<u4').tobytes()
    for b in PRINT.values():
        if b['model'] not in shapes:
            vs,f=mesh(b)
            shapes[b['model']]=[vs.tolist(),f.tolist()]
    (TEMP/'forms.json').write_text(dump(shapes),encoding='utf8')
    (TEMP/'models.gz').write_bytes(gzip.compress(raw,mtime=0))

if __name__=='__main__':meshes()
