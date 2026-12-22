"""Review the print PDFs, road priority and land / water registration in mm."""
import base64
import csv
from collections import Counter
import io
import json
import math
import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
import pypdfium2 as pdfium
from pypdf import PdfReader
from reportlab.lib.units import mm
from shapely import Point, box, union_all

from banks import BANKS, OVERLAP
from bearings import print_contacts
from landscape import DATA, traffic, PATHS, RAIL
from layout import OUT, STAGE, WATER, ISLAND, SHAPES, ARMS

MAPS=OUT/'Maps'
KIND={'cross':'十字路口','tee':'丁字路口','complex':'复合路口','ramp':'匝道落地口'}
CONTROL={'signal':'信号控制','through':'主路优先','stop':'停车让行','yield':'减速让行'}
NAMES=['西岸路','东岸路','北桥大道','南桥大道','市场街','大学街','山坡路','果园路','山麓大道','公园大道']
ARM_NAMES={'T2W':'北桥西','T2E':'北桥东','T5W':'南桥西','T5E':'南桥东'}


def rn(i):
    return NAMES[i] if i<len(NAMES) else {45:'西外环',57:'东外环'}.get(i,f'支路 {i:02}')


def code(i):
    return f'J{i+1:03}'


def side(a):
    return ['东','东南','南','西南','西','西北','北','东北'][round(math.atan2(a['dy'],a['dx'])*4/math.pi)%8]


def make_nodes():
    t=traffic()
    view=[];rules=Counter()
    table=[['路口','形式','图心Xmm','图心Ymm','会合道路','Ultra 原路名','控制','优先路或主轴','各进口由哪侧驶入与通行规则',
            '本节点绘过街线数','与相邻节点共用过街线','桥头或匝道','相邻节点','说明']]
    adjacency=[set() for n in t['nodes']]
    for e in t['links']:
        assert e['free_mm']>0
        s,u=e['source'],e['target']
        adjacency[s].add(u);adjacency[u].add(s)
    reached=set()
    queue=[0]
    while queue:
        i=queue.pop()
        if i in reached:continue
        reached.add(i)
        queue.extend(adjacency[i]-reached)
    assert len(reached)==len(t['nodes'])==116
    for i,n in enumerate(t['nodes']):
        arms=n['arms']
        ctl={a['control'] for a in arms}
        rule=next(k for k in ('signal','stop','yield') if k in ctl)
        rules[rule]+=1
        primary=rn(n['primary'])
        title=KIND[n['kind']]
        roads=[rn(r)for r in n['roads']]
        source=[DATA['roads'][r]['name']for r in n['roads']]
        ports=' ／ '.join(f"{side(a)}侧 {rn(a['road'])} {CONTROL[a['control']]}"for a in arms)
        may_share=sorted({code(a['neighbour'])for a in arms if a['shared']})
        zebras=sum(int(a['crossing'])for a in arms)
        link=n.get('lower')or next(iter(n['ramps']),'')
        annotation=[]
        if link and 'lower'in n:
            title=ARM_NAMES[link]+' · 下层路口'
            annotation.append('下层接滨河路，上层从此处跨过')
            source.append(link+' lower')
        elif link:
            title=ARM_NAMES[link]+' · 匝道口'
            annotation.append('只连接地面的低端')
            roads.append(link+' 引道')
            source.append(link+' landing')
        elif n['kind']=='complex':
            annotation.append('相邻路口合并控制')
        if may_share:annotation.append('与 '+'、'.join(may_share)+' 共用过街线')
        if n['unmarked']:
            assert RAIL.distance(Point(n['x'],n['y']))<4
            annotation.append('临轨一侧留空，避开铁路')
        if any(a['bar_only']for a in arms):annotation.append('狭窄进口只画停车线')
        summary='按信号交替通行'if rule=='signal' else primary+'优先，支路'+CONTROL[rule]
        detail='。'.join([summary]+annotation)+'。'
        short={'signal':'信号','stop':'停车','yield':'让行'}[rule]
        view.append(dict(id=code(i),name=title,kind=n['kind'],roads=roads,aliases=source,
                         x=round(n['x'],5),y=round(n['y'],5),primary=primary,lower=n.get('lower'),
                         link=link,rule=rule,short=short,detail=detail,ports=ports,
                         points=[(round(x,3),round(y,3))for x,y in n['points']]))
        table.append([code(i),title,round(n['x'],4),round(n['y'],4),' / '.join(roads),' / '.join(source),
                      CONTROL[rule],primary,ports,zebras,' '.join(may_share),link,
                      ' '.join(code(j) for j in sorted(adjacency[i])),detail])
    assert rules=={'signal':19,'stop':77,'yield':20}
    assert len(set(q['id']for q in view))==116
    with (MAPS/'Junctions.csv').open('w',encoding='utf-8-sig',newline='')as f:
        csv.writer(f).writerows(table)
    report=dict(t['stats'],priorityByJunction=dict(rules),connected=len(reached),
                unmarkedNearRail=[q['id']for q in view if '临轨'in q['detail']],
                barOnly=[q['id'] for q in view if '狭窄'in q['detail']])
    return view,report


