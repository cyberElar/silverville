"""Separate 1:1 west/east paper layers with a continuous underlay and loose island."""
from pathlib import Path
import json
import math
import shapely as sh
from shapely import box,Polygon,LineString
from shapely.ops import unary_union
from pypdf import PdfReader, PdfWriter
from reportlab.lib.units import mm

from layout import STAGE, OUT, SEAM, WATER, ISLAND, SHAPES, W,H,PARTS
from boardmap import Draw, output, draw_board, A2, rng, TEAL, INK, GOLD, CREAM, badge
from bearings import print_contacts
from landscape import rivers,traffic

WATER_LOW, WATER_HIGH=28.5,541.5
OVERLAP=box(300,WATER_LOW,460,WATER_HIGH)
BAND=box(0,WATER_LOW,W,WATER_HIGH)
LANDS=sorted(sh.get_parts(BAND-WATER),key=lambda p:p.centroid.x)
BANKS=[]
for i,land in enumerate(LANDS):
    # At the header and footer only, the two paper skins meet at x=380.
    a,b=(0,SEAM)if i==0 else (SEAM,W)
    BANKS.append(unary_union([land,box(a,0,b,WATER_LOW),box(a,WATER_HIGH,b,H)]))
assert len(BANKS)==2
assert all(p.is_valid and p.geom_type=='Polygon' for p in BANKS)
assert abs(BANKS[0].area+BANKS[1].area+WATER.area-W*H)<.00001
assert not BANKS[0].intersection(BANKS[1]).area
assert WATER.within(OVERLAP) or OVERLAP.covers(WATER)
assert all(any(poly.contains(footprint)for poly in BANKS)for footprint in SHAPES.values())


def outline_border(p,area):
    p.line(list(area.exterior.coords),'#326966',.164,cap=0)


def bank(p,index):
    west=index==0
    area=BANKS[index]
    count=sum(area.contains(poly)for poly in SHAPES.values())
    lo,_,hi,_=area.bounds
    # 10 mm or more of printer margin on both sides, even at the longest bend.
    dx=(420-(hi-lo))/2-lo
    assert min(lo+dx,420-hi-dx)>10
    p.begin(dx,12)
    rng.seed(82)
    p.c.saveState();p.clip_area(area)
    draw_board(p,'place',[])
    p.c.restoreState()
    outline_border(p,area)
    title='01   西岸   WEST' if west else '02   东岸   EAST'
    p.label((lo+hi)/2,-4.0,f'{title}   /   {count} 件主体    ·    彩印 100%    ·    沿外缘和深绿岸线裁切',
            2.79,INK,'Bold')
    p.label((lo+hi)/2,574.2,'先量 50 mm 标尺   ·   裁纸完成后与另一岸试拼   ·   两块底板本身不沿曲线切割',
            2.57,INK)
    p.end()


