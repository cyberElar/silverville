"""Read the actual coloured 3MF meshes back for the viewer and assembly checks."""
import json
import base64
import hashlib
import gzip
import io
import math
import re
from collections import Counter
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET

import manifold3d as mf
import numpy as np
import shapely as sh
from shapely import Point,Polygon,LineString,box
from shapely.affinity import rotate
import trimesh as tm
from PIL import Image
from pypdf import PdfReader
import pypdfium2 as pdfium

from layout import STAGE,OUT,PARTS,BLOCKS,SHAPES,ARMS,SEAM,TILES,ISLAND,arm_polygon,pt,ZONES,ROOT
from landscape import DATA,CARS,PAVEMENT
from buildings import PALETTE
from bridges import section,SLAB,RISE,TOP,JOINT as ROAD_GAP,CLEAR
from forms import union
from elevated import TRACK,PIER,TOP as RAIL_TOP,PIERS,SECTIONS,pier_pose,SS,JOINT,GAUGE,pose
from bearings import print_contacts


def load(data):
    with ZipFile(io.BytesIO(data))as z:
        assert z.testzip()is None
        root=ET.fromstring(z.read('3D/3dmodel.model'))
    assert root.get('unit')=='millimeter'
    colors=[(entry.get('name'),entry.get('displaycolor'))for entry in root.findall('.//{*}base')]
    objects={o.get('id'):o for o in root.findall('.//{*}object')}
    out={}
    for placement in root.findall('.//{*}item'):
        k=placement.get('partnumber')
        parts=[]
        for sub in objects[placement.get('objectid')].findall('.//{*}component'):
            obj=objects[sub.get('objectid')]
            color,hexcode=colors[int(obj.get('pindex'))]
            assert hexcode==PALETTE[color][1]+'FF'
            verts=np.array([[float(v.get(a)) for a in 'xyz']for v in obj.findall('.//{*}vertex')])
            faces=np.array([[int(f.get(q)) for q in ('v1','v2','v3')]for f in obj.findall('.//{*}triangle')])
            parts.append((color,verts,faces))
        assert k not in out
        out[k]=parts
    return out


def geometry_digest(parts):
    return [(k,hashlib.sha256(a.tobytes()+b.tobytes()).hexdigest())for k,a,b in parts]


def encoded(v):
    return base64.b64encode(v).decode('ascii')


def world(v,r):
    w,d,h=r['dims']
    if r.get('arch'):
        x,y,z=v[:,0]-w/2,h/2-v[:,2],v[:,1]
    else:
        x,y,z=v[:,0]-w/2,v[:,1]-d/2,v[:,2]
    a=r['angle']
    return np.column_stack([r['x']+math.cos(a)*x-math.sin(a)*y,
                            570-r['y']+math.sin(a)*x+math.cos(a)*y,z+r['elevation']])


def proof_geometry(r,parts):
    blobs=[]
    for color,v,f in parts:
        shape=mf.Manifold(mf.Mesh64(np.ascontiguousarray(v),np.ascontiguousarray(f,dtype=np.uint64)))
        assert shape.status()==mf.Error.NoError and shape.volume()>0,(r['id'],color)
        blobs.append(shape)
    geo=union(blobs)
    assert abs(geo.volume()-r['volume'])<max(.0015,r['volume']*.00001),r['id']
    assert np.allclose(geo.bounding_box(),[0,0,0,*r['dims']],atol=.00005)
    for ii,a in enumerate(blobs):
        for b in blobs[:ii]:
            assert (a^b).volume()<.0001,r['id']


