"""Independently inspect the enclosed shop files, print labels and fit after export."""
import csv
import hashlib
import io
import json
import math
import re
from collections import Counter
from functools import lru_cache
from itertools import product
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import numpy as np
from pypdf import PdfReader,PdfWriter
from reportlab.lib.units import mm
import shapely as sh
from shapely import Polygon
import manifold3d as mf
from layout import OUT,STAGE,SHAPES,PARTS,SEAM_LINE
from inspect_kit import load,world
from buildings import PALETTE
from elevated import SS,PIER,SECTIONS,PIERS
from bridges import SLAB,TOP
from forms import union
from manufacture import archive,csvbytes

ROWS=json.loads((STAGE/'rows.json').read_text(encoding='utf8')) if (STAGE/'rows.json').is_file() else []
by_id={r['id']:r for r in ROWS}


@lru_cache(None)
def master(key):
    folder=by_id[key]['fileGroup']
    return load((OUT/'Single_3MF'/folder/(key+'.3mf')).read_bytes())[key]


def shift(node):
    data=np.asarray([float(v)for v in node.get('transform').split()])
    assert np.array_equal(data[:9],np.eye(3).ravel())
    return data[9:]


def error(a,b):
    return float(np.abs(a-b).max())


def compare_verts(a,aa,b,bb):
    # The slicer may renumber vertices and reorder triangle records. Use
    # spatial bins and a conservative face check if the fast path misses.
    assert a.shape==b.shape and aa.shape==bb.shape,(a.shape,b.shape,aa.shape,bb.shape)
    if np.array_equal(aa,bb) and error(a,b)<.0001:return error(a,b)
    rank={}
    for i,t in enumerate(np.floor(a*1000).astype(int)):
        rank.setdefault(tuple(t),[]).append(i)
    mapping=[]
    for p in b:
        cell=np.floor(p*1000).astype('i4')
        candidates=rank.get(tuple(cell),[])
        if not candidates or not any(error(p,a[i])<.0001 for i in candidates):
            candidates=[i for step in product((-1,0,1),repeat=3)for i in rank.get(tuple(cell+step),[])]
        miss,hit=min((error(p,a[i]),i)for i in candidates)
        assert miss<.0001
        mapping.append(hit)
    mapped=np.asarray(mapping)
    assert Counter(tuple(sorted(f))for f in aa)==Counter(tuple(sorted(f))for f in mapped[bb])
    return error(a[mapped],b)


def verify_job(archive_bytes,meta,*,masters=master,catalog=by_id):
    count=0;maxerr=0.;triangles=0;volume_count=0
    names=set()
    with ZipFile(io.BytesIO(archive_bytes))as z:
        assert z.testzip()is None and not any('.gcode' in n for n in z.namelist())
        docs={}
        main=ET.fromstring(z.read('3D/3dmodel.model'))
        assert main.get('unit')=='millimeter'
        palette=json.loads(z.read('Metadata/project_settings.config'))['filament_colour']
        settings=ET.fromstring(z.read('Metadata/model_settings.config'))
        cfg={p.get('id'):p for p in settings.findall('object')}
        objs={n.get('id'):n for n in main.findall('.//{*}object')}
        def m(t,k):
            a=t.find(f'metadata[@key="{k}"]')
            return a.get('value')if a is not None else None
        builds=main.findall('.//{*}item')
        assert len(builds)==len(meta)
        for it in builds:
            label=cfg[it.get('objectid')]
            name=m(label,'name')
            info=meta[name]
            assert name not in names and it.get('printable')=='1',name
            names.add(name)
            key=info[5]or name
            orig=masters(key)
            # Bambu centres single-material objects on their instance and
            # multi-volume objects on the original common print origin.
            datum=np.array(catalog[key]['dims'])/2 if len(orig)==1 else np.zeros(3)
            assert np.allclose(shift(it)-datum,[float(info[11]),float(info[12]),0],rtol=0,atol=.0002),key
            basis=objs[it.get('objectid')]
            parts=label.findall('part')
            assembly=basis.findall('.//{*}component')
            assert len(assembly)==len(orig)==len(parts)
            for ref,material,(shade,v,f)in zip(assembly,parts,orig):
                part_id=ref.get('objectid')
                assert part_id==material.get('id')
                slot=int(m(material,'extruder')or m(label,'extruder'))-1
                assert palette[slot].upper()==PALETTE[shade][1]
                file=next(v.lstrip('/')for k,v in ref.attrib.items()if k.endswith('}path'))
                if file not in docs:
                    doc=ET.fromstring(z.read(file))
                    docs[file]={g.get('id'):g for g in doc.findall('.//{*}object')}
                obj=docs[file][part_id]
                vertices=np.array([[float(o.get(k))for k in 'xyz']for o in obj.findall('.//{*}vertex')])+shift(ref)+datum
                indices=np.array([[int(o.get(k))for k in ('v1','v2','v3')]for o in obj.findall('.//{*}triangle')])
                maxerr=max(maxerr,compare_verts(v,f,vertices,indices))
                triangles+=len(f);volume_count+=1
            count+=1
    assert names==set(meta)
    return count,maxerr,triangles,volume_count


