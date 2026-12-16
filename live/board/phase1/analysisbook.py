"""Classroom discussion and negotiation sheets, from the browser's model outputs."""
import json
import math
from plan import TEMP, PARTS, footprint, prepare
from maps import PDF, ground
from drawing import Book, fit, paragraph, arrow, INK, WHITE, TEAL, BLUE, WASH, LINE, MUTE, SAND, RUST

def link(p,x,y,text,url,width=60):
    fit(p,x,y,text,width,3.05,'bold',BLUE)
    p.c.linkURL(url,(x,y-4,x+width,y+1),relative=1,thickness=0)

def opening(p,d):
    a=d['snapshots']['base']
    l,e,g,t=[a[k] for k in ('land','electric','goods','roads')]
    p.head('先问城市能服务多少人','住宅固定 600 户。独栋、联排、公寓户均分别按 4、2.5 和 2 人试算。下面的容量均为课堂假设。','PHASE ONE','承载力核对')
    for j,(n,label) in enumerate([(f"{l['pop']:,} 人",'情景人口'),(f"{l['per']:.1f} m²",'人均可用居住面积'),
        (f"{e['at19']['missing']:.0f} kW",'19 时供电缺口'),(f"{g['need']/1000:.2f} t",'每日食物采购')]):
        x=12+47*j
        p.rect(x,44,45,24,WASH)
        p.text(x+3,54.7,n,5.5,'bold',TEAL)
        p.text(x+3,62,label,3.15,'cn',INK)
    p.section(81,'同一套房子，增加入住人数后会怎样？','按户均假设对照')
    rows=[]
    for name,k in [('首期','base'),('入住增加','growth')]:
        b=d['snapshots'][k];s=b['land'];h=b['electric']['at19']
        rows.append([name,str(s['pop']),f"{s['per']:.1f} m²",f"{h['need']:,.0f} kW",
                     f"{b['goods']['water']:.0f} m³",f"{s['seats'][0]['need']:.1f} 人"])
    p.table(88,[33,23,32,35,31,32],['情景','人口','人均可用','19 时用电','每日供水','小学需求'],rows,h=11.5)
    paragraph(p,12,128,'入住增加时，三类住宅分别住 5、3 和 2.5 人。小学若只有 150 个学位，需要补约 25 个。优先核实扩班能力和学生年龄分布，再考虑动用西北草地。',185,3.4,5.5)
    p.section(151,'把问题带到模型旁','按现场顺序查四处')
    p.table(158,[40,62,84],['观察点','要核实什么','怎么做'],[
        ('T2 和 T5','四车道会堵在桥上吗？','先看桥头绿灯、出口与校门。按第 2 页试改车流'),
        ('G1 和 C4','白天有余电，晚间为何仍缺？','用第 3 页逐小时核算，医院专用电量单独保留'),
        ('B1 和两岸街铺','断路几天后缺哪种食物？','先核实库存和冷链，再谈跨城分拨'),
        ('西北 P6 与河岸','扩建会牺牲哪些公共空间？','保留公园和步道，预留地先开放，再按需求决定')],h=13,fs=3.18)
    p.note(227,'把案例变成可以检验的提案','真实城市案例见第 4 页。第 5 页核算住宅、食水与雨洪，第 6 页可以拿去跟邻组谈。来源与关键计算口径在第 7 页。')
    p.note(252,'互动复核','打开 Silverville-Capacity.html，在“调整假设”改变人数、班次、发电、库存及互助上限。导出含输入的逐时表，方便同学复算。',True)
    p.foot('首期试算    /    学校、供水、冷链、储能与跨区供电条件均待核实。')

