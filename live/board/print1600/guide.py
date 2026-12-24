"""A4 field handbook and independent full-size parts gauges for the long-river kit."""
from paper import *
from sortkey import silhouette
from orders import getjobs,ship
from check_maps import measure,dim
from reportlab.pdfbase.pdfmetrics import stringWidth

WHITE='#FFFFFF';PINE='#12443F';MINT='#E6F1EB';RULE='#BCD0C6';TEXT='#244746'
SUB='#516961';SEA='#91CAD7';SAND='#F8EBDD';BLUE='#21658B'
FILE=OUT/'Assembly-Guide-1600.pdf'
STAT=read(TMP/'orders.json')
JOBS=getjobs()
PREVIEW=OUT/'Preview'
N=8


def line(p,x,y,s,size=3.49,c=TEXT,w=181,font='HZ',align='left'):
    if not s:return
    assert stringWidth(s,font,1)*2.82<w,(w,s)
    p.label(x,y,s,size,c,font,align,w)


def head(p,n,title,strap,topic):
    p.begin();p.rect(0,0,210,297,WHITE)
    p.rect(13,11,6,6,TEAL,r=1.1)
    p.line([(14,14.3),(15.3,13.5),(16.6,14.3),(18,13.5)],WHITE,.52)
    p.line([(14,15.9),(15.3,15.1),(16.6,15.9),(18,15.1)],WHITE,.52)
    line(p,22,14,'SILVERVILLE    /    LONG RIVER      1 : 1 600',3.35,TEAL,126,'No')
    p.label(197,14,topic,3.22,TEAL,'Bold','right')
    line(p,13,28,title,7.54,INK,184,'Bold')
    line(p,13,39,strap,3.55,SUB,184)
    p.line([(13,46),(197,46)],RULE,.3)


def foot(p,n):
    p.line([(13,277),(197,277)],RULE,.24)
    p.ruler(13,284.7)
    p.label(71,284.38,'A4  按实际大小单面打印     /     量两端刻线中心',2.91,SUB,'HZ','left')
    p.label(197,284.13,f'{n:02}    /    {N:02}',3.34,INK,'No','right')
    p.end()


def photo(p,n,x,y,w,h,fit=False):
    path=next(PREVIEW.glob(f'{n:02}-*.jpg'))
    with Image.open(path)as im:
        iw,ih=im.size
    f=(min if fit else max)(w/iw,h/ih)
    a,b=iw*f,ih*f
    p.c.saveState();p.clip(x,y,w,h)
    p.c.translate(x+(w-a)*.5,y+(h+b)*.5);p.c.scale(1,-1)
    p.c.drawImage(str(path),0,0,a,b)
    p.c.restoreState()


def sec(p,y,title,note='',x=13,w=184):
    line(p,x,y,title,4.82,INK,w,'Bold')
    if note:p.label(x+w,y+.15,note,3.15,TEAL,'Bold','right')


def step(p,i,y,name,description):
    p.circle(16.49,y,3.22,TEAL)
    p.label(16.49,y,str(i),3.81,WHITE,'No')
    line(p,23,y,name,3.77,INK,172,'Bold')
    line(p,23,y+6.3,description,3.38,SUB,172)


def note(p,y,title,desc,accent=False):
    p.rect(13,y,184,19.6,SAND if accent else MINT,r=1.5)
    p.rect(13,y,1.2,19.6,GOLD if accent else TEAL)
    line(p,18,y+5.8,title,3.79,GOLD if accent else TEAL,174,'Bold')
    line(p,18,y+13.25,desc,3.35,INK,174)


