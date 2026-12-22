"""Chinese assembly guide. Only page 5 is a 1:1 sorting template."""
import json
import math
from pathlib import Path
from PIL import Image
from pypdf import PdfReader
from reportlab.lib.units import mm
from boardmap import Draw,INK,TEAL,GOLD,CREAM
from layout import OUT,STAGE,SHAPES
from banks import BANKS,OVERLAP
from elevated import SECTIONS,SS
from sorting import draw_part,COLUMN
from ship import plates,stats,hrs,KEYS
from roadbook import picture

LINE='#C0D1C6'
FAINT='#EBF0E9'
BLUE='#1C6080'
WHITE='#FFFFFF'
PREV=OUT/'Preview'


def start(p,n,superhead,title,brief):
    p.begin()
    p.rect(0,0,210,297,'#FBFAF6')
    p.rect(0,0,210,2.6,TEAL)
    p.label(14,12,'SILVERVILLE    /    ULTRA    •    R2    /    1 : 2 000',3.14,TEAL,'No','left')
    p.label(196,12,superhead,3.05,TEAL,'Bold','right')
    p.label(14,26,title,7.75,INK,'Bold','left',181)
    p.label(14,37,brief,3.33,INK,'HZ','left',182)
    p.line([(14,278),(196,278)],LINE,.26)
    p.label(14,286,'1∶2000    /    图上 1 毫米对应实景 2 米    /    尺寸单位 mm',2.96,INK,'HZ','left')
    p.label(196,286,f'{n:02}   /   07',3.55,TEAL,'No','right')


def photo(p,file,x,y,w,h,fy=.50):
    file=Path(file)
    with Image.open(file)as im:iw,ih=im.size
    s=max(w/iw,h/ih)
    p.c.saveState();p.clip(x,y,w,h)
    picture(p,file,x+(w-iw*s)*.5,y+(h-ih*s)*fy,iw*s,ih*s)
    p.c.restoreState()


def row(p,y,num,title,lines):
    p.circle(18.5,y,4.1,TEAL)
    p.label(18.5,y,str(num),3.65,WHITE,'No')
    p.label(27,y,title,4.08,INK,'Bold','left')
    for j,line in enumerate(lines):
        p.label(27,y+7.8+6*j,line,3.31,INK,'HZ','left',167)


def call(p,y,title,lines):
    p.rect(14,y,182,14.5+6.1*len(lines),'#F6EBDA',r=2)
    p.label(19,y+6.4,title,3.67,GOLD,'Bold','left')
    for j,line in enumerate(lines):
        p.label(19,y+13.6+j*6.1,line,3.19,INK,'HZ','left',172)


def one(p):
    jobs=plates()
    stats0=stats(jobs)
    start(p,1,'交给商家    /    3D PRINT','只下一个打印包，按盘收货',
          '推荐使用 Silverville-Bambu-2000.zip。先复切报价，商家确认工期后再安排生产。')
    photo(p,PREV/'02-NorthBridge.jpg',14,45,182,59,.55)
    p.rect(14,104,182,9,TEAL)
    p.label(18,108.5,'正式 356 件   +   备件 28 件    /    普通 PLA 多色    /    0.10 mm 层高    /    原尺寸 100%',3.34,WHITE,'Bold','left')
    xs=(15,29,101,127,149,173)
    for x,txt in zip(xs,['盘','按这 11 盘各打印一次','喷嘴','件数','含料塔 g','估算工时']):
        p.label(x,122,txt,3.15,TEAL,'Bold','left')
    for j,r in enumerate(jobs):
        y=131+7.2*j
        if not j%2:p.rect(14,y-3.53,182,7.07,FAINT)
        for x,txt in zip(xs,[f'{j+1:02}',KEYS[j+1],r['nozzle'],str(r['objects']),f"{r['materialGrams']:.1f}",hrs(r['minutes'])]):
            p.label(x,y,txt,3.06,INK,'HZ','left',62 if x==29 else 23)
    p.line([(14,208),(196,208)],LINE,.2)
    p.label(15,215,'P1S 参考合计，含备件',3.42,INK,'Bold','left')
    for x,txt in zip(xs[-3:],[str(stats0['objects']),f"{stats0['grams']:.1f}",hrs(stats0['minutes'])]):
        p.label(x,215,txt,3.25,TEAL,'Bold','left',23)
    for j,t in enumerate(['每盘独立装袋，先拍热床正上方照片。分拣按 Sorting.pdf 的盘号核对，加号表示备用。',
                          '小件的精细度受喷嘴和首层影响。要求商家检查 U09 站亭、风机叶片、轨头与桥洞支撑。',
                          '工时为各盘相加，取决于实际设备。切片已检查，尚无实物试印。']):
        p.label(14,227+j*6.2,t,3.18,INK,'HZ','left',182)
    call(p,246,'商家只有 0.4 mm 喷嘴时',['可选 Alternatives 文件夹的 Only04 包，请商家先核对细节。两套任选一套。',
        'Single、Plates 和 TestOnly 留作补印或测试，整批订单不要重复计算。'])
    p.end()


