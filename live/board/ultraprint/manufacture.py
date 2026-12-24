"""Produce numbered STL solids and material-aware, unbound 3MF assemblies."""
from collections import Counter
from pathlib import Path
import csv
import argparse
import hashlib
import io
import json
import math
import struct
import xml.etree.ElementTree as ET
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

import lib3mf
import manifold3d as mf
import numpy as np
import trimesh as tm

from layout import PARTS, BLOCKS, STAGE, OUT, DIMS, ARMS, SHAPES, SEAM, pt, TILES, validate
from buildings import PALETTE,buildings
from bridges import all_bridges, TOP, RISE, SLAB, section
from forms import box, union
from elevated import railway, TRACK, SECTIONS, validate_supports, SS, PIER, TOP as RAIL_TOP
from shelters import shelters
from riverside import riverside

CORE='http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
TYPES='<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>'
RELS='<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="r1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>'
GROUPS={'Buildings':'A_Buildings','Houses':'B_Houses','Bridges':'C_Bridges',
        'Railway':'D_Railway','Riverside':'E_Riverside','Shelters':'F_Shelters'}
PARSER=lib3mf.get_wrapper()


def archive(files):
    buf=io.BytesIO()
    with ZipFile(buf,'w') as z:
        for key,content in sorted(files.items()):
            z.writestr(ZipInfo(key,(2026,1,1,0,0,0)),content,compress_type=ZIP_DEFLATED,compresslevel=8)
    with ZipFile(buf) as z:
        assert z.testzip() is None
    return buf.getvalue()


def csvbytes(rows):
    buf=io.StringIO(newline='')
    csv.writer(buf).writerows(rows)
    return buf.getvalue().encode('utf-8-sig')


def number(x):
    return str(round(float(x),6))


def check_binary(payload,solid,code):
    actual=tm.load_mesh(io.BytesIO(payload),file_type='stl',process=True)
    assert actual.is_volume and actual.is_watertight and actual.is_winding_consistent,code
    assert actual.unique_faces().all() and actual.nondegenerate_faces().all(),code
    assert abs(actual.volume-solid.volume())<max(.001,.000005*solid.volume()),code
    assert np.allclose(actual.bounds.ravel(),solid.bounding_box(),atol=.00005,rtol=0),code
    weld=mf.Manifold(mf.Mesh64(np.ascontiguousarray(actual.vertices),np.ascontiguousarray(actual.faces,dtype=np.uint64)))
    assert weld.status()==mf.Error.NoError and len(weld.decompose())==1,code
    assert abs(actual.bounds[0]).max()<.00001 and weld.slice(.001).area()>.2,code


def stl(solid,code,*,scale=2000):
    raw=solid.to_mesh64()
    vertices=np.asarray(raw.vert_properties[:,:3])
    faces=np.asarray(raw.tri_verts)
    obj=tm.Trimesh(vertices,faces,process=False)
    payload=obj.export(file_type='stl')
    payload=(f'Silverville / Ultra / 1:{scale} / mm / '+code).encode().ljust(80,b' ')+payload[80:]
    check_binary(payload,solid,code)
    return payload


def layout(items,side=180):
    x=y=6.
    row=0.
    current=[]
    for item in sorted(items,key=lambda i:(-i['dims'][1],-i['dims'][0],i['id'])):
        w,d=item['dims'][:2]
        assert max(w,d)<=side-12
        if x+w>side-6:
            x=6
            y+=row+4
            row=0.
        if y+d>side-6:
            yield current
            x=y=6.
            current=[]
            row=0.
        current.append((item,round(x,5),round(y,5)))
        x+=w+4
        row=max(row,d)
    if current:
        yield current


