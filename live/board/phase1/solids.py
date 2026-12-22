"""Single-solid, flat-bottom miniatures. No Blender scene or assets are read."""
import math
from functools import lru_cache

import manifold3d as m
import numpy as np

from parkforms import footbridge
from plan import PARTS, GROUPS, BRIDGES, BLOCKS, SEAM, TEMP

M = m.Manifold
ROAD_DECKS = {'Deck_'+b['id']: b for b in BRIDGES if b['id'] in ('T2','T5')}
GROOVE = .2  # One 0.2 mm layer, retaining at least 0.6 mm of deck.


def block(x, y, z, w, d, h):
    return M.cube((w,d,h)).translate((x,y,z))


def cyl(x,y,z,r,h,top=None):
    return M.cylinder(h,r,r if top is None else top,24).translate((x,y,z))


def join(items):
    return M.batch_boolean(items, m.OpType.Add)


def road_bridge(b):
    """One printable crossing. Local X runs east, Y south, Z up, in mm."""
    w,d,t,rise,clear = (b[k] for k in ('w','d','deckThickness','deckRise','clearHeight'))
    lane,walk,buffer = (b[k] for k in ('laneWidth','walkWidth','separator'))
    assert (b['levels'],b['lanes'],b['lanesPerDeck'],b['totalLanes']) == (2,4,4,8)
    assert (w,d,t,clear,lane,walk,buffer) == (78,15,.8,5,2.75,1.5,.5)
    assert rise == t+clear and b['h'] == rise+t and d == 4*lane+2*(walk+buffer)

    # Use recesses, not raised paint, to keep both the envelope and clearance.
    mid = d/2
    cuts = [block(0,mid-.25,0,w,.5,t)]
    arrow = m.CrossSection([(-2,-.25),(.5,-.25),(.5,-.75),(2,-.2),
                            (2,.2),(.5,.75),(.5,.25),(-2,.25)]).extrude(t)
    for sign in (-1,1):
        cuts.append(block(0,mid+sign*(2*lane+buffer/2)-buffer/2,0,w,buffer,t))
        for j in range(16):
            cuts.append(block(1.5+j*4.8,mid+sign*lane-.225,0,3,.45,t))
        # North pair westbound, south pair eastbound.
        direction = arrow if sign>0 else arrow.rotate((0,0,180))
        for x in (w/4,3*w/4):
            for n in (.5,1.5):
                cuts.append(direction.translate((x,mid+sign*n*lane,0)))
    deck = block(0,0,0,w,d,t) - join(cuts).translate((0,0,t-GROOVE))
    pw,pd,ph = b['padSize']
    assert (pw,pd,ph)==(4,walk,clear) and len(b['pads'])==4
    pads = [block((w-pw)/2+x,(d-pd)/2+y,t,pw,pd,ph) for x,y in b['pads']]
    bridge = join([deck,deck.translate((0,0,rise)),*pads]).simplify(1e-6)
    assert bridge.status()==m.Error.NoError and len(bridge.decompose())==1 and bridge.genus()==3
    assert math.isclose(bridge.volume(),2*deck.volume()+len(pads)*pw*pd*ph,abs_tol=1e-6)
    assert (bridge ^ block(0,mid-2*lane,t,w,4*lane,clear)).volume() < 1e-7
    return bridge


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
    if model in ROAD_DECKS:
        obj=road_bridge(ROAD_DECKS[model])
        assert np.allclose(obj.bounding_box(),[0,0,0,w,d,h],rtol=0,atol=1e-7)
        raw=obj.to_mesh64()
        return np.round(raw.vert_properties[:,:3],5),np.array(raw.tri_verts,dtype=int)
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
    if PRINT[code]['model'] in ROAD_DECKS:
        # Paper Y points south, bed Y north. Preserve the arrow directions.
        pts=pts.copy()
        pts[:,1]=PRINT[code]['d']-pts[:,1]
        tris=tris[:,[0,2,1]]
    return np.round(pts*s,5),tris


def approach_meshes(data):
    """Build the WebGL geometry once more for Blender, outside the print inventory."""
    import json, subprocess
    from pathlib import Path
    source={k:data[k] for k in ('approaches','bridges','width','height','seam')}
    script="""import {rampMeshes} from './rampforms.mjs';
import {readFileSync} from 'node:fs';
process.stdout.write(JSON.stringify(rampMeshes(JSON.parse(readFileSync(0,'utf8')))));"""
    raw=subprocess.run(['node','--input-type=module','-e',script],
                       cwd=Path(__file__).resolve().parent,input=json.dumps(source),
                       stdout=subprocess.PIPE,check=True,text=True,encoding='utf8')
    ramps=json.loads(raw.stdout)
    def inspect(code,shape):
        vs=np.array(shape['vertices'],dtype=float)
        ts=np.array(shape['faces'],dtype=np.uint64)
        slots=np.array(shape['slots'])
        obj=M(m.Mesh64(vs,ts))
        assert obj.status()==m.Error.NoError and obj.volume()>0 and obj.genus()==0,code
        assert len(obj.decompose())==1 and obj.num_tri()==len(ts)==len(slots),code
        a,b,c=vs[ts].transpose(1,0,2)
        normals=np.cross(b-a,c-a)
        assert np.all(np.linalg.norm(normals,axis=1)>1e-10),code
        assert np.all(normals[(slots>0)&(slots<6),2]>0), (code,'folded road surface')
        assert vs[:,2].min()==0,code
        return obj,vs,set(slots)
    for r in source['approaches']:
        code=r['id']
        card,vs,slots=inspect(code,ramps[code]['card'])
        pad,_,_=inspect(code,ramps[code]['pad'])
        assert {1,2,3,4,5}<=slots and (pad ^ card).volume()<1e-7,code
        b=next(b for b in source['bridges'] if b['id']==r['bridge'])
        # Verify the full sheet less the triangular wedge shaved at the toe.
        t=b['deckThickness']
        expected=r['width']*((r['flat']+r['run'])*t-t*t/(2*r['grade']))
        assert math.isclose(card.volume(),expected,abs_tol=1e-5),code
        assert math.isclose(pad.volume(),math.prod(r['padSize']),abs_tol=1e-5),code
        deck=road_bridge(b).translate((b['x']-b['w']/2,b['y']-b['d']/2,0))
        assert (card ^ deck).volume()<1e-7 and len((deck+card+pad).decompose())==1,code
        for x,y,z in r['points']:
            for dy in (-r['width']/2,r['width']/2):
                assert np.linalg.norm(vs-[x,y+dy,z],axis=1).min()<1e-5,(code,x,y,z)
    return ramps


def meshes():
    """Keep a local-space copy for the simple Blender scene and a packed WebGL mesh per address."""
    import json,gzip,struct
    from plan import DATA, dump
    shapes={}
    ramps=dict(source=DATA['approaches'],meshes=approach_meshes(DATA))
    (TEMP/'approaches.json').write_text(dump(ramps),encoding='utf8')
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