def two(p):
    start(p,2,'两人分工    /    GROUND','两岸沿河裁纸，底板保留直边',
          '请看第一张左上角的“滨河街区 R2”。Maps / Banks_A2_x3.pdf 用 A2 单面彩印，100% 实际大小。')
    p.rect(14,45,182,92,FAINT,r=2.4)
    s=.143
    tx,ty=21,50
    p.rect(tx,ty,760*s,570*s,'#BDDEDE')
    for i,a in enumerate(BANKS):
        p.polygon([(tx+s*x,ty+s*y)for x,y in a.exterior.coords],['#BDCFAB','#D7CBA6'][i],TEAL,.20)
    p.rect(tx+300*s,ty+28.5*s,160*s,513*s,None,BLUE,.25)
    for x,y,txt in [(190,260,'西岸'),(570,260,'东岸'),(190,309,'178 件主体'),(570,309,'95 件主体')]:
        p.label(tx+x*s,ty+y*s,txt,4.05 if y==260 else 3.3,INK,'Bold')
    p.line([(tx+380*s,ty-1),(tx+380*s,ty+570*s+1)],GOLD,.33,[1.1,1.3])
    for j,t in enumerate(['有效画面 760 × 570','每板占 380 × 570','两板各取靠缝一侧','蓝框为水面底纸','橙虚线为底板接缝','曲线为裁纸边']):
        p.label(137,59+9.2*j,t,3.25,INK,'Bold' if j<2 else 'HZ','left',54)
    p.label(137,123,'示意图，不用裁本页',2.87,GOLD,'HZ','left')
    row(p,149,'1','先量尺，平铺两板',['三张纸的 50 mm 标尺都要量。再量水面外框，成品应为 160 × 513 mm。',
          '每块板若是 400 × 600 mm，靠中缝对齐后，最外侧各留 20 mm，上下各留 15 mm。'])
    row(p,179,'2','第 3 页先铺水面',['裁下蓝色长方形，中心刻线对直缝，顶边距有效图幅顶部 28.5 mm。先用可移胶定位。',
          '需要分开收纳时，将水面纸沿中心直线分开。河心岛按外轮廓裁下，岛尖朝北。'])
    row(p,209,'3','第 1 页西岸，第 2 页东岸',['只裁纸。沿深绿线取两岸，先盖在水面上试拼，检查桥头、岛和路口连续后再固定。',
          '弯曲岸线有少量跨缝部分。保持可揭，或合板对齐后在直缝处把纸切开。'])
    call(p,242,'不需要沿岸分工时',['可改用 Board_A2_x2.pdf，裁成两张 380 × 570 mm 后直拼。大图机可直接用 Ground.pdf。',
                      '三个版本任选一套。建议哑面彩印，避免反光。Preview 和 Overview 用来看效果。'])
    p.end()


