"""Print the T2 and T5 deck kit. Millimetres, 1:1200. No machine profile or G-code."""
from __future__ import annotations
import argparse
import json
import shutil
from tempfile import TemporaryDirectory
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import lib3mf
import numpy as np
import manifold3d as m
import trimesh

from plan import ROOT, DATA, APPROACHES, BRIDGES, validate
import plates
import print_ramp
import archkit
from solids import block, join, road_bridge

TARGET = ROOT / 'output/bridges'
PALETTE = [('01 Gray road','#616970'), ('02 White markings','#FBFBF6'),
           ('03 Yellow centre','#F5C434')]
CORE = 'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
SHADE = ('gray','white','yellow')


def mesh(solid):
    shape=solid.simplify(1e-7)
    assert shape.status()==m.Error.NoError and shape.volume()>0
    raw=shape.to_mesh64()
    return np.round(raw.vert_properties[:,:3],6),np.array(raw.tri_verts,dtype=np.int32)


def read_mesh(data,one=True):
    v,f=data
    o=trimesh.Trimesh(v,f,process=False)
    assert (o.is_volume and o.is_winding_consistent and o.nondegenerate_faces().all()
            and o.unique_faces().all() and np.isfinite(v).all())
    obj=m.Manifold(m.Mesh64(np.ascontiguousarray(v,dtype=np.float64),
                           np.ascontiguousarray(f,dtype=np.uint64)))
    assert obj.status()==m.Error.NoError
    if one:assert len(obj.decompose())==1
    return obj


def check_volume(a,b,tol=.0002):
    assert (a-b).volume()+(b-a).volume()<tol, (a.volume(),b.volume())


def prototype():
    bridges=[b for b in BRIDGES if b.get('levels')==2]
    assert {b['id']for b in bridges}=={'T2','T5'}
    assert len(APPROACHES)==4
    t=bridges[0]
    assert (t['w'],t['d'],t['h'],t['deckRise'],t['clearHeight'])==(78,15,6.6,5.8,5)
    # Mirror plan Y to the actual print bed, preserving the right-hand arrows.
    a,b=[road_bridge(br).mirror((0,1,0)).translate((0,15,0)) for br in bridges]
    check_volume(a,b)
    full=block(0,0,0,78,15,.8)
    bottom=a ^ block(-1,-1,-1,80,17,6.8)
    top=(a ^ block(-1,-1,5.8,80,17,2)).translate((0,0,-5.8))
    check_volume(a,bottom+top.translate((0,0,5.8)))
    assert abs(bottom.volume()-top.volume()-4*4*1.5*5)<.0001
    for p in [bottom,top]:read_mesh(mesh(p))
    # Fill the recesses through two 0.2 mm layers. The lower half of the
    # 0.8 mm deck stays continuous so no coloured island begins in midair.
    # In the colour version, leave at least 0.535 mm of grey between the
    # arrowhead and centreline. Wider shafts also keep a 0.4 mm nozzle in play.
    yellow=block(0,7.25,.4,78,.5,.4)
    bands=[]
    arrow=m.CrossSection([(-2,-.27),(.48,-.27),(.48,-.59),(2,-.24),
                          (2,.24),(.48,.59),(.48,.27),(-2,.27)]).extrude(.4)
    for sign in (-1,1):
        bands.append(block(0,7.5+5.75*sign-.25,.4,78,.5,.4))
        bands.extend(block(1.5+4.8*j,7.5+sign*2.75-.25,.4,3,.5,.4)for j in range(16))
        east=arrow if sign<0 else arrow.rotate((0,0,180))
        for x in (19.5,58.5):
            for lane in (.5,1.5):
                bands.append(east.translate((x,7.5+sign*lane*2.75,.4)))
    white=join(bands)
    inset=yellow+white
    assert len(white.decompose())==42 and len(yellow.decompose())==1
    assert abs(yellow.volume()-78*.5*.4)<.00001
    whole={}
    for key,o in [('Lower',bottom),('Upper',top)]:
        gray=(full+o)-inset
        check_volume(gray+white+yellow,full+o)
        assert (gray ^ inset).volume()<.0001
        assert (yellow ^ white).volume()<.0001
        assert abs(gray.slice(.2).area()-78*15)<.0001
        read_mesh(mesh(gray))
        whole[key]=dict(gray=mesh(gray),white=mesh(white),yellow=mesh(yellow))
    return bottom,top,whole


def stl_set(folder,items):
    folder.mkdir(parents=True,exist_ok=True)
    for name,data in items.items():
        read_mesh(data)
        plates.stl(folder/(name+'.stl'),*data)