def raster(path,index=0,scale=4):
    with pdfium.PdfDocument(path) as doc:
        page=doc[index]
        # PDF point dimensions are rounded. Do not let ceil() add an extra
        # raster column to the master or an extra row to the A2 sheet.
        pic=page.render(scale=scale/mm*(1-1.e-6)).to_pil().convert('RGB')
        assert pic.size==(round(page.get_width()*scale/mm),round(page.get_height()*scale/mm))
        return pic


def tiles(nodes):
    # High resolution local crops for the road reference.
    image=raster(MAPS/'Ground.pdf',0,10)
    assert image.size==(7600,5700)
    folder=STAGE/'intersections'
    folder.mkdir(exist_ok=True)
    for q in nodes:
        x=min(7600-760,max(0,round(10*q['x'])-380))
        y=min(5700-640,max(0,round(10*q['y'])-320))
        tile=image.crop((x,y,x+760,y+640))
        tile.save(folder/(q['id']+'.png'))
    # Equal 95 x 95 mm cells have a 2-pixel bleed. The viewer only holds
    # the visible cells on the GPU at street scale. All four corners share
    # their absolute coordinates with the full-size PDF.
    cells=[]
    for j in range(6):
        for i in range(8):
            part=image.crop((950*i-2,950*j-2,950*i+952,950*j+952))
            stream=io.BytesIO()
            part.save(stream,format='WEBP',lossless=True,method=4)
            cells.append(dict(x=(i+.5)*95-380,y=(j+.5)*95-285,
                              src=base64.b64encode(stream.getvalue()).decode('ascii')))
    (STAGE/'tiles.json').write_text(json.dumps(cells,separators=(',',':')),encoding='utf8')
    contacts={}
    for k,g in print_contacts().items():
        contacts[k]=[[round(poly.centroid.x,4),round(poly.centroid.y,4)]
                     for poly in getattr(g,'geoms',[g]) if poly.area>.45]
    (STAGE/'contact.json').write_text(json.dumps(contacts,separators=(',',':')),encoding='utf8')
    (STAGE/'junctions.json').write_text(json.dumps(nodes,ensure_ascii=False,separators=(',',':')),encoding='utf8')


