"""Short independent evidence booklet for the 1:1600 R3 classroom model."""
from guide import *
from connections import street_art,greenway,geometry,PINS
from paths import bank,RES
import csv,math
from itertools import combinations
from collections import Counter

D=OUT/'Planning'
M=read(D/'Mobility.json');P=M['cases'];A=read(D/'Access.json')
R=read(D/'RoadCheck.json');E=read(D/'Energy-Checks.json')['summary'];SUN=read(D/'Sunlight.json')
FILE=D/'R3-Field-Notes.pdf'
FOREST='#107055';OCHRE='#AC4E2B';DIM='#586F69';CLOUD='#F1F5F2'

def start(p,n,name,title,sub):
    head(p,n,title,sub,'R3   /   '+name)

def finish(p,n,source):
    p.line([(13,277),(197,277)],RULE,.27)
    line(p,13,284,source,2.88,SUB,157)
    p.label(197,284,f'R3     /     {n:02}   -   08',3.31,TEAL,'No','right')
    p.end()

def para(p,y,*content):
    for i,s in enumerate(content):line(p,13,y+7.12*i,s,3.48,TEXT,184)

def area(p,title,x,y,w,h,bounds):
    a,b,c,d=bounds
    assert abs((c-a)/(d-b)-w/h)<.01
    s=w/(c-a)
    # Crop in vector page space. The image itself is the approved site artwork.
    p.c.saveState();p.clip(x,y,w,h);p.c.translate(x-s*a,y+s*(570-b));p.c.scale(1,-1)
    p.c.drawImage(str(MAP/'Ground.png'),0,0,760*s,570*s)
    p.c.restoreState()
    p.rect(x,y,w,h,None,RULE,.17)
    p.label(x+w*.5,y+h+5.7,title,3.16,TEAL,'Bold',limit=w)
    return lambda a,b:(x+(a-bounds[0])*s,y+(b-bounds[1])*s)

def highlight(p,x,y,w,h,c=FOREST):
    p.rect(x-w*.5,y-h*.5,w,h,None,WHITE,1.1,1.23)
    p.rect(x-w*.5,y-h*.5,w,h,None,c,.6,1.23)

def route(p,g,x,y,w,h):
    a,b,c,d=g
    s=min(w/(c-a),h/(d-b))
    dx=x-s*max(24.,min(736-w/s,(a+c-w/s)*.5));dy=y+(h-(d-b)*s)*.5-b*s
    p.c.saveState();p.clip(x,y,w,h);p.c.translate(dx,dy);p.c.scale(s,s)
    fill(p,FRAME,'#EFF2E7')
    for v in SHAPES.values():fill(p,v,'#CCD9CA')
    for l,t,u,i in PATHS:p.line(list(l.coords),'#A0B3AE',t*.84)
    fill(p,WATER,'#A3D7DF');fill(p,ISLAND,'#94C287')
    for k in ('T2_L','T5_L','T3W','T3E'):fill(p,geometry(k),'#748989')
    p.c.restoreState();p.rect(x,y,w,h,None,RULE,.24)
    return lambda pt:(dx+pt[0]*s,dy+pt[1]*s)

def journey(p,where,label,lines):
    conv=route(p,where,13,53,184,89)
    for case,col,dash in lines:
        pts=[conv(q)for q in P[case]['path']]
        for u,v in pts:assert 13<u<197 and 53<v<142,(case,u,v)
        p.line(pts,WHITE,1.81)
        p.line(pts,col,.97,[2.3,1.11]if dash else None)
    for name,pos,dx,dy in label:
        u,v=conv(pos)
        p.line([(u,v),(u+dx,v+dy)],INK,.24)
        p.circle(u,v,.96,INK,WHITE,.22)
        p.rect(u+dx-5,v+dy-2.65,10,5.3,INK,r=.96)
        p.label(u+dx,v+dy,name,3.02,WHITE,'No')
    for x,(case,col,dash)in zip([14,106],lines):
        p.line([(x,149),(x+13,149)],col,.97,[2,1]if dash else None)
        title={'C4':'双桥开放','C4b':'封北桥，经南桥','S1':'岛桥开放','S1b':'闭岛，经南桥'}[case]
        line(p,x+16,149,f"{title}    {P[case]['meters']:,.1f} m",3.57,col,73,'Bold')

