"""Move original full-detail office and housing meshes in the C3-corrected edition.

From the project root, in PowerShell:
& $blender -b --factory-startup --disable-autoexec tmp/scratch/ultraprint/blendcity/Silverville-Ultra-Civic.blend --python-exit-code 1 -P live/board/ultraprint/move_offices_blend.py

Use -- --survey to inventory the original parcels, -- --check-only to rehearse.
Coordinates are world metres, East / North / up. The classroom insert uses its
own 1:2500 coordinates. This script does not edit any archived models or plans.
"""
from pathlib import Path
from collections import Counter, defaultdict
import hashlib
import importlib.util
import json
import math
import sys
import uuid

import bpy
import numpy as np
from mathutils import Vector, Matrix

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
TMP=ROOT/'tmp/scratch/ultraprint/officeblend'
TMP.mkdir(parents=True,exist_ok=True)
OUT=TMP/'Silverville-Ultra-River.blend'
BASE=TMP.parent/'blendcity/Silverville-Ultra-Civic.blend'
PLAN=HERE/'waterfront.json'
sys.path[:0]=[str(HERE),str(ROOT/'live/riverfront')]
import check_blend as qa
import relocate_blend as civic
from relocate_blend import AUDIT, model as desk, replace, vertices, world, turn, facet_hash, digest, DESK, FULL, TOUR, PREVIEW

ARCH='Silverville | Architecture'
HOMES='Riverside | 河湾住宅'
LAND='07 • Context buildings and trees'
TREES='Silverville | Woodland'
PLANT='Street planting'
RESIDENTIAL={'detached','row','apartment'}
OFFICES={i:f'O{j:02}'for j,i in enumerate(qa.OFFICES,1)}
RIVER_MAT='Waterfront • '
EPS=.00015


def point(d):
    return np.array([d['x'],d['y']],float)


def angle(d):
    return d['new']['a']-d['old']['a']


def move_xy(xy,d,mini=False):
    origin,target=point(d['old']),point(d['new'])
    if mini:
        origin,target=desk(origin),desk(target)
    return (xy-origin)@turn(angle(d)).T+target


def metadata(survey):
    assert bpy.app.background and Path(bpy.data.filepath).samefile(BASE)
    source,sites,_=qa.detail.config()
    by_source={index:k for k,(_,index) in sites.items()if index is not None and index>=8}
    if survey:
        doc={'moves':[dict(id=k,source=i,old=source['lots'][i],new=source['lots'][i])for i,k in OFFICES.items()]}
    else:
        doc=json.loads(PLAN.read_text(encoding='utf8'))
    moves={int(move['source']):move for move in doc['moves']}
    assert len(moves)==len(doc['moves']) and set(OFFICES)<=set(moves)
    for i,d in moves.items():
        assert i>=8 and by_source[i]==d['id'] and i not in qa.replay.SHOPS,(i,d)
        for k in ('x','y','a'):
            assert abs(source['lots'][i][k]-d['old'][k])<1.e-5,(i,k,d)
            assert math.isfinite(d['new'][k])
    assert len(source['lots'])==926
    assert set(OFFICES.values())<={d['id']for d in moves.values()}
    return source,moves,doc


def scenic(child,group):
    if child not in bpy.data.collections:
        result=bpy.data.collections.new(child)
        group.children.link(result)
        return result
    result=bpy.data.collections[child]
    assert result.name in group.children
    return result


def ranges(lots,moves,residential):
    """Match source topology and positions across each joined mesh block.

    A landmark may straddle a 78k-vertex split. Work in creation order and
    never infer parcel membership via a distance threshold or material name.
    """
    group=bpy.data.collections[HOMES if residential else ARCH]
    pos,loops,counts=qa.merged(group)
    builder=qa.definitions('live/neighborhood.py'if residential else 'live/facades.py')
    palette=builder._palette()
    if residential:
        street,locations=qa.gardens()
    v=f=t=0
    ids={}
    for i,b in enumerate(lots):
        if i<8 or i in qa.replay.SHOPS or (b['type']in RESIDENTIAL)!=residential:
            continue
        entry=qa.Geometry()
        first=len(locations)if residential else 0
        if residential:
            house=builder._Lot(entry,palette,b,street)
            if b['type']=='apartment':house.apartment()
            else:house.house(b['type']=='row')
        else:builder._building(entry,b,palette)
        n=len(entry.verts)
        m=len(entry.faces)
        idx=np.fromiter((k for face in entry.faces for k in face),np.int32)
        qa.close(pos[v:v+n],np.float32(entry.verts),f'base {i}')
        assert np.array_equal(counts[f:f+m],list(map(len,entry.faces)))
        assert np.array_equal(loops[t:t+len(idx)],idx+v)
        if i in moves:
            ids[i]=(v,v+n,first,len(locations)if residential else 0,m,len(idx)-2*m)
        v+=n
        f+=m
        t+=len(idx)
    assert v==len(pos) and f==len(counts) and t==len(loops)
    if residential:
        qa.close([o.location[:] for o in bpy.data.collections[PLANT].objects],locations,PLANT)
    return pos.astype(float),ids