def table(p,y,widths,labels,records,h=8.4,x=13,align=(),emph=(),big=False):
    w=sum(widths);assert w+x<=197.01
    for i,r in enumerate([labels]+records):
        top=y+i*h
        p.rect(x,top,w,h,PINE if not i else MINT if i in emph else '#F1F5F1'if i%2 else WHITE)
        left=x
        for j,(t,a)in enumerate(zip(r,widths)):
            al='right'if j in align else'left'
            pad=left+a-2.7 if al=='right'else left+2.7
            line(p,pad,top+h*.48,str(t),3.44 if big else 3.25,
                 WHITE if i==0 else INK if not j or i in emph else TEXT,
                 a-4.6,'Bold'if not i or i in emph or j==0 else'HZ',al)
            left+=a
    p.line([(x,top+h),(x+w,top+h)],RULE,.24)


def cover(p):
    head(p,1,'银溪平原  /  实体搭建手册  R3','两块板，中间一条银溪。图左为上游，图右为下游。图上方是东岸，北方略偏左下。','01    准备交付')
    p.rect(13,51,184,101,'#60776A')
    photo(p,1,13,51,184,101,True)
    for i,(txt,b)in enumerate([('760 × 570 mm','两板有效图幅'),('337 + 28','正式件与备件'),('600','规划总户数')]):
        x=13+i*62.5
        line(p,x,162.4,txt,5.6,INK,58,'No')
        line(p,x,170.7,b,3.21,SUB,57)
    p.line([(13,178),(197,178)],RULE,.23)
    step(p,1,187,'模型店只发 Silverville-Bambu-1600.zip','11 盘各打一份，普通 PLA 多色，常规层高 0.10 mm。请先复切报价，按盘装袋并拍照。')
    step(p,2,204.6,'纸张店只发 Silverville-Paper-1600.zip','三张 A2 竖版，单面彩印，建议 140–180 g/m² 哑光纸。请保留整张，拿回后自己裁。')
    step(p,3,222.2,'组员各自打开 Silverville-Print-1600.html','按编号看朝向。点“规划”切换路线和能源模拟。先备料，裁图从第 4 页开始。')
    note(p,249,'R3 整套按 100% 输出。旧 1∶1600 若已下单，先核订单进度','只替换第 08 盘和三页 A2。其余十盘可直接沿用。旧底图有 25 个位置变动，另见 Planning/Change-List.csv。',True)
    foot(p,1)


def inventory(p):
    head(p,2,'先按打印盘核数，再分给两组','取件前请商家逐盘拍俯视照片，收件时对照 Sorting-1600.pdf。清点图上的加号表示备件。','02    验收')
    rows=[]
    for r in JOBS:
        rows.append([f"{r['number']:02}",r['description'],r['nozzle'],r['objects']-r['spares'],r['spares'],r['objects']])
    rows.append(['总计','11 盘各打印一次','',337,28,365])
    table(p,52,[17,81,26,20,19,21],['盘号','按用途分袋','喷嘴 mm','正式','备用','收到应有'],rows,h=8.8,align=(2,3,4,5),emph=(12,))
    sec(p,177,'哪些要额外留出来','28 件备件已包含在 11 盘内')
    for j,s in enumerate([
      '01 盘留 12 栋独栋。03 盘分开留 4 个城铁墩、4 个车桥层间墩。04 盘留高拱和低拱各一件。',
      '10 盘留 4 座站亭，宽窄两款各 2 座。11 盘留 P1-B 和 P1-C 售卖亭各一座。',
      '先核对细薄的站亭、三台风机和双拱。检查四条引道的洞口是否清通，再检查五段长梁有无翘曲。']):
        line(p,13,187+j*7.3,s)
    sec(p,215.6,'问清总价和交期')
    r=STAT['recommended'];b=STAT['only04']
    line(p,13,225,f"推荐方案的切片估算为 {r['grams']:.1f} g，累计机时约 {ship.hrs(r['minutes'])}。换色、料塔、支撑与清理工费均请商家列清。")
    line(p,13,232.6,f"若只有 0.4 mm 喷嘴，改发 Alternatives 内的 Only04 包。约 {b['grams']:.1f} g，累计机时约 {ship.hrs(b['minutes'])}。")
    line(p,13,240.2,'两种配置只选一种。上面是软件估算，实际用料、交货时间和能否打印细件以商家复核为准。')
    note(p,250,'碰到少件先查盘号','用 Materials-1600.xlsx 的“分盘收货”记录实收数。单件补打时按件号取 Single_3MF 下的文件。')
    foot(p,2)


