"""Replay the Live generators without Blender, then inspect actual linked City primitives."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import sys
import types
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tmp/live-py'))
import argparse
import hashlib
import numpy as np
import shapely as sh


def check(ok,why):
    if not ok:
        raise ValueError(why)


class Capture:
    # Only explicit rings, lane faces or panes are needed here. All the other
    # faces are independently checked against the render scene by check_source.
    def __init__(self):
        self.parts=defaultdict(list)
    def add(self,verts,faces,key):
        self.parts[key].append(np.asarray(verts,dtype='<f4'))
    def face(self,verts,key):
        self.add(verts,None,key)
    def beam(self,*args): pass
    def box(self,*args): pass
    def cyl(self,*args): pass


def references(run,p):
    sys.path.insert(0,str(run/'live'))
    # Geometry-only adapter. Never import bpy or run any scene generator here.
    urban=types.ModuleType('urban_utils')
    urban.Urban=Capture
    urban.mat=lambda name,*args:'concrete' if name.endswith('cast concrete') else name
    sys.modules['urban_utils']=urban
    import crossings
    from detail.sites.northbridge import SPRING
    from riverfront.approaches import _approaches
    from riverfront.noise import build_noise,web_screens
    ref=Capture()
    info={}
    palette={k:k for k in ('steel','rib','cable','light','satin','ochre','white','yellow','reflective')}
    for code,spec in p['riverfront']['bridges'].items():
        rd=next(r for r in p['roads'] if r['name']==spec['road'])
        deck=crossings._Deck(ref,palette,rd,p['river'],spec)
        for level in (False,True):
            crossings._markings(deck,level,True)
        if code=='T2':
            crossings._arch(deck)
            for s in (SPRING,deck.length-SPRING):
                for side in (-1,1):
                    crossings._arch_pier(deck,s,side)
    concrete=ref.parts['concrete']
    check(len(concrete)==8 and len(ref.parts['rib'])==2,'T2: two ribs and four pairs of footings/shafts')
    for j in range(4):
        base,shaft=concrete[2*j:2*j+2]
        shoe=ref.parts['steel'][2*j+1]
        end=ref.parts['rib'][j%2][:12] if j<2 else ref.parts['rib'][j%2][-12:]
        check(base[:,2].min()<0 and base[:,2].max()>=shaft[:,2].min()
              and shaft[:,2].max()>=shoe[:,2].min() and shoe[:,2].min()<=end[:,2].mean()<=shoe[:,2].max(),
              'separation in T2 vertical support '+str(j))
        axis=end[:,:2].mean(0)
        check(all(np.linalg.norm(v[:,:2].mean(0)-axis)<.002 for v in (base,shaft,shoe)),
              'misaligned T2 support '+str(j))
    arms=_approaches(p)
    pads=0
    support_triangles=0
    for code,arm in arms.items():
        arm.body()
        ref.parts['road'].append(np.asarray(arm.tris['road'],dtype='<f4'))
        info[code]=len(arm.tris['road'])
        # Include hillside abutment walls and the steel hull underneath the
        # wearing surface. Check all isolated posts, bearings and caps too.
        for k in ('wall','steel'):
            ref.parts['body_'+k].append(np.asarray(arm.tris[k],dtype='<f4'))
        arm.tris.clear()
        arm.supports()
        pads+=sum(len(v['pads']) for v in arm.data['supports'])
        for k,tri in arm.tris.items():
            ref.parts['supports_'+k].append(np.asarray(tri,dtype='<f4'))
            support_triangles+=len(tri)
    ground={k:k for k in ('dark','teal','roof','alloy','glazing','concrete')}
    screens=Capture()
    report=build_noise(screens,ground,p['rail'],p['river'],p)
    check(web_screens(report)==p['railScreens'],'noise layout differs from plan')
    ref.parts['glazing']=screens.parts['glazing']
    check(len(ref.parts['glazing'])==sum(len(row['tops']) for row in p['railScreens']),'screen count')
    return ref.parts,dict(roadTriangles=info,screenBays=len(ref.parts['glazing']),
                          supportPads=pads,supportTriangles=support_triangles,screenLengthM=report['total_m'],supports=4)


def indexed_city(base):
    city=json.loads((base/'Load_01_City.gltf').read_bytes())
    wanted={'Bridge • cast concrete':'concrete','Bridge • ceramic white':'rib',
            'Bridge • marine steel':'steel','Bridge • wearing course':'road',
            'Bridge • silver':'silver','Bridge • enamel':'trim',
            'Street / White paint':'white','Bridge • glass bead paint':'reflective',
            'Street / Ivory divider':'yellow'}
    def get(i):
        acc=city['accessors'][i]
        view=city['bufferViews'][acc['bufferView']]
        path=base/city['buffers'][view['buffer']]['uri']
        check(path.resolve().parent==base.resolve() and 'byteStride' not in view,'unexpected buffer')
        dtype={5123:'<u2',5125:'<u4',5126:'<f4'}[acc['componentType']]
        return np.fromfile(path,dtype,count=acc['count']*{'SCALAR':1,'VEC3':3}[acc['type']],
                           offset=view.get('byteOffset',0)+acc.get('byteOffset',0))
    chunks=defaultdict(list)
    for index in city['scenes'][city['scene']]['nodes']:
        n=city['nodes'][index]
        name=n['extras']['source']
        screen=name.startswith('Trackside | Noise screens')
        if not screen and not name.startswith('Silverville | Silver Creek crossings'):
            continue
        check(np.array_equal(n.get('matrix',np.eye(4).ravel()),np.eye(4).ravel()),name)
        for prim in city['meshes'][n['mesh']]['primitives']:
            m=city['materials'][prim['material']]
            if screen:
                if m['extras']['finish']!='glazing':
                    continue
                check(m.get('alphaMode')=='BLEND' and m['doubleSided'] and
                      0<m['pbrMetallicRoughness']['baseColorFactor'][3]<1,'screen glass lost transparency')
                key='glazing'
            else:
                key=wanted.get(m['extras']['blenderMaterial'].removeprefix('District • '))
            if key:
                pts=get(prim['attributes']['POSITION']).reshape(-1,3)[get(prim['indices'])]
                pts[:,1:]=pts[:,[2,1]]*[-1,1]
                chunks[key].append(pts.reshape(-1,3,3))
    return {k:np.concatenate(v) for k,v in chunks.items()}


def records(a,cols):
    a=np.ascontiguousarray(a,dtype='<f4').reshape(-1,cols).copy()
    a[a==0]=0
    return Counter(a.view('V'+str(4*cols)).ravel().tolist())


def compare(ref,actual):
    for key in ('concrete','steel','rib','white','reflective','yellow','glazing','road'):
        expected=np.concatenate(ref[key])
        check(key in actual and len(expected)>0,'missing '+key)
        out=actual[key]
        if key=='road':
            check(not (records(expected,9)-records(out,9)),'approach surface triangle mismatch')
        else:
            missing=records(expected,3).keys()-records(out,3).keys()
            check(not missing,f'{key}: {len(missing)} missing coordinates')
    for name,triangles in ref.items():
        if not name.startswith(('body_','supports_')):continue
        surface=name.split('_',1)[1]
        surface={'wall':'silver'}.get(surface,surface)
        check(not (records(np.concatenate(triangles),9)-records(actual[surface],9)),name+' geometry missing')
    check(len(actual['glazing'])==2*len(ref['glazing']),'each screen bay needs two triangles')


def load(path):
    return json.loads(path.read_bytes())

def require(ok,detail):
    if not ok: raise ValueError(detail)

def passages(plan,report):
    approaches=plan['riverfront']['approaches']
    roads={r['name']:r for r in plan['roads']}
    checks={}
    for code,arm in approaches['arms'].items():
        result=report['upperLandings'][code]
        seam=np.array(result['deckEdgeM'])[:,:2]
        foot=seam.mean(0)
        path=np.asarray(arm['line'])
        station=path[-1,0]-result['flatApproachM']
        # Derive each lane boundary from the physical end edge, follow the
        # surveyed centre and preserve the actual skew of the final mouth.
        pts=np.vstack([foot,path[path[:,0]>station+.002,1:3]])
        t=np.gradient(pts,axis=0)
        normals=t[:,[1,0]]*[-1,1]/np.linalg.norm(t,axis=1)[:,None]
        direction=(seam[1]-seam[0])/15
        normals[0]=direction*np.sign(direction@normals[0])
        lanes=[]
        for offset in (-6,-3,0,3):
            line1=pts+normals*offset
            line2=pts+normals*(offset+3)
            slab=sh.Polygon(np.vstack([line1,line2[::-1]]))
            require(slab.is_valid and slab.area>0,(code,offset))
            lanes.append(slab)
        throat=sh.union_all(lanes)
        require(throat.geom_type=='Polygon' and len(throat.interiors)==0,code+' strip gap')
        turns=[]
        for k,turn in approaches['turns'][code].items():
            require(turn['receiver']==arm['road'],(code,k))
            track=sh.LineString(turn['xy'])
            receiver=roads[arm['road']]
            start,end=track.coords[0],track.coords[-1]
            if k.startswith('in'): start,end=end,start
            require(throat.distance(sh.Point(start))<1,(code,k,'turn start'))
            require(sh.LineString(receiver['points']).distance(sh.Point(end))+1.42<receiver['w']/2,
                    (code,k,'turn end'))
            turns.append(track.buffer(1.42))
        require(len(turns)==4,code)
        area=sh.union_all([throat,*turns])
        require(sh.box(-730.8,-466.2,730.8,559.8).contains(area),code+' board')
        sh.prepare(area)
        checks[code]=(lanes,turns,area)
    return checks

def project(base,name,bounds):
    doc=load(base/name)
    boxes=np.asarray(bounds)
    def intersects(low,high):
        return np.any((boxes[:,0]<=high[0]) & (boxes[:,1]<=high[1]) &
                      (boxes[:,2]>=low[0]) & (boxes[:,3]>=low[1]))
    def array(i):
        a=doc['accessors'][i]
        view=doc['bufferViews'][a['bufferView']]
        path=base/doc['buffers'][view['buffer']]['uri']
        require(path.resolve().parent==base.resolve() and 'byteStride' not in view,name)
        return np.fromfile(path,{5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']],
                           count=a['count']*{'SCALAR':1,'VEC3':3}[a['type']],
                           offset=view.get('byteOffset',0)+a.get('byteOffset',0))
    meshbounds=[]
    for mesh in doc['meshes']:
        arr=[doc['accessors'][prim['attributes']['POSITION']] for prim in mesh['primitives']]
        lo=np.min([a['min'] for a in arr],axis=0)
        hi=np.max([a['max'] for a in arr],axis=0)
        meshbounds.append(((hi+lo)/2,(hi-lo)/2))
    cache={}
    for j in doc['scenes'][doc['scene']]['nodes']:
        n=doc['nodes'][j]
        source=n['extras']['source']
        mid=n['mesh']
        require('children' not in n and all(k not in n for k in ('rotation','scale','translation')),source)
        mat=np.asarray(n.get('matrix',np.eye(4).ravel())).reshape(4,4).T
        world=mat[[0,2,1],:]*np.array([[1],[-1],[1]])
        linear,offset=world[:,:3],world[:,3]
        c,h=meshbounds[mid]
        center=linear@c+offset
        extent=np.abs(linear)@h
        if center[2]-extent[2]>2.57 or center[2]+extent[2]<.068 or not intersects(center-extent,center+extent):
            continue
        for i,prim in enumerate(doc['meshes'][mid]['primitives']):
            material=doc['materials'][prim['material']]['extras']['blenderMaterial']
            if (mid,i) not in cache:
                cache[mid,i]=array(prim['attributes']['POSITION']).reshape(-1,3),array(prim['indices'])
            vertices,indices=cache[mid,i]
            points=(vertices@linear.T+offset)[indices].reshape(-1,3,3)
            yield source,material,points

def clearance(root,plan):
    base=root/'output/UE5/Base'
    regions=passages(plan,load(base/'source_check.json'))
    bounds=[a.bounds for _,_,a in regions.values()]
    asphalt=[]
    obstacles=Counter()
    examples={}
    tests=0
    caps=Counter()
    for layer in load(base/'layers.json')['layers']:
        name=layer['file']
        for source,material,faces in project(base,name,bounds):
            if source=='asphalt':
                require(abs(faces[:,:,2]-.07).max()<.002,'nonlevel street')
                asphalt.append(faces[:,:,:2])
                continue
            # Isolate thin road paint, expansion joints and the crossing wash
            # from higher solid parts. Do not mask whole materials or objects.
            high=faces[:,:,2].max(axis=1)
            low=faces[:,:,2].min(axis=1)
            paint=material.endswith(('White paint','Ivory divider','glass bead paint','Rain iron'))
            wash=source.startswith('Silverville | Silver Creek crossings') and material.endswith('marine steel')
            skip=((paint|wash)&(low>=.068)&(high<=.0901))
            if source.startswith('Avenues_') and material.endswith('White paint'):
                # Only the two flat crosswalk/stop-bar paint elevations in avenues.py.
                for z in (.092,.096):
                    skip|=(abs(high-z)<1e-6)&(abs(low-z)<1e-6)
            candidates=faces[(high>.072)&(low<=2.57)&~skip]
            if not len(candidates):continue
            lo=candidates[:,:,:2].min(axis=1)
            hi=candidates[:,:,:2].max(axis=1)
            for code,(_,_,area) in regions.items():
                x,y,u,v=area.bounds
                local=candidates[(lo[:,0]<=u)&(lo[:,1]<=v)&(hi[:,0]>=x)&(hi[:,1]>=y)]
                if not len(local):continue
                tests+=len(local)
                # Convex hull preserves the projections of vertical faces as lines.
                proj=sh.convex_hull(sh.polygons(local[:,:,:2]))
                hits=sh.intersects(area,proj)
                if hits.any() and material.endswith('Bridge • wearing course'):
                    # Rounded ends of a turning envelope extend onto the final
                    # sloping road face. Never count this as a free-standing
                    # obstruction or allow any slope above the level lanes.
                    throat=sh.union_all(regions[code][0])
                    for h in np.flatnonzero(hits):
                        tr=local[h]
                        norm=np.cross(tr[1]-tr[0],tr[2]-tr[0])
                        if norm[2]<=0 or np.linalg.norm(norm[:2])>.06*norm[2]:
                            continue
                        clipped=proj[h].intersection(throat)
                        if not clipped.is_empty:
                            pts=sh.get_coordinates(clipped)
                            z=tr[0,2]-(pts-tr[0,:2])@norm[:2]/norm[2]
                            if abs(z-.07).max()>=.002:continue
                        zone=proj[h].intersection(area)
                        if zone.distance(sh.LineString(load(base/'source_check.json')['upperLandings'][code]['deckEdgeM']))>1.42:continue
                        pts=sh.get_coordinates(zone)
                        z=tr[0,2]-(pts-tr[0,:2])@norm[:2]/norm[2]
                        if z.max()>.08:continue
                        caps[code]=max(caps[code],float(z.max()-.07))
                        hits[h]=False
                if hits.any():
                    key=(code,source,material)
                    obstacles[key]+=int(hits.sum())
                    examples[key]=local[hits][0].tolist()
    require(len(asphalt)>0,'asphalt missing')
    road=sh.union_all(sh.polygons(np.concatenate(asphalt)))
    report={}
    for code,(lanes,turns,area) in regions.items():
        missing=[float(g.difference(road).area) for g in lanes+turns]
        report[code]=dict(lanes=len(lanes),turns=len(turns),areaM2=area.area,uncoveredM2=missing,
                          turnCapSlopeRiseM=caps[code],obstructions=sum(n for k,n in obstacles.items() if k[0]==code))
    print(report,flush=True)
    for key,cnt in obstacles.items():print(key,cnt,examples[key],flush=True)
    require(all(not g.difference(road).area for ll,tt,_ in regions.values() for g in ll+tt),'uncovered road')
    require(not obstacles,'solid intrusions')
    return dict(sites=report,triangleTests=tests,clearanceBandM=[.072,2.57])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[2])
    parser.add_argument('--plan',type=Path,help='Matching Live plan. Default is tmp/live/plan.json.')
    args=parser.parse_args()
    root=args.root.resolve()
    base=root/'output/UE5/Base'
    plan=args.plan or root/'tmp/live/plan.json'
    pinned=(root/'live/ue5/closeup.sha256').read_text(encoding='ascii').strip()
    manifest=load(base/'manifest.json')
    source=load(base/'source_check.json')
    require(source['ok'] and source['sourceSHA256']==manifest['sourceSHA256']==pinned,'source version')
    require(manifest['layout']=='legacy-closeup-348' and manifest['revision']=='riverfront','layout')
    with (root/'output/models/Silverville-Closeup.blend').open('rb') as f:
        require(hashlib.file_digest(f,'sha256').hexdigest()==pinned,'Closeup mismatch')
    p=load(plan)
    require(p['riverfront']['approaches']==load(root/'live/riverfront/approaches/layout.json'),
            'Expected the same near-shore layout. Supply --plan with the matching Live plan.')
    ref,info=references(root,p)
    compare(ref,indexed_city(base))
    info['comparedToCity']=True
    info['passage']=clearance(root,p)
    print(json.dumps(info,ensure_ascii=False))


if __name__=='__main__':
    main()
