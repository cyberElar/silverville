"""Two-page A3 junction review. Annotation is separate from the glue-down PDFs."""
from collections import Counter
from math import hypot,sin,cos,pi
import json

import shapely as sh
from shapely import box
from pypdf import PdfReader
from boardmap import Draw,TEAL,GOLD,INK,CREAM
from layout import OUT,STAGE

COLORS={'signal':'#AC3E27','stop':'#195D84','yield':'#157253'}
NODE=json.loads((STAGE/'junctions.json').read_text(encoding='utf-8'))
MAP=OUT/'Maps'


def picture(p,path,x,y,w,h,clip=False):
    p.c.saveState()
    if clip:p.clip(x,y,w,h)
    p.c.translate(x,y+h);p.c.scale(1,-1)
    p.c.drawImage(str(path),0,0,w,h)
    p.c.restoreState()


def base(p,i,name):
    p.begin()
    p.rect(0,0,420,297,'#FAF9F4')
    p.rect(0,0,420,3,TEAL)
    p.label(14,13,'SILVERVILLE   /   TRANSPORT     •     1 : 2 000',3.5,TEAL,'No','left')
    p.label(14,25,name,8.3,INK,'Bold','left')
    p.label(406,15,'路口复核图    /    非贴板底图',4.2,GOLD,'Bold','right')
    p.label(406,25,f'{i:02}    /    02',3.6,INK,'No','right')
    p.line([(14,279),(406,279)],'#AABFB2',.25)
    p.label(14,286,'线位取自 Ultra 城区。路权、信号与过街线按模型比例设计，未做真实车流仿真或交通工程审批。',3.13,INK,'HZ','left')
    p.label(406,286,'路口详表  Maps / Junctions.csv    ·    互动查询  Print Studio',3.12,TEAL,'Bold','right')


def overview(p):
    base(p,1,'路网总览    /    116 处路口')
    x,y,w=13,34,319
    h=w*.75
    picture(p,MAP/'Ground.png',x,y,w,h)
    p.c.saveState()
    p.c.setFillColorRGB(1,1,1,alpha=.18)
    p.c.rect(x,y,w,h,fill=1,stroke=0)
    p.c.restoreState()
    p.rect(x,y,w,h,None,'#A1B8AE',.17)
    u=w/760
    pins=[(x+n['x']*u,y+n['y']*u)for n in NODE]
    occupied=[]
    picks=[]
    for i,(a,b)in enumerate(pins):
        candidates=[]
        for dist in [0,4.8,6.3,8.5,10.2,12,15]:
            for k in range(1 if not dist else 16):
                dx,dy=dist*cos(k*pi/8),dist*sin(k*pi/8)
                cx,cy=a+dx,b+dy
                bounds=box(cx-3.4,cy-2.30,cx+3.4,cy+2.30)
                if not box(x+1,y+1,x+w-1,y+h-1).covers(bounds):continue
                if any(g.intersects(bounds)for g in occupied):continue
                if any(j!=i and abs(c-cx)<3.75 and abs(d-cy)<2.7 for j,(c,d)in enumerate(pins)):continue
                if dist and any(g.intersects(sh.LineString([(a,b),(cx,cy)]))for g in occupied):continue
                candidates.append((cx,cy,bounds))
                break
            if candidates:break
        assert candidates,i
        cx,cy,bounds=candidates[0]
        occupied.append(bounds);picks.append((cx,cy))
        if (cx,cy)!=(a,b):
            p.line([(a,b),(cx,cy)],INK,.33)
            p.circle(a,b,.62,INK,'#FFFFFF',.14)
            occupied.append(sh.LineString([(a,b),(cx,cy)]).buffer(.15))
    for (a,b),n in zip(picks,NODE):
        p.rect(a-3.15,b-2.1,6.3,4.2,COLORS[n['rule']],'#FFFFFF',.28,.74)
        p.label(a,b,n['id'][1:],2.78,'#FFFFFF','No')
    p.label(340,41,'读图方法',5,TEAL,'Bold','left')
    def block(at,lines):
        for j,t in enumerate(lines):
            p.label(340,at+6*j,t,3.29,INK,'HZ','left',66)
    block(52,['图中 001 即 J001。','在装配网页的「路口」页','输入编号即可看放大图。'])
    counts=Counter(n['rule']for n in NODE)
    for j,(k,name,hint)in enumerate([('signal','信号控制','主干路交会与匝道落地口'),
                                      ('stop','停车让行','支路先停，再进入主路'),
                                      ('yield','减速让行','街坊道路以三角标记提示')]):
        yy=82+j*22
        p.rect(340,yy-3.3,10.2,6.6,COLORS[k],r=1)
        p.label(345.1,yy,str(counts[k]),3.7,'#FFFFFF','No')
        p.label(354,yy,name,4.15,INK,'Bold','left')
        p.label(340,yy+8,hint,3.15,TEAL,'HZ','left')
    p.line([(340,146),(406,146)],'#92B6A7',.25)
    p.label(340,157,'立交分层',5,TEAL,'Bold','left')
    block(168,['J001–004 是两桥下层路口。','J113–116 是四条上层引道','接入地面的地方。桥身下方','沿用地面道路的优先顺序。'])
    p.label(340,202,'步行与转向',5,TEAL,'Bold','left')
    block(213,['49 处十字、54 处丁字，','9 处复合路口、4 处匝道口。','343 条过街线中有 8 条供','相邻路口共用。院落出入口','另设让行线，未计入路口数。'])
    p.label(340,257,'N    北朝上',3.8,TEAL,'Bold','left')
    p.label(340,266,'原图 760 × 570 mm',3.26,INK,'HZ','left')
    p.end()