def check_assembly(rows):
    models={};photos={};bridges={};report={}
    solids={}
    rowid={r['id']:r for r in rows}
    placed={}
    max_deviation=0
    for f in sorted((OUT/'Plates').glob('*/*.3mf')):
        if f.parent.name=='TestOnly':continue
        for key,sub in load(f.read_bytes()).items():
            assert key not in placed
            placed[key]=(f.relative_to(OUT/'Plates').as_posix(),geometry_digest(sub))
    for r in rows:
        key=r['id']
        rel=Path(r['fileGroup'])/key
        col=(OUT/'Single_3MF'/rel.with_suffix('.3mf')).read_bytes()
        stl=(OUT/'Single_STL'/rel.with_suffix('.stl')).read_bytes()
        parts=load(col)[key]
        assert placed[key]==(r['plate'],geometry_digest(parts)),key
        assert [c for c,_,_ in parts]==r['shades']
        proof_geometry(r,parts)
        one=tm.load_mesh(io.BytesIO(stl),file_type='stl',process=True)
        assert one.is_volume and one.is_watertight and one.is_winding_consistent
        assert np.allclose(one.extents,r['dims'],atol=1e-5)
        coords=world(np.asarray(one.vertices),r)
        obj=mf.Manifold(mf.Mesh64(np.ascontiguousarray(coords),np.ascontiguousarray(one.faces,dtype=np.uint64)))
        assert obj.status()==mf.Error.NoError
        solids[key]=obj
        if r['group']=='Bridges':
            bridges[key]=obj
        if r['group']in ('Buildings','Houses'):
            assert np.all(np.abs(coords[:,0]-380)>3.38)
            if 'source' in r:
                q=DATA['lots'][r['source']]
                delta=math.hypot(r['x']-380-q['x']/2,r['y']-308.4+q['y']/2)
                max_deviation=max(max_deviation,delta)
                assert delta<.002 and abs(r['a']-q['a'])<1e-4,(key,delta)
            if 'members' in r:
                lots=[DATA['lots'][BLOCKS[i]['source']]for i in r['members']]
                delta=math.hypot(r['x']-380-np.mean([q['x']for q in lots])/2,
                                 r['y']-308.4+np.mean([q['y']for q in lots])/2)
                max_deviation=max(max_deviation,delta)
                assert delta<.002,(key,delta)
        models[key]=[dict(shade=color,xyz=encoded(np.asarray(v,dtype='<f4').tobytes()),
                          tri=encoded(np.asarray(f,dtype='<u2').tobytes())) for color,v,f in parts]
        photos[key]={'stl':encoded(stl),'3mf':encoded(col)}
    assert len(bridges)==20 and len(placed)==len(rows)==len(solids)==356
    assert not PAVEMENT.intersects(sh.union_all(list(SHAPES.values())))
    cuts=[];candidate_count=0;maximum_collision=0.
    allbounds={k:np.array(s.bounding_box())for k,s in solids.items()}
    for key,solid in solids.items():
        raw=solid.to_mesh64()
        v=np.asarray(raw.vert_properties)
        if v[:,0].min()<380<v[:,0].max():
            cuts.append(key)
        assert v[:,0].min()>=0 and v[:,1].min()>=0 and v[:,0].max()<=760 and v[:,1].max()<=570
        assert v[:,2].min()>=-.001
        for name,other in solids.items():
            if name>=key:continue
            ab,cd=allbounds[key],allbounds[name]
            if (ab[3:]<cd[:3]).any() or (cd[3:]<ab[:3]).any():continue
            candidate_count+=1
            shared=(solid^other).volume()
            maximum_collision=max(shared,maximum_collision)
            assert shared<.001,(key,name,shared)
        if key in ARMS:
            ring=arm_polygon(ARMS[key])
            xy=sh.points(np.column_stack([v[:,0],570-v[:,1]]))
            assert sh.distance(ring,xy).max()<.00015,key
            for s in (0,-1):
                x,y,z,nx,ny,half=ARMS[key]['sections'][s]
                for sign in (-1,1):
                    u,vv=pt(x+sign*nx*half,y+sign*ny*half)
                    top=np.array([u,570-vv,TOP if s==0 else SLAB])
                    assert np.linalg.norm(v-top,axis=1).min()<.00012,key
        elif key in bridges:
            shape=sh.convex_hull(sh.multipoints(np.column_stack([v[:,0],570-v[:,1]])))
            clearance=min(shape.distance(s)for s in SHAPES.values())
            assert clearance>.1,(key,clearance)
    for code in ('T2','T5'):
        l=bridges[code+'_L'];u=bridges[code+'_U']
        assert abs(l.bounding_box()[5]+CLEAR-u.bounding_box()[2])<.00001
        for suffix in ('P1','P2','P3','P4'):
            foot=bridges[code+suffix]
            assert abs(foot.bounding_box()[2]-SLAB)<.0001 and abs(foot.bounding_box()[5]-RISE)<.0001
            assert (foot.slice(SLAB+.02)^l.slice(SLAB-.02)).area()>7.1
            assert (foot.slice(RISE-.02)^u.slice(RISE+.02)).area()>7.1
        for side in ('W','E'):
            ring=arm_polygon(ARMS[code+side])
            shape=sh.convex_hull(sh.multipoints([(x,570-y)for x,y,z in l.to_mesh64().vert_properties]))
            assert abs(shape.distance(ring)-ROAD_GAP)<.001
        assert abs(u.bounding_box()[5]-TOP)<.00001
    for arm in ('T2_North','T2_South'):
        assert abs(bridges[arm].bounding_box()[2]-TOP)<.00001
    assert sorted(cuts)==['T2W','T3E','T5E','T6'],cuts
    assert len(print_contacts())==62
    for i,key in PIERS.items():
        x,y,a=pier_pose(i)
        assert abs(allbounds[key][5]-PIER)<.001
        assert abs(rowid[key]['angle']-a)<1.e-6
        # A thin horizontal sample at the top of each support must carry
        # either one beam or both adjacent beam ends at a splice.
        covering=[code for code,_,u,w in SECTIONS if u-.001<=SS[i-1]<=w+.001]
        assert covering
        cap=solids[key].slice(PIER-.02)
        areas=[(cap^solids[code].slice(PIER+.04)).area()for code in covering]
        assert sum(areas)>26 and min(areas)>13.5,(key,areas)
    for code,_,s,e in SECTIONS:
        beam=solids[code]
        assert abs(allbounds[code][2]-PIER)<.0001
        # Probe the four railheads at BOTH ends of each span at the installed
        # track height. All beams are aligned with the same eastbound survey.
        cap=beam.slice(RAIL_TOP-.05)
        top=[Polygon(q) for q in cap.to_polygons()]
        for u in (s+JOINT/2+.3,e-JOINT/2-.3):
            c,n=pose(u)
            for offset in GAUGE:
                x,y=(c+n*offset)[0]
                assert any(poly.covers(Point(x,570+y)) for poly in top),(code,u,offset)
    station=solids['T1'].slice(RAIL_TOP-.05)
    for offset in GAUGE:
        for x in (270.,292.5,315.):
            assert any(Polygon(q).covers(Point(x,570-184.9+offset))for q in station.to_polygons()),offset
    assert set(q for r in rows for q in r.get('screens',[]))==set(range(2,9))
    assert 'Solar'in rowid['T1']['shades']
    assert all(abs(rowid[k]['x']-v)<1e-6 for k,v in [('C3',556),('T1',292.5)])
    report.update(crossSeam=sorted(cuts),maxSourceCenterErrorMm=float(max_deviation),
                  validatedPlateItems=len(rows),validatedStl=len(rows),verifiedBridgeParts=len(bridges),
                  collisionTest=dict(pairs=len(rows)*(len(rows)-1)//2,detailed=candidate_count,
                                     maximumCommonVolumeMm3=round(maximum_collision,8)),
                  railCoverage=dict(pierCapsChecked=30,trackTipsChecked=72,stationCrossSections=3,
                                    screenPaths=8,nominalJointGapMm=JOINT))
    return models,photos,report