def verify_3mf(payload,placed,expected,palette,side=180):
    model=PARSER.CreateModel()
    reader=model.QueryReader('3mf')
    reader.SetStrictModeActive(True)
    reader.ReadFromBuffer(payload)
    assert reader.GetWarningCount()==0 and model.GetUnit()==lib3mf.ModelUnit.MilliMeter
    it=model.GetBuildItems()
    rects=[]
    for item,x,y in placed:
        code=item['id']
        assert it.MoveNext()
        obj=it.GetCurrent()
        assert obj.GetPartNumber()==code
        assert np.allclose(obj.GetObjectTransform().Fields,np.vstack((np.eye(3),[x,y,0])),atol=1e-5)
        assembly=model.GetComponentsObjectByID(obj.GetObjectResourceID())
        assert assembly.GetComponentCount()==len(expected[code])
        for j,(color,xyz,tri) in enumerate(expected[code]):
            part=model.GetMeshObjectByID(assembly.GetComponent(j).GetObjectResourceID())
            assert part.IsValid() and part.IsManifoldAndOriented(),(code,color)
            assert part.GetName()==code+'_'+color
            assert np.allclose([v.Coordinates for v in part.GetVertices()],xyz,rtol=0,atol=1e-5),code
            assert np.array_equal([t.Indices for t in part.GetTriangleIndices()],tri),code
            # 3MF importers typically read single-precision coordinates.
            # Check the exported colours after rounding, not just the originals.
            read_vertices=np.asarray([v.Coordinates for v in part.GetVertices()],dtype=np.float64)
            actual=mf.Manifold(mf.Mesh64(read_vertices,np.ascontiguousarray(tri,dtype=np.uint64)))
            assert actual.status()==mf.Error.NoError and actual.volume()>0,(code,color)
        w,d=item['dims'][:2]
        assert min(x,y)>=5.99 and max(x+w,y+d)<side-5.99,(code,w,d)
        for u,v,a,b in rects:
            assert max(u-x-w,v-y-d,x-u-a,y-v-b)>3.99,code
        rects.append((x,y,w,d))
    assert not it.MoveNext()
    with ZipFile(io.BytesIO(payload))as z:
        doc=ET.fromstring(z.read('3D/3dmodel.model'))
        colors=[q.get('displaycolor') for q in doc.findall('.//{*}base')]
        assert colors==[PALETTE[k][1]+'FF'for k in palette]
        for node in doc.findall('.//{*}object'):
            if node.get('pid'):
                assert node.get('name').endswith('_'+palette[int(node.get('pindex'))])


def plate(title,placed,*,scale=2000,side=180):
    doc=ET.Element('model',{'unit':'millimeter','xml:lang':'en-US','xmlns':CORE})
    ET.SubElement(doc,'metadata',name='Title').text=f'Silverville Ultra / 1:{scale} / '+title
    res=ET.SubElement(doc,'resources')
    jobs=ET.SubElement(doc,'build')
    colors=ET.SubElement(res,'basematerials',id='1')
    used={k for item,x,y in placed for k in item['colors']}
    palette=[k for k in PALETTE if k in used]
    for k in palette:
        ET.SubElement(colors,'base',name=k,displaycolor=PALETTE[k][1]+'FF')
    index=2
    expected={}
    for item,x,y in placed:
        code=item['id']
        expected[code]=[]
        children=[]
        for color,solid in item['colors'].items():
            label=code+'_'+color
            obj=ET.SubElement(res,'object',id=str(index),type='model',name=label,partnumber=label,
                              pid='1',pindex=str(palette.index(color)))
            mesh=ET.SubElement(obj,'mesh')
            vertices=ET.SubElement(mesh,'vertices')
            triangles=ET.SubElement(mesh,'triangles')
            raw=solid.to_mesh64()
            xyz=np.asarray(raw.vert_properties[:,:3])
            tris=np.asarray(raw.tri_verts)
            expected[code].append((color,xyz,tris))
            for px,py,pz in xyz:
                ET.SubElement(vertices,'vertex',x=number(px),y=number(py),z=number(pz))
            for a,b,c in tris:
                ET.SubElement(triangles,'triangle',v1=str(a),v2=str(b),v3=str(c))
            children.append(index)
            index+=1
        obj=ET.SubElement(res,'object',id=str(index),type='model',name=code,partnumber=code)
        composite=ET.SubElement(obj,'components')
        for child in children:
            ET.SubElement(composite,'component',objectid=str(child))
        ET.SubElement(jobs,'item',objectid=str(index),partnumber=code,transform=f'1 0 0 0 1 0 0 0 1 {x} {y} 0')
        index+=1
    payload=archive({'[Content_Types].xml':TYPES,'_rels/.rels':RELS,
                     '3D/3dmodel.model':ET.tostring(doc,encoding='UTF-8',xml_declaration=True)})
    verify_3mf(payload,placed,expected,palette,side)
    return payload