def color_stls(folder,data):
    """Each three-file set shares an origin. A colour can have many islands."""
    folder.mkdir(parents=True,exist_ok=True)
    for i,color in enumerate(SHADE):
        v,f=data[color]
        source=read_mesh((v,f),one=color!='white')
        dest=folder/f'{i+1:02d}_{color}.stl'
        obj=trimesh.Trimesh(v,f,process=False)
        dest.write_bytes(obj.export(file_type='stl'))
        read=trimesh.load_mesh(dest,file_type='stl',process=True)
        assert read.is_volume and read.is_winding_consistent and read.nondegenerate_faces().all()
        assert np.allclose(read.bounds,obj.bounds,atol=.00002,rtol=0)
        assert abs(read.volume-source.volume())<.001


def mono(path,entries,size):
    # (name, mesh, x, y), each mesh already in its intended orientation.
    shapes={k:vs for k,vs,_,_ in entries}
    spots={k:(x,y,*np.ptp(data[0],axis=0)[:2])for k,data,x,y in entries}
    plates.write_plate(path,spots,shapes,{k:'mm' for k in shapes},size)


def write_color_3mf(path,parts,placements):
    # Core 3MF assembly with three named material volumes for each build item.
    # No model-specific printer name, AMS slot order or process settings.
    doc=ET.Element('model',{'unit':'millimeter','xml:lang':'en-US','xmlns':CORE})
    ET.SubElement(doc,'metadata',name='Title').text='Silverville / '+path.stem
    resources=ET.SubElement(doc,'resources')
    build=ET.SubElement(doc,'build')
    palette=ET.SubElement(resources,'basematerials',id='1')
    for title,rgb in PALETTE: ET.SubElement(palette,'base',name=title,displaycolor=rgb+'FF')
    index=2
    for label,key,x,y in placements:
        children=[]
        for i,shade in enumerate(SHADE):
            code=label+'_'+shade
            obj=ET.SubElement(resources,'object',id=str(index),type='model',name=code,
                              partnumber=code,pid='1',pindex=str(i))
            geo=ET.SubElement(obj,'mesh')
            vertices=ET.SubElement(geo,'vertices')
            triangles=ET.SubElement(geo,'triangles')
            v,f=parts[key][shade]
            for point in v:
                ET.SubElement(vertices,'vertex',dict(zip(('x','y','z'),map(str,point))))
            for tri in f:
                ET.SubElement(triangles,'triangle',dict(zip(('v1','v2','v3'),map(str,tri))))
            children.append(index)
            index+=1
        obj=ET.SubElement(resources,'object',id=str(index),type='model',name=label,partnumber=label)
        composite=ET.SubElement(obj,'components')
        for i in children:ET.SubElement(composite,'component',objectid=str(i))
        ET.SubElement(build,'item',objectid=str(index),partnumber=label,transform=f'1 0 0 0 1 0 0 0 1 {x} {y} 0')
        index+=1
    plates.archive(path,{'[Content_Types].xml':'<?xml version="1.0" encoding="utf-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>',
        '_rels/.rels':'<?xml version="1.0" encoding="utf-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="r1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>',
        '3D/3dmodel.model':ET.tostring(doc,encoding='utf-8',xml_declaration=True)})
    wrapper=lib3mf.get_wrapper()
    model=wrapper.CreateModel()
    reader=model.QueryReader('3mf')
    reader.SetStrictModeActive(True)
    reader.ReadFromBuffer(path.read_bytes())
    assert model.GetUnit()==lib3mf.ModelUnit.MilliMeter and not reader.GetWarningCount()
    items=model.GetBuildItems()
    for label,key,x,y in placements:
        assert items.MoveNext()
        item=items.GetCurrent()
        assert item.GetPartNumber()==label
        assert np.allclose(np.array(item.GetObjectTransform().Fields)[3],(x,y,0))
        obj=model.GetComponentsObjectByID(item.GetObjectResourceID())
        assert obj.GetComponentCount()==3
        for i,shade in enumerate(SHADE):
            ch=obj.GetComponent(i)
            mat=model.GetMeshObjectByID(ch.GetObjectResourceID())
            assert mat.IsValid() and mat.IsManifoldAndOriented()
            assert mat.GetName()==label+'_'+shade
            v,f=parts[key][shade]
            assert np.allclose([a.Coordinates for a in mat.GetVertices()],v,atol=.00001,rtol=0)
            assert np.array_equal([a.Indices for a in mat.GetTriangleIndices()],f)
    assert not items.MoveNext()
    with ZipFile(path) as zipped:
        room=ET.fromstring(zipped.read('3D/3dmodel.model'))
        assert [r.get('pindex')for r in room.iter('{'+CORE+'}object')if r.get('pid')]==['0','1','2']*len(placements)


PLACEMENTS=[('T2_Lower','Lower',11,12),('T2_Upper','Upper',11,32),
            ('T5_Lower','Lower',11,52),('T5_Upper','Upper',11,72)]