def opening(p):
    start(p,1,'现场核对   FIELD CHECK','先核版本，再固定模型','银溪平原    /    1∶1600 长边版    /    现场验收、运营情景与课堂演示')
    photo(p,1,13,52,184,101,True)
    sec(p,163,'印件沿用范围','R3 版与上一套 1∶1600 比较')
    table(p,170,[46,29,109],['类型','数量','处理方式'],[
        ['更改实体','4 件','只换 R3 第 08 盘的 T2W、T2E、T5W、T5E。'],
        ['只改摆位','25 件','两段 T3、20 亭、E1、E2 和 L18。按新图白框与落点放。'],
        ['原件原位','308 件','包括所有六栋公寓、16 栋办公楼、两座车桥的上下板。'],
        ['备用件','28 件','沿用原备件。装上板的正式件总数为 337。'],
    ],h=8.85)
    sec(p,224,'外廓依据与现场测量')
    para(p,233,'沿用组员记录中由老师发放或明确认可的两张实板。每张实测约 60 × 40 cm，误差约 1 cm。',
        '按长边相接约 80 × 60 cm。复量两张纸各 380 × 570 mm，中缝上下十字重合，50 mm 尺读数一致。',
        '项目书第 2 页与第 5 页的外廓上限不同。记录实际板材和成品尺寸，不能把这组实板视作通用尺寸豁免。')
    note(p,253,'演示口径   /   How to read the model','A model check verifies printed geometry. Traffic, staffing and power results are planning scenarios, not certifications.')
    finish(p,1,'依据    项目书第 2、5 页，组员实板确认与复测记录，Change-List.csv，Access.json。')

def clearance(p):
    start(p,2,'道路与桥   CROSSINGS','先拿掉引道看横道，再放回去','235 组白纹均未被引道接地面压住。12 组位于悬空投影下方，需清除桥洞里的临时支撑。')
    q=area(p,'J001   /   新版桥下路口',13,53,89,58,(303,280,347.5,309))
    highlight(p,*q(328.8,305.8),16,6.2)
    q=area(p,'东岸 09 号城铁墩   /   临水绕行',108,53,89,58,(205,189,249.5,218))
    highlight(p,*q(227.76,205.8),28,18.2)
    sec(p,127,'现场可以怎样查')
    step(p,1,137,'四个路口按 J001 至 J004 核对','测得最近白纹与实墙相距 1.30 mm。引道净空至少 4.75 mm，双层桥两板之间净距为 3.75 mm。')
    step(p,2,154,'J077 至 J080 是引道低端，需分时放行','白箭头表示主路双向交替，黄箭头表示匝道进出。最窄处折算 3.44 m。行人单独放行，短段不得停车等候。')
    step(p,3,171,'桥底和步道沿线按实物轮廓留空','T3W、T3E 退出车道 6.16、3.52 mm，岛内补线 6.52 mm。09 号城铁墩脚到绕行步道边缘约 2.51 mm。')
    sec(p,193,'无台阶接法示意','河岸  /  步行桥  /  岛面')
    p.rect(13,209,184,12,'#C7E6E7')
    for x in [13,148]:p.rect(x,204,49,17,'#C3D6AA')
    p.rect(61,204,88,2.6,INK)
    p.line([(17,203.8),(193,203.8)],TEAL,.62)
    for x in [62,148]:p.line([(x,201.3),(x,209.7)],GOLD,.45)
    p.label(37,214.4,'岸边坡口',3.26,INK,'Bold');p.label(105,214.4,'接缝找平，桥上设防护栏',3.19,INK,'Bold')
    p.label(172.5,214.4,'岛上步道',3.26,INK,'Bold')
    para(p,229,'上图表达将来设计的通行面。打印件为强度加厚，有可见台阶，不能把模型厚度当成真实高差。',
         '平面试走使用 4.8 × 2.1 m 小客车与 6 m 转弯半径，共 72 条轨迹。货车、消防车、净高与承重须另验。')
    note(p,251,'四条标线不能证明四条车道同时通行','The lower deck was checked for one test lane each way. At the ramp toes, traffic uses a shared lane in separate phases.',True)
    finish(p,2,'核对    Maps/Road-Proof.pdf、Crossings.csv、Movements.csv、Gates.csv 和 KeepClear.csv。')