def vendor(path):
    maximum=0.;total=0;tris=0;colors=0
    with ZipFile(path)as z:
        assert z.testzip()is None
        data=list(csv.reader(io.StringIO(z.read('Items.csv').decode('utf-8-sig'))))[1:]
        files=sorted(n for n in z.namelist() if n.endswith('.3mf'))
        assert len(files)==11
        for f in files:
            items={r[2]:r for r in data if r[1]==Path(f).name}
            n,e,tri,sub=verify_job(z.read(f),items)
            total+=n;maximum=max(maximum,e);tris+=tri;colors+=sub
        assert total==384
        assert sum(not r[5]for r in data)==356
        assert maximum<.0001
    result=dict(plateCount=11,standard=356,spare=28,parts=total,materialVolumes=colors,
                triangles=tris,maxVertexDifferenceMm=round(maximum,8))
    print(path.name,result,flush=True)
    return result


def registration():
    # Inspect 1:1 width of the removable T6 piece and all eight neighbours
    # in the guide by reading its vector paths, independent of raster DPI.
    doc=PdfReader(str(OUT/'Assembly-Guide.pdf'))
    stream=doc.pages[4].get_contents().get_data().decode('latin1')
    assert all(f'n {u} 261.15 m {u} 264.5 l'in stream for u in (15,65))
    widths=[]
    for key,_,_,_ in SECTIONS:
        w=by_id[key]['dims'][0]
        # The draw_part x origin is 35. No path is scaled after this step.
        candidates=[float(t)for t in re.findall(r'\b([0-9]+\.[0-9]+) [0-9.]+ [ml]\b',stream)]
        miss=min(abs(c-35-w)for c in candidates)
        assert miss<.001,(key,miss)
        widths.append(round(w,3))
    return dict(railSortingWidthsMm=widths,rulerMm=50)


@lru_cache(None)
def installed(key):
    shapes=[]
    for _,v,f in master(key):
        coords=world(v,by_id[key])
        shapes.append(mf.Manifold(mf.Mesh64(np.ascontiguousarray(coords),np.ascontiguousarray(f,dtype='u8'))))
    return union(shapes)


def section(key,z):
    loops=installed(key).slice(z).to_polygons()
    # Even-odd fill preserves open underpasses and the station's end shelves.
    poly=sh.Polygon()
    for q in loops:poly=poly.symmetric_difference(Polygon(q))
    assert not poly.is_empty and poly.is_valid,(key,z)
    return poly


def fitting():
    # An illustrative stress case, independent of printer accuracy claims.
    # Inflate each edge by .30 mm and erode each bearing by the same amount.
    margin=.30
    gaps=[];contacts=[]
    def joint(a,b):
        gap=a.distance(b)
        # The 1 mm gap is measured along the centreline. The inside of a
        # curve is shorter. Require another .30 mm free after both offsets.
        assert gap>=3*margin,gap
        assert not a.buffer(margin).intersects(b.buffer(margin))
        gaps.append(gap)
    level=PIER+.04
    rail=[section(key,level)for key,_,_,_ in SECTIONS]
    station=section('T1',level)
    for i,(x,y)in enumerate(zip(rail,rail[1:])):
        if i==2:
            joint(x,station);joint(station,y)
        else:
            a,b=(by_id[v[0]]for v in SECTIONS[i:i+2])
            assert abs(b['start']-a['end']-1)<.001
            joint(x,y)
    for i,pier in PIERS.items():
        cap=section(pier,PIER-.05).buffer(-margin)
        for j,(_,_,first,last)in enumerate(SECTIONS):
            if first-.001<=SS[i-1]<=last+.001:
                contacts.append(cap.intersection(rail[j].buffer(-margin)).area)
    assert min(contacts)>9,min(contacts)
    for q in ('T2','T5'):
        upper=section(q+'_U',TOP-.65)
        for s in ('W','E'):
            joint(upper,section(q+s,TOP-.65))
    assert len(gaps)==13
    return dict(designChecks=len(gaps),narrowestMm=round(min(gaps),4),
                allowancePerPartMm=margin,remainingGapMm=round(min(gaps)-2*margin,4),
                pierContactCount=len(contacts),erodedRailBearingMinMm2=round(min(contacts),3))