def materials(p):
    head(p,3,'桌上先备齐这几样','按两人分工列出建议备量。已有的工具可以共用。预算表中填入现有数量和商家报价，就能计算还需买多少。','03    备料与试配')
    table(p,52,[44,41,99],['物料','建议备量','用法'],[
       ['平整硬底板','约 400 × 600 mm，2 块','每块净面至少 380 × 570 mm，厚度相同，拼缝边平直。'],
       ['薄双面胶','10 mm × 20 m，1 卷','大面贴纸，先压中线再向外抹平，边缘补胶。'],
       ['可移胶点','1 包','给小岛、B2 和两段步行桥用。先在余纸测试揭除。'],
       ['透明模型胶','约 20 mL，1 支','选适用 PLA 与纸面的产品。用牙签少量点胶。'],
       ['纸胶带与分装袋','低粘胶带 1 卷，袋 14 个','定位、背面临时拼板、分装小件和备件。'],
       ['直尺与切割垫','600 mm 金属尺，垫 1 张','量图幅、对中缝、裁直边。'],
       ['剪刀、尖头镊子','每人各 1 把','剪刀沿岸慢剪。镊子夹底座，别夹风叶或拱肋。'],
       ['硬盒与软垫','1 套','运输时分区平放易折件和可拆岛。'],
       ['可选薄卡纸','至少 120 × 65 mm','仅在岛纸太软时使用。复核桥端与两岸等高。']
    ],h=9.68)
    sec(p,160,'先量纸，再试两种接触面')
    step(p,1,171,'三张 A2 底图都要量','50 mm 标尺量两端刻线的中心。前两页外轮廓须为 380 × 570 mm，第 3 页每个蓝框为 356 × 170 mm。')
    step(p,2,188,'先在裁下的废边试胶','用余纸和一个备用墩试粘，观察纸面是否起皱、掉色或撕破。胶水按包装说明通风使用并等到固化。')
    step(p,3,205,'先不涂胶，把代表件放上来比一下','下图按模型实物尺寸绘制。若纸尺有误请重新打印。只有某个零件明显不合时，先查件号和打印缩放。')
    for x,k,label in [(33,'D001','独栋'),(68,'A01','公寓'),(104,'T2P1','车桥墩'),(140,'T6P01','城铁墩'),(176,'U09','窄站亭')]:
        w,d,h=BY[k]['dims']
        silhouette(p,k,x-w*.5,237+d*.5)
        p.label(x,250,k,3.34,TEAL,'No')
        p.label(x,257,label,3.05,INK,'Bold')
        p.label(x,264,f'{w:g} × {d:g}',3.17,SUB,'No')
    p.label(105,272,'印件俯视外包尺寸    /    单位 mm    /    此页按实际大小打印后可叠放比对',2.96,TEAL,'HZ')
    foot(p,3)


