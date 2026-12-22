"""Independent spatial regression checks against the pinned, untouched .blend."""
from pathlib import Path
from collections import Counter
import hashlib
import csv
import json

import bpy
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'output/UE5/Base'


def get(name):
    return json.loads((BASE/name).read_text(encoding='utf8'))


def flip(matrix):
    # Inverse glTF axis conversion, expressed independently of the exporter.
    m=np.asarray(matrix).reshape(4,4).T
    idx=[0,2,1,3]
    rev=m[idx][:,idx]
    rev[:,1]*=-1
    rev[1,:]*=-1
    return rev


def source_points(item):
    coords=np.empty((len(item.data.vertices),3),np.float32)
    item.data.vertices.foreach_get('co',coords.ravel())
    # Match the glTF reader's precision before rounding spatial hash keys.
    # Otherwise identical vertices at a cell boundary can land in different cells.
    world=np.asarray(item.matrix_world,dtype=np.float64)
    return coords@world[:3,:3].T+world[:3,3]


def geometry(doc,path):
    buf=np.memmap(path,dtype='u1',mode='r')
    for node in doc['nodes']:
        mat=flip(node.get('matrix',np.eye(4).ravel()))
        for p in doc['meshes'][node['mesh']]['primitives']:
            item=doc['accessors'][p['attributes']['POSITION']]
            view=doc['bufferViews'][item['bufferView']]
            verts=np.ndarray((item['count'],3),'<f4',buffer=buf,
                             offset=view['byteOffset']+item.get('byteOffset',0))
            xyz=verts[:,[0,2,1]]*np.array([1,-1,1])
            yield xyz@mat[:3,:3].T+mat[:3,3]


def points_check(scene,records):
    # The road, bank and housing sheets have no render modifiers. Compare their
    # actual vertex locations to the finished merged tiles, in scene space.
    summary={}
    for role in ('residential','commercial','connections','riverbanks','roads','water','avenues'):
        selected=[r for r in records if r['role']==role]
        sources={s for r in selected for s in r['sources']}
        before=np.concatenate([source_points(scene.objects[name]) for name in sorted(sources)])
        chunks=[]
        for record in selected:
            chunks.extend(geometry(get(record['file']),BASE/record['buffer']))
        after=np.concatenate(chunks)
        # Every sample is checked in double precision against candidate points
        # from a 10 cm spatial hash. Also compare global bounds of the surfaces.
        rng=np.random.default_rng(1712)
        sample=before[rng.choice(len(before),min(256,len(before)),replace=False)]
        def bucket(arr):
            cell=np.floor(arr*10+.5).astype(np.int64)
            return (cell[:,0]*200000+cell[:,1])*200000+cell[:,2]
        keys=bucket(after)
        order=np.argsort(keys)
        sorted_keys=keys[order]
        max_error=0.
        for v,k in zip(sample,bucket(sample)):
            ids=order[np.searchsorted(sorted_keys,k):np.searchsorted(sorted_keys,k,side='right')]
            dist=np.linalg.norm(after[ids]-v,axis=1).min(initial=1.)
            if dist>=.002:
                # A neighbouring cell may contain the match even if this cell
                # already contains a different vertex from the same thin slab.
                near=after[(np.abs(after-v)<.002).all(axis=1)]
                dist=np.linalg.norm(near-v,axis=1).min(initial=dist)
            max_error=max(max_error,dist)
        error=max(np.max(np.abs(after.min(axis=0)-before.min(axis=0))),
                  np.max(np.abs(after.max(axis=0)-before.max(axis=0))))
        summary[role]=dict(verticesSampled=len(sample),largestDistanceM=float(max_error),
                           maxBoundsErrorM=float(error))
        print(role,summary[role],flush=True)
        assert error<.002 and max_error<.002,role
    return summary


