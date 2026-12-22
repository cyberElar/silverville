"""Make A4 flush-fitting dry assembly jigs. All transformations preserve scale."""
from guide import *
from sortkey import profiles
from shapely.ops import unary_union

F=MAP/'Alignment-A4.pdf'
STRIPE='#F4F7F3'
PAPER='#FBFBF7'
ACTIVE='#BF5726'
TRACED={}


def project(k):
    b=BY[k];w,d,_=b['dims']
    s=unary_union([g for _,g in profiles(k)])
    a=b['angle'];c=cos(a);v=sin(a)
    return affine_transform(s,[c,-v,-v,-c,b['x']-w*.5*c+d*.5*v,b['y']+w*.5*v+d*.5*c])


def marked(p,k,dx,dy,area):
    g=af.translate(project(k),dx,dy)
    # The removable paper guide may not truncate any part, including curved ends.
    assert area.covers(g),(k,g.bounds,area.bounds)
    assert abs(g.area-project(k).area)<.001
    installed(p,k,dx,dy)
    TRACED.setdefault(k,[]).append((round(dx,6),round(dy,6)))
    return g


def orange(p,g):
    for part in sh.get_parts(g):
        if part.geom_type=='Polygon':
            stroke(p,part.exterior,ACTIVE,.28)


def sidebar(p,n):
    p.rect(12,13,60,8,TEAL,r=1.25)
    p.label(42,16.88,'SILVERVILLE     /     1 : 1 600',3.19,WHITE,'No')
    line(p,12,31,'城铁试拼定位纸',5.58,INK,65,'Bold')
    line(p,12,41,'01   西端到河岸'if n==1 else'02   河岸到东端',4.14,TEAL,65,'Bold')
    line(p,12,51,'本页从下向上摆。',3.54,SUB,64)
    line(p,12,57,'保持和底图相同的方向。',3.54,SUB,64)
    photo(p,3 if n==1 else 9,12,65,61,40)
    y=115
    if n==1:
        nums=[('T6C    01 至 05 号墩','最长的弯梁。下端压在 01 号','墩上，上端搭在车站平托。'),
              ('T1     银溪站','把站房放在图上，试着对齐','两端的平托和两段梁。'),
              ('T6D    06 至 08 号墩','上端只占 08 号墩的一侧。','另一侧留给跨河主梁。')]
    else:
        nums=[('T6      08 至 09 号墩','这段直接跨水。两端都与','相邻梁共用墩帽。'),
              ('T6F    09 至 13 号墩','长直段带蓝色隔音屏。','上端和 T6G 共用 13 号墩。'),
              ('T6G    13 至 15 号墩','把弯曲的尾端摆到最上方，','末端落在 15 号墩上。')]
    for a,b,c in nums:
        line(p,12,y,a,3.84,INK,65,'Bold')
        line(p,12,y+7.36,b,3.4,TEXT,65);line(p,12,y+13.31,c,3.4,TEXT,65)
        y+=28.6
    p.line([(12,200),(73,200)],RULE,.26)
    line(p,12,208,'橙色实框是墩脚位置',3.51,ACTIVE,64,'Bold')
    line(p,12,216,'墩脚 4.50 × 5.75 mm 朝下。',3.27,INK,64)
    line(p,12,222,'图上 08 号墩重复，一共 15 座。',3.27,INK,64)
    line(p,12,228,'梁端预留约 1.25 mm 胶缝。',3.27,INK,64)
    line(p,12,241,'本纸用于核对，不贴上底板。',3.33,TEAL,64,'Bold')
    line(p,12,247,'A4 原大打印。先量下方 50 mm 标尺。',3.28,INK,64)
    p.ruler(12,260)
    line(p,12,279,f'装配定位纸       /       {n:02}   of   04',3.39,SUB,66,'Bold')