def base_geometry(lots,moves,rows,dry):
    for homes,name in [(False,ARCH),(True,HOMES)]:
        if not any((lots[i]['type']in RESIDENTIAL)==homes for i in moves):continue
        pos,ids=ranges(lots,moves,homes)
        verts=pos.copy()
        planted=list(bpy.data.collections[PLANT].objects)
        for i,(a,b,first,end,faces,tris)in ids.items():
            d=moves[i]
            rows[i].update(batch=name,range=[a,b],faces=faces,baseTris=tris,
                           gardenRange=[first,end],base=pos[a:b].copy())
            if dry:continue
            verts[a:b,:2]=move_xy(pos[a:b,:2],d)
            for obj in planted[first:end]:
                assert not obj.parent and obj.type in ('MESH','LIGHT')
                obj.location.x,obj.location.y=move_xy(np.array(obj.location[:2]),d)
                obj.rotation_euler.z+=angle(d)
        if dry:continue
        at=0
        for obj in bpy.data.collections[name].objects:
            span=slice(at,at+len(obj.data.vertices))
            if not np.array_equal(verts[span],pos[span]):
                before=facet_hash(obj)
                replace(obj,verts[span])
                assert facet_hash(obj)==before
            at=span.stop
        assert at==len(pos)


def detail(moves,rows,dry):
    root=bpy.data.collections[qa.ULTRA]
    objects=defaultdict(list)
    for obj in root.all_objects:
        if obj.type=='MESH'and obj.get('sv_lot')in moves:
            objects[int(obj['sv_lot'])].append(obj)
    assert set(objects)==set(moves)
    for i,d in moves.items():
        tri=Counter()
        tiers={}
        for obj in objects[i]:
            level=int(obj['sv_level'])
            assert obj['sv_site']==d['id'] and np.linalg.norm(np.array(obj.location[:2])-point(d['old']))<.0001
            original=world(obj)
            assert level not in tiers
            tri[level]+=len(obj.data.polygons)
            tiers[level]=dict(name=obj.name,src=original,uv=facet_hash(obj))
            if dry:continue
            obj.location.x,obj.location.y=point(d['new'])
            obj.rotation_euler.z+=angle(d)
            x,y=np.floor(point(d['new'])/200).astype(int)
            bucket=f'U{level} • 200 m • X{x:+d} Y{y:+d}'
            group=scenic(bucket,root.children[qa.TIERS[level]])
            old,=obj.users_collection
            if group!=old:
                group.objects.link(obj)
                old.objects.unlink(obj)
            obj['Waterfront ID']=d['id']
            obj['Waterfront road']=d['new'].get('road','')
            qa.close(world(obj)[:,:2],move_xy(original[:,:2],d),obj.name,tol=EPS)
        rows[i].update(tiers=tiers,triangles=dict(tri))


def tower_ranges(lots,verts):
    """Replay the exact solid counts of live/legend.py::_green."""
    first=0
    spans={}
    for i,b in enumerate(lots):
        if i<8 or b['type']in RESIDENTIAL:continue
        ctr=desk(point(b))
        w,depth=.31*b['w'],.31*b['d']
        if np.any(abs(ctr)+math.hypot(w,depth)*.5>np.array([299,224])):continue
        h=b['h']*.21*(1.21 if b['type']=='spire'else 1)
        n=8*(1+(2+len(range(2,int(h),3))if h>9 else 0))
        local=(verts[first:first+8,:2]-ctr)@turn(b['a'])
        qa.close(abs(local),np.array([[w/2,depth/2]]*8),f'Desk lot {i}')
        qa.close(verts[first:first+8,2],np.repeat([.1,h+.1],4),f'Desk lot {i} height')
        spans[i]=(first,first+n)
        first+=n
    return spans,first


