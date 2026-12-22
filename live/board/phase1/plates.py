"""STL masters and ungrouped 3MF plates. All meshes are in millimetres."""
import struct
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import lib3mf
import manifold3d as m
import numpy as np
import trimesh

from solids import PRINT as PARTS, STYLES as GROUPS, ROAD_DECKS, geometry
from plan import side, savecsv as write_csv


def shape(b):return b['model']


def archive(path, files):
    with ZipFile(path, "w") as zf:
        for name, content in sorted(files.items()):
            zf.writestr(ZipInfo(name, (2026,12,14,0,0,0)),content,
                        compress_type=ZIP_DEFLATED,compresslevel=9)


def stl(path, xyz, triangles):
    with path.open("wb") as f:
        f.write(("Silverville | mm | " + path.stem).encode("ascii").ljust(80,b" "))
        f.write(struct.pack("<I",len(triangles)))
        pts=xyz[triangles]
        n=np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0])
        norm=np.linalg.norm(n,axis=1)
        assert norm.min()>1e-7, (path,norm.min())
        for face, normal in zip(pts, n/norm[:,None]):
            f.write(struct.pack("<12fH", *normal,*face.ravel(),0))
    # Reopen the actual binary. Welding is essential because STL has no index buffer.
    result=trimesh.load_mesh(path, file_type="stl",process=True)
    # Four connecting pads create three independent through holes (Euler 2−2g).
    genus = 3 if path.stem in ROAD_DECKS else 0
    assert result.is_volume and result.euler_number==2-2*genus and result.is_winding_consistent, path
    assert result.unique_faces().all(),path
    solid=m.Manifold(m.Mesh64(np.ascontiguousarray(result.vertices),
                              np.ascontiguousarray(result.faces,dtype=np.uint64)))
    assert solid.status()==m.Error.NoError and len(solid.decompose())==1, path
    if genus:
        # Measure the welded STL, including the gap and all four support footprints.
        scale=result.extents[0]/ROAD_DECKS[path.stem]['w']
        bridge=solid.scale(1/scale)
        levels=np.unique(np.round(result.vertices[:,2]/scale,4))
        assert np.array_equal(levels,[0,.6,.8,5.8,6.4,6.6]),path
        for z in (.4,6.2):
            assert abs(bridge.slice(z).area()-78*15)<.001,path
        for z in (.7,6.5):
            # Two plain walks and two carriageways, each with 16 dashes and 4 arrows.
            bands=sorted(bridge.slice(z).decompose(),key=lambda p:p.bounds()[1])
            assert [p.num_contour() for p in bands]==[1,21,21,1],path
        pads=sorted(part.bounds() for part in bridge.slice(3.3).decompose())
        assert np.allclose(pads,[(x,y,x+4,y+1.5) for x in (.5,73.5) for y in (0,13.5)],
                           rtol=0,atol=1e-4),path
    assert len(result.faces)==len(triangles) and result.nondegenerate_faces().all(),path
    assert np.allclose(result.triangles,pts,atol=1e-5,rtol=0),path
    assert np.allclose(result.bounds, [xyz.min(0),xyz.max(0)],atol=1e-5)
    assert np.allclose(result.bounds[0],0) and result.area>0
    return result.volume


def design_batches():
    groups={}
    for k,v in sorted(PARTS.items()):
        code='01_West' if k.startswith('D') and side(v)=='左' else '02_East' if k.startswith('D') else '03_Rows' if k[0] in 'LA' else '04_City' if k[0] in 'MOH' else '05_Services' if k[0] in 'CSB' else '06_Energy' if k[0] in 'EGP' and v['key']!='E2' else '07_Bridges' if v['key']=='bridge' else '08_Station' if k=='T1' else '09_'+k
        groups.setdefault(code,[]).append(k)
    assert sorted(x for items in groups.values() for x in items)==sorted(PARTS)
    return groups


def layouts(sizes, bed):
    """Pack unrotated rectangles with 5 mm margins and 4 mm part spacing."""
    x=y=5.
    row=0.
    sites={}
    for i in sorted(sizes,key=lambda q:(-sizes[q][1],-sizes[q][0],q)):
        w,d = sizes[i]
        if min(w,d)<=0 or max(w,d)>bed-10:
            raise ValueError(f"{i} ({w} × {d} mm) does not fit the {bed} mm bed")
        if x+w+5>bed:
            y=round(y+row+4,4)
            x,row=5,0
        if y+d+5>bed:
            yield sites
            x=y=5.
            row=0.
            sites={}
        sites[i]=(x,y,w,d)
        x=round(x+w+4,4)
        row=max(row,d)
    if sites:
        yield sites


def place(ids,s):
    sizes={i:(PARTS[i]['w']*s,PARTS[i]['d']*s) for i in ids}
    sites, = layouts(sizes,200)
    return sites