def emergency(p):
    start(p,3,'医疗保障   EMERGENCY','医院在东岸，西岸怎样接续急救','车行从住宅门前的接入点出发，经地面道路或上层引道，终点设在 C4 的急诊回车道。两座车桥均按整座关闭测试。')
    journey(p,(264,98,666,408),[('A02',P['C4']['path'][0],-9,-4),('C4',P['C4']['path'][-1],7,-5),
        ('T2',(316,245),-10,0),('T5',(590,309),10,1)],
        [('C4b',OCHRE,True),('C4',FOREST,False)])
    table(p,158,[48,33,35,34,34],['桥梁条件','可到 C4','需绕行','多走 ≥300 m','最远路程'],[
        [name,str(t['reachable'])+' 户',str(t['detours'])+' 户'if key in ('north','south')else'—',
        str(t['over300'])+' 户'if key in ('north','south')else'—',f"{t['longest']:,.1f} m"]for name,key in [
            ('开放','open'),('关闭 T2','north'),('关闭 T5','south'),('双车桥关闭','both')]for t in [M['stats'][key]]],h=8.69,align=(1,2,3,4))
    sec(p,211,'两座车桥均关闭时','仅剩东岸 242 户有图内车行路线')
    para(p,220,'W1 设在银溪站前，预留急救物资、通信和备用电。西岸 358 户可达 W1，A02 至此约 301 m。',
         '由 W1 向西岸边界 XW 行驶约 543 m。图外接收医院、车辆、人员与通信协议落实前，不能承诺转诊时间。',
         'C4 急救车从支路 28 进出。后勤经支路 33 的另一入口，与 C3 羁押所用车分开。接入点实际转弯需实测。')
    note(p,251,'演示动作    在“规划”中关闭两座车桥，再点“改去 W1”','Both road bridges are closed. All 358 west-bank homes can reach the proposed first-aid post, but not the hospital by road.')
    finish(p,3,'数据    Mobility.json、Journeys.csv。米数含端部接入，未计排队、灯时、室内路径和图外路程。')

def schools(p):
    start(p,4,'上学与公交   SCHOOL ACCESS','关岛后，如何从公寓走到小学','步行按可用铺面、标记过街和校门接线计算。经车桥时，预设下层暂停机动车并由人员引导。')
    journey(p,(224,182,800,504),[('A03',P['S1']['path'][0],-10,-2),('S1',P['S1']['path'][-1],10,-3),
        ('T3',(420,294),-10,0),('T5',(590,309),10,-1)],
        [('S1b',OCHRE,True),('S1',FOREST,False)])
    sec(p,161,'过街与接送分开','K1 小学   /   K2 初中   /   K3 高中')
    para(p,170,'日常由 A03 步行，经 J053 的两处过街线进入东岸绿道。过岛后沿西岸步道走到 J019，从 J020 转去小学。',
         '关岛改走南桥，经 J056、J004、J003 和 J023。严禁车辆走 T3。自行车在桥头下车推行。',
         '1,650 人时按学龄占 17%、小初高按 2∶1∶1 估计，约需 141、71、71 席。按 150、90、90 席试算，',
         '若增至 2,050 人，小学至少缺 25 席。扩建前按实际名册与到校时间核算，并错开 S1 和 S2 接送。')
    sec(p,204,'新增的两对站位能缩短多少步行路程')
    table(p,211,[51,39,45,49],['从门口到站点','20 座原类型站亭','加入 V1 和 V2','减少'],[
        [t,f"{P[k+'old']['meters']:.1f} m",f"{P[k+'bus']['meters']:.1f} m",f"{P[k+'old']['meters']-P[k+'bus']['meters']:.1f} m"]for k,t in [('C4','医院 C4'),('S3','高中 S3')]],h=8.6,align=(1,2,3))
    line(p,13,243,'3,420 个截面逐一核对。每处绿带净宽 1.68 m，橙色上车区 1.82 × 2.59 m，候车、转向和班次仍需试行。',3.23,SUB)
    note(p,251,'增设 6E 后 600 户均可在 400 m 内走到模型站点','Four signed stops serve the proposed shuttle. Walking distance does not include waiting, riding or transfers.')
    finish(p,4,'数据    Stops.csv、Journeys.csv。用三角网边中点近似步行路线，计入口短线。不能替代无障碍验收。')


