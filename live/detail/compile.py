"""Compile metre-scale architectural additions. Source of geometry for web, Blender and GLB."""
from __future__ import annotations
from pathlib import Path
import argparse
import base64
from functools import lru_cache
import gzip
import hashlib
import importlib.util
import itertools
import json
from math import sin, cos, sqrt, tau
import re
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'live'))
from riverfront import nuclear
BUILD=ROOT/'tmp/live/detail'
COLORS={
    'iron':('383f43',.33,.78),'steel':('abb3b4',.3,.74),'zinc':('778389',.45,.63),
    'brass':('d7a854',.28,.76),'copper':('a5613f',.38,.72),'patina':('3e8279',.51,.39),
    'oak':('b48252',.67,.03),'walnut':('673e29',.52,.03),'stone':('d5c3a8',.77,.02),
    'concrete':('aeb4b3',.83,.01),'porcelain':('f6edd8',.33,.04),'glass':('428798',.16,.38),
    'rubber':('242931',.78,.01),'light':('ffda8f',.33,.0),'red':('ac4631',.62,.07),
    'green':('488045',.75,.0),'solar':('1e4166',.19,.51),'fabric':('ead7b2',.82,.0)
}
CIVIC={'C1':('cityhall',2),'C2':('court',2),'C3':('civic_annex',2),'C4':('clinic',3),
       'S1':('library_school',4),'S2':('middle_school',4),'S3':('high_school',5),
       'B1':('market',1),'B2':('offices',0),'B3':('factory',7),'E1':('wind',6),
       'E2':('photovoltaic',6),'E3':('microstation',None),'E4':('gas',7),'G1':('substation',6)}
SCENERY={'P1':'pavilion','T1':'station','T2':'northbridge','T3':'footway','T5':'southbridge',
         'P2':'courtpark','Quay':'quayedge','Island':'wetbanks','Floodplain':'foothill',
         'Stops':'stops','TreePits':'quayplant','Crossings':'crosswalks','Viaduct':'railspan'}
QUAY={335,358,386,330,465,346}

def config():
    page=(ROOT/'output/live/Silverville-Live.html').read_bytes()
    raw=gzip.decompress(base64.b64decode(re.search(rb'<script id="routes"[^>]*>([^<]+)',page)[1]))
    model=json.loads(raw)
    data=gzip.decompress((ROOT/'assets/closeup/studio-board.gz').read_bytes())
    board=json.loads(re.search(rb'<script id="data"[^>]*>([^<]+)',data)[1])
    assert len(model['lots'])==926 and len(board['blocks'])==348
    homes={b['id']:b['index']for b in model['study']['homes']}
    specs={}
    for b in board['blocks']:
        code=b['id']
        if code in CIVIC:
            module,index=CIVIC[code]
        elif code in SCENERY:
            module,index=SCENERY[code],None
        else:
            index=b['source']
            if code in homes:assert index==homes[code],code
            k,n=code[0],int(code[1:])
            module={'D':'detached','R':'rowhouse','A':'apartment'+str(n),
                    'O':('spire' if n<=5 else 'office')+str(n),'H':'hotel'+str(n),
                    'M':('quay' if index in QUAY else 'shop')+str(index)}[k]
        specs[code]=module,index
    for code,module in SCENERY.items():specs[code]=(module,None)
    for i in sorted(QUAY):
        if not any(n==i for _,n in specs.values()):specs['Q'+str(i)]=('quay'+str(i),i)
    represented={index for _,index in specs.values() if index is not None}
    for index,lot in enumerate(model['lots']):
        if index in represented:continue
        category=lot['type'] if lot['type'] in ('shop','loft','block') else 'towers'
        specs['X'+str(index)]=('background_'+category,index)
    assert {i for _,i in specs.values()if i is not None}==set(range(926))
    return model,specs,hashlib.sha256(raw).hexdigest()

def cross(a,b):
    x,y,z=a;u,v,w=b
    return y*w-z*v,z*u-x*w,x*v-y*u

def norm(a):
    length=sqrt(sum(x*x for x in a))
    if length<1e-8:raise ValueError('Zero-length beam')
    return tuple(x/length for x in a)

def axes(direction):
    t=norm(direction);reference=(0.,0.,1.)if abs(t[2])<.999999 else (0.,1.,0.)
    x=norm(cross(reference,t))
    return x,cross(t,x),t

def fan(face):
    return [(face[0],face[i],face[i+1])for i in range(1,len(face)-1)]

