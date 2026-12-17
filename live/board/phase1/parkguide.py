"""The park planting and print locator, including a dry-fit plan at 100%."""
import math
from pathlib import Path
import numpy as np
from drawing import Book, INK, TEAL, MUTE, WHITE, BLUE, LINE, WASH, SAND, RUST, arrow, paragraph, fit
from plan import DATA, TEMP, OUT, ECO, BRIDGES, prepare, PARTS
from maps import ground, PDF, deck, raster
from riverprint import local_mesh
from parkforms import footbridge
from reportlab.lib.colors import Color,HexColor


def iso(p,mesh,x,y,w,h,tint):
    """Parallel projection of the manufacturing mesh itself, with depth sorting."""
    v,t=mesh
    col=HexColor(tint)
    uv=np.column_stack([v[:,0]*.91-v[:,1]*.414,(v[:,0]*.414+v[:,1]*.91)*.54-v[:,2]*.842])
    uv-=uv.min(0)
    k=min(w/max(uv[:,0]),h/max(uv[:,1]))
    uv=uv*k
    uv+=np.array([x,y])+([w,h]-uv.max(0))*.5
    depth=v@np.array([.3486,.766,.54])
    for tri in t[np.argsort(depth[t].mean(1))]:
        a,b,c=v[tri]
        normal=np.cross(b-a,c-a)
        normal/=np.linalg.norm(normal)
        if normal@[.3486,.766,.54]<1e-5:continue
        gain=.74+.26*(normal@np.array([-.18,.45,.87]))
        fill='#'+''.join('%02x'%int(gain*q*255)for q in (col.red,col.green,col.blue))
        p.polygon(uv[tri].tolist(),fill,fill,.08)


def locator(p):
    p.head('无车河心岛与两岸护脚','沿图幅 X 291–469、Y 162–370 mm 截取。北朝上，虚线为板缝。只做首期 1∶1200 的对位核查。','PARK   /   1:1','原大核对')
    p.c.saveState()
    p.c.translate(16-291,45-162)
    p.c.clipPath(p.path([(291,162),(469,162),(469,370),(291,370),(291,162)]),stroke=0,fill=0)
    ground(p,True)
    p.c.restoreState()
    p.rect(16,45,178,208,None,INK,.24)
    p.text(105,260,'T3W 和 T3E 分别固定在自己的半板。桥头与步道衔接，拼缝上不粘硬件。',3.24,'bold',INK,'center')
    p.text(105,268,'RP1–RP6 沿两岸，RP7、RP8 分置岛头。白底标签落在水面，只作定位。',3.1,'cn',MUTE,'center')
    p.foot('印前关闭适应纸张。校准尺 50 mm，双板中缝 X = 380 mm。',True)


def workshop(p,info):
    p.head('学校打印机，先做三件小样','优先试步桥、座椅和一条护脚。下图按真实打印网格放大，实际尺寸看表格和上页。','PARK   /   MAKING','可选打印')
    items=ECO['fittings']
    stone=next(b for b in items if b['id']=='RP1')
    bench=next(b for b in items if b['id']=='BK2')
    for i,(geo,caption,tint)in enumerate([(footbridge(),'T3W   步行桥','#D69C60'),(local_mesh(bench),'BK   休息长椅','#B27746'),(local_mesh(stone),'RP1   连体护脚','#98A198')]):
        p.rect(12+i*63,44,60,43,WASH,r=1.4)
        iso(p,geo,16+i*63,46,52,30,tint)
        p.text(42+i*63,83,caption,3.1,'bold',INK,'center')
    p.section(98,'01_River 正式盘','共 12 件，其中两座桥与全城打印包重复')
    p.table(104,[35,45,24,82],['件号','模型尺寸 mm','数量','摆放方式'],[
        ('T3W / T3E','17 × 4.8 × 1.8','2','桥板厚 0.8，两侧实栏各宽 0.8，通行净宽 3.2'),
        ('BK1 / BK2','6.4 × 3.4 × 1.6','2','BK1 在西侧面向北，BK2 在东侧面向南'),
        ('RP1–RP6','厚 0.6，最高 1.2','6','顺着岸线靠陆地摆，奇数在西，偶数在东'),
        ('RP7 / RP8','厚 0.6，最高 1.2','2','岛北端各放一块，拼缝留空，勿压窄水道')],h=10.7,fs=3.14)
    p.section(167,'三个独立文件，按需要选','切片时使用本校设备与材料配置')
    rows=[
        ('00_Test_Only','先打印 T3W、BK1、RP1。拿到实物先对位，核对首层与栏顶。样件能用，正式盘中就扣掉相同件号。'),
        ('01_River','整套护岸和桥椅占一个 100 × 100 mm 排盘。实体几何体积约 %.3f cm³。用量、支撑与时间以实际切片为准。'%info['river_cm3']),
        ('99_Demo_Only','另含独栋 D001、联排 L01、公寓 A01、凉亭 P8 和 E3。都是示范替换件，不能重复计数。')]
    for j,(name,desc)in enumerate(rows):
        y=177+j*17
        p.text(12,y,name,3.23,'num',TEAL)
        paragraph(p,49,y,desc,149,3.04,4.8,INK,3)
    p.note(225,'先看切片，再决定是否试印','单位毫米，缩放 100%。假设喷嘴 0.4 mm，层高 0.2 mm，先看两道外壁能否成形。模型还没有经过学校设备试印。',True)
    p.note(250,'全部手工也能完成','桥面取 Water 第 5 页，沿长边描实栏，座椅用卡纸余料。石脚留底图纹理，或粘少量 0.3–0.6 mm 灰色细砾。不要向河里堆料。')
    p.foot('同一组零件在 STL 与 3MF 中各提供一种使用方式。小件按编号分袋，试拼后再固定。')