def split_jobs(items):
    jobs={}
    for item in items:
        code=item['id']
        group=GROUPS[item['group']]
        if group=='D_Railway':
            category=('04_Piers'if item.get('pier')else
                      {'西':'01_West','中':'02_River','东':'03_East'}[item['section']])
        elif group=='E_Riverside':
            category='01_Park_Jetty'
        elif group=='F_Shelters':
            category='01_SolarStops'
        elif group=='C_Bridges':
            category='05_Piers' if item.get('roadPier') else '01_Decks' if code.endswith(('_L','_U')) else (
                '02_CurvedRamps' if item.get('ramp') else '03_TwinArches' if item.get('arch')
                else '04_Footbridges')
        elif group=='B_Houses':
            category='West' if item['side']=='西' else 'East'
        else:
            category={'L':'01_Rows','A':'02_Apartments','M':'03_Shops_Hotels','H':'03_Shops_Hotels',
                      'O':'04_Offices'}.get(code[0])
            if not category:
                category=('05_Civic' if code in ('C1','C2','T1') else '06_Landmarks' if code in ('B1','B2','B3','C3','E3','E4','G1') else
                         '07_Schools' if code in ('S1','S3') else '08_Solar' if code in ('S2','E2') else
                         '09_Hospital' if code=='C4' else '10_Wind')
        jobs.setdefault(group+'/'+category,[]).append(item)
    return jobs


def packed(r):
    return {k:v for k,v in r.items()if k not in ('solid','colors')}