def cutpaper(p):
    head(p,4,'水面在下，两岸在上','沿用老师发放或认可的两块板。每块实测约 400 × 600 mm，误差约 10 mm。长边相接，图纸贴紧中缝。','04    沿岸裁纸')
    x,y,s=18.5,57,.195
    X=lambda t:x+s*t
    Y=lambda t:y+s*t
    def plan(g):
        return affine_transform(g,[s,0,0,s,x,y])
    p.rect(X(-20),Y(-15),800*s,600*s,'#E6E1D5','#ACA89B',.2)
    for i,q in enumerate(LINERS):
        fill(p,plan(q),SEA,BLUE,.22)
        fill(p,plan(BANKS[i]),'#F0F6E8'if not i else'#DFEEDD',TEAL,.24)
        left,top,_,_=plan(q).bounds
        p.rect(left,top,356*s,170*s,None)
        p.line([(left,top),(left+s*356,top),(left+s*356,top+s*170),(left,top+s*170),(left,top)],BLUE,.24,[1.2,.86])
    p.line([(X(380),Y(-15)),(X(380),Y(585))],GOLD,.5)
    fill(p,plan(ISLAND),'#7AB779',TEAL,.28)
    fill(p,plan(SHAPES['B2']),'#F5CF98',GOLD,.26)
    p.label(X(190),Y(69),'01   上游   /   左板',4.04,INK,'Bold')
    p.label(X(570),Y(69),'02   下游   /   右板',4.04,INK,'Bold')
    for u in [190,570]:
        p.label(X(u),Y(109),'380 × 570 mm',3.54,TEAL,'No')
        p.label(X(u),Y(480),'水面底纸   356 × 170 mm',3.13,BLUE,'Bold')
    p.label(X(144),Y(249),'A',4.03,INK,'No')
    p.label(X(593),Y(313),'B',4.03,INK,'No')
    p.label(X(416),Y(289),'C',3.3,INK,'No')
    p.line([(X(380),Y(349)),(X(331),Y(402)),(X(282),Y(402))],GOLD,.3)
    p.label(X(276),Y(402),'B2 留空',3.06,GOLD,'Bold','right')
    p.label(X(380),50.7,'中缝',3.3,GOLD,'Bold')
    p.label(X(380)+3,Y(537),'两张橙边相接',3.12,GOLD,'Bold','left')
    for a,b,val in [(0,195,'195'),(195,365,'170'),(365,570,'205')]:
        for t in (a,b):
            p.line([(X(760),Y(t)),(182,Y(t))],SUB,.16)
        p.line([(180,Y(a)),(180,Y(b))],SUB,.25)
        p.label(189,(Y(a)+Y(b))*.5,val,3.49,INK,'No')
    p.label(189,53.4,'mm',2.85,SUB,'No')
    p.label(105,178.8,'蓝虚线为藏在岸纸下的水面底纸。尺寸从纸图边缘量起，图中示意不按原大。',3.03,BLUE,'HZ')
    step(p,1,190,'先用铅笔标出纸图的上边与外边','若板高 600 mm，上下各留 15 mm。板宽 400 mm 时外侧留 20 mm。尺寸有差异时，优先让两图顶部等高。')
    step(p,2,205.8,'第 3 页剪出 A、B 两张完整蓝色矩形，另剪下 C 岛','A 靠左、B 靠右，橙边贴缝。矩形顶边离纸图顶部 195 mm。先固定蓝底，保留矩形内的全部蓝色。')
    step(p,3,221.6,'第 1、2 页沿深青轮廓裁整张岸纸','从中缝处的白色缺口沿河弯慢剪，剪去白色河槽。试摆并确认青色岸线对齐，再把岸纸压在蓝底上。')
    step(p,4,237.4,'两板合拢试拼，再分给两组','对齐上下两个橙色十字与 B2 的两个半框。小岛和 B2 暂时收起。只剪纸，整块硬底板保持完整。')
    note(p,252,'若选择不裁河道的直拼版','只用 Board_A2_x2.pdf 两页，按角标裁外边。水面与岛面已印好，省去蓝底和岛片，岛亭建议用可移胶。')
    foot(p,4)


def gauge(p,k,x,mid,s=1):
    w,d,h=BY[k]['dims']
    silhouette(p,k,x,mid+s*d*.5,s)
    return w*s,d*s