def paper():
    folder=OUT/'Maps'
    result=folder/'Separate'
    result.mkdir(exist_ok=True)
    names=['01-West','02-East','03-River-Island']
    reader=PdfReader(str(folder/'Banks_A2_x3.pdf'))
    assert len(reader.pages)==3
    for name,page in zip(names,reader.pages):
        dst=result/(name+'_A2.pdf')
        writer=PdfWriter();writer.add_page(page)
        with dst.open('wb')as f:writer.write(f)
        one,=PdfReader(str(dst)).pages
        assert abs(float(one.mediabox.width)/mm-420)<.001 and abs(float(one.mediabox.height)/mm-594)<.001
        assert one.get_contents().get_data()==page.get_contents().get_data()
    note="""Silverville 1∶2000   /   仅纸张彩印
请仅将 Banks_A2_x3.pdf 打印一份，三张竖版 A2，420 × 594 mm，彩色单面，100% 实际大小。
不要选择适合页面、缩放到可打印区域、多页合一或无边距自动扩印。建议平整哑面纸。
第一张西岸、第二张东岸、第三张水面和岛。请保留边线，不要沿中缝或河岸代裁。
请实量三页底部的 50 mm 标尺。水面外框应为 160 × 513 mm。如尺寸不符，请取消驱动缩放再印。
"""
    (OUT/'Silverville-Paper-2000.zip').write_bytes(archive({'00-Paper.txt':note.encode('utf-8-sig'),
                                     'Banks_A2_x3.pdf':(folder/'Banks_A2_x3.pdf').read_bytes()}))


def roster():
    # Bridge pieces and scenery are handled together when the two bank
    # teams meet; no duplicated piece is assigned to both banks.
    kit=list(csv.reader(io.StringIO((OUT/'Bambu-Items.csv').read_text(encoding='utf-8-sig'))))[1:]
    nums={r[2]:r[0]for r in kit if not r[5]}
    work=OUT/'Teams';work.mkdir(exist_ok=True)
    allcodes=[]
    for group,filename,expected,homes in [('西','West',178,358),('东','East',95,242),('合板','Shared',83,0)]:
        pool=[r for r in ROWS if ('合板'if r['side'] not in ('西','东')else r['side'])==group]
        assert len(pool)==expected and sum(r['units']for r in pool)==homes
        fields=[['盘号','件号','用途','户数','所属地址','全图Xmm','全图Ymm','分板Xmm','图上逆时针角度','安装高度mm','备注']]
        for q in sorted(pool,key=lambda r:(nums[r['id']],r['id'])):
            key=q['id']
            allcodes.append(key)
            local=''if group=='合板'else round(q['x']-(380 if group=='东'else 0),4)
            fields.append([nums[key],key,q['name'],q['units'],' '.join(q.get('members',[key]))if group!='合板'else'',
                          round(q['x'],4),round(q['y'],4),local,round(math.degrees(q['angle']),4),
                          q['elevation'],'跨缝、可拆'if key in ('T2W','T5E','T3E','T6') else '先竖起 90°'if q.get('arch')else''])
        (work/(filename+'.csv')).write_bytes(csvbytes(fields))
    assert Counter(allcodes)==Counter(by_id.keys())


def main():
    assert len(ROWS)==356,'Generate the 1:2000 solids with manufacture.py first'
    checks=json.loads((OUT/'Checks.json').read_text(encoding='utf8'))
    from waterfront_check import audit as check_sites
    checks['waterfront']=check_sites()
    paper();roster()
    checks['guide']=registration()
    checks['glueFitExample']=fitting()
    checks['shippedGeometry']=[vendor(OUT/'Silverville-Bambu-2000.zip'),
                             vendor(OUT/'Alternatives/Silverville-Bambu-Only04.zip')]
    audit=STAGE/'blendcity'/'audit.json'
    if audit.exists():
        record=json.loads(audit.read_text(encoding='utf8'))
        checks['ultraCivic']={k:record[k]for k in ('newXY','movedCityTriangles','entryElevationM',
                'groundTriangles','reopened','images','assetsChecked','sha256')}
    report=STAGE/'officeblend'/'audit.json'
    if report.exists():
        q=json.loads(report.read_text(encoding='utf8'))
        with (OUT/'Silverville-Ultra-Civic.blend').open('rb')as scene:
            assert q['sha256']==hashlib.file_digest(scene,'sha256').hexdigest()
        assert q['planSHA256']==hashlib.sha256(Path(__file__).with_name('waterfront.json').read_bytes()).hexdigest()
        assert q['reopened'] and q['homes']==600 and not q['legacyTreesInside']
        checks['waterfrontBlender']={k:q[k]for k in ('sha256','groundSHA256','groundTriangles','images',
            'cameras','timelineCameras','inventoryChecks','meshChecks','maxHorizontalErrorM','reopened')}
        checks['ultraCivic']['intermediateSHA256']=q['sourceSHA256']
        checks['ultraCivic']['sha256']=q['sha256']
    (OUT/'Checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('Paper, team assignments and geometry checked.')


if __name__=='__main__':main()