def daylight(p):
    start(p,5,'能源组合   ENERGY MIX','风机迎南风，光伏低边朝南','两件均转到 94.5°，在图上朝右略偏上。三台风机是同一件 E1，E2 有九组板，另一处光伏在初中 S2。')
    photo(p,8,13,53,89,56);photo(p,9,108,53,89,56)
    p.label(57.5,115,'E1、E2 与 G1 同区布置',3.37,TEAL,'Bold')
    p.label(152.5,115,'城铁的深蓝隔音屏不计入发电',3.37,TEAL,'Bold')
    sec(p,128,'用 35 组太阳位置比对地面光伏','每格表示被其他印件遮住的面积百分比')
    for x,k,name in [(13,'former-E2','调整前'),(108,'E2','调整后')]:
        obj=SUN[k]
        line(p,x,138,f"{name}    平均 {obj['meanPct']:.2f}%    最高 {obj['maxPct']:.1f}%",3.24,INK,89,'Bold')
        for i,deg in enumerate([135,150,165,180,195,210,225]):p.label(x+17.5+10.77*i,146,str(deg)+'°',2.78,INK,'No')
        for j,alt in enumerate([60,45,35,25,15]):
            y=150+j*7.2
            p.label(x+5.7,y+3.4,str(alt)+'°',2.89,INK,'No')
            for i,a in enumerate([135,150,165,180,195,210,225]):
                v=next(t['shade']for t in obj['samples']if t['alt']==alt and t['az']==a)
                u=x+12.4+i*10.77
                fill='#E6F1E7'if v<.05 else'#B9DCC7'if v<=7 else'#74B6A2'if v<=17 else'#368578'if v<=25 else'#0F584F'
                p.rect(u,y,10.38,6.91,fill)
                p.label(u+5.19,y+3.4,f'{v:.1f}',2.85,INK if v<=17 else WHITE,'No')
    para(p,193,'列是从正北顺时针量的太阳方位角，行是高度角。新址最差的方向是方位 210°、高度 15°。',
         '平均遮挡下降，最差角度却略升。两档抽样都未看到其他印件挡住 S2，但未计树冠、天气、转子运动和自遮挡。')
    sec(p,214,'核算面积，保留四类能源')
    para(p,223,'地面 E2 底座 1,215 m² × 假设覆盖率 28% × 0.20 kW/m² = 68.04 kWp。S2 有 144 m²，折算 28.80 kWp。',
         '合计 96.84 kWp。E2 蓝色投影 784.08 m² 只用于另一种情景。S3、站亭自用光伏和旧五片光伏不重复计入。',
         'E1 为风电，E2 为太阳能，E3 为微型核电候选点，E4 为天然气热电联产。G1 只配电。')
    note(p,251,'日照实验无法单独给出年发电量','Average obstruction fell from 15.0% to 2.45%, but the worst tested direction rose to 39.4%. This is not an annual yield estimate.')
    finish(p,5,'数据    Sunlight.csv。每个向上组件三角面分别取 484、1,764 个样本，按水平投影面积加权。')