def build(positions_only=False):
    report=validate()
    rows=[*buildings(),*all_bridges(),*railway(),*riverside(),*shelters()]
    ids={b['id']:b for b in rows}
    assert len(ids)==len(rows)==356
    assert Counter(r['group'] for r in rows)==dict(Buildings=73,Houses=200,Bridges=20,
                                                    Railway=39,Riverside=4,Shelters=20)
    assert sum(r['units'] for r in rows)==600
    # Footbridges land on the island for 1.45 mm on each bank. A regression
    # here can leave a valid STL drawn at the wrong position on the map.
    from layout import ZONES, ISLAND, WATER
    from shapely import LineString
    start,stop=[pt(*p)for p in ZONES['T3']['lines'][0]]
    for i,end in zip(('T3W','T3E'),(start,stop)):
        q=ids[i];half=q['dims'][0]/2
        line=LineString([(q['x']-half,q['y']),(q['x']+half,q['y'])])
        assert abs(line.intersection(ISLAND).length-1.45)<.0001
        assert line.intersection(WATER).length>10 and abs(q['y']-end[1])<.001
        assert abs(q['x']+(-half if i=='T3W' else half)-end[0])<.0001
    stls={}; batches={}; singles={}; parts=[]; trials={}
    vtot=Counter()
    for r in rows:
        code=r['id']
        group=GROUPS[r['group']]
        stls[f'{group}/{code}.stl']=stl(r['solid'],code)
        xy=next(layout([r]))
        singles[f'{group}/{code}.3mf']=plate(code,xy)
        r['volume']=round(r['solid'].volume(),4)
        vtot[group]+=r['solid'].volume()
        r['shades']=list(r['colors'])
        r['triangles']=r['solid'].num_tri()
        r['fileGroup']=group
    for category,job in sorted(split_jobs(rows).items()):
        for n,placed in enumerate(layout(job),1):
            file=f'{category}_{n:02d}.3mf'
            batches[file]=plate(category,placed)
            for r,x,y in placed:
                r.update(plate=file,bedX=x,bedY=y)
                parts.append(r['id'])
    assert Counter(parts)==Counter(ids.keys())
    samples=['D001','D002','L08','A01','M02','E1','E2','C4','T6P01','T6H','U04','U09','P1-A','P1-B','Q1']
    for j,sample in enumerate([samples[:5],samples[5:8],samples[8:12],samples[12:]],1):
        placed,=layout([ids[q]for q in sample])
        trials[f'TestOnly/Sample_{j:02d}.3mf']=plate('TestOnly',placed)
    # A short test of the exact deck stack, excluding the long span.
    test_pieces=[]
    for key in ('T2_L','T2_U'):
        source=ids[key]
        clip=box(-1,-1,-1,24,18,10)
        geo={k:(o^clip).simplify(1e-6)for k,o in source['colors'].items()}
        test_pieces.append(dict(id='Test_'+key,colors=geo,dims=[23,*source['dims'][1:]]))
    for key in ('T2P1','T2P2','T2P3','T2P4'):
        test_pieces.append(dict(ids[key],id='Test_'+key))
    trials['TestOnly/Bridge_23mm.3mf']=plate('Bridge_test',next(layout(test_pieces)))
    report.update(trays=len(batches),sampleIDs=samples,stl=len(stls),single3mf=len(singles),
                  totalPieces=len(rows),rail=dict(lengthMm=round(TRACK.length,4),trackTopMm=RAIL_TOP,
                         supports=len(SS),spans=len(SECTIONS),bearingHeightMm=PIER,
                         pierClearanceMm=validate_supports(),order=[s[0] for s in SECTIONS]),
                  shelterOffsetsMm={r['id']:r['movedMm']for r in rows if r.get('movedMm')},
                  pieces=dict(Counter(r['fileGroup'] for r in rows)),
                  solidCM3={k:round(v/1000,4)for k,v in vtot.items()})
    info=[['件号','用途','分组','彩色排盘','打印宽mm','打印深mm','打印高mm','耗材颜色','颜色代码','件数',
           '实体体积cm³','所属板','图心Xmm','图心Ymm','图上逆时针角度','安装高差mm','立起角度','户数','联排分户顺序','床左下Xmm','床左下Ymm']]
    for r in rows:
        info.append([r['id'],r['name'],r['fileGroup'],r['plate'],*r['dims'],
                     ' + '.join(PALETTE[c][0] for c in r['shades']),'/'.join(r['shades']),1,
                     round(r['volume']/1000,5),r['side'],round(r['x'],4),round(r['y'],4),
                     round(math.degrees(r['angle']),4),r['elevation'],round(math.degrees(r.get('tilt',0))),
                     r['units'],' '.join(r.get('members',[])),r['bedX'],r['bedY']])
    table=csvbytes(info)
    # A siting-only edit must not change a single part, filament or print
    # bed. Compare every manufactured file before replacing any placement data.
    output_sets=[('Single_3MF',singles),('Single_STL',stls),('Plates',batches|trials)]
    if positions_only:
        for path,files in output_sets:
            for name,data in files.items():
                assert (OUT/path/name).read_bytes()==data, (path,name,'part changed')
        old=json.loads((OUT/'Checks.json').read_text(encoding='utf8'))
        assert (old['totalPieces'],old['pieces'])==(report['totalPieces'],report['pieces'])
        report.update({k:old[k]for k in ('bambu','ultraCivic')if k in old})
        report['identicalPrintFiles']=sum(len(files)for path,files in output_sets)
    (OUT/'Parts.csv').write_bytes(table)
    addrs=[['地址号','实体件号','用途','户数','图上地址中心Xmm','图上地址中心Ymm','Ultra地块索引']]
    for code,b in sorted(BLOCKS.items()):
        i=b.get('row',code)
        addrs.append([code,i,ids[i]['name'],b.get('units',0),b['x'],b['y'],b.get('source','')])
    (OUT/'Addresses.csv').write_bytes(csvbytes(addrs))
    for path,files in [] if positions_only else output_sets:
        for name,data in files.items():
            f=OUT/path/name
            f.parent.mkdir(parents=True,exist_ok=True)
            f.write_bytes(data)
    (STAGE/'rows.json').write_text(json.dumps([packed(x) for x in rows],ensure_ascii=False),encoding='utf8')
    (OUT/'Checks.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    print(report)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--positions-only',action='store_true')
    build(parser.parse_args().positions_only)