def transit(p,d):
    p.head('四条车道，三个可能的瓶颈','桥头信号、单车道出口和校门落客分开核算。T2、T5 各为双向四车道，两座 17 mm 木桥连无车公园。','TRANSPORT','早高峰一小时')
    p.section(48,'过河看目的地','A03 去市政厅，步行可走岛，驾车要绕桥')
    j=d['examples'][1]
    p.c.saveState()
    p.c.translate(12,54);p.c.scale(.36,.36);p.c.translate(-221,-218)
    p.c.clipPath(p.path([(221,218),(521,218),(521,407),(221,407),(221,218)]),stroke=0,fill=0)
    ground(p)
    for b in PARTS.values():
        p.polygon(list(footprint(b).exterior.coords),WHITE,MUTE,.4)
    for typ,col in [('car',RUST),('ped',TEAL)]:
        pts=j[typ+'Path']
        p.line(pts,WHITE,5);p.line(pts,col,2.8)
        for pt in (pts[0],pts[-1]):p.dot(*pt,4,INK,WHITE,.6)
    for x,y,i in [(295,292,'A03'),(468,281,'C1'),(380,258,'T3'),(380,349,'T5')]:
        p.text(x,y,i,8,'num',INK,'center')
    p.c.restoreState()
    for idx,(k,name,c,label,t) in enumerate([('ped','步行',TEAL,'河心公园','foot'),('car','驾车',RUST,'南桥','auto')]):
        y=60+idx*29
        p.line([(126,y),(135,y)],c,1.3)
        p.text(138,y+1.2,name+'经'+label,3.5,'bold',c)
        p.text(126,y+10,f"{j[k][0]:.0f} m，约 {j[t]:.1f} 分钟",4.1,'bold',INK)
    paragraph(p,126,112,'驾车包含停车、过桥附加时间。时间均为估计。',72,3.05,4.7)
    p.section(136,'18 m 桥面横断面','按 10 倍示意，纸样在 Water 第 5 页')
    p.c.saveState();p.c.translate(15,142)
    for x,w,c in [(0,18,'#ECDCB6'),(18,6,'#91B6A0'),(24,132,'#647B80'),(156,6,'#91B6A0'),(162,18,'#ECDCB6')]:p.rect(x,0,w,15,c)
    for x in (57,90,123):p.line([(x,.5),(x,14.5)],'#FEE89D'if x==90 else WHITE,.48,None if x==90 else [3,2])
    for j,x in enumerate([40.5,73.5,106.5,139.5]):
        arrow(p,x,12 if j<2 else 3,x,3 if j<2 else 12,WHITE,.68,2.1)
        p.text(x,20,'3.3 m',3.25,'num',INK,'center')
    for x in [9,171]:
        p.text(x,8.8,'步道',3.1,'bold',INK,'center')
        p.text(x,20,'1.8 m',3.1,'num',INK,'center')
    p.c.restoreState()
    p.text(105,169,'两条绿色隔离带各 0.6 m。模型桥面宽 15 mm，行车部分 11 mm。',3.15,'cn',MUTE,'center')
    rows=[]
    for k,name in [('base','首期'),('rush','邻城车流增加'),('storm','北桥封闭')]:
        r=d['snapshots'][k]['roads'];b=r['worst'];q=r['bays']['K1']
        rows.append([name,'南桥向东',f"{b['peak']:.0f}",f"{b['peak']/b['before']:.0%}",f"{b['ratio']:.0%}",f"{q['arrivals']:.1f} / {q['capacity']:.1f}"])
    p.table(177,[34,25,28,29,29,41],['情景','最忙方向','折算车流','原双车道','四车道','K1 到达 / 容量'],rows,h=10.1)
    paragraph(p,12,225,'按最忙 15 分钟折算每小时车流。首期每向桥面 3,230、桥头约 1,357、下游出口折合约 1,468 辆/时。加宽能提高余量。高车流情景下，西校区 15 分钟仍可能多到约 10 辆，应分年级错峰。',185,3.2,5.15)
    p.note(249,'从住宅查到站点','14 个站点位置，U1 经北桥，U2 经斜街，U3 经南桥。首期户均走约 113 m 到最近站。最忙的 U3 从高中往西校区，15 分钟约 13 人，假设可用 54 个位置。')
    p.foot('课堂容量为假设流量下的筛查。每户可在“通勤与桥梁”页查看步行、候车和驾车路线。')

