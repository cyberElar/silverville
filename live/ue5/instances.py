"""Optional HISM handoff using prototype meshes and per-cell instance matrices.

Coordinates in the table are Blender east, north, up in metres. Import either
the regular scene or these prototype assets with separate placement, not both.
"""
from collections import Counter,defaultdict
import csv
from pathlib import Path
import json
import math

BASE=Path(__file__).resolve().parents[2]/'output/UE5/Base'
ROLES={'furniture','shelters','park_fixtures','displays','visitors','woodland','greenery'}
AXES=(0,2,1,3)
SIGNS=(1,-1,1,1)


def read(name):
    return json.loads((BASE/name).read_text(encoding='utf8'))


def matrix_blender(node):
    data=node.get('matrix',[int(i%5==0)for i in range(16)])
    return [data[4*AXES[j]+AXES[i]]*SIGNS[i]*SIGNS[j] for i in range(3)for j in range(4)]


def write():
    manifest=read('manifest.json')
    groups=defaultdict(list)
    prototypes={}
    for item in manifest['modules']:
        if item['role'] not in ROLES:
            continue
        doc=read(item['file'])
        output='Library_'+item['module'].removeprefix('SVB_')+'.gltf'
        count=Counter()
        for n in doc['nodes']:
            name=doc['meshes'][n['mesh']]['name']
            matrix=matrix_blender(n)
            key=(math.floor(matrix[3]/256),math.floor(matrix[7]/256))
            groups[key].append([*key,output,name,n['extras']['source'],*matrix])
            count[name]+=1
        doc['nodes']=[dict(name=m['name'],mesh=j) for j,m in enumerate(doc['meshes'])]
        doc['scenes']=[dict(nodes=list(range(len(doc['nodes']))),name=output[:-5])]
        assert len(count)==len(doc['nodes'])
        prototypes[output]=dict(instances=sum(count.values()),byMesh=dict(count))
        (BASE/output).write_text(json.dumps(doc,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
    with (BASE/'instances.csv').open('w',newline='',encoding='utf-8-sig') as fp:
        writer=csv.writer(fp)
        writer.writerow(['cellEast','cellNorth','library','mesh','object']+
                        [f'b{i}{j}'for i in range(3)for j in range(4)])
        for key,rows in sorted(groups.items()):
            writer.writerows(sorted(rows))
    total=sum(len(rows) for rows in groups.values())
    assert total==sum(s['nodes']for s in manifest['modules'] if s['role']in ROLES)
    report=dict(cellM=256,cells=len(groups),instances=total,libraries=prototypes)
    (BASE/'instances.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print('Instance tables:',len(prototypes),'libraries,',sum(len(v['byMesh'])for v in prototypes.values()),
          'prototypes,',len(groups),'cells,',total,'placements')


if __name__=='__main__':
    write()