def check_landings(paving,asphalt,obstacles):
    """Find each free ramp edge. The rest of the approach belongs to the street."""
    from mathutils.bvhtree import BVHTree

    def tree(surfaces):
        return BVHTree.FromPolygons(surfaces.reshape(-1,3).tolist(),
                                     np.arange(surfaces.size//3).reshape(-1,3).tolist(),
                                     all_triangles=True)

    streets=tree(asphalt)
    blockers=tree(obstacles)
    a,b,c=paving.transpose(1,0,2)
    top=paving[np.cross(b-a,c-a)[:,2]>0]
    ramps=tree(top)
    edges=np.stack((top,np.roll(top,-1,axis=1)),axis=2).reshape(-1,2,3)
    # A real terminal edge belongs to one upward triangle. An interior
    # cross-section near the same height belongs to two and must not qualify.
    candidates=edges[(abs(np.linalg.norm(edges[:,1]-edges[:,0],axis=1)-15)<.002)&
                     (np.max(abs(edges[:,:,2]-.07),axis=1)<.002)]
    multiplicity=Counter(tuple(sorted(map(tuple,e))) for e in candidates)
    boundary=np.array([key for key,n in multiplicity.items() if n==1])
    assert len(boundary)==4,('grounded deck edges',len(boundary))
    centers=boundary.mean(axis=1)
    layout=json.loads((ROOT/'live/riverfront/approaches/layout.json').read_bytes())
    targets={'T2W': ('market street', -179.11908, 90.26218),
             'T2E': ('east bank', 149.67599, 229.18563),
             'T5W': ('market street', -320.62076, -364.01039),
             'T5E': ('university street', 173.00714, -285.43778)}
    assert set(layout['arms'])==set(targets)=={'T2W','T2E','T5W','T5E'}
    results={}
    used=set()
    for code,(road,x,y) in targets.items():
        spec=layout['arms'][code]
        line=np.asarray(spec['line'],dtype=np.float64)
        assert road==spec['road'] and np.linalg.norm(line[-1,1:]-[x,y,.07])<.002,code
        assert (np.diff(line[:,0])>0).all() and abs(line[0,3]-7.03)<.002,code
        # The first surveyed level sample can precede the analytical grade
        # break. Between samples include the grade break explicitly.
        flat=np.flatnonzero(line[:,3]<=.0700001)
        assert len(flat) and flat[0]>0,code
        station=min(float(line[flat[0],0]),spec['end'])
        remaining=float(line[-1,0]-station)
        assert 12<=remaining<=15 and np.max(abs(line[flat[0]:,3]-.07))<.002,code
        tip=[np.interp(station,line[:,0],line[:,j]) for j in (1,2)]+[.07]
        ids=np.flatnonzero(np.linalg.norm(centers-tip,axis=1)<.002)
        assert len(ids)==1,(code,'landing edge',len(ids),tip)
        i=int(ids[0])
        assert i not in used,code
        used.add(i)
        start,end=boundary[i]
        assert abs(np.linalg.norm(end-start)-15)<.002 and np.max(abs(boundary[i,:,2]-.07))<.002,code
        normal=(end-start)[:2]/15
        track=np.vstack([centers[i,:2],line[line[:,0]>station+.002,1:3]])
        tangents=np.gradient(track,axis=0)
        tangents/=np.linalg.norm(tangents,axis=1)[:,None]
        normals=tangents[:,[1,0]]*[-1,1]
        if np.dot(normal,normals[0])<0:
            normal=-normal
        assert np.dot(normal,normals[0])>.995,code
        normals[0]=normal
        for u,v in np.vstack([track-7.5*normals,track+7.5*normals]):
            assert 14<=420+u/1.8<=826 and 12<=323-v/1.8<=582,code
        gaps=[]
        for lane in (-4.5,-1.5,1.5,4.5):
            for lateral in (lane-1.4,lane,lane+1.4):
                path=track+lateral*normals
                # On the upstream side of the joint, the ramp itself must
                # reach grade. Check actual upward-facing pavement, not paint.
                point=path[0]-.025*tangents[0]
                hit=ramps.ray_cast((*point,.57),(0,0,-1),.502)[0]
                assert hit is not None and abs(hit.z-.07)<.002,(code,lateral,'ramp',hit)
                gaps.append(abs(hit.z-.07))
                for j,(p,q) in enumerate(zip(path,path[1:])):
                    n=max(1,int(np.ceil(np.linalg.norm(q-p)/.10)))
                    for xy in np.linspace(p,q,n+1)[int(j>0):]:
                        hit=streets.ray_cast((*xy,.57),(0,0,-1),.502)[0]
                        assert hit is not None and abs(hit.z-centers[i,2])<.002,(code,lateral,'street',xy,hit)
                        gaps.append(float(abs(hit.z-centers[i,2])))
                        obstruction=blockers.ray_cast((*xy,1.07),(0,0,-1),.998)[0]
                        assert obstruction is None,(code,lateral,'raised surface',xy,obstruction)
        center=streets.ray_cast((x,y,.57),(0,0,-1),.502)[0]
        assert center is not None and abs(center.z-.07)<.002,(code,'cross street',center)
        results[code]=dict(road=road,centerBlenderM=list(center),
                           deckEdgeCenterM=centers[i].tolist(),deckEdgeM=boundary[i].tolist(),
                           flatApproachM=remaining,lanesChecked=4,probes=len(gaps),
                           maxHeightGapM=max(gaps))
    return results


def check_riverfront(scene):
    """Compare actual indexed triangles in the linked city, including lane paint.

    These meshes are unbatched and have no discarded triangles. The writer
    preserves triangle order within each material, even when it splits UV seams.
    """
    city=get('Load_01_City.gltf')
    counts={'E3 Microstation': 1412,
            'industry': 17604,
            'Floodplain | Upstream farm F1': 336,
            'Floodplain | Upstream farm F2': 170,
            'asphalt': 6863,
            'pavement': 12847,
            'kerb': 13053,
            'plaza': 4585,
            '02b  Quays and edge courses   •   驳岸': 39988,
            'Silverville | Silver Creek crossings': 134744,
            'Silverville | Silver Creek crossings.001': 75096,
            'Silver Creek | Regional rail': 51540,
            'Trackside | Noise screens': 23316}
    assert len(scene.objects['industry'].data.polygons)==2852  # retired yard removed, before bevel
    station=scene.objects['E3 Microstation']
    assert station['id']=='E3' and tuple(station.location.xy)==(80.,-406.)
    for name in counts:
        obj=scene.objects[name]
        for mod in obj.modifiers:
            mod.show_viewport=mod.show_render
        if obj.data.uv_layers:
            mod=obj.modifiers.new('Check render ngons','TRIANGULATE')
            mod.min_vertices=5
            mod.keep_custom_normals=True
    graph=bpy.context.evaluated_depsgraph_get()

    def array(index):
        acc=city['accessors'][index]
        view=city['bufferViews'][acc['bufferView']]
        path=BASE/city['buffers'][view['buffer']]['uri']
        dtype={5123:'<u2',5125:'<u4',5126:'<f4'}[acc['componentType']]
        width={'VEC3':3,'SCALAR':1}[acc['type']]
        return np.fromfile(path,dtype,count=acc['count']*width,
                           offset=view['byteOffset']+acc.get('byteOffset',0))

    checked={}
    paving=[]
    asphalt=[]
    obstacles=[]
    for index in city['scenes'][city['scene']]['nodes']:
        node=city['nodes'][index]
        name=node['extras']['source']
        if name not in counts:
            continue
        obj=scene.objects[name].evaluated_get(graph)
        assert name not in checked and np.allclose(flip(node.get('matrix',np.eye(4).ravel())),
                                                   obj.matrix_world,rtol=0,atol=1e-5),name
        mesh=obj.data
        triangles=mesh.loop_triangles
        assert len(triangles)==counts[name],name
        xyz=np.empty((len(mesh.vertices),3),np.float32)
        mesh.vertices.foreach_get('co',xyz.ravel())
        faces=np.empty((len(triangles),3),np.int32)
        triangles.foreach_get('vertices',faces.ravel())
        slots=np.empty(len(triangles),np.int32)
        triangles.foreach_get('material_index',slots)
        expected={mesh.materials[i].name:xyz[faces[slots==i]] for i in np.unique(slots)}
        for prim in city['meshes'][node['mesh']]['primitives']:
            material=city['materials'][prim['material']]['extras']['blenderMaterial']
            pos=array(prim['attributes']['POSITION']).reshape(-1,3)
            local=pos[:,[0,2,1]]*[1,-1,1]
            actual=local[array(prim['indices'])].reshape(-1,3,3)
            assert np.array_equal(actual,expected.pop(material)),(name,material)
            if name in ('kerb','pavement','plaza'):
                assert np.array_equal(obj.matrix_world,np.eye(4)),name
                obstacles.append(actual)
            if name=='asphalt' or name.startswith('Silverville | Silver Creek crossings'):
                assert np.array_equal(obj.matrix_world,np.eye(4)),name
                assert not material.endswith('Bridge • closure'),name
                if name=='asphalt':
                    asphalt.append(actual)
                elif material.endswith('Bridge • wearing course'):
                    paving.append(actual)
        assert not expected,name
        checked[name]=len(triangles)
    assert checked==counts,checked
    print('City triangles by source',checked,flush=True)
    return checked,check_landings(np.concatenate(paving),np.concatenate(asphalt),np.concatenate(obstacles))


def run():
    scene=bpy.context.scene
    manifest=get('manifest.json')
    src=ROOT/manifest['source']
    assert manifest['layout']=='legacy-closeup-348' and manifest['revision']=='riverfront'
    assert Path(bpy.data.filepath).resolve()==src.resolve()==ROOT/'output/models/Silverville-Closeup.blend'
    assert manifest['sourceSHA256']==Path(__file__).with_name('closeup.sha256').read_text(encoding='ascii').strip()
    with src.open('rb') as fp:
        assert hashlib.file_digest(fp,'sha256').hexdigest()==manifest['sourceSHA256']
    assert scene.name==manifest['scene'] and scene.frame_current==manifest['frame']==121
    assert scene.unit_settings.scale_length==1
    roles=Counter()
    max_error=0.
    names=set()
    planting={'woodland':'Silverville | Woodland','greenery':'Street planting'}
    expected={role:{obj.name for obj in scene.collection.children[group].objects
                    if obj.type=='MESH' and not obj.hide_render} for role,group in planting.items()}
    assert len(expected['woodland'])==5968 and len(expected['greenery'])==5334
    movement={c.name:len(c.objects) for c in scene.collection.children if c.name.startswith('Movement •')}
    assert sum(movement.values())==1005
    assert {k:v for k,v in manifest['omitted'].items() if k.startswith('Movement •')}==movement
    for rec in manifest['modules']:
        if rec['role'] in ('avenues','residential','commercial','shopfronts','hinterland'):
            continue
        for node in get(rec['file'])['nodes']:
            name=node['extras']['source']
            assert name not in names
            names.add(name)
            if rec['role'] in planting:
                expected[rec['role']].remove(name)
            tr=flip(node.get('matrix',np.eye(4).ravel()))
            obj=scene.objects[name]
            # Hidden render-only forests have no evaluated matrix_world in a
            # fresh file. Check the authored TRS for every unparented object.
            source=obj.matrix_world if obj.parent or obj.constraints else obj.matrix_basis
            err=float(np.max(np.abs(tr-np.asarray(source))))
            assert err<1.e-5,(name,err)
            max_error=max(err,max_error)
            roles[rec['role']]+=1
    assert not any(expected.values()), 'Missing trees or hedges'
    assert not names.intersection(o.name for group in movement for o in scene.collection.children[group].objects)
    assert roles['landmarks']==9 and roles['farms']==2 and roles['rotors']==3 and roles['shelters']==20
    assert roles['connections']==4
    lights=get('lights.json')
    cameras=get('cameras.json')
    assert len(lights)==manifest['lights']==841
    assert [l['name'] for l in lights]==sorted(o.name for o in scene.objects if o.type=='LIGHT' and not o.hide_render)
    assert len(cameras['cameras'])==manifest['cameras']==30
    assert [c['name'] for c in cameras['cameras']]==sorted(o.name for o in scene.objects if o.type=='CAMERA')
    markers=[dict(frame=m.frame,camera=m.camera.name) for m in sorted(scene.timeline_markers,key=lambda m:m.frame) if m.camera]
    assert len(markers)==24 and cameras['markers']==markers
    results=points_check(scene,manifest['modules'])
    instance_names=set()
    with (BASE/'instances.csv').open(encoding='utf-8-sig',newline='') as fp:
        for row in csv.DictReader(fp):
            name=row['object']
            assert name not in instance_names and name in names
            instance_names.add(name)
            matrix=np.array([[float(row[f'b{i}{j}'])for j in range(4)]for i in range(3)])
            assert np.allclose(matrix,np.asarray(scene.objects[name].matrix_basis)[:3,:],rtol=0,atol=1e-5)
            assert int(row['cellEast'])==int(matrix[0,3]//256)
            assert int(row['cellNorth'])==int(matrix[1,3]//256)
    assert len(instance_names)==get('instances.json')['instances']
    triangles,landings=check_riverfront(scene)
    result=dict(ok=True,sourceSHA256=manifest['sourceSHA256'],frame=121,
                sourceTransforms=len(names),maxMatrixError=max_error,byRole=roles,
                lights=len(lights),cameras=len(cameras['cameras']),markers=len(markers),
                geometrySamples=results,instanceRows=len(instance_names),unit='metres',
                riverfrontTriangles=triangles,upperLandings=landings)
    (BASE/'source_check.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print('Checked',len(names),'node transforms. Max component error',max_error,flush=True)


if __name__=='__main__':
    run()