def demand(p,d):
    e=d['study']['original']
    p.head('正午有余电，晚间仍需补电','蓝绿黄为可用风光核，棕色为实际燃气调度。深线是用户需求。两侧都以一小时平均功率计。','POWER BALANCE','首期 · 未签约')
    left=28;dx=6.9
    def y(v):return 122-v*.022
    for v in range(0,3201,800):
        p.line([(left,y(v)),(194,y(v))],LINE,.22)
        p.text(25,y(v)+1,str(v),2.7,'num',MUTE,'right')
    p.text(13,46,'kW',2.9,'num',INK)
    pts=[]
    for a in e['rows']:
        x=left+(a['h']+.5)*dx
        total=0
        for k,c in [('nuclear','#4075A6'),('wind','#358B7B'),('pv','#E1A339'),('gas','#956647')]:
            val=a[k]
            if val>.01:p.rect(x-2.5,y(total+val),5,val*.022,c)
            total+=val
        if a['missing']>.01:p.rect(x-2.5,y(a['need']),5,a['missing']*.022,'#D74221')
        if a['h']%3==0 or a['h']==23:p.text(x,127,str(a['h'])+' 时',2.75,'cn',MUTE,'center')
        pts.append([x,y(a['need'])])
    p.line(pts,WHITE,1.15);p.line(pts,INK,.62)
    for j,(label,c)in enumerate(zip(['核电份额','风电','光伏','天然气','需求','缺口'],['#4075A6','#358B7B','#E1A339','#956647',INK,'#D74221'])):
        p.rect(24+j*28,133,5,3,c);p.text(31+j*28,135.7,label,3,'cn',INK)
    p.section(148,'同样的日照，试四个办法','除最后一行外，均不含医院专用储能')
    rows=[]
    for k,name in [('original','不加措施'),('shift','只预冷'),('storage','只用公用电池'),('import','只靠跨城互助'),('protect','预冷并分设储能')]:
        v=d['study'][k]
        rows.append([name,f"{v['at19']['missing']:.0f}",f"{v['total']['missing']:.1f}",f"{v['total']['spill']:,.0f}",
                     f"{v['total']['buy']:.1f}",f"{v['backupHours']:.1f}"])
    p.table(155,[37,30,29,31,30,29],['首期试验','19 时缺 kW','日缺 kWh','未用 kWh','调入 kWh','备用 h'],rows,h=8.75)
    paragraph(p,12,215,'预冷把 18、19 时各 100 kWh 移到正午两小时。公用电池按 600 kWh / 300 kW。分设方案按 800 kWh / 300 kW，医院独占 35% 的能量与功率，关键设备按 60 kW。',185,3.32,5.4)
    p.note(232,'能量不能重复计算','公用仓从空开始，医院仓事先充满。充放往返效率假设 90%。医院约可独立供电 4.4 小时，需经独立回路与设备验证。')
    p.note(255,'再做一次不利天气试验','若日照只剩 20%、无风且 E3 在 18–21 时检修，即使有预冷和分设储能，全天仍缺约 3.64 MWh。需另谈可用备用和分级减载。',True)
    p.foot('本页对照不构成投建建议。未测设备、实际负荷、真实气象和配网参数，不能承诺供电可靠性。')

def cases(p,d):
    p.head('真实城市怎样处理供电时差','四个案例各取一条有来源的做法。右侧链接可打开原始资料，银溪平原的数字另按本城假设计算。','CASE STUDIES','电力与协作')
    for j,b in enumerate(d['sources'][:4]):
        y=45+56.4*j
        p.line([(12,y),(198,y)],TEAL,.36)
        p.text(12,y+7,b['place'],3.4,'bold',TEAL)
        p.text(12,y+16,b['title'],4.65,'bold',INK)
        p.text(198,y+16,b['spec'],4.05,'bold',BLUE,'right')
        link(p,170,y+7,'来源 ['+str(j+1)+']  打开',b['url'],28)
        paragraph(p,12,y+24,b['story'],185,3.28,5.2,MUTE)
        p.rect(12,y+34,186,18,WASH,r=1.3)
        p.text(16,y+41,'本城应用',3.15,'bold',TEAL)
        paragraph(p,39,y+41,b['apply'],155,3.1,4.9,INK,limit=3)
    p.foot('案例项目方或主管机构公开信息。不同城市的负荷、气候、成本与监管条件各异。')