def write_plate(path,spots,meshes,labels,bed):
    # Use the actual 3MF translations, including rounding, for clearance checks.
    for i,(x,y,w,d) in spots.items():
        assert min(x,y)>=5 and max(x+w,y+d)<=bed-5,(i,x,y,w,d)
        xyz=meshes[i][0]
        assert np.allclose(xyz.min(0),0) and np.allclose(xyz.max(0)[:2],[w,d]),i
        for j,(a,b,u,v) in spots.items():
            if i!=j:
                assert max(a-x-w,b-y-d,x-a-u,y-b-v)>3.99
    model=ET.Element("model",{"unit":"millimeter","xml:lang":"en-US",
                              "xmlns":"http://schemas.microsoft.com/3dmanufacturing/core/2015/02"})
    ET.SubElement(model,"metadata",name="Title").text="Silverville / "+path.stem
    if any(labels[i] in ROAD_DECKS for i in spots):
        ET.SubElement(model,"metadata",name="Description").text=(
            "T2 / T5: support the upper deck across the 69 mm gap or rotate onto "
            "the long edge and check adhesion and the 5 mm spans in the slicer.")
    resources=ET.SubElement(model,"resources")
    build=ET.SubElement(model,"build")
    for num,(i,(x,y,w,d)) in enumerate(spots.items(),1):
        xyz,tris=meshes[i]
        obj=ET.SubElement(resources,"object",id=str(num),type="model",name=i+"_"+labels[i],partnumber=i)
        mesh=ET.SubElement(obj,"mesh")
        vertices=ET.SubElement(mesh,"vertices")
        triangles=ET.SubElement(mesh,"triangles")
        for pt in xyz:
            ET.SubElement(vertices,"vertex",dict(zip(("x","y","z"),map(str,pt))))
        for face in tris:
            ET.SubElement(triangles,"triangle",dict(zip(("v1","v2","v3"),map(str,face))))
        ET.SubElement(build,"item",objectid=str(num),partnumber=i,
                      transform=f"1 0 0 0 1 0 0 0 1 {x:.4f} {y:.4f} 0")
    archive(path, {
        "[Content_Types].xml":'<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>',
        "_rels/.rels":'<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="r1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>',
        "3D/3dmodel.model":ET.tostring(model,encoding="utf-8",xml_declaration=True)})
    # Check with the official independent parser, including the build item transforms.
    wrapper=lib3mf.get_wrapper()
    native=wrapper.CreateModel()
    rd=native.QueryReader("3mf")
    rd.SetStrictModeActive(True)
    rd.ReadFromBuffer(path.read_bytes())
    assert rd.GetWarningCount()==0 and native.GetUnit()==lib3mf.ModelUnit.MilliMeter
    items=native.GetBuildItems()
    seen=[]
    while items.MoveNext():
        it=items.GetCurrent()
        code=it.GetPartNumber()
        geom=native.GetMeshObjectByID(it.GetObjectResourceID())
        assert geom.IsValid() and geom.IsManifoldAndOriented(), code
        assert geom.GetName()==code+"_"+labels[code] and geom.GetPartNumber()==code
        xyz,tris=meshes[code]
        assert np.allclose([v.Coordinates for v in geom.GetVertices()],xyz,atol=1e-5,rtol=0),code
        assert np.array_equal([t.Indices for t in geom.GetTriangleIndices()],tris),code
        x,y,*_=spots[code]
        assert np.allclose(np.array(it.GetObjectTransform().Fields),np.vstack((np.eye(3),[x,y,0])),
                           atol=1e-5,rtol=0),code
        seen.append(code)
    assert sorted(seen)==sorted(spots)


def plate(path,ids,s):
    spots=place(ids,s)
    write_plate(path,spots,{i:geometry(i,s) for i in ids},{i:shape(PARTS[i]) for i in ids},200)
    return spots


def generate(folder,s):
    stls=folder/"STL"
    plates=folder/"3MF"
    stls.mkdir(parents=True,exist_ok=True)
    plates.mkdir(parents=True,exist_ok=True)
    volume=0
    for name,ids in sorted(GROUPS.items()):
        volume+=stl(stls/(name+".stl"), *geometry(ids[0],s))*len(ids)
    groups={"00_Test_Only":["D001","D002","L08","L18","A01","E1","E3"],**design_batches()}
    rows=[]
    for name,ids in groups.items():
        placed=plate(plates/(name+".3mf"),ids,s)
        for i,coords in placed.items():
            use="试印重复件" if name.startswith("00") else "正式件"
            if shape(PARTS[i]) in ROAD_DECKS:
                use+="（整桥，上层下方需支撑，或绕长轴侧放 90° 后检查附着与 5 mm 跨空）"
            rows.append([name+".3mf",i,shape(PARTS[i]),*[round(c,3) for c in coords],use])
    write_csv(folder/"排盘位置.csv",["3MF","件号","款式","左下Xmm","左下Ymm","宽mm","深mm","用途"],rows)
    return volume/1000