@lru_cache(None)
def box_shape(chamfer):
    # Each corner gets three vertices where the chamfer meets the main planes.
    signs=list(itertools.product([-1.,1.],repeat=3))
    ids=[(p,i)for p in signs for i in range(3 if chamfer else 1)]
    corners=np.array([p for p,i in ids])
    offsets=np.array([[0 if j==i or not chamfer else -p[j] for j in range(3)]for p,i in ids])
    v=corners+offsets*.15
    normals=[n for n in itertools.product([-1,0,1],repeat=3)
             if sum(abs(x)for x in n) in ((1,2,3)if chamfer else (1,))]
    triangles=[]
    for n in normals:
        proj=v@np.array(n)
        idx=np.where(np.abs(proj-proj.max())<1e-6)[0]
        a,b,_=np.array(axes(n))
        order=np.argsort(np.arctan2(v[idx]@b,v[idx]@a))
        triangles.extend(fan(idx[order]))
    return corners,offsets,np.asarray(triangles,dtype=np.uint32)

@lru_cache(None)
def round_shape(n):
    if not 3<=n<=256:raise ValueError('Unsupported cylinder resolution')
    vs=np.array([(cos(tau*i/n),sin(tau*i/n))for i in range(n)])
    fs=fan(list(reversed(range(n))))+fan(list(range(n,2*n)))
    for i in range(n):
        j=(i+1)%n
        fs.extend([(i,j,j+n),(i,j+n,i+n)])
    return vs,np.array(fs,dtype=np.uint32)

class Kit:
    def __init__(self,plan,code,module,index,materials):
        self.plan=plan;self.code=code;self.module=module;self.index=index;self.materials=materials
        # E3 uses a site-local frame like a landmark, but has no lots[] index.
        lot=plan['lots'][index] if index is not None else None
        if code=='E3':
            lot=nuclear.site(plan)
        self.lot=lot
        self.origin=np.zeros(3); self.rot=np.eye(3)
        if lot:
            c,s=cos(lot['a']),sin(lot['a'])
            self.origin[:2]=lot['x'],lot['y']
            self.rot=np.array([[c,s,0.],[-s,c,0.],[0.,0.,1.]])
            if code=='E3':
                self.origin[2]=nuclear.BASE
            elif code in CIVIC:
                self.rot*=lot['scale'];self.origin[2]=.145
            elif index in QUAY:
                self.origin+=np.array([0.,-(lot['d']-1.08)/2,.15])@self.rot
        self.parts=[]

    def surface(self,key):
        if key not in self.materials:
            if key in COLORS:rgb,r,m=COLORS[key]
            elif re.fullmatch(r'#[0-9a-fA-F]{6}',key):rgb,r,m=key[1:],.59,.04
            else:raise ValueError(f'{self.code}: unknown material {key!r}')
            name=key if key in COLORS else 'Enamel_'+key[1:].lower()
            self.materials[key]=dict(name=name,hex='#'+rgb,roughness=r,metalness=m,emission=2.4 if key=='light'else 0.)
        return self.materials[key]

    def put(self,v,f,mat,tier):
        assert tier in (0,1,2)and len(f)>0 and len(v)>=3,(self.code,mat,tier)
        self.surface(mat)
        self.parts.append((v,f,mat,int(tier)))

    def box(self,x,y,z,w,d,h,mat,rz=0,bevel=0,tier=1):
        if min(w,d,h)<=0 or bevel<0 or bevel*2>=min(w,d,h):raise ValueError((self.code,w,d,h,bevel))
        coords,offsets,f=box_shape(bevel>0)
        v=coords*(w*.5,d*.5,h*.5)
        if bevel:v+=offsets*bevel
        if rz:
            c,s=cos(rz),sin(rz)
            v=v@np.array([[c,s,0],[-s,c,0],[0,0,1]])
        self.put(v+(x,y,z),f,mat,tier)

    def bar(self,a,b,w,d,mat,tier=1):
        a,b=np.array(a),np.array(b)
        side,up,_=axes(b-a)
        assert min(w,d)>0
        v,_,f=box_shape(False)
        basis=np.array([np.multiply(side,w),np.multiply(up,d),b-a])
        self.put((v@basis+a+b)*.5,f,mat,tier)

    def _rod(self,center,axis,r,top,h,mat,n,tier):
        assert min(r,top,h)>0,(self.code,r,top,h)
        base,f=round_shape(int(n))
        v=np.empty((2*n,3));v[:n,:2]=base*r;v[n:,:2]=base*top
        v[:n,2]=-h/2;v[n:,2]=h/2
        self.put(v@np.array(axes(axis))+center,f,mat,tier)

    def cyl(self,x,y,z,r,h,mat,n=16,axis='Z',top=None,tier=1):
        direction={'X':(1,0,0),'Y':(0,1,0),'Z':(0,0,1)}[axis.upper()]
        self._rod((x,y,z),direction,r,r if top is None else top,h,mat,int(n),tier)

    def beam(self,a,b,r,mat,n=8,tier=1):
        a,b=np.array(a),np.array(b)
        self._rod((a+b)*.5,b-a,r,r,np.linalg.norm(b-a),mat,int(n),tier)

    def mesh(self,vertices,faces,mat,tier=1):
        v=np.array(list(vertices),dtype=np.float64)
        f=np.array([tri for face in faces for tri in fan(tuple(face))],dtype=np.int64)
        assert f.min()>=0 and f.max()<len(v)
        self.put(v,f.astype(np.uint32),mat,tier)

    def export(self,folder):
        if not self.parts:raise ValueError('No geometry: '+self.code)
        vs,fs,mats,levels=zip(*self.parts)
        v=np.concatenate(vs)@self.rot
        a,b=v.min(0),v.max(0)
        if self.lot is None:
            self.origin=np.round((a+b)/2,2);self.origin[2]=0.
            v-=self.origin
        else:
            a+=self.origin;b+=self.origin
        v=v.astype('<f4')
        assert np.all(np.isfinite(v))
        sizes=np.fromiter(map(len,fs),np.int32)
        part=np.repeat(np.arange(len(fs),dtype='<u4'),sizes)
        idx=np.cumsum([0]+[len(x)for x in vs[:-1]],dtype='<u4')
        f=np.concatenate(fs)+idx[part,None]
        lut={m:i for i,m in enumerate(self.materials)}
        mat=np.array([lut[i] for i in mats],dtype='<u2')[part]
        level=np.array(levels,dtype='u1')[part]
        tri=v[f].astype(np.float64)
        normals=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        areas=np.linalg.norm(normals,axis=1)
        if areas.min()<1e-12:raise ValueError((self.code,'degenerate triangle',part[areas.argmin()],areas.min()))
        fn=f'sites/{self.code}.npz'
        np.savez(folder/fn,v=v,f=f,mat=mat,level=level,part=part)
        return dict(id=self.code,module=self.module,lot=self.index,origin=self.origin.tolist(),
                    bounds=[a.round(6).tolist(),b.round(6).tolist()],file=fn,sha256=hashlib.sha256((folder/fn).read_bytes()).hexdigest(),primitives=len(fs),
                    vertices=len(v),triangles=len(f),tierTriangles=np.bincount(level,minlength=3).tolist())

