"""Reopen the shipped ZIP, not build scratch files. Run after build.py."""
import csv
import io
import struct
import xml.etree.ElementTree as ET
from collections import Counter
from zipfile import ZipFile

import numpy as np
import manifold3d as mf
import pypdfium2 as pdfium
import trimesh
from pypdf import PdfReader
from reportlab.lib.units import mm

from parts import OUT, PARTS, BLOCK, ROWS, GROUPS, SIZES, checks, shape
from river import check_river
from templates import faces
from terrain import INLAYS,stencils
from supply import items


def rows(data):
    return list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"))))


def document(data, sizes):
    d=PdfReader(io.BytesIO(data))
    pages=d.pages
    assert len(pages)==len(sizes),(len(pages),len(sizes))
    texts=[]
    for page,expected in zip(pages,sizes):
        rect=page.mediabox
        assert np.allclose([float(rect.width)/mm,float(rect.height)/mm],expected,atol=.001)
        t=page.extract_text()
        assert "�" not in t
        texts.append(t)
    return texts


def render(data,n):
    # Ten pixels/mm makes every trim and tile edge fall on an integer pixel.
    pdf=pdfium.PdfDocument(data)
    page=pdf[n]
    # PDFium rounds dimensions up. A2 returns 5940.00177 px after PDF point
    # conversion, so use the midpoint of the ceil interval for the exact grid.
    width,height=page.get_size()
    scale_px=max((round(d*10/mm)-.5)/d for d in (width,height))
    bmp=page.render(scale=scale_px)
    assert (bmp.width,bmp.height)==tuple(round(d*10/mm) for d in (width,height))
    result=bmp.to_numpy()[:,:,:3].copy()
    bmp.close()
    page.close()
    pdf.close()
    return result


def black_ruler(bitmap,x,y,vertical=False):
    a,b=round(x*10),round(y*10)
    band=bitmap[b-500:b,a:a+15] if vertical else bitmap[b:b+15,a:a+500]
    if vertical:
        band=np.rot90(band,k=-1)
    assert band.shape[:2]==(15,500)
    levels=[band[4:11,i*100+12:(i+1)*100-12].mean() for i in range(5)]
    assert max(levels[::2])<120 and min(levels[1::2])>230,levels


def verify_panels(large,tiles,s):
    small=s<1
    cols,grid=(1,2) if small else (2,3)
    w,h=round(4200*s),round(5940*s)
    cw,ch=w//cols,h//grid
    x=(2970-cw)//2
    y=(2100-ch)//2
    for side in range(2):
        bitmap=render(large,side)
        art=np.full((h,w,3),255,np.uint8)
        if small:
            art[:]=bitmap[318:318+h,225:225+w]
            black_ruler(bitmap,22.5,403)
        elif side==0:
            art[:,60:]=bitmap[:h,:w-60]
            black_ruler(bitmap,11,586.9)
        else:
            art[:,:w-60]=bitmap[:h,60:w]
            black_ruler(bitmap,17,586.9)
        mosaic=np.empty_like(art)
        for j in range(grid):
            for k in range(cols):
                part=render(tiles,(side*grid+j)*cols+k)
                black_ruler(part,(x+cw)/10+12,193,True)
                mosaic[ch*j:ch*(j+1),cw*k:cw*(k+1)]=part[y:y+ch,x:x+cw]
        # Exclude the different furniture in the margins and the physical trim marks.
        step=round(120*s)+2
        crop=np.s_[step:-step,4:-4:2]
        diff=np.abs(art[crop].astype(np.int16)-mosaic[crop])
        assert diff.mean()<.6,(s,side,diff.mean())
        assert (diff>40).mean()<.004,(s,side,(diff>40).mean())
        print("tile vs panel",s,side,"mean channel error",round(float(diff.mean()),4))
        # Verify the actual painted ink at each nominal slot, including narrow homes.
        for b in BLOCK.values():
            if (b["x"]>=420)!=bool(side):
                continue
            cx=round(b["x"]*10*s)-side*w
            cy=round(b["y"]*10*s)
            radius=round(min(b["d"],b["w"])*s*3.8)
            assert art[cy-radius:cy+radius,cx-radius:cx+radius].mean()<232,b["id"]


def verify_models(bundle,root,s):
    reader=lambda name:bundle.read(root+"/3D/"+name)
    stls=[n for n in bundle.namelist() if n.startswith(root+"/") and n.endswith(".stl")]
    assert len(stls)==32
    samples=0
    for n,ids in GROUPS.items():
        b=PARTS[ids[0]]
        stl=reader("STL/"+n+".stl")
        assert len(stl)==84+struct.unpack("<I",stl[80:84])[0]*50
        mesh=trimesh.load_mesh(io.BytesIO(stl),file_type="stl",process=True)
        assert mesh.is_volume and mesh.is_watertight and mesh.euler_number==2
        assert np.allclose(mesh.extents,[b[k]*s for k in "wdh"],atol=1e-4)
        assert abs(mesh.bounds[0,2])<1e-6
        # Test the actual reloaded part. A sampled island with no area in common
        # with the preceding layer would start in the air. Not a slicer profile.
        obj=mf.Manifold(mf.Mesh(np.array(mesh.vertices,np.float32),np.array(mesh.faces,np.uint32)))
        previous=obj.slice(.05)
        assert previous.area()>0
        for z in np.arange(.17,mesh.bounds[1,2],.12):
            current=obj.slice(z)
            assert current.area()>0 and all((a ^ previous).area()>1.e-6 for a in current.decompose()),(n,z)
            previous=current
            samples+=1
    print(root,"sampled layers",samples)
    plates=[n for n in bundle.namelist() if n.startswith(root+"/") and n.endswith(".3mf")]
    assert len(plates)==6
    all_ids=[]
    slots=rows(reader("排盘位置.csv"))
    for plate in plates:
        with ZipFile(io.BytesIO(bundle.read(plate))) as file:
            xml=ET.fromstring(file.read("3D/3dmodel.model"))
        assert xml.attrib["unit"]=="millimeter"
        objs={v.get("id"):v for v in xml.findall(".//{*}object")}
        seen=[]
        for item in xml.findall(".//{*}item"):
            obj=objs[item.get("objectid")]
            name=item.get("partnumber")
            assert obj.get("name")==name+"_"+shape(PARTS[name])
            seen.append(name)
            xyz=np.array([[float(p.get(k)) for k in "xyz"] for p in obj.findall(".//{*}vertex")])
            assert np.allclose(xyz.max(axis=0),[s*PARTS[name][k] for k in "wdh"])
            assert np.allclose(xyz.min(axis=0),0)
        assert sorted(seen)==sorted(t["件号"] for t in slots if plate.endswith(t["3MF"]))
        if "/00_" not in plate:
            all_ids+=seen
        else:
            assert len(seen)==7
    assert sorted(all_ids)==sorted(PARTS)
    manifest=rows(reader("款式与份数.csv"))
    assert sum(int(t["总份数"]) for t in manifest)==272