def bridges(p):
    head(p,5,'双层车桥先在桌上叠好','03 盘取 8 个矮墩，04 盘取一高一低两片拱，07 盘取四片桥面，第 08 盘只用带 R3 的四条引道。按图试拼。','05    T2 与 T5')
    photo(p,2,13,51,90,52);photo(p,5,107,51,90,52)
    p.label(58,109,'T2   北桥   /   左板有双拱',3.61,INK,'Bold')
    p.label(152,109,'T5   南桥   /   右板无拱',3.61,INK,'Bold')
    for x,k in [(22.8,'T2'),(114.6,'T5')]:
        for i,t in enumerate(['_U','_L']):
            y=125+i*22
            w,d=gauge(p,k+t,x,y)
            if t=='_L':
                # Lower-deck white inlays coincide with the four independent piers.
                for off in (3.15*K,w-3.15*K):
                    for z in (-1,1):
                        p.rect(x+off-2.5,y+z*(d*.5-.98*K)-1.125,5,2.25,None,'#C8461D',.26)
            p.label(x-2.6,y,t[1],3.34,TEAL,'No','right')
        p.label(x+w*.5,160.4,f'{w:.2f} × {d:g} mm',3.48,INK,'No')
    p.label(105,168.9,'实物大小   /   示意中西端 W 在左，东端 E 在右。红框是层间墩落点。',3.18,GOLD,'Bold')
    step(p,1,181,'上层 U 和下层 L 都把黄色中线朝上','下层两端有四块较大的白色定位标记。T2 上层白块较小，T5 上层没有白色定位块。')
    step(p,2,197.3,'四墩夹在两片之间，先对齐四边','长 5 × 宽 2.25 × 高 3.75 mm 的墩顺着车道放，下层白块居中。墩顶平齐再点胶。两片各厚 1.5 mm。')
    step(p,3,213.6,'试对弯引道，高端接上层，低端接地','整桥放回底图，W 在图下、E 在图上。先放四条引道再微调，桥面顶高 6.75 mm。桥头留约 1.25 mm。')
    step(p,4,229.9,'最后将 T2 双拱沿长边立起 90°','高拱 T2_North 放图左、低拱 T2_South 放图右。平直底边落在上层白块上。夹住拱脚，等胶固化。')
    note(p,250.3,'保持桥下通道畅通。T2E 底部的纵向加劲肋必须保留','确认 08 盘标有 R3，清理临时支撑。只在接触面点胶，避开过街线。层间墩贴下层桥面，勿直插底板。',True)
    foot(p,5)


def railway(p):
    head(p,6,'把五段城铁梁按原大排一遍','整条城铁都在左板。先找银溪站 T1，从图下的 01 号墩沿轨道往上排至 15 号墩。下图梁端从左到右依次接续。','06    T6 城铁')
    for k,a,b,y in [
       ('T6C','01、02、03、04、05 号墩，右端接银溪站的平托。','进站大弯',68),
       ('T1','放在白框内。两端平托接 T6C 和 T6D。','银溪站',106),
       ('T6D','从车站出发，接 06、07、08 号墩。','出站',136),
       ('T6','跨水面的直梁，接 08 和 09 号墩。','跨河',162),
       ('T6F','接 09、10、11、12、13 号墩。','隔音屏段',187),
       ('T6G','接 13、14、15 号墩，到此结束。','尾弯',212)]:
        w,d,h=BY[k]['dims']
        p.label(13,y,k,4.47,TEAL,'No','left')
        gauge(p,k,33,y)
        p.label(197,y-2.8,b,3.22,INK,'Bold','right')
        p.label(197,y+3.3,f'{w:.2f} mm',3.16,SUB,'No','right')
        line(p,33,y+d*.5+5.3,a,3.27,SUB,160)
        p.line([(13,y+d*.5+10.5),(197,y+d*.5+10.5)],RULE,.21)
    line(p,13,235.6,'原大俯视图，右侧数字为印件外包长度。蓝色是隔音屏，深灰轨面向上。',3.27,TEAL,182,'Bold')
    line(p,13,242.6,'高墩窄脚 4.50 × 5.75 mm 对棕框，宽帽 8 × 7.25 mm 朝上，墩高 9 mm。站前后先平搭，轨面高 11.05 mm。',3.33,TEXT)
    note(p,251,'08、09、13 号墩要共用，留出相邻梁的支承面','梁端不要顶死。设计接缝约 1.25 mm，最窄约 1.15 mm。先把五段全试放，确认都能平搭才逐点固定。',True)
    foot(p,6)


