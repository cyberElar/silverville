"""Paper sorting key. Draw model silhouettes from the same 3MF geometry as the order."""
from functools import lru_cache
from math import isclose
import base64
import json
import numpy as np
import shapely as sh
from pypdf import PdfReader
from reportlab.lib.units import mm

from layout import OUT,STAGE
from boardmap import Draw,INK,TEAL,GOLD,CREAM
from ship import plates,KEYS
from buildings import PALETTE


STOCK=plates()
DATA=json.loads((STAGE/'view.json').read_text(encoding='utf8'))
COLUMN={r['id']:r for r in DATA['rows']}
NOTE={
 1:('200 件独栋分给西岸 137 件、东岸 63 件。陶瓦红屋顶朝上，门廊朝底图橙边。','12 件备用分三种屋型。备件标签的加号只出现在本图上，模型上没有印字。'),
 2:('25 段联排共对应 100 户。请按 L 编号收纳，勿把每段沿屋面凹槽掰开。','底图橙点为该段起始端。每段包含的 R 门牌号见 Addresses.csv，或在装配网页中搜索门牌号。'),
 3:('浅灰色墩分两袋。高架城铁 30 + 4 件，高 7.2 mm，宽顶小脚。公路桥层间墩 8 + 4 件，高 3 mm。','同种墩完全通用。T6W 是 16 号，T6E 是 17 号。其余按 T6P 后两位对应。高楼从底座拿取。'),
 4:('两条拱肋均平放打印，每种多一件。高拱装在北侧，低拱装在南侧，均竖起 90°。','E1 是三台连在同一底座上的风机，握住底部，勿用手捏叶尖。C4 屋顶有红色十字。'),
 5:('T3W、T3E 是上岛步行桥。较短的一段接西岸，较长的一段接东岸。','S2 屋面为深蓝色光伏，H 开头是酒店，M 开头是沿街商铺。'),
 6:('站房底部朝下，长边保持东西向。站顶两端均为向上敞开的平托。','西端从 T6C 接入，东端接 T6D。请先在墩顶试放，勿将梁段强压进站。'),
 7:('较宽的一对是 T2 北桥，较窄的一对是 T5 南桥。两层均有道路标线。','白色小矩形用来定位层间墩和拱肋。T2 下层的矩形较大，T5 上层没有墩位标记。'),
 8:('四段曲线不同，装配前保留件号。高端接桥面，低端接地面横街。','清除高端桥洞内的临时支撑，保留两侧承重墙。T2W 与 T5E 需要跨缝，最后安装。'),
 9:('T6 连接 16 与 17 号墩。九段梁的另八件按 A、B、C、D 和 F、G、H、J 分组。','深蓝条是隔音屏。E2 为九组光伏，C3 是医院东侧的独立小楼。请勿把长梁弯成直线。'),
 10:('20 个公交站亭，另有 4 个备用。U09 为 0.84 mm 宽的窄款，另外两件同款标为 +U09。','站亭深蓝顶向上，座椅开口对准青色小框的橙边。C1 市政厅装在原址广场北面。'),
 11:('P1-A 是音乐亭，台口朝东。P1-B 陶瓦红顶在南侧，P1-C 暖白顶在北侧，两者柜台都朝西。','Q1 木码头的西侧窄端对准岸上棕色框，较宽的平台伸向水面。两座售卖亭各有 1 个备用。')
}


@lru_cache(None)
def silhouette(key):
    # Top-facing triangles are grouped by colour and cleaned in plane, so
    # the twin arches retain their real openings. The base is drawn first.
    layers=[]
    for part in DATA['meshes'][key]:
        v=np.frombuffer(base64.b64decode(part['xyz']),dtype='<f4').reshape(-1,3)
        i=np.frombuffer(base64.b64decode(part['tri']),dtype='<u2').reshape(-1,3)
        faces=v[i].astype('f8')
        normals=np.cross(faces[:,1]-faces[:,0],faces[:,2]-faces[:,0])[:,2]
        mask=normals>1e-9
        shape=sh.union_all(sh.polygons(faces[mask,:,:2]),grid_size=.0001).simplify(.015)
        layers.append((part['shade'],shape))
    return layers