def desk_geometry(lots,moves,rows,dry):
    deskbody=bpy.data.objects[LAND]
    assert deskbody.data.users==1
    v=vertices(deskbody)
    spans,first=tower_ranges(lots,v)
    for i,d in moves.items():
        if lots[i]['type']in RESIDENTIAL:
            obj=bpy.data.objects['Home '+d['id']]
            assert obj.get('Housing ID')==d['id']
            qa.close(obj.location[:2],desk(point(d['old'])),obj.name)
            rows[i]['deskHome']=obj.name
            if dry:continue
            obj.location.x,obj.location.y=desk(point(d['new']))
            obj.rotation_euler.z+=angle(d)
            x,y=point(d['new'])
            obj['Print sheet']='ABC'[int((615-y)//375)]+str(1+int((750+x)//500))
            if 'access'in d['new']:
                obj['Route to bus (m)']=float(d['new']['access'])
            elif 'Route to bus (m)'in obj:
                obj['Former bus route (m)']=obj['Route to bus (m)']
                del obj['Route to bus (m)']
        else:
            a,b=spans[i]
            rows[i]['deskRange']=[a,b]
            if not dry:
                v[a:b,:2]=move_xy(v[a:b,:2],d,mini=True)
    if not dry:replace(deskbody,v)
    return first


def office_views(moves,dry):
    changed={}
    for obj in bpy.data.scenes[FULL].objects:
        if obj.type!='CAMERA' or 'sv_site' not in obj:continue
        d=next((d for d in moves.values()if d['id']==obj['sv_site']),None)
        if not d:continue
        assert not obj.parent and not obj.animation_data
        origin=np.array(obj.location[:2])
        target=move_xy(origin,d)
        changed[obj.name]=dict(site=d['id'],old=origin.tolist(),new=target.tolist())
        if dry:continue
        obj.location.x,obj.location.y=target
        obj.rotation_euler=(Matrix.Rotation(angle(d),3,'Z')@obj.rotation_euler.to_matrix()).to_euler('XYZ')
    return changed


def inventory(moves,rows,lots):
    brief=[]
    for i,r in rows.items():
        d=moves[i]
        b=lots[i]
        v=np.vstack([r['base'],*[q['src']for q in r['tiers'].values()]])
        uv=(v[:,:2]-point(d['old']))@turn(d['old']['a'])
        bounds=np.r_[uv.min(0),uv.max(0)]
        brief.append(dict(id=d['id'],source=i,baseTris=r['baseTris'],detailTris=r['triangles'],
                          geometryBoundsM=bounds.round(4).tolist(),zRangeM=[float(v[:,2].min()),float(v[:,2].max())],
                          fragments=r.get('range'),classroom=r.get('deskRange',r.get('deskHome')),
                          gardenObjects=r['gardenRange'][1]-r['gardenRange'][0]))
        if i in OFFICES:
            assert (abs(uv).max(0)<[b['w']/2,b['d']/2]).all(),d['id']
    return brief


def collect(survey):
    source,moves,doc=metadata(survey)
    lots=source['lots']
    rows={i:{}for i in moves}
    base_geometry(lots,moves,rows,survey)
    detail(moves,rows,survey)
    first=desk_geometry(lots,moves,rows,survey)
    shots=office_views(moves,survey)
    brief=inventory(moves,rows,lots)
    report=dict(sites=brief,shots=shots,deskVegetationStart=first,
                totalBase=sum(r['baseTris']for r in brief),
                totalUltra=sum(sum(r['detailTris'].values())for r in brief))
    print('Mapped',len(moves),'lots',report['totalBase'],'base triangles',report['totalUltra'],'detail triangles',flush=True)
    return source,moves,doc,rows,report



def tree_inventory(source,doc,report,dry=False):
    """Resolve every moved tree in the three distinct forest representations.

    The classroom was built from an earlier, *longer* list than the website.
    Use the centre of each five-sided trunk base, including records split
    across the two classroom meshes. Never reuse a web index in that list.
    """
    trees=list(bpy.data.collections[TREES].objects)
    assert len(source['trees'])==3647 and len(trees)==5968
    poses=np.array([o.location[:2]for o in trees])
    visible=np.flatnonzero(abs(poses).max(1)<=825)
    indices={a:b for b,a in enumerate(visible)}
    preview=bpy.data.objects[PREVIEW]
    proxy=vertices(preview).reshape(-1,20,3)
    qa.close(proxy[:,:5,:2].mean(1),poses[visible],'preview trees')
    meshes=list(bpy.data.collections[LAND].objects)
    v=np.concatenate([vertices(o)for o in meshes])
    starts=np.flatnonzero((v[:,2]==0)&(np.roll(v[:,2],1)>0))
    assert starts[0]==report['deskVegetationStart']
    sizes=np.diff(np.r_[starts,len(v)])
    assert set(sizes)=={24,38}
    centers=v[starts[:,None]+np.arange(5),:2].mean(1)
    current=centers.copy()
    report['trees']=[]
    used=set()
    for item in doc.get('trees',[]):
        j=item['index']
        old,new=np.array(item['old'][:2]),np.array(item['new'][:2])
        assert j not in (2458,3028) and j not in used and 0<=j<len(source['trees'])
        assert np.isfinite(new).all()
        used.add(j)
        qa.close(source['trees'][j][:2],old,f'tree {j} source',tol=.001)
        qa.close(poses[j],old,f'tree {j} scene',tol=.001)
        assert j in indices and max(abs(new))<825
        no=indices[j]
        qa.close(proxy[no,:5,:2].mean(0),old,f'tree {j} preview',tol=.001)
        target=desk(old)
        matches=np.flatnonzero(np.linalg.norm(centers-target,axis=1)<.001)
        assert len(matches)<=1
        record=dict(index=j,old=old.tolist(),new=new.tolist(),proxy=no,name=trees[j].name)
        if len(matches):
            k=matches[0]
            a,b=int(starts[k]),int(starts[k]+sizes[k])
            assert b-a==(24 if source['trees'][j][3]else 38)
            record['desk']=[a,b]
            if not dry:
                v[a:b,:2]+=desk(new)-centers[k]
                current[k]=desk(new)
        if not dry:
            proxy[no,:,:2]+=new-poses[j]
            trees[j].location.x,trees[j].location.y=new
            poses[j]=new
        report['trees'].append(record)
    if not dry and used:
        replace(preview,proxy.reshape(-1,3))
        offset=0
        for ob in meshes:
            n=len(ob.data.vertices)
            replace(ob,v[offset:offset+n])
            offset+=n
    report['treeCount']=len(trees)
    report['deskTreeCount']=len(starts)
    if dry:return
    # Old classroom-only trunks (for example, a planting before a road was
    # widened) may not have a counterpart in the 3647-element routing table.
    extras=[]
    for d in doc['moves']:
        b=source['lots'][d['source']]
        xy=point(d['new'])
        half=np.array([b['w'],b['d']])*.5
        collision=((abs((poses-xy)@turn(d['new']['a']))<half).all(1))
        if collision.any():
            raise ValueError(f"Tree trunk inside {d['id']}: {np.flatnonzero(collision).tolist()}")
        overlaps=np.flatnonzero((abs((current-desk(xy))@turn(d['new']['a']))<half*.4).all(1))
        if len(overlaps):
            extras.extend((d['id'],int(k),current[k].tolist())for k in overlaps)
    report['legacyTreesInside']=extras
    print('Tree moves:',len(used),'classroom included',sum('desk'in t for t in report['trees']),
          'additional classroom trees',len(extras),flush=True)


def ground_source():
    import gzip
    f=ROOT/'assets/closeup/waterfront-site.json.gz'
    b=gzip.decompress(f.read_bytes())
    return json.loads(b),hashlib.sha256(b).hexdigest()


def ground_geometry(report,raw,sha):
    parent=bpy.data.collections.new('Waterfront • 滨河街区')
    for scene in (FULL,TOUR):
        bpy.data.scenes[scene].collection.children.link(parent)
    classroom=bpy.data.collections.new('Classroom • 滨河街区')
    bpy.data.scenes[DESK].collection.children.link(classroom)
    report['groundSHA256']=sha
    report['groundObjects']=[]
    report['groundTriangles']=0
    report['groundHeights']=[]
    for j,spec in enumerate(raw['objects']):
        xyz=np.asarray(spec['vertices'],float)
        faces=np.asarray(spec['faces'],np.int32)
        assert xyz.ndim==faces.ndim==2 and xyz.shape[1]==faces.shape[1]==3
        assert len(xyz)>0 and len(faces)>0 and np.isfinite(xyz).all()
        assert faces.min()>=0 and faces.max()<len(xyz)
        tag=f"{j:02} • {spec['name']}"
        rgb=(*AUDIT.linear_color(spec['color']),1.)
        m=bpy.data.materials.new(RIVER_MAT+tag)
        m.diffuse_color=rgb
        shader=m.node_tree.nodes['Principled BSDF']
        shader.inputs['Base Color'].default_value=rgb
        shader.inputs['Roughness'].default_value=.71
        # Keep identical topology in the desk model. Its grass, asphalt,
        # pavement and plaza occupy 0, .13, .121 and .09 mm respectively.
        for mini,group in ((False,parent),(True,classroom)):
            co=xyz.copy()
            if mini:
                co[:,:2]=desk(co[:,:2])
                co[:,2]=.04+co[:,2]*.4
                co[xyz[:,2]<0,2]=-.002
            name=('Mini • 'if mini else '')+RIVER_MAT+tag
            mesh=bpy.data.meshes.new(name)
            mesh.from_pydata(co.tolist(),[],faces.tolist())
            mesh.materials.append(m)
            mesh.update()
            assert not mesh.validate(clean_customdata=False),name
            o=bpy.data.objects.new(name,mesh)
            group.objects.link(o)
            report['groundObjects'].append(o.name)
        report['groundTriangles']+=len(faces)
        report['groundHeights'].append([spec['name'],float(xyz[:,2].min()),float(xyz[:,2].max())])
    parent['source']='waterfront.json / waterfront-site.json.gz'
    parent['sourceSHA256']=report['planSHA256']
    parent['surfaceSHA256']=sha


def check_moved(moves,rows,report):
    data=bpy.data
    points={n:np.vstack([vertices(o)for o in data.collections[n].objects])for n in (ARCH,HOMES)}
    miniature=np.vstack([vertices(o)for o in data.collections[LAND].objects])
    max_error=0.
    for i,d in moves.items():
        r=rows[i]
        a,b=r['range']
        actual=points[r['batch']][a:b]
        expected=move_xy(r['base'][:,:2],d)
        qa.close(actual[:,:2],expected,f"{d['id']} shell",tol=EPS)
        qa.close(actual[:,2],r['base'][:,2],f"{d['id']} shell Z",tol=0)
        max_error=max(max_error,float(np.abs(actual[:,:2]-expected).max()))
        if 'deskHome'in r:
            qa.close(data.objects[r['deskHome']].location[:2],desk(point(d['new'])),d['id'])
        else:
            a,b=r['deskRange']
            qa.close(miniature[a:a+8,:2].mean(0),desk(point(d['new'])),d['id'])
        for tier,record in r['tiers'].items():
            o=data.objects[record['name']]
            assert o.get('sv_site')==d['id'] and o.get('sv_lot')==i
            assert len(o.users_collection)==1 and o.users_collection[0].name==(
                f"U{tier} • 200 m • X{math.floor(d['new']['x']/200):+d} Y{math.floor(d['new']['y']/200):+d}")
            assert facet_hash(o)==record['uv']
            actual=world(o)
            expected=move_xy(record['src'][:,:2],d)
            qa.close(actual[:,:2],expected,record['name'],tol=EPS)
            qa.close(actual[:,2],record['src'][:,2],record['name']+' Z',tol=EPS)
            max_error=max(max_error,float(np.abs(actual[:,:2]-expected).max()))
    for name,q in report['shots'].items():
        obj=data.objects[name]
        qa.close(obj.location[:2],q['new'],name)
        assert obj['sv_site']==q['site']
    proxies=vertices(data.objects[PREVIEW]).reshape(-1,20,3)
    for t in report['trees']:
        qa.close(data.objects[t['name']].location[:2],t['new'],t['name'])
        qa.close(proxies[t['proxy'],:5,:2].mean(0),t['new'],t['name'])
        if 'desk'in t:
            a,b=t['desk']
            qa.close(miniature[a:a+5,:2].mean(0),desk(np.array(t['new'])),t['name'])
    assert len(data.collections[TREES].objects)==report['treeCount']
    assert len(data.scenes[TOUR].timeline_markers)==len(data.scenes[FULL].timeline_markers)==24
    assert sum(o['Units']for o in data.scenes[DESK].objects if 'Housing ID'in o)==600
    assert all(im.packed_file for im in data.images if im.source=='FILE')
    for name in (civic.ANNEX,*civic.LEVELS):
        qa.close(data.objects[name].location[:2],civic.CENTER,name)
    assert len(data.objects['city'].data.polygons)==2260
    assert data.objects['Site C3']['Print sheet']=='B3'
    assert len(data.collections[qa.ULTRA].all_objects)>920
    report['maxHorizontalErrorM']=max_error
    print('Verified placement to',max_error,'m',flush=True)


def adjacent_lots(moves,source,report):
    """Separating-axis test on all 926 real lots in projected metres."""
    lots=[{**b,**moves[i]['new']}if i in moves else b for i,b in enumerate(source['lots'])]
    centers=np.array([point(b)for b in lots])
    axes=np.array([turn(b['a']).T for b in lots])
    half=np.array([[b['w'],b['d']]for b in source['lots']])*.5
    report['separation']={}
    for i,d in moves.items():
        # The largest signed gap on the four candidate axes is a lower
        # bound for disjoint parcels. A negative value signals penetration.
        dist=centers-centers[i]
        along_i=abs(dist@axes[i].T)-half[i]
        along_j=abs(np.einsum('na,nba->nb',dist,axes))-half
        products=abs(axes@axes[i].T)
        gap_i=along_i-np.einsum('nba,nb->na',products,half)
        gap_j=along_j-products@half[i]
        sep=np.maximum(gap_i.max(1),gap_j.max(1))
        sep[i]=np.inf
        j=int(sep.argmin())
        report['separation'][d['id']]=dict(nearestAxisParcel=j,lowerBoundM=round(float(sep[j]),5))
        assert sep[j]>.01,(d['id'],j,'lot overlap',sep[j])


def verify_ground(moves,rows,report):
    from mathutils.bvhtree import BVHTree
    surfaces=[]
    for key in report['groundObjects']:
        if key.startswith('Mini • '):continue
        obj=bpy.data.objects[key]
        assert key in bpy.data.scenes[FULL].objects and key in bpy.data.scenes[TOUR].objects
        surfaces.append(BVHTree.FromPolygons(vertices(obj).tolist(),qa.read(obj.data.loops,'vertex_index').reshape(-1,3).tolist(),all_triangles=True))
    report['foundations']={}
    for i,d in moves.items():
        if i not in OFFICES:continue
        # Check every distinct vertex on the main shell's foot plane, even
        # when the parcel is chamfered or rotated relative to the map.
        base=rows[i]['base']
        bottom=base[:,2].min()
        assert abs(bottom-.16)<1.e-4,d['id']
        points=move_xy(base[np.abs(base[:,2]-bottom)<.0001,:2],d)
        unique=np.unique(np.round(points,4),axis=0)
        misses=[]
        for x,y in unique:
            results=[tree.ray_cast((x,y,.203),(0,0,-1),.06)[0]for tree in surfaces]
            if not any(q is not None and .1599<=q[2]<=.202 for q in results):
                misses.append([x,y])
        report['foundations'][d['id']]=dict(vertices=len(unique),missing=misses)
        assert not misses,(d['id'],len(misses),misses[:3])


def workshop_views(report):
    """Check both locations of each exported view, never save test frames."""
    for scene in (bpy.data.scenes[FULL],bpy.data.scenes[TOUR]):
        for mark in scene.timeline_markers:
            if mark.camera:
                scene.frame_set(mark.frame)
                assert scene.camera==mark.camera
    report['timelineCameras']=48



def keystamp(report):
    names=[o.name for col in (LAND,ARCH,HOMES,civic.PAVING,civic.YARD)
           for o in bpy.data.collections[col].objects]
    names.extend(report['groundObjects'])
    names.extend(['city',civic.ANNEX,*civic.LEVELS,PREVIEW,civic.PINS,civic.BLOCK])
    return {n:(AUDIT.digest(vertices(bpy.data.objects[n])).hex(),facet_hash(bpy.data.objects[n]))for n in names}


def audit_cameras(moves,source,report):
    """Resolve actual view/target rays against relocated high-rise envelopes."""
    specs=json.loads((ROOT/'assets/closeup/detail-views.json').read_bytes())
    views={s['id']:s for s in specs}
    by_id={d['id']:d for d in moves.values()}
    hits=[]
    for cam in bpy.data.scenes[FULL].objects:
        if cam.type!='CAMERA':continue
        eye=np.array(cam.location[:])
        ray=np.array(cam.rotation_euler.to_matrix()@Vector((0.,0.,-1.)))
        label=cam.name.split(' •')[0]
        limit=45.
        if label in views:
            spec=views[label]
            target=np.array(spec['target'],float)
            if spec['site']in by_id:
                target[:2]=move_xy(target[:2],by_id[spec['site']])
            limit=np.linalg.norm(target-eye)
            qa.close(eye+ray*limit,target,cam.name,tol=.002)
        for i,d in moves.items():
            if d['id']==cam.get('sv_site'):continue
            lot=source['lots'][i]
            q=turn(d['new']['a'])
            local=np.r_[(eye[:2]-point(d['new']))@q,eye[2]]
            direction=np.r_[ray[:2]@q,ray[2]]
            ext=np.array([lot['w'],lot['d'],lot['h']])*.5
            local[2]-=ext[2]
            inv=1./np.where(abs(direction)>1e-9,direction,1e-9)
            a,b=(-ext-local)*inv,(ext-local)*inv
            low=max(0.,float(np.minimum(a,b).max()))
            high=min(float(limit),float(np.maximum(a,b).min()))
            if low<high:
                hits.append([cam.name,d['id'],round(low,2),round(high,2)])
    report['cameraEnvelopeHits']=hits
    print('Camera envelopes',hits[:20],flush=True)


def save_report(report,name):
    (TMP/name).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')


def main():
    if '--survey'in sys.argv:
        *_,report=collect(True)
        save_report(report,'survey.json')
        return
    rehearsal='--check-only'in sys.argv
    if not rehearsal and OUT.exists():raise FileExistsError(OUT)
    before=AUDIT.inventory()
    source_hash=digest(BASE)
    source,moves,doc,rows,report=collect(False)
    report.update(planSHA256=digest(PLAN),sourceSHA256=source_hash)
    adjacent_lots(moves,source,report)
    tree_inventory(source,doc,report)
    audit_cameras(moves,source,report)
    check_moved(moves,rows,report)
    save_report(report,'positions.json')
    ground_geometry(report,*ground_source())
    verify_ground(moves,rows,report)
    bpy.context.view_layer.update()
    for item in bpy.data.all_ids:
        if not item.users:item.use_fake_user=True
    ready=AUDIT.inventory()
    assert not set(before)-set(ready)
    changed=[k for k,v in before.items()if ready[k]!=v]
    for k,n in changed:
        if k=='SCENE':
            assert before[k,n][0]==ready[k,n][0] and set(before[k,n][1])<=set(ready[k,n][1])
        else:
            assert k=='COLLECTION'and any(n.startswith(f'U{j} • 200 m •')for j in range(3)),(k,n)
    checks=keystamp(report)
    report.update(meshChecks=len(checks),inventoryChecks=len(ready),materials=len(bpy.data.materials),
                  cameras=len(bpy.data.cameras),images=len(bpy.data.images),homes=600)
    save_report(report,'check.json')
    if rehearsal:return
    stage=TMP/(uuid.uuid4().hex+'.blend')
    bpy.context.preferences.filepaths.file_preview_type='NONE'
    bpy.context.preferences.filepaths.save_version=0
    result=bpy.ops.wm.save_as_mainfile(filepath=str(stage),copy=True,compress=True,
                                       relative_remap=False,check_existing=False)
    assert 'FINISHED'in result
    bpy.ops.wm.open_mainfile(filepath=str(stage),load_ui=False,use_scripts=False)
    assert Path(bpy.data.filepath).samefile(stage)
    after=AUDIT.inventory()
    missing=[k for k,v in ready.items()if k not in after or after[k]!=v]
    assert not missing,missing[:10]
    assert checks==keystamp(report)
    check_moved(moves,rows,report)
    audit_cameras(moves,source,report)
    bpy.ops.file.report_missing_files()
    verify_ground(moves,rows,report)
    workshop_views(report)
    assert digest(BASE)==source_hash
    assert digest(PLAN)==report['planSHA256'] and ground_source()[1]==report['groundSHA256']
    report.update(reopened=True,sha256=digest(stage),bytes=stage.stat().st_size)
    if OUT.exists():raise FileExistsError(OUT)
    stage.rename(OUT)
    save_report(report,'audit.json')
    print(f'OK {OUT} / {len(ready)} datablocks / {report["sha256"]}',flush=True)


if __name__=='__main__':main()