def blocks(p):
    head(p,7,'按白框摆建筑，按门牌数住房','先把不易伸手的位置做完，再装周围高楼。两位组员各用自己的清单，带加号的备件都留在袋里。','07    分组摆楼')
    photo(p,6,13,51,90,51);photo(p,8,107,51,90,51)
    p.label(58,108,'临水住宅与后排写字楼',3.39,INK,'Bold')
    p.label(152,108,'左上角的风机与地面光伏',3.39,INK,'Bold')
    table(p,116,[34,20,20,30,23,18,19,20],['分工','独栋','联排段','公寓楼','住宅户数','主体','配件','件数'],[
      ['01 左板','106','14','4','366','150','45','195'],
      ['02 右板','94','11','2','234','122','16','138'],
      ['03 合板','0','0','0','0','1','3','4'],
      ['整套','200','25','6','600','273','64','337']
    ],h=7.85,align=tuple(range(1,8)),emph=(4,))
    line(p,13,162,'25 段联排合计 100 户，每段户数不完全相同。每栋公寓 50 户。348 个地址对应 273 件主体。',3.21,TEAL,182,'Bold')
    sec(p,175,'四种底图标记')
    labels=[
     ('白框橙线','门口朝橙线。按字母和数字找模型，D 是独栋，A 是公寓，O 是写字楼。'),
     ('联排圆点','橙点标第一户。R073 是 L18 整件，与 L19 对齐留 0.45 mm 胶缝，勿粘回旧址。'),
     ('青色细框','座椅开口对橙边。绿色通道、橙色上下车区留空。V1、V2 是地面站位，无需再加亭。'),
     ('棕色框','按框放桥脚、城铁墩、岛亭和码头。Q1 窄端接岸，宽平台伸向水面。')]
    for i,(k,s)in enumerate(labels):
        top=186.6+11.7*i
        c=[INK,INK,'#00716C','#AB6238'][i]
        d=3.05 if i==2 else 5.58
        p.rect(13.4,top-d*.5,12.4,d,'#E9F6F0'if i==2 else'#FFF4DC'if i==3 else'#FFFEF6',c,.29)
        if i<3:p.line([(16,top+d*.5-.31),(23,top+d*.5-.31)],'#DC6D2A',.63)
        if i==1:p.circle(14.62,top+d*.5-1,.63,GOLD)
        if i==3:p.label(19.6,top,'08',2.98,c,'No')
        line(p,29.8,top,k,3.39,c,23,'Bold')
        line(p,52,top,s,3.22,TEXT,144)
    line(p,13,235,'E1 风机机头和 E2 光伏板低边都朝南，即图右略偏上。屋顶光伏在 S2。E3 为候选点，G1 是变电站。')
    line(p,13,242,'C1 市政厅和 C2 法院前留出广场。安放高楼时握住底部，避免顶到已装好的桥和轨道。')
    note(p,251,'Teams 文件夹中有两份分板清单和一份合板清单','离线网页点右上角清点进度，先备份本组，再合并队友的 JSON。合并保留双方已勾选的件号。')
    foot(p,7)


def installed(p,k,x,y):
    r=BY[k]
    w,d,_=r['dims']
    around(p,r['x']+x,r['y']+y,r['angle'])
    silhouette(p,k,-w/2,d/2)
    p.c.restoreState()