@lru_cache(None)
def source(key):
    path=HERE/'sites'/(key+'.py')
    spec=importlib.util.spec_from_file_location('sv_'+key,path)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def run(folder,partial=False):
    model,specs,sha=config()
    (folder/'sites').mkdir(parents=True,exist_ok=True)
    materials={};sites=[];issues=[]
    for code,(module,i)in specs.items():
        try:
            k=Kit(model,code,module,i,materials)
            source(module).build(k)
            sites.append(k.export(folder))
        except Exception as e:
            import traceback
            if module not in issues:traceback.print_exc()
            issues.append(module)
    if issues:print('Failed',len(issues),sorted(set(issues)))
    if not partial and (issues or set(p.stem for p in (HERE/'sites').glob('*.py'))-set(k[0]for k in specs.values())):
        raise ValueError('Missing or unassigned modules. Check the site registry.')
    stats={k:sum(s[k]for s in sites)for k in ('vertices','triangles','primitives')}
    stats.update(sites=len(sites),modules=len(set(s['module']for s in sites)),
                 tierTriangles=np.array([s['tierTriangles'] for s in sites]).sum(0).tolist())
    manifest=dict(schema=1,baseRoutesSHA256=sha,materials=list(materials.values()),sites=sites,stats=stats)
    (folder/'manifest.json').write_bytes((json.dumps(manifest,ensure_ascii=False,indent=1)+'\n').encode('utf-8'))
    print('Shared detail geometry:',stats,'materials',len(materials))
    return manifest

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,default=BUILD)
    parser.add_argument('--partial',action='store_true',help='Development only, skip incomplete modules')
    args=parser.parse_args()
    run(args.out,args.partial)