def verify_size(bundle,root,s):
    def read(prefix):
        paths=[n for n in bundle.namelist() if n.startswith(root+"/"+prefix)]
        assert len(paths)==1
        return bundle.read(paths[0])
    S=s<1
    main=read("01a")
    tiled=read("01b")
    mp=document(main,[(297,420) if S else (420,594)]*2)
    tp=document(tiled,[(297,210)]*(4 if S else 12))
    for i,b in (BLOCK | ROWS).items():
        assert i in mp[int(b["x"]>=420)],i
        assert any(i in t for t in tp),i
    assert all("50 mm" in t for t in mp+tp)
    assert all(f"P{n}" in "".join(mp) for n in range(1,8))
    verify_panels(main,tiled,s)
    pieces=rows(read("02_"))
    ids=rows(read("03_"))
    assert len(pieces)==272 and len(ids)==348
    assert {a["原编号"] for a in ids}==BLOCK.keys()
    assert {a["件号"] for a in pieces}==PARTS.keys()
    assert sum(int(v["户数"]) for v in pieces)==sum(int(v["户数"]) for v in ids)==600
    assert sum(int(v["模型板片数"]) for v in pieces)==100
    assert Counter(t["加工人"] for t in pieces)=={"甲":133,"乙":139}
    for r in pieces:
        b=PARTS[r["件号"]]
        assert r["可选STL文件"]==shape(b)+".stl"
        assert np.allclose([float(r["图幅中心X坐标mm"]),float(r["图幅中心Y坐标mm"])],
                           [b["x"]*s,b["y"]*s],atol=.00051)
        assert r["原始编号"].split()==b.get("members",[r["件号"]])
    assert next(t["建筑"] for t in pieces if t["件号"]=="E3")=="核能"
    ct=read("04_")
    paper=document(ct,[(210,297)]*7)
    assert all(i in paper[2] for i in BLOCK if i.startswith("R"))
    assert all(a.id in paper[5] for a in INLAYS)
    assert len(faces(s))==100
    for kind in ("水","草"):
        assert len(stencils(kind,s))==sum(a.kind==kind for a in INLAYS)
    for i in [0,1,2,3,4,6]:
        black_ruler(render(ct,i),12,287)
    rivers=read("05_")
    rp=document(rivers,[(210,297)]+[(297,210)]*(1 if S else 2))
    for i in ("T2","T3","T5","T6"):
        assert i in rp[0]
    for i in range(1,len(rp)):
        black_ruler(render(rivers,i),10.3,170,True)
    verify_models(bundle,root,s)


def verify():
    checks()
    check_river()
    with ZipFile(OUT/"Silverville-Workshop.zip") as kit,ZipFile(OUT/"Silverville-Print.zip") as subset:
        assert kit.testzip() is None and subset.testzip() is None
        assert len(kit.namelist())==len(set(kit.namelist()))
        for member in subset.namelist():
            if not member.startswith("00_"):
                assert subset.read(member)==kit.read(member)
        for name in kit.namelist():
            assert not name.startswith("/") and ".." not in name
            assert not name.endswith((".blend",".pptx",".exe",".bat",".lnk"))
        book=kit.read("制作指南.pdf")
        assert book==(OUT/"pdf/Silverville-Workshop.pdf").read_bytes()
        texts=document(book,[(210,297)]*10)
        assert all(q in texts[5] for q in ("风能","太阳能","核能","天然气","变电站","300","200"))
        assert "PET" in texts[9] and "0.5" in texts[9]
        assert len(rows(kit.read("采购清单.csv")))==len(items())
        assert kit.read("采购与核价.xlsx")==(OUT/"Silverville-Supplies.xlsx").read_bytes()
        with ZipFile(io.BytesIO(kit.read("采购与核价.xlsx"))) as xls:
            sheet=ET.fromstring(xls.read("xl/worksheets/sheet1.xml"))
            assert len(sheet.findall(".//{*}dataValidation"))>=7
            assert not any(v.get("t")=="e" for v in sheet.findall(".//{*}c"))
            assert "立体岸" in xls.read("xl/worksheets/sheet1.xml").decode("utf-8")
        for k,s in SIZES.items():
            verify_size(kit,"S_小板" if k=="S" else "A2_大板",s)
        print("Verified",len(kit.namelist()),"kit entries on both scales")


if __name__=="__main__":
    verify()