def compare(reference,layer,mask,offset,scale):
    # Convert the printed area to the master frame and ignore only cut strokes.
    x,y,x1,y1=mask.bounds
    l,t,r,b=(math.floor(x*scale),math.floor(y*scale),math.ceil(x1*scale),math.ceil(y1*scale))
    crop=reference.crop((l,t,r,b))
    dx,dy=offset
    rect=layer.transform(crop.size,Image.Transform.AFFINE,(1,0,dx*scale+l,0,1,dy*scale+t),Image.Resampling.BILINEAR)
    active=Image.new('1',crop.size)
    brush=ImageDraw.Draw(active)
    for poly in getattr(mask,'geoms',[mask]):
        brush.polygon([(round(px*scale)-l,round(py*scale)-t)for px,py in poly.exterior.coords],fill=1)
        for loop in poly.interiors:
            brush.polygon([(round(px*scale)-l,round(py*scale)-t)for px,py in loop.coords],fill=0)
    diff=np.abs(np.array(crop,dtype=np.int16)-np.array(rect,dtype=np.int16))[np.asarray(active)]
    return round(float(diff.mean()),4)


def bank_check():
    path=MAPS/'Banks_A2_x3.pdf'
    pages=PdfReader(str(path)).pages
    assert len(pages)==3
    assert all(abs(float(p.mediabox.width)/mm-420)<.001 and abs(float(p.mediabox.height)/mm-594)<.001 for p in pages)
    assert all(b'(50 mm' in p.get_contents().get_data() for p in pages)
    with pdfium.PdfDocument(MAPS/'Ground.pdf')as pdf:
        pt=pdf[0]
        assert abs(pt.get_width()/mm-760)<.001 and abs(pt.get_height()/mm-570)<.001
    stream=PdfReader(str(MAPS/'Ground.pdf')).pages[0].get_contents().get_data().decode('latin1')
    master=re.findall(r'\(([A-Z0-9_a-z]+)\) Tj',stream)
    missing=[k for k in SHAPES if master.count(k)!=1]
    assert not missing,missing
    assert not any(k in master for k in ['T2_L','T2_U','T5_L','T5_U','T2_North','T2_South','T6','T3W','T3E'])
    scales=[]
    ref=raster(MAPS/'Ground.pdf')
    errors={}
    for j,mask in enumerate(BANKS):
        a,_,b,_=mask.bounds
        dx=(420-b+a)/2-a
        layer=raster(path,j)
        name=['west','east'][j]
        errors[name]=compare(ref,layer,mask.buffer(-.7),(dx,12),4)
        # Measure the ticks on the actual PDF, independently of the crop width.
        stream=pages[j].get_contents().get_data().decode('latin1')
        tick=(309,400)[j]
        assert all(f'n {i} 558.15 m {i} 561.5 l'in stream for i in (tick,tick+50))
        scales.append(50)
    river=raster(path,2)
    a,b,c,d=ISLAND.bounds
    errors['island']=compare(ref,river,ISLAND.buffer(-.8),(299-(a+c)/2,221-(b+d)/2),4)
    errors['water']=compare(ref,river,WATER.buffer(-1.8)-ISLAND.buffer(2.2),(-277,12),4)
    stream=pages[2].get_contents().get_data().decode('latin1')
    assert all(f'n {i} 533.15 m {i} 536.5 l'in stream for i in (211,261))
    scales.append(50)
    print('Bank mean pixel errors:',errors,flush=True)
    assert max(errors.values())<3,errors
    wet=WATER-ISLAND
    feet=print_contacts()
    assert all(feet[k].intersection(wet).area<1.e-6 for k in feet)
    assert len(feet)==62
    assert union_all(BANKS+[WATER]).symmetric_difference(box(0,0,760,570)).area<1e-6
    return dict(fullSizeMm=[760,570],a2BankPages=len(pages),bankVectorRulersMm=scales,
                meanChannelError=errors,readablePartIDs=len(SHAPES),contactGroups=list(feet),
                wetContactMm2=0,westCount=sum(BANKS[0].contains(p)for p in SHAPES.values()),
                eastCount=sum(BANKS[1].contains(p)for p in SHAPES.values()))


def run():
    nodes,report=make_nodes()
    banks=bank_check()
    tiles(nodes)
    file=OUT/'Checks.json'
    checks=json.loads(file.read_text(encoding='utf8'))
    checks['junctions']=report
    checks['maps']=banks
    file.write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('OK',banks,report)


if __name__=='__main__':run()