def dispatch(p):
    start(p,6,'电力与韧性   ENERGY SECURITY','19 时少的 150 千瓦从哪里来','1,650 人的课堂用电情景。未干预时，19 时用电需求 2,000 kW。风电出力 100，光伏为 0，E3 配额 800，燃气上限 950。')
    vals=[('E1   100',100,'#448F85'),('E3   800 kW',800,'#406283'),('E4   950 kW',950,'#AA6433'),('150',150,'#B9382E')]
    line(p,13,56,'基准晚峰    /    原始负荷 2,000 kW',3.62,INK,162,'Bold')
    x=13.
    for label,v,c in vals:
        length=184*v/2000
        p.rect(x,62,length,16,c)
        p.label(x+length/2,70.2,'100'if v==100 else label,3.3,WHITE,'No',limit=length-1.)
        x+=length
    line(p,13,85,'红色部分为缺电。17 时起的三个小时分别缺 20.5、148.1、150.0 kW，合计约 318.6 kWh。',3.32,OCHRE)
    sec(p,97,'模型中怎样处理','选“规划”中的能源调度，按小时检查')
    step(p,1,108,'先问哪些用电能提前','假设商场和办公楼能提前制冷。18、19 时各挪 100 kWh 到 12、13 时，日需求不变。需核设备和租户意愿。')
    step(p,2,125,'把共享电池和医院专储分开','BG 和 BC 分别预留 300 kWh、150 kW。共享电池从空电起算，医院专储预充满。19 时共享放电 50 kW。')
    step(p,3,142,'停电时只承诺情景内的医院关键负荷','假设能独立切换，60 kW × 4 h = 240 kWh，考虑单程效率需预存约 253 kWh。反复停电还要补能。')
    opts=[('base','基准，未移峰或储能'),('shift','只移峰'),('plan','移峰与双储能'),('outage','G1 晚间停运四小时'),
          ('noE3','E3 全天无配额'),('growth','增长至 2,050 人'),('contract','增长并约定互济')]
    table(p,157,[69,38,41,36],['首个模拟日','19 时缺口 kW','日缺电 kWh','医院缺电 kWh'],
          [[title,*[f"{E[k][0][t]:,.1f}"for t in ['gapAt19KW','missing','criticalGap']]]for k,title in opts],h=8.29,align=(1,2,3),emph=(3,))
    para(p,232,'无风、低光、连续晚间停电时，专储第二晚仍差 112.15 kWh。假设 E4 在凌晨多发 266.67 kWh 可补足。',
         '互济按 17 时起、最多 220 kW 假设。若 18 时才开始，增长情景仍差 4.88 kWh。尚无合同或实测容量。')
    note(p,251,'三日平衡不代表全年保供','Storage and load shifting close the 150 kW evening gap on a normal test day. Outages still disrupt supply.',True)
    finish(p,6,'数据    Energy.html、Energy-Hourly.csv，27 个情景共 1,944 小时。医院栏仅计 60 kW 关键负荷。')

