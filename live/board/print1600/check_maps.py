"""Digital print preflight and a paper-only handoff. No 3D files in this archive."""
from paper import *
from proof import compare
from pypdf import PdfReader,PdfWriter
from xml.etree import ElementTree as ET
from zipfile import ZipFile
from collections import Counter
import re


def signature(page):
    data=page.get_contents().get_data().decode('latin1')
    labels=re.findall(r'\(([A-Z0-9_a-z-]+)\) Tj',data)
    return data,Counter(labels)


def dim(page,w,h):
    assert abs(float(page.mediabox.width)/mm-w)<.001
    assert abs(float(page.mediabox.height)/mm-h)<.001


def papercheck():
    ground=PdfReader(str(MAP/'Ground.pdf'))
    assert len(ground.pages)==1
    root=ground.pages[0]
    dim(root,760,570)
    raw,labels=signature(root)
    assert all(labels[k]==(2 if k=='B2'else 1) for k in MAIN)
    assert all(labels[k]==1 for k in ['P1-A','P1-B','P1-C','Q1',*[f'U{i:02}'for i in range(1,21)]])
    assert all(labels[f'{i:02}']==1 for i in range(1,16))
    assert not any(labels[k] for k in [*RAIL_IDS,'T2_U','T5_U','T2_L','T5_L','T2_North','T2_South'])
    assert raw.count('(50 mm  =  80 m)')==2
    sheets=PdfReader(str(MAP/'Banks_A2_x3.pdf'))
    direct=PdfReader(str(MAP/'Board_A2_x2.pdf'))
    assert len(sheets.pages)==3 and len(direct.pages)==2
    for doc in (sheets,direct):
        for page in doc.pages:
            dim(page,420,594);source=signature(page)[0]
            assert '(50 mm  =  80 m)' in source
    errors={};rulers=[]
    full=raster(MAP/'Ground.pdf')
    third=raster(MAP/'Banks_A2_x3.pdf',2)
    for n,label in enumerate(('upstream','downstream')):
        xoff=20-380*n
        for name,source,mask in [('bay','Banks_A2_x3.pdf',BANKS[n]),('direct','Board_A2_x2.pdf',PANEL[n])]:
            current=raster(MAP/source,n)
            errors[f'{label}-{name}']=compare(full,current,mask.buffer(-.65),(xoff,12),4)
            x0=(302,408)[n]+xoff
            rulers.append(measure(MAP/source,n,x0,578.3))
        water=(WATER-ISLAND).intersection(LINERS[n]).buffer(-1.1)
        errors[label+'-underlay']=compare(full,third,water,(8-356*n,(-151,46)[n]),4)
    x0,y0,_,_=ISLAND.bounds
    errors['island']=compare(full,third,ISLAND.buffer(-.88),(32-x0,465-y0),4)
    rulers.append(measure(MAP/'Banks_A2_x3.pdf',2,33,555))
    print('Registration errors',errors,'Rulers',rulers,flush=True)
    assert max(errors.values())<3.8 and max(abs(v-50)for v in rulers)<.12
    return dict(paperPages=3,pageMm=[420,594],boardMm=[760,570],mainPositions=273,markedSupports=47,
                printedRailSpans=0,splitRegistrationMeanChannelError=errors,rasterRulerMm=rulers,
                waterLinersMm=[356,170],islandSizeMm=[round(ISLAND.bounds[i+2]-ISLAND.bounds[i],3)for i in (0,1)])


def measure(file,n,x,y):
    with pdfium.PdfDocument(file)as doc:
        g=doc[n]
        w,h=g.get_width()/mm,g.get_height()/mm
        # Tick ends, measured above the heavy dark segments.
        crop=[q*mm for q in (x-2,h-y-2.9,w-x-52,y-1)]
        im=g.render(scale=20/mm,crop=crop).to_pil().convert('RGB')
        band=np.array(im)[12:18]
    centers=[]
    for t in (40,1040):
        m=255-band[:,t-8:t+9].mean(2)
        center=t+np.average(np.arange(-8,9),weights=m.sum(0))
        assert m.max()>128
        centers.append(center)
    return round(float((centers[1]-centers[0])/20),3)


def cutouts():
    sub=MAP/'Cutlines';sub.mkdir(exist_ok=True)
    outlines=[('01-Upstream',BANKS[0]),('02-Downstream',BANKS[1]),('03-Water-A',LINERS[0]),
              ('04-Water-B',LINERS[1]),('05-Island',ISLAND)]
    for name,poly in outlines:
        x,y,r,b=poly.bounds
        xy=' '.join(f'{u-x:.6f},{v-y:.6f}'for u,v in poly.exterior.coords)
        data=f'<svg xmlns="http://www.w3.org/2000/svg" width="{r-x:.6f}mm" height="{b-y:.6f}mm" viewBox="0 0 {r-x:.6f} {b-y:.6f}"><polygon points="{xy}" stroke="#147060" fill="none" stroke-width="0.12"/></svg>'
        rebuilt=sh.Polygon([(float(s.split(',')[0])+x,float(s.split(',')[1])+y) for s in ET.fromstring(data)[0].get('points').split()])
        assert poly.symmetric_difference(rebuilt).area<.001,name
        (sub/(name+'.svg')).write_text(data,encoding='utf8')
    pages=PdfReader(str(MAP/'Banks_A2_x3.pdf')).pages
    separate=MAP/'Separate';separate.mkdir(exist_ok=True)
    for n,name in enumerate(('01-Upstream_A2','02-Downstream_A2','03-Water-Island_A2')):
        w=PdfWriter();w.add_page(pages[n])
        dst=separate/(name+'.pdf')
        with dst.open('wb')as f:w.write(f)
        result=PdfReader(str(dst))
        assert len(result.pages)==1
        assert signature(result.pages[0])==signature(pages[n])


def paperkit():
    note="""Silverville   /   长边版 1∶1600 R3   /   彩色纸张店

只印本包内一个 PDF 的全部三页，各一份。每页 A2 竖版，420 × 594 毫米，彩色单面。
按 100% 实际大小。关掉适合页面、自动放大、缩到可打印区域、无边距扩印与双面。
请使用平整的哑光纸，建议 140–180 g/m²。保留整张，买家自己裁纸。
第 1 页上游左板，第 2 页下游右板，第 3 页两张水面底纸和河心岛。请勿将三张缩到一张。
核对每页 50 mm 校准尺。前两页外轮廓 380 × 570 mm，第三页蓝框均为 356 × 170 mm。
排版标记“1∶1600”是城市比例，不能再按这个数字缩放。请在交付前实量长边、短边与水面框。
"""
    contents={'00-Paper.txt':note.replace('\n','\r\n').encode('utf-8-sig'),'Banks_A2_x3_1600_R3.pdf':(MAP/'Banks_A2_x3.pdf').read_bytes()}
    f=OUT/'Silverville-Paper-1600.zip'
    f.write_bytes(archive(contents))
    with ZipFile(f)as z:
        assert len(z.namelist())==2 and z.testzip()is None and all(z.read(k)==v for k,v in contents.items())
    return hashlib.sha256(f.read_bytes()).hexdigest()


if __name__=='__main__':
    q=papercheck()
    cutouts()
    q['packageSHA256']=paperkit()
    write(TMP/'maps.json',q)
    print('Verified three riverbank sheets, separate PDF pages, cut vectors and alternate two-panel sheets.')