def three(p):
    start(p,3,'桥梁    /    T2    T3    T5','桥面平粘，先搭一座再复制',
          '北桥 T2 略宽，有高低两条白拱。南桥 T5 较窄。车桥上下两层各为双向四车道。')
    photo(p,PREV/'02-NorthBridge.jpg',14,45,110,66)
    photo(p,PREV/'08-Island.jpg',127,45,69,66)
    p.label(14,117,'T2   北桥双拱与两侧引道',3.1,TEAL,'Bold','left')
    p.label(127,117,'T3   两段步行桥在岛上分开',3.1,TEAL,'Bold','left')
    p.rect(14,126,182,38,FAINT,r=2)
    for off in (0,79):
        p.rect(22+off,146,6,6,'#B7C8C8',r=.3)
    for y in (142.5,152.1):
        p.rect(20,y,89,3.4,'#566370',r=.32)
        p.line([(20,y+.45),(109,y+.45)],'#F1BC49',.28)
    p.line([(20,156),(109,156)],TEAL,.3)
    p.line([(24.8,142.4),(30,137.6),(50,137.6)],GOLD,.23)
    p.label(52,137.6,'层间墩在两侧白色短块上',2.98,INK,'HZ','left')
    for j,t in enumerate(['上层厚 1.2 mm','层间墩高 3.0 mm','下层厚 1.2 mm','总高 5.4 mm，不含拱']):
        p.label(120,133.5+7.2*j,t,3.28,INK,'Bold'if j==3 else 'HZ','left')
    row(p,177,'1','把 03 盘的小墩粘在 07 盘的下层桥面上',['下层为 T2_L、T5_L。每块各放 4 个 4 × 1.8 × 3 mm 层间墩，长边顺桥。',
           '上层为 T2_U、T5_U。对齐边缘，点胶粘到墩顶。北桥的高拱靠北，低拱靠南。'])
    row(p,207,'2','在棕框上对齐桥端，桥面不要压住路口',['08 盘每条引道高端对齐上层，低端落在标有件号的定位框。桥端留 1 mm，不用压紧。',
           '跨直缝的 T2W、T5E 不要粘死。双拱来自 04 盘，平放打印后竖起 90°。'])
    call(p,240,'05 盘的 T3 只走行人',['T3W 长约 34 mm，接西岸与岛。T3E 约 37 mm，接岛与东岸。每段均在岛上搭约 1.45 mm。',
           '岛面和两岸要同高，避免桥面一端悬空。T3E 跨缝，建议保留可拆。'])
    p.end()


def four(p):
    start(p,4,'高架铁路    /    T1    T6','先立桥墩，再架双轨',
          '全线沿原始平面曲线约 778.8 mm，含车站。30 个独立墩、9 段轨道和一座车站在不同盘。')
    photo(p,PREV/'05-Station.jpg',14,45,89,56)
    photo(p,PREV/'06-RailBridge.jpg',106,45,90,56)
    p.label(14,107,'T1   西侧进站，东侧接隔音屏',3.13,TEAL,'Bold','left')
    p.label(106,107,'T6   河跨架在 16、17 号墩上',3.13,TEAL,'Bold','left')
    p.rect(14,115,182,45,FAINT,r=2)
    p.rect(37,148,14,3,'#7B9095')
    p.polygon([(39,148),(40,137),(32,130),(56,130),(48,137),(49,148)],'#A7B8BA')
    p.rect(32,128,24,2.7,'#72898C')
    for x in (19,46):
        p.rect(x,123,23,5,'#50636D')
        p.line([(x,123.2),(x+23,123.2)],'#173F7C',.66)
    p.line([(44,121.5),(44,118.3),(58,118.3)],GOLD,.24)
    p.label(61,118.3,'约 1 mm',2.86,GOLD,'Bold','left')
    p.label(44,155,'墩帽横向承托示意',2.73,TEAL,'HZ')
    for i,t in enumerate(['窄底朝下，墩脚 3.6 × 4.6 mm。','宽顶朝上，墩帽 6.4 × 5.8 mm。','墩高 7.2 mm，轨顶离板面 8.84 mm。','相邻梁在同一墩顶各搭约 2.7 mm。']):
        p.label(82,123+8*i,t,3.16,INK,'HZ','left',109)
    row(p,173,'1','按地面 01–30 号放墩，先不粘',['03 盘里有 34 个相同城铁墩，含 4 个备用。脚的长边横跨轨道，宽顶顺线路悬出。',
          '车站用 06 盘，放到 T1 的白色框中。轨道用 09 盘，先按下页的形状逐段分清。'])
    row(p,204,'2','从车站向两端干拼，最后落下跨河段',['T6C 与 T6D 各搭上车站敞口托面约 2.9 mm。入口左右各留 1 mm，端头也留 1 mm。',
          '接缝用于吸收误差，胶点放在墩顶。先排平再固定，勿用力把接缝挤成零。'])
    call(p,239,'运输时最后装，拆板时最先取下',['跨缝的 T6 梁长 72.6 mm，落在 16、17 号墩上，建议用可移胶点。不要抓隔音屏提梁。',
         '底纸没有轨道线，桥下道路仍可辨认。蓝色隔音屏随梁及站房一体打印。'])
    p.end()