def track(p,n):
    p.begin();p.rect(0,0,210,297,WHITE);sidebar(p,n)
    x0=82;span=box(x0,8,199,289)
    p.rect(x0,8,117,281,STRIPE,'#C9D6CB',.18,1.4)
    if n==1:
        dx,dy=-119.,-278.
        which=['T6C','T1','T6D'];numbers=range(1,9)
    else:
        dx,dy=-65.,-13.
        which=['T6','T6F','T6G'];numbers=range(8,16)
    p.c.saveState();p.clip_area(span)
    fill(p,af.translate(WATER,dx,dy),'#CFE9EA')
    p.c.restoreState()
    for key in which:marked(p,key,dx,dy,span)
    for i in numbers:
        key=PIERS[i];b=BY[key];x,y=dx+b['x'],dy+b['y']
        cap=af.translate(project(key),dx,dy)
        foot=af.translate(FOOT[key],dx,dy)
        assert span.covers(cap)and cap.covers(foot)
        orange(p,foot)
        p.line([(96.4,y),(x-5,y)],'#7B9489',.196,[1.07,.65])
        p.label(94,y,f'{i:02}',3.55,ACTIVE,'No','right')
        p.circle(x,y,.52,WHITE,ACTIVE,.17)
    for key in which:
        b=BY[key];x,y=dx+b['x'],dy+b['y']
        x1=(189 if n==1 else 193)
        left=x+12 if key!='T6C' else x+15
        assert x1-left>10,key
        p.line([(left,y),(x1-8,y)],'#93AFA2',.2)
        p.label(x1,y,key,3.78,TEAL,'No')
    p.end()


def deck(p,n):
    upper=n==3
    E='E'if upper else'W'
    side='东岸' if upper else'西岸'
    obj='图上'if upper else'图下'
    head(p,n,side+'引道与桥面试拼',
     f'将这一页和底图保持同向。两座桥各试一次{obj}的引道，再用另一页核对另一端。左右两栏是独立局部。',f'装配定位纸     {n:02} / 04')
    for group,mx,w in [('T2',13,100),('T5',117,80)]:
        k=group+E;key=group+'_U'
        a=BY[key]
        total=unary_union([project(k),project(key)])
        l,t,r,b=total.bounds
        x=mx+(w-l-r)*.5;y=151.1-(t+b)*.5
        boxarea=box(mx,50,mx+w,251.5)
        p.rect(mx,50,w,201.5,STRIPE,'#C9D6CB',.18,1.4)
        p.c.saveState();p.clip_area(boxarea)
        fill(p,af.translate(WATER,x,y),'#CFE9EA')
        p.c.restoreState()
        g=marked(p,k,x,y,boxarea)
        h=marked(p,key,x,y,boxarea)
        for pad in [group+'_L',k]:
            orange(p,af.translate(pads()[pad],x,y))
        ytop=t+y+7 if upper else y+b-7
        options=[(mx+9.3,ytop),(mx+w-9.3,ytop),(mx+9.3,ytop+(21 if upper else -21)),
                 (mx+w-9.3,ytop+(21 if upper else -21))]
        labelx,ytop=max(options,key=lambda pt:Point(*pt).distance(g))
        assert Point(labelx,ytop).distance(g)>9
        stamp(p,labelx,ytop,k,TEAL,w=15)
        u=a['x']+x;v=a['y']+y
        dir=1 if u<mx+w*.5 else -1
        ex=mx+w-10 if dir==1 else mx+10
        p.line([(u+dir*7,v),(ex-dir*6,v)],'#789687',.25)
        stamp(p,ex,v,group,INK,w=11)
        assert abs(g.distance(h)-1.25)<.03,(k,g.distance(h))
    line(p,13,258.6,'先对齐路面中线，再量桥头间距。弯引道的高端与上层桥面齐平，低端接地面街道。',3.38,INK,184,'Bold')
    line(p,13,266.2,'橙色线框与底图接地框同位。此页和另一岸的桥面重复，用来对位。仅供比对，请勿贴到板上。',3.27,SUB)
    p.line([(13,273.6),(197,273.6)],RULE,.21)
    p.ruler(13,282);line(p,74,282,'A4 原大打印   /   量两端刻线中心   /   单位 mm',3.11,TEAL)
    p.end()


def run():
    p=Page(F,(210,297));p.c.setTitle('Silverville 1∶1600  /  桥与高架城铁试拼定位纸')
    track(p,1);track(p,2);deck(p,3);deck(p,4);p.c.save()
    doc=PdfReader(str(F));assert len(doc.pages)==4
    ruler=[]
    for i,page in enumerate(doc.pages):
        dim(page,210,297)
        ruler.append(measure(F,i,*((12,260)if i<2 else(13,282))))
    assert max(abs(v-50)for v in ruler)<.12
    assert set(TRACED)=={*RAIL_IDS,'T1','T2W','T2E','T5W','T5E','T2_U','T5_U'}
    write(TMP/'gauges.json',dict(pages=4,rulersMm=ruler,parts=sorted(TRACED),allPierFeet=15))
    print('A4 jigs',ruler)


if __name__=='__main__':run()