def water(p):
    start(p,7,'防灾与邻城   FLOOD AND SERVICES','先撤岛，再决定谁来接收和补给','岸线 50 m 观察带涉及 334 户。筛查只量住房外框到常水线的距离，不代表洪水一定达到这些住宅。')
    sec(p,56,'从通报到清场','两岸分别集合，不把人送回岛上')
    step(p,1,67,'情景触发与停用','收到洪水预警、现场水位逼近步道或发现漂浮物堵塞时，公园值班人员先停放行、查岛亭与码头。')
    step(p,2,84,'就近离岛并逐项确认','沿可用的 T3 撤向最近安全岸，复核岛上人数。再关闭 P1、T3、Q1，不派人逆行穿涉水路。')
    step(p,3,101,'同岸清点与交接','西岸 W2 距常水线约 251 m，东岸 E5 约 80 m。两处均须查高程、回水、救援通道和容量，再决定能否使用。')
    sec(p,119,'把雨量换算成待处理的水量')
    paved=street_art()[2].area*2.56
    table(p,126,[74,55,55],['估算对象','30 mm 降雨','60 mm 降雨'],[
        [f'车行道约 {paved/10000:.2f} ha',f'{paved*.03*.9:,.0f} m³',f'{paved*.06*.9:,.0f} m³'],
        ['1,000 m² 路面分区','27 m³','54 m³'],['0.15 m 有效水深所需面积','180 m²','360 m²']],align=(1,2),h=8.34)
    para(p,167,'按 0.90 径流系数试算，仅取主路地面。P4、P5 设置路缘口、沉砂、植草沟与可检查溢流口。',
         '超量径流避开学校、C4、G1 和集合点。用高程与土壤资料定向，不能把碎片绿地都算作可用池容。')
    sec(p,188,'跨界责任与停电预案')
    para(p,197,'供水按 150 L/人·日、另加 20%，污水按供水量的 80% 试算。1,650 人约需 297 和 237.6 m³/日。',
         '若容量为 330 与 255 m³/日，2,050 人将分别缺 39 和 40.2 m³/日。先谈图外处理、停泵备用和隔离阀。',
         'F1、F2 合计 8,967 m²，保留田侧草带。上游、设施下游和出境口同步采水样，异常先通知下游再复测。',
         'E4 和 B3 车行入口分开，事故水先围控。医疗、工业废物分运。B1 冷链与 M04 提货不按本地收成抵扣。',
         'E3 离常水岸约 60 m、球场 111 m、高中 148 m。保留候选与区域供电两案，未核场址和应急安排前不承诺投运。')
    note(p,251,'通行距离与真实避险能力要分开','Check flood levels, routes and receiving capacity before using these sites. The 50 m band guides surveys.')
    finish(p,7,'核对    Teams/Display-A4.pdf 第 2–3 页，Mobility.json 和住址外轮廓。模型未提供洪水位、土壤或实测流量。')