def pdf_check():
    # Render at exactly two pixels per mm, crop each 380 x 570 window and
    # compare it with the corresponding half of the master.
    a2=OUT/'Maps/Board_A2_x2.pdf'
    master=OUT/'Maps/Ground.pdf'
    def raster(path,num):
        doc=pdfium.PdfDocument(path);page=doc[num]
        # Work around ceil() adding an entire extra raster column for
        # fractional PDF point units within 0.0001 mm of the paper size.
        img=page.render(scale=2*25.4/72*(1-1e-6)).to_pil().convert('RGB')
        return np.array(img,dtype=np.int16)
    orig=raster(master,0)[:1140,:1520]
    crops=[raster(a2,k)[24:1164,40:800]for k in (0,1)]
    pair=np.hstack(crops)
    error=np.abs(orig-pair).mean()
    assert error<3,error
    # Re-render just the ruler at ten pixels per millimetre.
    lengths=[]
    doc=pdfium.PdfDocument(a2)
    scale=72/25.4
    for side,at in enumerate((309,20)):
        # Measure the centre-to-centre distance of the tick marks, excluding
        # stroke thickness and antialiased outer pixels.
        x=at+18
        crop=[q*scale for q in (x,19,420-x-54,569)]
        line=np.array(doc[side].render(scale=10/scale,crop=crop).to_pil().convert('RGB'))[13:17]
        marks=[]
        for t in (20,520):
            profile=255-line[:,t-4:t+4].mean(axis=2)
            assert profile.max()>120
            marks.append((t+np.average(np.arange(8),weights=profile.sum(axis=0))-3.5)/10)
        lengths.append(round(float(marks[1]-marks[0]),3))
    assert all(abs(50-q)<.11 for q in lengths),lengths
    for page in PdfReader(str(a2)).pages:
        stream=page.get_contents().get_data().decode('latin1')
        assert all(f'n {i} 558.15 m {i} 561.5 l' in stream for i in (309,359,400,450))
    return dict(cropMeanError=round(float(error),4),vectorTickSpacingMm=50,rasterTickEstimateMm=lengths)


def main():
    rows=json.loads((STAGE/'rows.json').read_text(encoding='utf8'))
    models,files,checks=check_assembly(rows)
    checks.update(pdf_check())
    data=dict(rows=rows,meshes=models,files=files,palette=PALETTE,terrain=encoded((STAGE/'Terrain.png').read_bytes()))
    (STAGE/'view.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf8')
    report=json.loads((OUT/'Checks.json').read_text(encoding='utf8'))
    report.update(checks)
    (OUT/'Checks.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(checks)


if __name__=='__main__':
    main()
