"""STL masters and ungrouped 3MF plates. All meshes are in millimetres."""
import math
import struct
from collections import Counter
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import lib3mf
import numpy as np
import trimesh

from miniatures import geometry
from parts import PARTS, GROUPS, side, shape, write_csv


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
    assert result.is_volume and result.euler_number==2 and result.is_winding_consistent, path
    assert np.allclose(result.bounds, [xyz.min(0),xyz.max(0)],atol=1e-5)
    assert np.allclose(result.bounds[0],0) and result.area>0
    return result.volume


def design_batches():
    groups={
        "01_West_D": [k for k,v in PARTS.items() if k.startswith("D") and side(v)=="左"],
        "02_East_D": [k for k,v in PARTS.items() if k.startswith("D") and side(v)=="右"],
        "03_Rows_Apts": [k for k in PARTS if k[0] in "LA"],
        "04_Towers_Shops": [k for k in PARTS if k[0] in "MHO"],
        "05_Sites_Power": [k for k in PARTS if k[0] in "CBESTG"],
    }
    assert sorted(x for items in groups.values() for x in items)==sorted(PARTS)
    return groups


def place(ids,s):
    # Fixed order so the locator CSV matches the slicer. Keep 4 mm between parts.
    x=y=5.
    row=0.
    width=min(140, max(80,math.ceil(sum((PARTS[k]["w"]*s+4)*(PARTS[k]["d"]*s+4) for k in ids)**.5*1.25)))
    sites={}
    for i in sorted(ids,key=lambda q:(-PARTS[q]["d"],-PARTS[q]["w"],q)):
        b=PARTS[i]
        w,d = b["w"]*s,b["d"]*s
        if x+w+5>width:
            y+=row+4
            x,row=5,0
        sites[i]=(x,y,w,d)
        x+=w+4
        row=max(row,d)
    for i,(x,y,w,d) in sites.items():
        assert min(x,y)>=5 and max(x+w,y+d)<=155,(i,x,y,w,d)
        for j,(a,b,u,v) in sites.items():
            if i!=j:
                assert max(a-x-w,b-y-d,x-a-u,y-b-v)>3.99
    return sites


def plate(path,ids,s):
    model=ET.Element("model",{"unit":"millimeter","xml:lang":"en-US",
                              "xmlns":"http://schemas.microsoft.com/3dmanufacturing/core/2015/02"})
    ET.SubElement(model,"metadata",name="Title").text="Silverville / "+path.stem
    resources=ET.SubElement(model,"resources")
    build=ET.SubElement(model,"build")
    spots=place(ids,s)
    for num,(i,(x,y,w,d)) in enumerate(spots.items(),1):
        xyz,tris=geometry(i,s)
        obj=ET.SubElement(resources,"object",id=str(num),type="model",name=i+"_"+shape(PARTS[i]),partnumber=i)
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
        assert geom.GetName().split("_")[0]==code
        x,y,*_=spots[code]
        assert np.allclose(list(it.GetObjectTransform().Fields[3]),[x,y,0])
        seen.append(code)
    assert sorted(seen)==sorted(ids)
    return spots


def generate(folder,s):
    stls=folder/"STL"
    plates=folder/"3MF"
    stls.mkdir(parents=True,exist_ok=True)
    plates.mkdir(parents=True,exist_ok=True)
    volume=0
    for name,ids in GROUPS.items():
        volume+=stl(stls/(name+".stl"), *geometry(ids[0],s))*len(ids)
    groups={"00_Test_Only":["D001","D002","L08","L18","A01","E1","E3"],**design_batches()}
    rows=[]
    for name,ids in groups.items():
        placed=plate(plates/(name+".3mf"),ids,s)
        for i,coords in placed.items():
            rows.append([name+".3mf",i,shape(PARTS[i]),*[round(c,3) for c in coords],
                         "试印重复件" if name.startswith("00") else "正式件"])
    write_csv(folder/"排盘位置.csv",["3MF","件号","款式","左下Xmm","左下Ymm","宽mm","深mm","用途"],rows)
    return volume/1000


if __name__=="__main__":
    from parts import TEMP
    print(generate(TEMP/"qa-model",.6))