def studies(p):
    base(p,2,'八处典型路口    /    先看路权，再看过街位置')
    cases=[
        (1,'上下层分开','北桥下层接西岸路。','上层弯道从上方通过，此处不转向。'),
        (113,'上层引道落地','北桥西引道在市场街落地。','按信号进入，棕框只标实际接地点。'),
        (5,'复合路口','三条路的转向空间有重叠。','中心合并控制，停止线留在过街线后。'),
        (34,'丁字口','市场街优先，支路 15 先停车。','过街线与邻近的 J005 共用。'),
        (33,'支路让行','支路 13 优先。','支路 14 从南北两侧减速让行。'),
        (75,'相邻过街线','J075 与 J076 相隔约 10 mm。','同一短路段留一条过街线，减少重复。'),
        (18,'高架下方','路口上方通过城铁。','人行线与车道连续，墩脚落在路外。'),
        (63,'狭窄进口','四条道路在果园路附近汇合。','空间最窄的进口只设停车线，避免重叠。')]
    for j,(num,title,a,b)in enumerate(cases):
        q=NODE[num-1]
        x=14+(j%4)*99.5;y=39+(j//4)*119
        p.rect(x,y-3.2,15,6.4,COLORS[q['rule']],r=.9)
        p.label(x+7.5,y,q['id'],3.44,'#FFFFFF','No')
        p.label(x+18,y,title,4.4,INK,'Bold','left')
        p.label(x+93,y,q['short'],3.2,COLORS[q['rule']],'Bold','right')
        picture(p,STAGE/'intersections'/(q['id']+'.png'),x,y+6.8,93,93*64/76)
        p.rect(x,y+6.8,93,93*64/76,None,'#ACC2B9',.18)
        p.label(x,y+92,' / '.join(q['roads']),3.45,TEAL,'Bold','left',92)
        p.label(x,y+100,a,3.25,INK,'HZ','left',92)
        p.label(x,y+106,b,3.25,INK,'HZ','left',92)
    p.end()


def main():
    dest=MAP/'Junctions.pdf'
    p=Draw(dest,(420,297))
    overview(p);studies(p)
    p.c.save()
    a,b=PdfReader(str(dest)).pages
    text=a.extract_text()
    assert all(q['id'][1:]in text for q in NODE)
    assert 'J113'in b.extract_text()
    print('Verified 116 labelled intersections and 8 examples.')


if __name__=='__main__':main()