def underlay(p):
    # Keep the river no narrower than 160 mm, 80 mm on either side of seam.
    p.begin(23-300,40.5-WATER_LOW)
    p.c.saveState()
    p.clip_area(OVERLAP)
    p.rect(300,WATER_LOW,160,513,'#7BBFD1')
    rivers(p)
    # Hide the island's landscaping on this sheet. The loose island is
    # positioned on the outline, leaving only continuous water at each span.
    p.polygon(list(ISLAND.exterior.coords),'#B2D6D2',TEAL,.23)
    p.label(362,345,'P1',3.1,TEAL,'Bold')
    p.line(list(WATER.exterior.coords),TEAL,.16)
    p.c.restoreState()
    outline_border(p,OVERLAP)
    for y,s in [(WATER_LOW,-1),(WATER_HIGH,1)]:
        p.line([(380,y),(380,y+s*4.5)],GOLD,.27)
        p.label(380,y+s*7.7,'80  +  80 mm',2.65,INK,'No')
    p.c.restoreState()
    p.begin()
    p.label(23,17,'03    SILVERVILLE    /    WATER + ISLAND',6.1,INK,'No','left')
    p.label(23,25,'河面底层与独立河心岛    ·    原大单面    ·    1∶2 000',3.42,TEAL,'Bold','left')
    p.label(23,575,'水面裁取 160 × 513 mm。沿直线裁外框，内部岸线供对位。',3.29,INK,'Bold','left')
    p.label(211,53,'A    水面底层',5.2,TEAL,'Bold','left')
    body=[
        '① 先从左侧取下整张蓝色长方形。保留两侧蓝色出血，',
        '    等西岸、东岸贴上去后，由岸线盖住多余的蓝色。',
        '② 顶端与底端分别距 760 × 570 mm 图幅边缘 28.5 mm。',
        '    两个橙色短线对准图幅的直中缝，两侧各 80 mm。',
        '③ 底板要分开收纳时，先沿中缝将河面纸分成两半。',
        '    岸线弯过中缝的地方先试拼，切勿直接跨缝粘死。'
    ]
    for j,t in enumerate(body):p.label(211,67+8*j,t,3.24,INK,'HZ','left',170)
    p.label(211,141,'B    河心岛  P1',5.2,TEAL,'Bold','left')
    p.label(211,153,'按右侧原大外形裁下，岛尖朝北，放到左图 P1 的水色轮廓。',3.14,INK,'HZ','left',176)
    p.label(211,162,'右岸步行桥会压在中缝附近，先试摆再固定。',3.14,INK,'HZ','left')
    p.label(211,285,'岛宽约 48.0 mm，南北长约 86.0 mm。核对两端棕色落脚框。',3.17,INK,'HZ','left',175)
    p.label(211,322,'C    两岸拼装',5.2,TEAL,'Bold','left')
    body=[
        '先铺水，再覆岸。蓝色长方形两侧留有余量，',
        '以 01、02 的真实河岸线盖到水面上相应位置。',
        '地面图同高时，桥件直接按棕色落点干拼。',
        '抬高两岸时，河心岛也要垫到同一高度。',
        '桥身、桥拱和引道另用 3D 打印件，水面不用补画。',
        '主板分开保管时，沿直中缝切开纸层或保留活接。'
    ]
    for j,t in enumerate(body):p.label(211,337+j*8,t,3.25,INK,'HZ','left',178)
    p.label(211,421,'D    四件跨缝件最后安装',5.2,TEAL,'Bold','left')
    for j,t in enumerate(('T2W   北桥西弯引道','T5E   南桥东弯引道','T3E   步行桥东段','T6      城铁桥面')):
        p.label(211,436+j*9,t,3.44,INK,'HZ','left')
    p.label(211,485,'先装主体和桥墩。拆板时，托住桥面或引道，勿提拱肋。',3.17,INK,'HZ','left',174)
    p.ruler(211,534)
    p.label(211,548,'如果校准线长度不对，取消「缩放到纸张」后重印。',3.15,INK,'HZ','left')
    p.c.saveState()
    x0,y0,x1,y1=ISLAND.bounds
    p.c.translate(299-(x0+x1)/2,221-(y0+y1)/2)
    p.c.saveState();p.clip_area(ISLAND)
    rng.seed(82)
    draw_board(p,'place',[])
    p.c.restoreState()
    outline_border(p,ISLAND)
    p.c.restoreState()
    p.end()


def generate():
    path=output/'Banks_A2_x3.pdf'
    p=Draw(path,A2)
    for i in range(2):
        bank(p,i)
    underlay(p)
    p.c.save()
    doc=PdfReader(str(path))
    assert len(doc.pages)==3
    for page in doc.pages:
        assert abs(float(page.mediabox.width)/mm-420)<.001
        assert abs(float(page.mediabox.height)/mm-594)<.001
        assert '50 mm' in page.extract_text()
    # Vector cut paths are defined in the same board frame; a laser/cutter
    # operator can select these paths independently of the printed artwork.
    bag={'West':BANKS[0],'East':BANKS[1],'Island':ISLAND,'Underlay':OVERLAP}
    sub=output/'Cutlines'
    sub.mkdir(exist_ok=True)
    for name,geom in bag.items():
        x,y,r,b=geom.bounds
        xy=' '.join(f'{u-x:.5f},{v-y:.5f}' for u,v in geom.exterior.coords)
        (sub/(name+'.svg')).write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{r-x:.6f}mm" height="{b-y:.6f}mm" viewBox="0 0 {r-x:.6f} {b-y:.6f}">'
            f'<polygon points="{xy}" fill="none" stroke="#ad673f" stroke-width=".12"/></svg>\n',encoding='utf8')
    stats={k:dict(bounds=list(g.bounds),areaMm2=round(g.area,3))for k,g in bag.items()}
    stats.update(westCount=sum(1 for s in SHAPES.values()if BANKS[0].contains(s)),
                 eastCount=sum(1 for s in SHAPES.values()if BANKS[1].contains(s)),
                 dryContactPatches={k:round(s.area,3)for k,s in print_contacts().items()})
    (STAGE/'banks.json').write_text(json.dumps(stats,indent=2)+'\n',encoding='utf8')
    print('Separate riverbank templates verified',stats['westCount'],stats['eastCount'])


if __name__=='__main__':generate()