def spaces(p):
    start(p,8,'住房与运营   HOUSING AND JOBS','房子如何住，办公楼何时启用','下图是功能分区草案，实际门窗和楼梯仍需另做建筑平面。图示不作为结构、消防或居住合规证明。')
    schemes=[('独栋    7.2 × 9 m',7.2,[('起居','厨房'),('卧室','卫生间')],['家庭 2–8 人。两层按 82% 净率','8 人约 13.3 m²/人。']),
             ('联排    5.4 × 9 m',5.4,[('起居','厨房'),('卧室','卫浴')],['家庭 1–4 人。同样假设下','4 人约 19.9 m²/人。']),
             ('公寓    每层 5 户',12,[('楼梯 A','楼梯 B'),('住宅','等候区')],['每栋 10 层、50 户，规划两处','独立楼梯和辅助疏散点。'])]
    for j,(name,width,rooms,notes)in enumerate(schemes):
        x=13+62.6*j;cx=x+29.3;w=width*4.0
        p.rect(x,51,58.6,76,CLOUD,r=1.6)
        p.label(cx,58.6,name,3.52,TEAL,'Bold')
        def room(x,y,w,h,name,shade):
            p.rect(x,y,w,h,shade,TEAL,.19)
            p.label(x+w/2,y+h/2,name,2.65,INK,'Bold',limit=w-.64)
        if j<2:
            # Two floor diagrams, common circulation band and stair on both levels.
            for floor in [0,1]:
                w=width*3.42
                x0=cx+(-14 if floor==0 else 14)-w*.5
                p.label(x0+w/2,64.3,'首层'if floor==0 else'二层',2.68,INK,'Bold')
                ratio=.5 if floor and not j else .59
                room(x0,68,w*ratio,11,'卧 1'if floor==0 and j==0 else '餐厅'if floor==0 else'卧 2',MINT)
                room(x0+w*ratio,68,w*(1-ratio),11,'厨'if floor==0 else '卧 4'if not j else'卫',MINT if floor and not j else SAND)
                room(x0,79,w,5.5,'过厅',WHITE)
                room(x0,84.5,w*.59,14.28,'起居'if floor==0 else'卧 3'if j==0 else'卧 1',MINT)
                room(x0+w*.59,84.5,w*.41,7.14,'梯',SAND)
                room(x0+w*.59,91.64,w*.41,7.14,'储物'if j and floor else'卫',SAND)
                if floor==0:
                    for a,b in [(x0+w*.30,68),(x0+w*.3,98.78)]:
                        p.line([(a-1.66,b),(a+1.66,b)],GOLD,.91)
                else:p.line([(x0+w*.22,68),(x0+w*.48,68)],BLUE,.78)
        else:
            x0=cx-23
            for u in range(3):room(x0+46*u/3,66,46/3,14,'0'+str(u+1),MINT)
            room(x0,80,46,5.5,'双向走廊',WHITE)
            for u in range(2):room(x0+8+u*15,85.5,15,12,'0'+str(u+4),MINT)
            for u in (0,1):
                a=x0+38*u
                room(a,85.5,8,7,'梯 A'if not u else'梯 B',SAND)
                room(a,92.5,8,5,'等候',WHITE)
                p.line([(a+2,97.5),(a+6,97.5)],GOLD,1.)
            p.label(cx,102,'每层两端分设保护楼梯',2.76,INK,'Bold')
        for n,s in enumerate(notes):p.label(cx,111+n*6.4,s,3.04,TEXT,'HZ',limit=55)
    para(p,135,'橙色标出疏散方向，蓝色标出二层救援窗候选处。沿路侧优先用厨房、卫浴等缓冲噪声。卧室需另核净面积。',
         'A02、A06 预留消防到达面，逐层确认楼梯间、无障碍等候区、断电协助和地面集合点。不可把电梯作为唯一出口。',
         'L18 的 R073 接到 L19 后，联排仍是 100 户。部分临引道和铁路的房屋要另测昼夜噪声、振动与冬夏日照。')
    sec(p,163,'分期启用，避免把所有楼同时算满')
    table(p,170,[47,43,94],['每栋在岗人数','16 栋合计','示例对照，1,650 人 × 48% = 792 人'],[
        ['25 人','400 人','还须为工业、酒店、学校与医院留人。'],
        ['50 人','800 人','与假设本地劳动人口相近，并不代表就业平衡。'],
        ['100 人','1,600 人','核外来通勤、出租率和高峰公交。']],h=8.44)
    para(p,212,'先用站前 O01、O16 和沿街商铺。按月比较空置、客流和出行方式，再决定下一批开放量。',
         '以房租和水电占家庭收入 30% 作筛查，同时列公交月票成本。另计桥梁养护、班次、备用电和水处理费用。',
         'B1 先试可移路缘与树池，装卸错开接送。J018–019 保留，记录队尾、转弯冲突、停留人数和日照下的温度。',
         '未开展实测前，不声称改善幅度。演示时说明哪些来自实物、哪些来自假设，并用自己的话说明取舍。')
    note(p,251,'从可核对的地点解释规划意图','Open O01 and O16 near the station first. Check rents, trips and occupancy before putting the other offices into service.')
    finish(p,8,'依据    模型外形和课程户数。参考 U.S. Access Board 第 3 章、EPA Smart Growth 与原审查第 17 页。')

def run():
    p=Page(FILE,(210,297));p.c.setTitle('Silverville R3   /   现场复核与规划答辩')
    for page in [opening,clearance,emergency,schools,daylight,dispatch,water,spaces]:page(p)
    p.c.save()
    pdf=PdfReader(str(FILE))
    assert len(pdf.pages)==8
    for n,q in enumerate(pdf.pages,1):
        dim(q,210,297)
        assert 'R3'in q.extract_text(),n
    print('Eight evidence pages checked')

if __name__=='__main__':run()