def islandpage(p):
    head(p,8,'合板后装岛，再搭两段步行桥','先用低粘纸胶带从背面暂时连板。检查十字、上下游河岸和 B2 的白框是否闭合。保留拆板的余地。','08    合拢与运输')
    # A full-size transparent overlay, independent of any marks on the ground PDF.
    dx,dy=104-ISLAND.centroid.x,120-ISLAND.centroid.y
    valid=box(13,50.5,197,187)
    p.c.saveState();p.clip_area(valid)
    tx=lambda g:af.translate(g,dx,dy)
    p.rect(13,50.5,184,136.5,'#EEF3DF')
    fill(p,tx(WATER),SEA)
    stroke(p,tx(WATER.exterior),TEAL,.33)
    fill(p,tx(ISLAND),'#BCD99D',TEAL,.31)
    p.line([(380+dx,50.5),(380+dx,187)],GOLD,.23,[1.25,.82])
    for k in ['P1-A','P1-B','P1-C','T3E','T3W']:
        installed(p,k,dx,dy)
    p.c.restoreState()
    for k,lx,ly,align in [('P1-A',45,114,'right'),('P1-C',150,95,'left'),('P1-B',161,132,'left'),
                         ('T3E',128,73,'left'),('T3W',132,165,'left')]:
        x,y=dx+BY[k]['x'],dy+BY[k]['y']
        txt={'T3E':'T3E   46.24 mm','T3W':'T3W   42.47 mm'}.get(k,k)
        s=1 if align=='left'else -1
        p.line([(x+s*2.75,y),(lx-6*s,ly),(lx-1.4*s,ly)],INK,.21)
        p.circle(x+s*2.75,y,.62,INK)
        line(p,lx,ly,txt,3.76,INK,54,'No',align)
    p.label(380+dx-2.7,58,'中缝',3.12,GOLD,'Bold','right')
    p.label(20,58,'东岸',3.31,TEAL,'Bold','left')
    p.label(20,179,'西岸',3.31,TEAL,'Bold','left')
    p.label(190,179,'实物大小   /   仅供比对',3.08,TEAL,'Bold','right')
    step(p,1,196,'按浅蓝岛形放下 C 岛片，只用可移胶固定','P1-A 音乐亭开口朝图上。P1-B 为红顶，P1-C 为暖白顶，两座售卖亭朝图下。三件可跟岛片一起收起。')
    step(p,2,212.8,'长桥 T3E 接图上东岸，短桥 T3W 接图下西岸','仅按 R3 棕框定位，岸端让开车道，岛内留约 6.52 mm 步道。不要在桥底整面涂胶，收板前先取桥。')
    step(p,3,229.6,'B2 仅一件，最后放在跨缝的整框内','B2 底座 33.75 × 27 mm。两边各印一次编号，指的是同一栋。用少量可移胶固定，避免永久跨缝粘接。')
    note(p,251,'撤展时依次取下两段步行桥、B2 和岛片，再松开背面胶带','拿底板边缘搬动，硬盒内用软垫分隔拱肋、长梁与风机。保留备用件和分组进度，复装时按本页倒序检查。',True)
    foot(p,8)


def run():
    p=Page(FILE,(210,297))
    p.c.setTitle('Silverville 1∶1600  /  实体搭建手册')
    for draw in (cover,inventory,materials,cutpaper,bridges,railway,blocks,islandpage):draw(p)
    p.c.save()
    doc=PdfReader(str(FILE))
    assert len(doc.pages)==N
    rulers=[]
    for n,page in enumerate(doc.pages):
        dim(page,210,297)
        assert f'{n+1:02}    /    {N:02}' in page.extract_text()
        rulers.append(measure(FILE,n,13,284.7))
    assert max(abs(t-50)for t in rulers)<.12
    print('A4 pages',N,'rulers',rulers)
    write(TMP/'guide.json',dict(guidePages=N,rulersMm=rulers,sortingPages=11))


if __name__=='__main__':run()