def quality(p,d):
    l=d['snapshots']['base']['land'];g=d['snapshots']['base']['goods']
    p.head('人均值容易漏掉什么？','住宅看户型与入住人数，物资看中断天数，排水看下游要承担的变化。全页共用 1,650 人的首期情景。','DAILY LIFE','户型与供应')
    p.section(48,'每类住宅分别核算','可用面积仅为估算，不含庭院')
    rows=[]
    for h,title,people,worst in zip(l['homes'],['独栋','联排','公寓'],[4,2.5,2],[8,4,4]):
        rows.append([title,str(h['count']),str(h['floor']),f"{h['perHome']:.1f} m²",str(people),f"{h['per']:.1f} m²",f"{worst} 人时 {h['perHome']/worst:.1f} m²"])
    p.table(55,[21,18,17,30,27,30,43],['类型','户数','层数','每户可用','户均人数','人均可用','满住压力测试'],rows,h=10.4)
    paragraph(p,12,103,'低层按 82% 可用，公寓扣除公共空间后按 76% 可用。公寓每层 5 户。独栋最多 8 人和联排最多 4 人来自项目书，公寓住 4 人是另设情景。目标 25 m²/人仅供比较。',185,3.2,5.35)
    p.section(124,'不把没有落实的粮源计入本地产量','干粮 0.4 kg、鲜食 0.9 kg / 人·日')
    p.table(131,[35,32,36,32,51],['物资','日需求','假设可用量','支撑时长','完全中断 3 天后'],[
        ('干粮','660 kg','5,000 kg','7.6 天','余 3,020 kg'),
        ('鲜食','1,485 kg','3,200 kg','2.2 天','缺 1,255 kg'),
        ('应急净水','24.75 m³','60 m³','2.4 天','缺 14.25 m³')],h=10.5)
    paragraph(p,12,179,'预计每天 2.145 吨食物，按每车有效载重 2 吨至少两车次。北口进 B1，东口进 M03，B1 拟留 100 m² 周转区。按存量和假设堆放密度估计需约 68 m²。须核实承重、保质期、冷链和备用电源。',185,3.2,5.25)
    p.section(203,'水向南流，工程影响可能出现在邻城','应急净水参考 WHO [5]')
    paragraph(p,12,213,f"平日按每人生活用水 150 L，再加 20% 公建用水，共 {g['water']:.0f} m³/日，按 80% 回流估计污水 {g['waste']:.1f} m³/日。净水与污水处理上限暂设 330、255 m³/日。没有协定时不能预支邻城能力。",185,3.24,5.25,INK)
    p.note(235,'两条桥头引道加宽后','陆上硬化范围比原图约增加 4,366 m²。30 mm 降雨下，若径流系数由 0.25 增至 0.90，新增径流约 85 m³。RG1、RG2 约 885 m²，暂按七成可蓄深 0.15 m，几何容积约 93 m³。')
    paragraph(p,12,264,'建议分散截留清洁雨水，车行道初期雨水与工业废水另行处理。补测洪水位、土壤渗透率、泵站能力和雨强后再定设施尺寸。',185,3.17,5.1)
    p.foot('食品重量是物流情景，无法代替营养评估。15 L/人·日只用于应急，医疗和消防另计。')

