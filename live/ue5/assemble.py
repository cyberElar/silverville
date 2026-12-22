"""Reindex portable glTF scenes over shared modules and write a self-contained sample."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output/UE5/Base'
LAYERS={
    'Load_01_City': {'ground','water','roads','riverbanks','connections','parks','avenues',
                     'residential','commercial','landmarks','rotors','shopfronts','farms'},
    'Load_02_Street': {'furniture','shelters','park_fixtures','displays','visitors','habitat'},
    'Load_03_Plain': {'hinterland'},
    'SVB_Hedges': {'greenery'},
    'SVB_Trees': {'woodland'}
}


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def compact(obj):
    return json.dumps(obj,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()


def self_contained(path,dest):
    """Embed this scene's binary buffers and images, with no URI dependencies."""
    data=load(path)
    binary=bytearray()
    def append(src):
        binary.extend(b'\x00'*(-len(binary)%4))
        offset=len(binary)
        binary.extend((path.parent/src).read_bytes())
        return offset,len(binary)-offset
    starts=[append(x['uri'])[0] for x in data['buffers']]
    for view in data['bufferViews']:
        view['byteOffset']=view.get('byteOffset',0)+starts[view['buffer']]
        view['buffer']=0
    for im in data.get('images',[]):
        uri=im.pop('uri')
        offset,size=append(uri)
        im.update(mimeType='image/png' if uri.endswith('.png') else 'image/jpeg',
                  bufferView=len(data['bufferViews']))
        data['bufferViews'].append(dict(buffer=0,byteOffset=offset,byteLength=size))
    data['buffers']=[{'byteLength':len(binary)}]
    binary.extend(b'\x00'*(-len(binary)%4))
    desc=compact(data)
    desc+=b' '*(-len(desc)%4)
    with dest.open('wb') as fp:
        fp.write(struct.pack('<4sIII4s',b'glTF',2,28+len(desc)+len(binary),len(desc),b'JSON'))
        fp.write(desc)
        fp.write(struct.pack('<I4s',len(binary),b'BIN\x00'))
        fp.write(binary)


def assemble(group,records):
    doc=dict(asset={'version':'2.0','generator':'Silverville linked scenes'},
             scene=0,scenes=[dict(name=group,nodes=[])],nodes=[],meshes=[],buffers=[],
             bufferViews=[],accessors=[],images=[],textures=[],materials=[])
    images,materials={},{}
    for rec in records:
        src=load(OUT/rec['file'])
        assert len(src['buffers'])==1 and len(src['scenes'])==1
        assert len(src['nodes'])==len(src['scenes'][0]['nodes'])
        assert not src.get('extensionsUsed')
        base={k:len(v) for k,v in doc.items() if isinstance(v,list)}
        doc['buffers'].extend(src['buffers'])
        for view in src['bufferViews']:
            view['buffer']+=base['buffers']
            doc['bufferViews'].append(view)
        for accessor in src['accessors']:
            accessor['bufferView']+=base['bufferViews']
            doc['accessors'].append(accessor)
        tex={}
        for j,item in enumerate(src.get('textures',[])):
            im=src['images'][item['source']]
            key=im['uri']
            if key not in images:
                images[key]=len(images)
                doc['images'].append(im)
                doc['textures'].append(dict(name=item['name'],source=images[key]))
            tex[j]=images[key]
        remap={}
        for i,mat in enumerate(src['materials']):
            for d in (mat,mat['pbrMetallicRoughness']):
                for k,v in d.items():
                    if k.endswith('Texture'):
                        v['index']=tex[v['index']]
            key=mat['name']
            if key not in materials:
                materials[key]=len(materials)
                doc['materials'].append(mat)
            remap[i]=materials[key]
            assert mat==doc['materials'][remap[i]]
        for mesh in src['meshes']:
            for p in mesh['primitives']:
                p['indices']+=base['accessors']
                p['material']=remap[p['material']]
                for k in p['attributes']:
                    p['attributes'][k]+=base['accessors']
            doc['meshes'].append(mesh)
        for node in src['nodes']:
            node['mesh']+=base['meshes']
            doc['nodes'].append(node)
    doc['scenes'][0]['nodes']=list(range(len(doc['nodes'])))
    if not images:
        del doc['images'],doc['textures']
    path=OUT/(group+'.gltf')
    path.write_bytes(compact(doc)+b'\n')


def group_report(group,records):
    path=OUT/(group+'.gltf')
    data=load(path)
    assert [x['uri']for x in data['buffers']]==[r['buffer']for r in records]
    for b in data['bufferViews']:
        assert b['byteOffset']+b['byteLength']<=data['buffers'][b['buffer']]['byteLength']
    count=[]
    for mesh in data['meshes']:
        n=0
        for p in mesh['primitives']:
            acc=data['accessors'][p['indices']]
            assert acc['type']=='SCALAR' and acc['count']%3==0
            view=data['bufferViews'][acc['bufferView']]
            for slot in p['attributes'].values():
                assert data['bufferViews'][data['accessors'][slot]['bufferView']]['buffer']==view['buffer']
            n+=acc['count']//3
            assert 0<=p['material']<len(data['materials'])
        count.append(n)
    placed=sum(count[o['mesh']] for o in data['nodes'])
    assert placed==sum(r['placedTriangles']for r in records)
    assert sum(count)==sum(r['storedTriangles']for r in records)
    assert len(data['nodes'])==sum(r['nodes']for r in records)
    return dict(file=path.name,sha256=digest(path),meshes=len(count),nodes=len(data['nodes']),
                storedTriangles=sum(count),placedTriangles=placed,modules=[r['file'] for r in records])


def main():
    manifest=load(OUT/'manifest.json')
    validation=load(OUT/'validation.json')
    assert validation['ok'] and len(manifest['modules'])==validation['gltf_files']
    assert set(validation['tiles'])=={r['file']for r in manifest['modules']}
    for r in manifest['modules']:
        assert digest(OUT/r['file'])==r['sha256'] and digest(OUT/r['buffer'])==r['bufferSHA256']
        report=validation['tiles'][r['file']]
        assert report['unique_triangles']==r['storedTriangles']
        assert report['instanced_triangles']==r['placedTriangles']
    for t in manifest['textures']:
        assert digest(OUT/t['file'])==t['sha256']
    layers=[]
    for name,roles in LAYERS.items():
        records=[r for r in manifest['modules'] if r['role'] in roles]
        if name.startswith('Load_'):
            assemble(name,records)
        layers.append(group_report(name,records))
    assert Counter(m for layer in layers for m in layer['modules'])==Counter(r['file'] for r in manifest['modules'])
    demo=OUT/'Try_NorthQuay.glb'
    self_contained(OUT/'SVB_Shop_NORTH_QUAY_BOOKS.gltf',demo)
    (OUT/'layers.json').write_text(json.dumps(dict(layers=layers,example=dict(file=demo.name,sha256=digest(demo),
        replaces='SVB_Shop_NORTH_QUAY_BOOKS.gltf')),indent=2)+'\n',encoding='utf-8')
    for r in layers:
        print(r['file'],len(r['modules']),'modules,',r['nodes'],'nodes,',r['placedTriangles'],'triangles')
    print(demo.name,demo.stat().st_size,'bytes')


if __name__=='__main__':
    main()