def bridge_sheets(dest):
    """Run the normal quick-print assembly with fresh ramps and private outputs."""
    import plan, maps, rampsheet
    from build import bridge_quickprint
    from pypdf import PdfReader

    with TemporaryDirectory(dir=dest) as folder:
        original = plan.OUT, maps.PDF
        try:
            plan.OUT = Path(folder)
            maps.PDF = plan.OUT / 'pdf'
            rampsheet.generate()
            name = 'Silverville-Water.pdf'
            shutil.copyfile(ROOT / 'output/pdf' / name, maps.PDF / name)
            bridge_quickprint()
            pdf = maps.PDF / 'Silverville-Bridges.pdf'
            ramp = PdfReader(maps.PDF / 'Silverville-Ramps.pdf').pages[0]
            second = PdfReader(pdf).pages[1]
            assert second.get_contents().get_data() == ramp.get_contents().get_data()
            text = second.extract_text()
            assert all(code in text for code in rampsheet.CODES)
            shutil.copyfile(pdf, dest / pdf.name)
        finally:
            plan.OUT, maps.PDF = original


def build(dest):
    validate()
    dest.mkdir(exist_ok=False,parents=True)
    bottom,top,parts=prototype()
    split=dict(Lower=mesh(bottom),Upper=mesh(top))
    mono(dest/'01_Bridges_Flat.3mf',[(n,split[k],x,y) for n,k,x,y in PLACEMENTS],100)
    write_color_3mf(dest/'02_Bridges_Color.3mf',parts,PLACEMENTS)
    write_color_3mf(dest/'05_One_Bridge_Color.3mf',parts,PLACEMENTS[:2])
    # Sample one full-depth transverse slice, including every colour and arrow.
    coupon={'Sample':{k:mesh(read_mesh(data,one=k!='white') ^ block(-1,-1,-1,24,17,3))
                      for k,data in parts['Upper'].items()}}
    write_color_3mf(dest/'00_Color_Test_23mm.3mf',coupon,[('Test','Sample',12,12)])
    stl_set(dest/'Flat_STL',split)
    for name,colors in parts.items():color_stls(dest/'Color_STL'/name,colors)
    test={k:mesh(o ^ block(-1,-1,-1,24,17,8)) for k,o in [('Lower',bottom),('Upper',top)]}
    mono(dest/'00_Test_23mm.3mf',[(k+'Test',test[k],10,10+20*j)
                                      for j,k in enumerate(('Lower','Upper'))],100)
    # Include both proven whole-bridge templates for the optional supported print.
    with ZipFile(ROOT/'output/Silverville-Print.zip') as zipfile:
        for label in ('T2','T5'):
            f=dest/'Whole_STL'/('Deck_'+label+'.stl')
            f.parent.mkdir(exist_ok=True)
            f.write_bytes(zipfile.read('STL/'+f.name))
            old=trimesh.load_mesh(f,process=True)
            assert old.is_volume and np.allclose(old.extents,[78,15,6.6])
            check_volume(read_mesh((old.vertices,old.faces)),bottom+top.translate((0,0,5.8)),.002)

    ramp=print_ramp.geometry()
    halves=print_ramp.geometry(True)
    stl_set(dest/'Ramp_STL',dict(**ramp,**halves))
    mono(dest/'03_Ramps_125mm.3mf',[(code,ramp['Ramp125'],12,10+11*i)
                                     for i,code in enumerate(('T2W','T2E','T5W','T5E'))],150)
    mono(dest/'04_Ramps_Split.3mf',[(code+kind,halves['Ramp'+kind],10,7+11*(2*i+j))
                 for i,code in enumerate(('T2W','T2E','T5W','T5E'))for j,kind in enumerate(('Head','Foot'))],100)
    preview=[]
    for level,sets in parts.items():
        for code,(v,f) in sets.items():
            preview.append(dict(name=code+level,vertices=v.tolist(),faces=f.tolist()))
    v,f=print_ramp.assembled()
    preview.append(dict(name='ramp',vertices=v.tolist(),faces=f.tolist()))
    archkit.generate(dest)
    data = {'parts':preview, 'arches':archkit.preview()}
    (dest/'preview.json').write_text(json.dumps(data,separators=(',',':'),allow_nan=False),encoding='utf8')
    bridge_sheets(dest)
    print('Flat, colour, test and two approach trays verified. Total for two bridges, cubic cm',
          round(2*(top.volume()+bottom.volume())/1000,3))


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--out',type=Path,default=TARGET)
    args=cli.parse_args()
    out=args.out.resolve()
    assert out==TARGET or out.is_relative_to(ROOT/'tmp/scratch')
    build(out)
