"""Validate every linked scene and its lightweight library alternatives."""
import csv
from collections import Counter
from pathlib import Path
import json
import struct
from assemble import OUT, load, digest, group_report
from instances import ROLES, matrix_blender


def check(condition, detail):
    if not condition:
        raise ValueError(detail)


def run():
    manifest=load(OUT/'manifest.json')
    report=load(OUT/'validation.json')
    layers=load(OUT/'layers.json')
    prototypes=load(OUT/'instances.json')
    pin=Path(__file__).with_name('closeup.sha256').read_text(encoding='ascii').strip()
    check(manifest['sourceSHA256']==pin and manifest['layout']=='legacy-closeup-348'
          and manifest['revision']=='riverfront','Unexpected Closeup version')
    modules={r['file']:r for r in manifest['modules']}
    check(len(modules)==len(manifest['modules'])==report['gltf_files'],'Module count')
    check(report['ok'] and set(report['tiles'])==set(modules),'Module validation mismatch')
    check(len(layers['layers'])==5,'Expected five loading groups')
    for field,key in [('nodes','nodes'),('meshes','meshes'),('primitives','primitives'),
                      ('storedTriangles','unique_triangles'),('placedTriangles','instanced_triangles'),
                      ('bytes','module_bytes'),('textureBytes','texture_bytes'),('materials','distinct_material_names')]:
        check(manifest['totals'][field]==report['totals'][key],field)
    check(Counter(p for row in layers['layers'] for p in row['modules'])==Counter(modules.keys()),'Overlap')
    check({p.name for p in OUT.glob('*.bin')}=={r['buffer'] for r in modules.values()},'Unlisted buffers')
    check({p.name for p in OUT.glob('*.gltf')}==
          set(modules)|{r['file']for r in layers['layers']}|set(prototypes['libraries']),'Unexpected glTF')
    check({p.relative_to(OUT).as_posix() for p in (OUT/'Textures').glob('*') if p.is_file()}==
          {t['file']for t in manifest['textures']},'Unexpected texture files')
    for row in modules.values():
        check(digest(OUT/row['file'])==row['sha256'],row['file'])
        check(digest(OUT/row['buffer'])==row['bufferSHA256'],row['buffer'])
    for image in manifest['textures']:
        check(digest(OUT/image['file'])==image['sha256'],image['file'])
    for row in layers['layers']:
        name=Path(row['file']).stem
        check(group_report(name,[modules[k] for k in row['modules']])==row,name)
    reference={}
    expected={name.replace('SVB_','Library_',1) for name,row in modules.items() if row['role'] in ROLES}
    check(set(prototypes['libraries'])==expected and len(expected)==len(ROLES),'Prototype libraries')
    for library,info in prototypes['libraries'].items():
        doc=load(OUT/library)
        src=load(OUT/library.replace('Library_','SVB_'))
        for field in ('buffers','bufferViews','meshes','accessors','images','textures','materials'):
            check(doc.get(field)==src.get(field),library+' / '+field)
        check(len(doc['nodes'])==len(doc['meshes'])==len(info['byMesh']),library)
        counts=Counter(src['meshes'][n['mesh']]['name'] for n in src['nodes'])
        check(info['instances']==len(src['nodes']) and info['byMesh']==dict(counts),library+' placements')
        for n in src['nodes']:
            key=n['extras']['source']
            check(key not in reference,key)
            reference[key]=(library,src['meshes'][n['mesh']]['name'],matrix_blender(n))
    check(len(reference)==prototypes['instances'] and prototypes['cellM']==256,'Instance totals')
    cells=set()
    with (OUT/'instances.csv').open(encoding='utf-8-sig',newline='') as fp:
        for row in csv.DictReader(fp):
            key=row['object']
            matrix=[float(row[f'b{i}{j}'])for i in range(3)for j in range(4)]
            check(reference.pop(key)==(row['library'],row['mesh'],matrix),key)
            cell=(int(row['cellEast']),int(row['cellNorth']))
            check(cell==(matrix[3]//256,matrix[7]//256),key+' cell')
            cells.add(cell)
    check(not reference,'Missing placement rows')
    check(len(cells)==prototypes['cells'],'Cell count')
    demo=layers['example']
    f=OUT/demo['file']
    check(digest(f)==demo['sha256'],f.name)
    data=f.read_bytes()
    magic,version,size,json_size,kind=struct.unpack_from('<4sIII4s',data)
    check(magic==b'glTF' and version==2 and len(data)==size and kind==b'JSON','GLB header')
    obj=json.loads(data[20:20+json_size])
    sz,kind=struct.unpack_from('<I4s',data,20+json_size)
    check(kind==b'BIN\0' and sz+28+json_size==size,'GLB payload')
    binary=memoryview(data)[28+json_size:]
    original=load(OUT/demo['replaces'])
    src=(OUT/original['buffers'][0]['uri']).read_bytes()
    check(binary[:len(src)]==src,'GLB geometry')
    for a,b in zip(original['images'],obj['images'],strict=True):
        view=obj['bufferViews'][b['bufferView']]
        start=view['byteOffset']
        check(binary[start:start+view['byteLength']]==(OUT/a['uri']).read_bytes(),a['uri'])
    print('Verified all module hashes, five scene groups, seven libraries, every placement and the embedded GLB.')


if __name__=='__main__':
    run()