def draw_part(p,key,x,y,scale):
    for shade,shape in silhouette(key):
        color=PALETTE[shade][1]
        path=p.c.beginPath()
        for area in sh.get_parts(shape):
            if area.geom_type!='Polygon':continue
            for ring in (area.exterior,*area.interiors):
                u,v=ring.coords[0]
                path.moveTo(x+scale*u,y-scale*v)
                for u,v in ring.coords[1:]:path.lineTo(x+scale*u,y-scale*v)
                path.close()
        p.shape(color,'#617171'if shade in ('Ivory','Sand','Stone')else '#395057',.128)
        p.c.drawPath(path,stroke=1,fill=1,fillMode=0)


def sheet(p,job):
    n=job['number']
    p.begin()
    p.rect(0,0,297,210,'#FBFAF6')
    p.rect(0,0,297,2.6,TEAL)
    p.label(12,12,'SILVERVILLE   /   SORTING KEY     +     1 : 2 000',3.3,TEAL,'No','left')
    p.label(12,23,f"{n:02}    {KEYS[n]}",7.2,INK,'Bold','left')
    text=f"{job['objects']-job['spares']} 件正式件   +   {job['spares']} 件备用"
    p.label(285,13,text,4.34,INK,'Bold','right')
    p.label(285,22,'热床上方俯视   /   加号为备用   /   仅供分拣，图形已放大',3.12,TEAL,'HZ','right')
    p.rect(11,32,275,126,'#EDF1EB','#C3D3C8',.18,2.3)
    items=job['entries']
    maxx=max(r['x']+r['dims'][0]for r in items)
    maxy=max(r['y']+r['dims'][1]for r in items)
    minx=min(r['x']for r in items)
    miny=min(r['y']for r in items)
    s=min(263/(maxx-minx),111/(maxy-miny))
    tx=148.5-s*(minx+maxx)*.5
    ty=92+s*(miny+maxy)*.5
    seen=[]
    for r in items:
        x,y=tx+r['x']*s,ty-r['y']*s
        key=r['spareOf']or r['id']
        w,d,_=r['dims']
        draw_part(p,key,x,y,s)
        label='+'+key if r['spareOf'] else key
        idx=GOLD if r['spareOf']else INK
        fs=min(3.25,2*s)
        p.label(x+s*w/2,y+min(2.73,1.85*s),label,fs,idx,'No',limit=s*(w+2.5))
        seen.append(r['id'])
    assert len(set(seen))==job['objects']
    p.label(13,165,'前缘   /   FRONT',2.9,TEAL,'Bold','left')
    left=81
    for code in job['colors']:
        name,color=PALETTE[code]
        p.rect(left,162.7,5.5,4.2,color,'#8A9F9C',.12,.75)
        p.label(left+7.7,164.7,name,3.1,INK,'HZ','left')
        left+=28
    p.label(284,165,'按原工程摆放，商家重排后以实拍为准',2.97,TEAL,'HZ','right')
    for j,text in enumerate(NOTE[n]):
        p.label(12,177+j*7.2,text,3.55,INK,'Bold' if j==0 else 'HZ','left',272)
    p.line([(12,193),(285,193)],'#B3C9C0',.2)
    p.label(12,199,'SILVERVILLE    /    PRINT STUDIO     •     '+job['name'],2.9,TEAL,'No','left')
    p.label(284,199,f'{n:02}   /   11',3.3,TEAL,'No','right')
    p.end()


def main():
    f=OUT/'Sorting.pdf'
    p=Draw(f,(297,210))
    for job in STOCK:sheet(p,job)
    p.c.save()
    pdf=PdfReader(str(f))
    assert len(pdf.pages)==11
    for page,job in zip(pdf.pages,STOCK):
        assert abs(float(page.mediabox.width)/mm-297)<.0005
        assert abs(float(page.mediabox.height)/mm-210)<.0005
        text=page.extract_text()
        assert all((r.get('spareOf')or r['id'])in text for r in job['entries'])
    print('Verified all model labels on 11 plate diagrams.')


if __name__=='__main__':main()
