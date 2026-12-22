"""Independent diagram sheets. Neither drawing is mounted under the models."""
from guide import *
from gauges import project
from itertools import combinations

C={'signal':'#A63626','stop':'#195D84','yield':'#16704C'}
HOME='#D98457';WORK='#7569A4';POWER='#9B5A14';CITY='#216C83';MOVE='#145F59';FIELD='#648955'
NODE=read(TMP/'nodes.json')
REPORT=read(TMP/'network.json')
assert len(NODE)==80 and REPORT['components']==[80]


def back(p,x,y,w):
    # Use a simplified vector layer. Only the inset diagrams display the
    # alignment watermarks. Adhesive contact drawings remain untouched.
    p.c.saveState();p.c.translate(x,y);p.c.scale(w/760,w/760)
    p.rect(0,0,760,570,'#EFF2E6')
    fill(p,WATER,'#ABD9E0')
    fill(p,ISLAND,'#9CC482')
    for q in spaces().values():fill(p,q,'#BCD9A8')
    for q in FIELDS.values():fill(p,q,'#E8D7AC')
    fill(p,PARK_AREA,'#ACCC9A')
    for g,_,_,_ in PATHS:p.line(list(g.coords),'#AAB9B8',4.1)
    for g,w,sw,i in PATHS:
        stroke(p,g.difference(WET),'#BAC7C4',w)
        stroke(p,g.difference(WET),'#FCF9EC',.52,[1.55,1.67])
    p.line([(380,0),(380,570)],'#9DA79F',.7,[5.5,4.3])


def closeback(p,x,y,w):
    p.c.restoreState()
    p.rect(x,y,w,.75*w,None,'#879F94',.2)


def dited(p,y,lines):
    for i,v in enumerate(lines):line(p,340,y+6.36*i,v,3.48,TEXT,66)


def roadtitle(p,n,t,info):
    p.begin();p.rect(0,0,420,297,WHITE)
    line(p,14,13,'SILVERVILLE   /   LONG RIVER   R3   1 : 1 600   /   TRANSPORT',3.46,TEAL,218,'No')
    line(p,14,24,t,7.14,INK,260,'Bold')
    p.label(406,13,f'交通参考图    /    0{n}      A3',3.66,TEAL,'Bold','right')
    p.label(406,24,info,3.43,SUB,'HZ','right')
    p.line([(14,279),(406,279)],RULE,.26)
    line(p,14,286,'这是课堂模型的路权示意，未做车流预测。用于讲解及复核，贴板请使用 Banks_A2_x3.pdf。',3.25,SUB,267)
    p.label(406,286,'每个进口的规则见  Maps / Junctions.csv',3.29,TEAL,'Bold','right')


def networkmap(p):
    roadtitle(p,1,'80 处路口怎么走','图左是上游。北指向左下方，地理东岸在图上。')
    x,y,w=14,34,318.
    back(p,x,y,w)
    for q in SHAPES.values():fill(p,q,'#D1DCCF')
    for key,q in ARMS.items():fill(p,q,'#EACE9D','#A9805A',.43)
    for key in ['T2_U','T5_U']:fill(p,project(key),'#D2A776')
    for key in ['T3W','T3E']:fill(p,project(key),'#A08063')
    stroke(p,TRACK,TEAL,1.4,[4.5,3.4])
    closeback(p,x,y,w)
    pins=[(x+n['x']*w/760,y+n['y']*w/760)for n in NODE]
    # The closest pair still fits separate four-millimetre markers.
    assert min(math.dist(u,v)for u,v in combinations(pins,2))>4.56
    for (u,v),node in zip(pins,NODE):
        c=C[node['rule']]
        p.circle(u,v,2.24,c,WHITE,.195)
        p.label(u,v,str(int(node['id'][1:])),2.51,WHITE,'No')
    sec(p,40,'读图方法',x=340,w=66)
    dited(p,50,['圆内 1 对应 J001。','80 个路口相互连通。','颜色表示该处控制方式。'])
    for j,(k,title,hint)in enumerate([('signal','信号控制','交叉口按信号分时通行。'),
      ('stop','停车让行','次要进口先停车，再进入。'),('yield','减速让行','遇优先车流或行人要让行。')]):
        yy=77+j*23
        p.circle(344.6,yy,4.48,C[k]);p.label(344.6,yy,str(REPORT['rules'][k]),4.11,WHITE,'No')
        line(p,353,yy,title,4.3,INK,49,'Bold');dited(p,yy+9.7,[hint])
    p.line([(340,143),(406,143)],RULE,.25)
    sec(p,153,'跨河交通',x=340,w=66)
    dited(p,164,['1–4 接两座车桥下层。','77–80 接四条上层引道。','橙色标出上层桥及弯引道。','深青虚线是独立高架城铁，','桥墩位置避开地面行车道。'])
    sec(p,205,'路口组成',x=340,w=66)
    dited(p,216,['37 处十字，34 处丁字，','5 处复合，4 处引道落地。','共绘制 235 条过街线。','相邻路口过近时，部分进口','共用同一条过街线。'])
    p.label(340,262,'760 × 570 mm   /   示意缩印',3.3,TEAL,'Bold','left')
    p.end()


def detail(p):
    roadtitle(p,2,'检查桥下的道路和引道尽头','上排是下层桥口，下排是同一方向的上层引道落地点。')
    for i,j in enumerate([0,1,2,3,76,77,78,79]):
        n=NODE[j];link=n['link'];lower=i<4
        assert link==['T2W','T2E','T5W','T5E'][i%4]
        x=14+(i%4)*99.35;y=40+(i//4)*120
        stamp(p,x+8.4,y,n['id'],C[n['rule']],16.7)
        title=('北桥' if link[1]=='2'else'南桥')+('西端'if link[-1]=='W'else'东端')
        line(p,x+21,y,title+'   /   '+link,4.73,INK,70,'Bold')
        cx,cy=x+47,y+48.6;f=1.8
        p.c.saveState();p.clip(x,y+7.01,94,83)
        p.c.translate(cx-n['x']*f,cy-n['y']*f);p.c.scale(f,f)
        p.c.translate(0,570);p.c.scale(1,-1)
        p.c.drawImage(str(MAP/'Ground.png'),0,0,760,570)
        p.c.restoreState()
        p.rect(x,y+7,94,83,None,RULE,.23)
        p.circle(cx,cy,10.5,None,WHITE,1.23)
        p.circle(cx,cy,10.5,None,C[n['rule']],.6)
        line(p,x,y+97,n['roads'],4.02,TEAL,93,'Bold')
        txt='R3 桥洞下方通行。收货后清除临时支撑。'if lower else'白箭头沿街交替放行，黄箭头标出引道。'
        line(p,x,y+105,txt,3.41,TEXT,93)
        line(p,x,y+112,f"中心 X {n['x']:.1f}    Y {n['y']:.1f} mm      /      信号控制",3.17,SUB,93)
    p.end()


if __name__=='__main__':
    from legend import export
    f=MAP/'Junctions.pdf'
    p=Page(f,(420,297));p.c.setTitle('Silverville R3  /  路口与桥下衔接')
    networkmap(p);detail(p);p.c.save()
    pages=PdfReader(str(f)).pages
    assert len(pages)==2
    for q in pages:dim(q,420,297)
    export()