def peers(p,d):
    p.head('银溪平原与邻城互助提案','把这一页带去找邻组，双方各填自己能保证的数量。不要把一份备用量同时答应给多座城市。','DISTRICT','待协商，未签约')
    p.rect(12,44,85,69,WASH)
    for j,(x,y,t) in enumerate([(29,59,'西北山地'),(54,70,'中部湖区'),(80,57,'银溪平原'),(29,89,'西南片区'),(54,101,'南部河口'),(80,85,'东南河谷')]):
        p.rect(x-10.5,y-5,21,10,TEAL if j==2 else WHITE,r=1.5)
        p.text(x,y+1.13,t,3.05,'bold',WHITE if j==2 else INK,'center')
    arrow(p,80,64,80,78,BLUE,.68)
    p.text(83,72,'水',2.7,'bold',BLUE)
    arrow(p,67,79,67,58,TEAL,.6)
    p.text(64,70,'风',2.7,'bold',TEAL,'right')
    p.text(104,50,'水向南，风向北',4.3,'bold',TEAL)
    paragraph(p,104,59,'六个位置按老师本年度地图重绘。本城在右上角。其他方位名称仅为讨论方便。先和东南组核对水系和取水口，再约定排水、施工和预警。',93,3.16,5.1,INK,5)
    paragraph(p,104,86,'发电、粮源、互联和交通条件须向各组询问。风向北时还要检查北侧图外地区。',93,3.16,5.1,MUTE,4)
    p.section(126,'可供讨论的交换条件','所有数字按全城合计，双方另填成交量')
    p.table(133,[30,75,81],['议题','银溪平原可提供','希望对方提供或确认'],[
        ('电力','09–16 时，试送最多 350 kW，共 2.45 MWh','18–19 时需 148.1 kW，19–20 时需 150 kW'),
        ('食物','B1 合并订单，两岸街铺协助分拨','常规共 2.145 t/日。断路时试谈 0.8 t/日替代量'),
        ('通勤','协调换乘与错峰收货，避开学校门口','通勤最忙 15 分钟需约 62 个对外列车席位'),
        ('水系','分享水位与施工通知，优先截流和处理','核对取水时段、出水口和预警联系人')],h=11.5,fs=3.08)
    p.note(193,'先验证再签','上述外送依赖日照、G1、联络线与邻城需求。每日替代量暂按原食物配比。若对方也在经历同一场风暴，须重新确认能否交付。',True)
    for j,text in enumerate(['伙伴组与联系人','物品或功率、数量上限及交付时段','交接路线、费用和双方确认方式','减供条件、通知时间及备选措施']):
        y=227+13*j
        p.text(12,y,text,3.25,'bold',INK)
        p.line([(17+len(text)*3.25,y+.6),(198,y+.6)],MUTE,.22)
    p.foot('在互动页“邻城互助”下载提案文本和逐小时限额表。协议上限不代表已落实的供应。')

def references(p,d):
    p.head('资料来源与复核办法','参考资料可点击。课堂地图、评分表和学生信息不随包转发。报告中应说明哪些是假设，哪些源自公开案例。','REFERENCES','口头与书面引用')
    y=47
    for j,b in enumerate(d['sources']):
        p.text(12,y,'['+str(j+1)+']',3.1,'num',TEAL)
        end=paragraph(p,21,y,b['cite'],151,2.96,4.75,INK,4,'en')
        link(p,177,y,'打开原文',b['url'],18)
        p.line([(12,end+3.1),(198,end+3.1)],LINE,.21)
        y=end+9
    assert y<=163,y
    p.section(163,'怎样从图上复算','使用同一版总图和 24 小时表')
    notes=[
      ('人口与面积','200 × 4 + 100 × 2.5 + 300 × 2 = 1,650 人。每平方毫米折合 1.44 平方米，乘层数和可用比例，再除以总人数。'),
      ('交通','参考 [6] 的信号通行能力方法。每向两车道 × 1,900 × 0.85 × 42% ≈ 1,357 辆/时。0.85 和 42% 是假设。落客按 4 位 × 900 秒 ÷ 75 秒 × 0.85。'),
      ('电力','19 时需求为 600 × 0.85 + 1,650 × 0.4 + 830 = 2,000 kW。风、光、核、气可用量分别为 100、0、800、950 kW。核电按本区份额试算，参考机型见 [7]。'),
      ('环境与物资','水流、风向、相对位置取自课堂课件第 12–13 页。户型依据项目书第 2 页。学校班额、常规食物、配网和出行比例为小组可修改的假设。')]
    for j,(t,desc) in enumerate(notes):
        y=174+j*21
        p.text(12,y,t,3.3,'bold',TEAL)
        paragraph(p,40,y,desc,157,3.1,4.85,INK,3)
    p.note(256,'提交前','保留小组试算的导出文件。展示时给出案例机构、年份、原始链接和引用，说明 AI 的协助内容，并由组员复核结论。')
    p.foot('Silverville 1∶1200    /    课堂情景，非交通预测、营养处方、工程选址或设备报价。')

def generate():
    d=json.loads((TEMP/'snapshot.json').read_text(encoding='utf8'))
    p=Book(PDF/'Silverville-Capacity.pdf','城市承载力、能源案例与邻城互助')
    for page in [opening,transit,demand,cases,quality,peers,references]:page(p,d)
    p.c.save()

if __name__=='__main__':
    prepare()
    generate()
