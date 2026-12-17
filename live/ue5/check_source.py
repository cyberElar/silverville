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
    world=np.array(item.matrix_world)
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
            if not len(ids):
                ids=np.flatnonzero((np.abs(after-v)<.01).all(axis=1))
            dist=np.linalg.norm(after[ids]-v,axis=1).min(initial=1.)
            max_error=max(max_error,dist)
        error=max(np.max(np.abs(after.min(axis=0)-before.min(axis=0))),
                  np.max(np.abs(after.max(axis=0)-before.max(axis=0))))
        summary[role]=dict(verticesSampled=len(sample),largestDistanceM=float(max_error),
                           maxBoundsErrorM=float(error))
        print(role,summary[role],flush=True)
        assert error<.002 and max_error<.002,role
    return summary


def run():
    scene=bpy.context.scene
    manifest=get('manifest.json')
    src=ROOT/manifest['source']
    assert Path(bpy.data.filepath).resolve()==src.resolve()
    with src.open('rb') as fp:
        assert hashlib.file_digest(fp,'sha256').hexdigest()==manifest['sourceSHA256']
    assert scene.name==manifest['scene'] and scene.frame_current==manifest['frame']==121
    assert scene.unit_settings.scale_length==1
    roles=Counter()
    max_error=0.
    names=set()
    for rec in manifest['modules']:
        if rec['role'] in ('avenues','residential','commercial','shopfronts','hinterland'):
            continue
        for node in get(rec['file'])['nodes']:
            name=node['extras']['source']
            assert name not in names
            names.add(name)
            tr=flip(node.get('matrix',np.eye(4).ravel()))
            obj=scene.objects[name]
            # Hidden render-only forests have no evaluated matrix_world in a
            # fresh file. Check the authored TRS for every unparented object.
            source=obj.matrix_world if obj.parent or obj.constraints else obj.matrix_basis
            err=float(np.max(np.abs(tr-np.asarray(source))))
            assert err<1.e-5,(name,err)
            max_error=max(err,max_error)
            roles[rec['role']]+=1
    assert roles['woodland']==6202 and roles['greenery']==5370
    assert roles['landmarks']==8 and roles['rotors']==3 and roles['shelters']==20
    assert len(get('cameras.json')['markers'])==24 and len(get('lights.json'))==847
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
    result=dict(ok=True,sourceSHA256=manifest['sourceSHA256'],frame=121,
                sourceTransforms=len(names),maxMatrixError=max_error,byRole=roles,
                geometrySamples=results,instanceRows=len(instance_names),unit='metres')
    (BASE/'source_check.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print('Checked',len(names),'node transforms. Max component error',max_error,flush=True)


if __name__=='__main__':
    run()