def five(p):
    start(p,5,'原大比对    /    100%','九段轨道，按轮廓找位置',
          '本页单面打印，选择实际大小，先量 50 mm 标尺。轨面朝上，西端在左，将实物放在相应轮廓上。')
    for x,t in [(14,'件号'),(35,'各段已单独转正，弧形保留'),(148,'落在哪些墩上')]:
        p.label(x,50,t,3.43,TEAL,'Bold','left')
    y=57
    for j,(key,title,first,last)in enumerate(SECTIONS):
        r=COLUMN[key];w,d,h=r['dims']
        band=max(16.2,d+8.3)
        if j%2==0:p.rect(13,y,184,band,FAINT)
        cy=y+band/2
        p.label(14,cy,key,4.1,TEAL if key!='T6'else GOLD,'No','left')
        draw_part(p,key,35,cy+d/2,1.)
        idx=[i for i,s in enumerate(SS,1)if first<=s<=last]
        text=f'{idx[0]:02} – {idx[-1]:02}'
        if key=='T6C':text+='  到站'
        if key=='T6D':text='出站  '+text
        if key=='T6':text+='  可拆'
        p.label(148,cy-2.75,text,3.39,INK,'Bold','left')
        p.label(148,cy+3.32,f'外包宽 {w:.2f} mm',2.84,TEAL,'HZ','left')
        y+=band
    assert y<226,y
    p.label(14,232,'东西顺序',3.74,TEAL,'Bold','left')
    p.label(14,242,'T6A    /    T6B    /    T6C    /    T1    /    T6D    /    T6    /    T6F    /    T6G    /    T6H    /    T6J',3.69,INK,'No','left',181)
    p.ruler(15,262)
    p.label(80,258,'线形图只用来分拣，勿贴在底板上。',3.2,INK,'HZ','left')
    p.label(80,265,'按底纸上的墩脚方向找最终转角。',3.2,INK,'HZ','left')
    p.end()


def six(p):
    start(p,6,'收尾与讲解    /    WALKTHROUGH','核准门牌，再合板',
          '先按分拣图找零件，用装配网页搜索件号。门牌、打印件和户数分别统计。')
    photo(p,PREV/'01-Board.jpg',14,45,182,93)
    for j,(val,txt)in enumerate([('600','住宅户数'),('348','项目地址'),('273','主体件'),('83','交通与滨水件')]):
        x=14+j*46
        p.rect(x,143,43.4,17,FAINT,r=1.1)
        p.label(x+4,151.2,val,5.5,TEAL,'No','left')
        p.label(x+38.7,151.4,txt,2.86,INK,'Bold','right',21)
    row(p,171,'1','两岸分别清点，备用件不要放进城市',['西岸主体 178 件，东岸 95 件。200 户独栋、25 段联排共 100 户、6 栋公寓每栋 50 户。',
        '河心岛音乐亭朝东，两座售卖亭柜台朝西。木码头只在接岸端点胶。20 个站亭开口朝路。'])
    row(p,201,'2','C3 在医院东侧，原址是市政广场',['短期羁押所通过支路 33 接入，访客步道与车辆出入分开。建筑件外形 7.2 × 7.2 × 3.8 mm。',
       '与最近编号住宅的外墙净距从约 12 m 增至 140 m。此为方案比较值，非规定的安全距离。'])
    call(p,237,'合板前最后四件',['T2W、T5E、T3E、T6 均跨两板直缝。先看两岸和河心岛，再装桥与轨道，拆时顺序相反。',
      '遇到松动时把少量胶点放在支承面，不要整段灌胶。拆开收纳时用分袋和硬盒保护小件。'])
    p.end()