def ecology(p):
    p.head('保留水边的公共空间','A car-free island with public paths on both banks.    现场指图用，非工程施工图。','PARK   /   ECOLOGY','讨论与核实')
    p.section(49,'石脚草坡，步道在陆地一侧','现场应由水文与土壤调查决定护岸方式')
    p.rect(12,55,186,68,'#EFF6F0')
    p.polygon([(12,79),(87,79),(166,111),(198,111),(198,123),(12,123)],'#DEC6A5')
    p.polygon([(136,98.85),(198,98.85),(198,111),(166,111)],'#7FC6D4')
    p.line([(14,78),(86,78),(119,91)],'#77A266',2.3)
    p.rect(28,76,30,4,'#D4D0BE',INK,.25)
    for x in range(65,116,4):
        y=78+max(0,x-86)*.4
        for dx in [-2,0,2]:
            p.line([(x,y),(x+dx,y-4+abs(dx)*.6)],TEAL,.48)
            p.line([(x,y),(x+dx,y+3),(x+dx*2,y+5)],'#A77446',.28)
    p.line([(118,92),(166,111)],MUTE,1.1)
    for j in range(10):
        x=119+j*5;y=89+j*2
        p.polygon([(x-2,y+1),(x-1,y-2),(x+2,y-1),(x+3,y+2),(x+1,y+3)],'#ABB1A4'if j%2 else '#8A998F',INK,.2)
    for x,y,t,tx,ty in [(40,64,'公共步道',42,75),(92,64,'草灌固土',91,75),(143,73,'局部块石护脚',138,94),(174,88,'银溪水面',177,98),(110,114,'反滤层示意',129,98)]:
        p.text(x,y,t,3.2,'bold',INK,'center')
        arrow(p,x,y+2 if ty>y else y-4,tx,ty,MUTE,.3,1.35)
    p.section(136,'在沙盘上讲清三件事','仅作风险筛查，效果尚未实测')
    p.table(142,[40,66,80],['定位','设计意图','怎样检验'],[
        ('RP1–RP8','保护局部坡脚，保留其余自然岸线','两份同坡度土样等量浇水，比收集到的泥沙'),
        ('T3 / BK / P8','步行、休憩和遮阴，两岸均可进入','对照两岸住户步行路线、阴影与可达性'),
        ('RG1 / RG2','球场旁预留下凹绿地，试收清洁水','量汇水范围、滞蓄深度、下渗率和溢流去向')],h=12.3,fs=3.1)
    capacity=ECO['gardenArea']*ECO['effectiveShare']*ECO['runoffDepth']
    p.note(196,'雨水花园能否接得住？','两处平面共 %.1f m²。假设其中 70%% 可暂蓄 0.15 m，约 %.1f m³。30 mm 降雨下新增径流估计 85.1 m³，60 mm 时约 170.3 m³。总容积不能证明雨水都能流到这里。'%(ECO['gardenArea'],capacity))
    p.note(220,'取水和排水分开核实','W0 是板外上游水源调查方向。W1 在工业区下游，W2 在城南边界，拟协同核查。供水须处理检测。工业径流需另行收集处理。',True)
    paragraph(p,12,253,'The paths stay public. Rocks protect selected bank toes, while planted slopes hold soil. We still need to check flood levels, local currents and downstream water quality before deciding where protection belongs.',185,3.38,5,INK,4,'en')
    p.foot('岸线参考 Broads Authority, Stabilisation options。布局、构件尺寸和降雨情景均为小组提案。')


def generate(info):
    p=Book(PDF/'Silverville-Park.pdf','无车河心公园和学校打印对位图')
    locator(p);workshop(p,info);ecology(p);p.c.save()