def seven(p):
    data=json.loads((OUT/'Checks.json').read_text(encoding='utf8'))['waterfront']
    offices=data['office']
    start(p,7,'滨河街区    /    WATERFRONT','住宅临水，高楼退后一排',
          '600 户保留原位。O01–O16 移到站北、桥头与市场街后方。商铺、步行道和四处小广场连接住宅和办公入口。')
    photo(p,PREV/'09-RiverDistrict.jpg',14,44,90,48)
    photo(p,PREV/'15-RiverDay.jpg',106,44,90,48)
    p.label(14,98,'1∶2000 装配模型   /   Print assembly',3.02,TEAL,'Bold','left')
    p.label(106,98,'精修街景   /   Ultra district',3.02,TEAL,'Bold','left')
    for j,(label,metric)in enumerate([('高楼距岸中位数  /  Bank','byShoreMetres'),
                                      ('距最近住宅的净距中位数  /  Homes','footprintGapToNearestHomeM')]):
        x=14+j*92
        p.rect(x,105,90,21,FAINT,r=1.3)
        p.label(x+4,110.6,label,3,TEAL,'Bold','left')
        stat=data[metric]
        p.label(x+4,119.3,f"{stat['before']['median']:.1f} m  →  {stat['after']['median']:.1f} m",5,INK,'Bold','left')
    for j,(bank,items)in enumerate([('西岸  WEST',[k for k in offices if COLUMN[k]['side']=='西']),
                                      ('东岸  EAST',[k for k in offices if COLUMN[k]['side']=='东'])]):
        x=14+j*92
        p.label(x,135,bank,3.9,TEAL,'Bold','left')
        for col,t in enumerate(['编号','整图 X','整图 Y','最近住宅','净距 m']):
            p.label(x+[1,16,35,54,73][col],143,t,2.98,INK,'Bold','left')
        for i,k in enumerate(sorted(items,key=lambda u:COLUMN[u]['y'])):
            item=offices[k];r=COLUMN[k];y=150+i*6.25
            if i%2==0:p.rect(x,y-3.0,89,6.1,FAINT)
            for cell,t in enumerate([k,f"{r['x']:.1f}",f"{r['y']:.1f}",item['nearest'],f"{item['housingGapM']:.1f}"]):
                p.label(x+[1,16,35,54,73][cell],y,t,3.08,INK,'No' if cell==0 else 'HZ','left')
    p.label(106,191,'两边都从图幅左上角量，单位 mm。',3.1,INK,'HZ','left')
    p.label(106,197,'东岸单板 X = 整图 X − 380。',3.1,INK,'HZ','left')
    p.label(106,203,'橙边对准正门，编号朝向以底图为准。',3.1,INK,'HZ','left')
    p.label(14,218,'距岸从楼心量至最近主河岸。住宅净距按两件底面外缘量算，再换成实景米。均为平面直线距离。',3.03,INK,'HZ','left',181)
    p.label(14,225,'Both distances use the printed plan. The first starts at the tower centre. The second uses the nearest residential footprint.',2.64,TEAL,'HZ','left',181)
    counts=[len(data['projectedAddressIntersections']['after'][str(h)])for h in (10,12,15)]
    call(p,237,'为何留出间距    /    Daylight check',[
        f'按北纬 23° 春分的简化地面投影，10 时、12 时、15 时与塔影相交超过 1 m² 的住宅地块依次有 {counts[0]}、{counts[1]}、{counts[2]} 处。',
        '仅计这 16 栋塔楼。结果用于解释楼间距和日照取舍，不能推断室内采光或实际降温。','在主网页按 V 可逐栋对照。更多位置、角度与距离见 Maps / Office-Moves.csv。'])
    p.end()


def main():
    f=OUT/'Assembly-Guide.pdf'
    p=Draw(f,(210,297))
    for fn in (one,two,three,four,five,six,seven):fn(p)
    p.c.save()
    pages=PdfReader(str(f)).pages
    assert len(pages)==7
    assert all(abs(float(q.mediabox.width)/mm-210)<.001 and abs(float(q.mediabox.height)/mm-297)<.001 for q in pages)
    text=pages[4].extract_text()
    assert all(key in text for key,_,_,_ in SECTIONS) and '50 mm'in text
    assert '356'in pages[0].extract_text()
    assert all(f'O{i:02}'in pages[-1].extract_text()for i in range(1,17))
    print('7 A4 sheets, rail key and all 16 office positions OK')


if __name__=='__main__':main()
