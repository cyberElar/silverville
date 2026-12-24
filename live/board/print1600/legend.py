"""Bilingual keys that remain legible once the models cover the installation sockets."""
from connections import PINS
from guide import *
from gauges import project
from itertools import combinations
from math import hypot

HOME='#C86E43';OFFICE='#6C5798';POWER='#94521B';CIVIC='#226989';MOVE='#115C55';PARK='#46733F'
FLOOD='#9A4024';PURPLE='#704998';SKY='#235F9E';FOOD='#9A620E'
X=10.;Y=31.;W=192.;S=W/760
STUDY=read(OUT/'Planning/Mobility.json')
def data_point(k):
    if k in PINS:return PINS[k]
    if k in BY:return BY[k]['x'],BY[k]['y']
    if k in FIELDS:return FIELDS[k].centroid.coords[0]
    if k in ('P1','P2'):return zone(k).centroid.coords[0]
    if k.startswith('V'):return BAYS[k+'A']['center'].coords[0]
    return {'T3':(419,325),'P4':(153,303),'P5':(187,224),'F':(73,465),'XW':(24,400),
            '6A':(371,457),'6B':(486,441),'6E':(461,185),'R':(122,270),
            'East':(33,279),'West':(667,304)}[k]
def xyf(k):
    x,y=data_point(k)if isinstance(k,str)else k
    return X+S*x,Y+S*y

def background(p,num,title,sub):
    from atlas import back,closeback
    p.begin();p.rect(0,0,297,210,WHITE)
    line(p,10,12.6,'SILVERVILLE   /   R3      •      1 : 1 600      /      '+f'{num:02}  -  04',3.38,TEAL,154,'No')
    line(p,10,23,title,6.02,INK,180,'Bold')
    p.label(286,12.8,'东岸在上   /   East bank above     •     上游在左   /   Upstream left',3.04,SUB,'HZ','right')
    p.label(286,23,sub,3.47,TEAL,'Bold','right')
    back(p,X,Y,W)
    for key,g in SHAPES.items():
        c=HOME if MAIN[key]['units']else OFFICE if key[0]in 'BHMO'else POWER if key[0]in 'EG'else MOVE if key=='T1'else CIVIC
        fill(p,g,c if num==1 else '#C4D0C4')
    for k in ['T2_U','T5_U','T3W','T3E']:fill(p,project(k),MOVE if num==1 else'#9AB6A9')
    if num==1:
        for g in ARMS.values():fill(p,g,'#49857C')
    stroke(p,TRACK,MOVE if num<3 else'#93AEA1',1.65)
    closeback(p,X,Y,W)
    p.line([(X+16,Y+132),(X+6,Y+132.78)],INK,.42)
    p.polygon([(X+4,Y+132.94),(X+8.68,Y+130.9),(X+7.75,Y+132.68),(X+8.96,Y+134.2)],INK)
    p.label(X+18.8,Y+132,'N',3.44,INK,'No')
    p.line([(10,181.1),(286,181.1)],RULE,.25)
    p._labels=[]

def point(p,code,color,dx=0,dy=0,txt=None):
    x,y=xyf(code)
    if txt is None:txt=code.split('_')[0]
    u,v=x+dx,y+dy
    w=8.6 if len(txt)>2 else 7.15
    rect=box(u-w*.5-.13,v-2.49,u+w*.5+.13,v+2.49)
    bounds=box(X+.4,Y+.4,X+W-.4,Y+W*.75-.4)
    if not bounds.contains(rect) or any(a.intersects(rect) for _,a in p._labels):
        for radius in [5.5,7.5,9,11,13]:
            for j in range(16):
                dx,dy=radius*cos(j*pi/8),radius*sin(j*pi/8)
                u,v=x+dx,y+dy
                rect=box(u-w*.5-.13,v-2.49,u+w*.5+.13,v+2.49)
                if bounds.contains(rect)and all(a.disjoint(rect)and a.disjoint(LineString([(x,y),(u,v)]))for _,a in p._labels):break
            else:continue
            break
    assert rect.within(bounds),(txt,u,v)
    assert all(not a.intersects(rect)for t,a in p._labels),(txt,[t for t,a in p._labels if a.intersects(rect)])
    p._labels.append((txt,rect))
    if dx or dy:
        p.line([(x,y),(u,v)],color,.37);p.circle(x,y,.52,color,WHITE,.11)
    p.rect(u-w*.5,v-2.34,w,4.68,color,WHITE,.23,.62)
    p.label(u,v,txt,2.82,WHITE,'No',limit=w-.83)

def rows(p,items):
    for i,(color,name,cn,en)in enumerate(items):
        y=34.96+i*20.92
        p.rect(208.6,y-2.03,3.87,3.87,color,r=.6)
        line(p,214.4,y,name,3.58,INK,72,'Bold')
        line(p,208.6,y+6.04,cn,3.11,TEXT,78)
        p.label(208.6,y+11.49,en,3.02,SUB,'HZ','left',78)

def end(p,cn,en):
    line(p,10,188.7,cn,3.51,TEAL,276,'Bold')
    p.label(10,196.4,en,3.12,SUB,'HZ','left',276)
    p.end()

def landuse(p):
    background(p,1,'银溪平原   /   City guide','600 户   /   600 homes      •      展示缩图   /   Display only')
    for k,c,x,y in [('E1',POWER,-5,1.5),('E2',POWER,6.5,-1),('E4',POWER,-4.5,.5),('G1',POWER,5,1.8),
                    ('E3',POWER,0,0),('B3',OFFICE,5.2,2.3),('B2',OFFICE,0,0),('B1',OFFICE,0,0),
                    ('C1',CIVIC,4.5,-3.2),('C2',CIVIC,-4.9,-2.7),('C3',CIVIC,0,0),('C4',CIVIC,0,0),
                    ('T1',MOVE,0,0),('T2_U',MOVE,0,0),('T5_U',MOVE,0,0),('T3',MOVE,0,0),
                    ('S1',CIVIC,2,-1.3),('S2',CIVIC,-2,1.4),('S3',CIVIC,0,-3.5),
                    ('P1',PARK,0,0),('P2',PARK,0,0),('Q1',MOVE,-4,0),('F1',PARK,0,0),('F2',PARK,0,0),
                    ('A03',HOME,3.5,-2.8),('D037',HOME,0,0),('L19',HOME,0,0),('O01',OFFICE,-4.3,0)]:
        point(p,k,c,x,y)
    p.label(*xyf((133,270)),'银溪   /   Silver Creek',3.37,'#195B6B','Bold',angle=-12)
    rows(p,[
      (HOME,'住宅   /   Homes','独栋 200 户、联排 100 户、公寓 300 套','200 detached, 100 attached, 300 flats'),
      (CIVIC,'公共服务   /   Civic services','C1 市政厅、C2 法院、C3 羁押所、C4 医院','City hall, courthouse, jail, hospital'),
      (OFFICE,'就业与购物   /   Work and retail','B1 市集、B2 办公园区、B3 工业区','Market, office park, industrial district'),
      (CIVIC,'教育   /   Schools','S1 小学、S2 初中、S3 高中','Primary, middle and high schools'),
      (PARK,'自然与运动   /   Parks and sports','P1 河心公园、P2 球场、F1 和 F2 农田','Island park, ball fields and two farms'),
      (MOVE,'交通   /   Transport','T1 车站、T2 和 T5 车桥、T3 岛桥、Q1 码头','Station, road bridges, footbridge, pier'),
      (POWER,'电力   /   Power','E1 风、E2 光、E3 核、E4 气、G1 变电站','Wind, solar, nuclear, gas, substation')])
    end(p,'公共步道通往两岸，滨河住宅后方是 16 栋办公楼。E3 仅是候选点，G1 负责配电。三排屋顶光伏位于 S2。',
        'Public paths serve both banks. Sixteen office towers stand behind the homes. E3 is a candidate site. G1 distributes power. S2 hosts rooftop solar.')

def service(p):
    background(p,2,'交通与应急   /   Access and response','公交与集合点   /   Transit and muster sites')
    colours={'6A':BLUE,'6B':PURPLE,'6E':FOOD}
    for k,v in STUDY['transit'].items():
        path=[xyf(t)for t in v]
        p.line(path,WHITE,1.58);p.line(path,colours[k],.94,[2,1] if k=='6E'else None)
    for k,b in BAYS.items():
        pointxy=xyf(b['pose'][:2]);c=colours[{2:'6A',4:'6B',5:'6E'}[b['i']]]
        p.circle(*pointxy,1.11,c,WHITE,.28)
    for k,c,dx,dy in [('6A',BLUE,-5,5),('6B',PURPLE,6.2,6.5),('6E',FOOD,0,-5),
                      ('V1',FOOD,-4,6.4),('V2',FOOD,-4,-6),('C4',CIVIC,0,-1.2),('W1',FLOOD,4,-3),
                      ('W2',PARK,0,3.5),('E5',PARK,2,3.5),('K1',MOVE,5,-1),('K2',MOVE,-4,2),
                      ('K3',MOVE,4,0),('P1',PARK,0,0),('T1',MOVE,0,0),('M04',OFFICE,1,1),
                      ('T2_U',MOVE,0,0),('T5_U',MOVE,0,0),('Q1',MOVE,-4,0),('XW',FLOOD,4,-6),
                      ('B1',OFFICE,0,0),('O01',OFFICE,-5,0),('O16',OFFICE,-5,0)]:
        point(p,k,c,dx,dy)
    for pos,dy in [(TRACK.coords[0],-3),(TRACK.coords[-1],3)]:
        x,y=xyf(pos);p.label(x+3,y+dy,'Rail ↗'if dy>0 else'Rail ↘',2.51,MOVE,'Bold','left')
    rows(p,[
      (BLUE,'6A   /   North Bridge','北桥双向公交。封北桥时暂停跨河运营。','Cross-river service closes with T2.'),
      (PURPLE,'6B   /   Market Street','西岸保留市场街线路，服务车站片区。','West-bank link to the station area.'),
      (FOOD,'6E   /   East shuttle','拟加 V1 医院、V2 高中双向站。','New stops for the hospital and high school.'),
      (FLOOD,'W1 与 XW   /   First response','站前急救点，向西岸图外医院转运。','First aid, then an agreed off-map transfer.'),
      (PARK,'W2 与 E5   /   Muster sites','候选集合地，先核高程。洪水先撤岛。','Check elevation. Evacuate the island first.'),
      (MOVE,'K1–K3   /   Drop-off areas','小学、初中、高中分别接送，步行分流。','Separate school pickup from walking.'),
      (OFFICE,'B1 与 M04   /   Pickup','市集与东岸提货柜。站前办公分期启用。','Market, east pickup and staged leasing.')])
    end(p,'地理东岸 242 户，西岸 358 户。两板分工为左板 366 户、右板 234 户。W1 只提供初步处置，图外接收尚待确认。',
        'East and west hold 242 and 358 homes. The two boards hold 366 and 234. W1 offers first aid only. Confirm the receiving hospital before relying on transfer.')

def utility(p):
    background(p,3,'水、能源与物资   /   Utilities','系统走向示意   /   Proposed connections')
    def connect(coords,c,dash=None):
        pts=[xyf(v)for v in coords];p.line(pts,WHITE,1.62);p.line(pts,c,.94,dash)
        for a,b in zip(pts,pts[1:]):
            if math.dist(a,b)<12:continue
            u,v=np.array(a)*.46+np.array(b)*.54
            ang=math.atan2(b[1]-a[1],b[0]-a[0])
            p.c.saveState();p.c.translate(u,v);p.c.rotate(degrees(ang))
            p.polygon([(1.67,0),(-1.26,.98),(-1.26,-.98)],c);p.c.restoreState()
    # Connections are diagrammatic. No treatment capacity is credited to
    # an unverified on-site parcel. The intake and plants require approval.
    connect([(34,259),(54,226),(87,174),(180,148),(311,146),'C4'],SKY)
    connect([(180,148),(189,208),(196,302),(202,409),(363,451),(536,466)],SKY)
    connect(['C4',(487,122),(655,119),(726,156)],PURPLE,[2.4,1.05])
    connect([(201,422),(356,479),(531,504),(673,481),(725,461)],PURPLE,[2.4,1.05])
    connect(['F2',(150,474),(217,449),(383,420),'B1',(559,420),(723,406)],FOOD)
    connect(['M04',(535,264),(676,218),(724,216)],FOOD)
    connect(['B3',(29,115)],FOOD)
    connect(['E4','B3'],FLOOD)
    for k in ['E1','E2','E4','E3']:
        connect([k,'G1'] if k!='E3'else[k,(611,78),(277,63),'G1'],POWER,[1.3,1.1])
    connect(['G1','BG',(158,83),'C4','BC'],POWER,[1.3,1.1])
    for k,c,dx,dy in [('G1',POWER,0,0),('BG',POWER,6.9,5.8),('BC',POWER,-6,4),('C4',CIVIC,4,-3),
                      ('E1',POWER,-4.3,-1),('E2',POWER,5,0),('E3',POWER,0,0),('E4',POWER,-4,1.5),
                      ('B3',OFFICE,0,2.4),('B1',OFFICE,0,0),('F2',PARK,0,0),('M04',OFFICE,0,0),
                      ('P4',PARK,0,0),('P5',PARK,0,0),('S2',POWER,-6,5)]:
        point(p,k,c,dx,dy)
    for loc,tag,c,dx,dy in [((34,259),'IN',SKY,3,0),((87,174),'WT',SKY,0,0),((180,148),'RE',SKY,0,0),
               ((202,409),'RW',SKY,0,0),((726,156),'SE',PURPLE,-1,0),((725,461),'SW',PURPLE,0,0),
               ((33,270),'M1',PARK,3,6),((701,274),'M3',PARK,0,0),((136,276),'M2',PARK,0,0)]:
        point(p,loc,c,dx,dy,tag)
    rows(p,[
      (SKY,'饮用水   /   Drinking water','IN 调查取水点，WT 净水，RE、RW 蓄水。','Test intake, treat, store on both banks.'),
      (PURPLE,'生活污水   /   Wastewater','经 SE、SW 送处理厂，防倒灌。','To treatment via SE and SW. No river outlet.'),
      (PARK,'雨水   /   Stormwater','P4、P5 沉砂调蓄，M1–M3 采水样。','Swales, sediment traps and sampling.'),
      (FOOD,'补给与回收   /   Logistics','B1 冷链补给，工业和医疗废物单运。','Separate food, clinical and industrial trips.'),
      (POWER,'备用电   /   Backup power','BG 共用储能，BC 医院独立备用回路。','Shared storage and hospital backup.'),
      (FLOOD,'余热   /   Heat recovery','E4 优先试接 B3，供回水分管。','Separate supply and return. Test demand.'),
      (CIVIC,'现场核验   /   Field checks','调查高程、水质、容量、供电与许可。','Check levels, quality, permits and power.')])
    end(p,'点线只表示系统关系。水厂、储能、图外处理和备用供应均须另核。S2 是屋顶光伏，E2 是地面光伏。',
        'Proposed systems only. Verify capacity and permits before counting any service. Rooftop PV is on S2. The ground array is E2.')

def labels(p):
    p.begin()
    line(p,10,13,'选用标牌   /   Cut-out labels',6.,INK,171,'Bold')
    p.label(286,13,'R3    /    04 - 04',3.47,TEAL,'No','right')
    line(p,10,24,'沿细框剪下，虚线处向后折。可立在展示图旁或另附的图例条上。请勿遮住道路、桥洞、门牌和公共步道。',3.47,TEXT,275)
    names=[
     ('D','独栋 200 户','200 detached homes',HOME),('L','联排 100 户','100 townhomes',HOME),('A','公寓 300 套','300 flats',HOME),
     ('B1','社区市集','Community market',OFFICE),('B2','办公园区','Office park',OFFICE),('B3','工业区','Industry',OFFICE),
     ('C1','市政厅','City hall',CIVIC),('C2','法院','Courthouse',CIVIC),('C3','羁押所','Jail',CIVIC),('C4','综合医院','Hospital',CIVIC),
     ('W1','站前急救预留点','First aid · proposed',FLOOD),('E5 / W2','集合候选地','Muster sites',PARK),
     ('S1','小学','Primary school',CIVIC),('S2','初中与屋顶光伏','Middle school · PV',CIVIC),('S3','高中','High school',CIVIC),
     ('P1','河心公园','Island park',PARK),('P2','球场','Ball fields',PARK),('F1 / F2','农田','Farmland',PARK),
     ('T1','银溪站','Silver Creek Station',MOVE),('T2 / T5','双层车桥','Road bridges',MOVE),('T3','上岛步行桥','Footbridge',MOVE),
     ('6A / 6B','公交线路','Bus services',MOVE),('6E','东岸拟增接驳','Proposed shuttle',MOVE),('Q1','木码头','Pier',MOVE),
     ('E1','风力发电','Wind energy',POWER),('E2','地面光伏','Solar PV',POWER),('E3','微型核电候选点','Nuclear · candidate',POWER),
     ('E4','天然气热电联产','Gas cogeneration',POWER),('G1','变电站','Substation',POWER),('P4 / P5','银溪与滨河步道','Silver Creek',PARK)]
    for i,(k,t,s,c)in enumerate(names):
        x=10+(i%6)*46.4;y=32+(i//6)*32.6
        p.rect(x,y,44.3,30.4,WHITE,'#849990',.16)
        p.rect(x+.4,y+.4,43.5,6.0,c)
        p.label(x+22.15,y+3.35,k,3.33,WHITE,'No')
        p.label(x+22.15,y+11.5,t,3.79,INK,'Bold',limit=41.5)
        p.label(x+22.15,y+17.5,s,3.07,TEXT,'HZ',limit=41.35)
        p.line([(x,y+22),(x+44.3,y+22)],'#758D87',.18,[1.,.67])
        p.label(x+22.15,y+26.15,'SILVERVILLE    /    R3',2.07,'#7F9086','No')
    line(p,10,199,'Optional. Cut around each card. Fold the tab back and stand the card beside the display. Keep the street and river paths clear.',3.11,SUB,277)
    p.end()

def export():
    f=OUT/'Teams/Display-A4.pdf'
    p=Page(f,(297,210));p.c.setTitle('Silverville R3  /  课堂双语图例与选用标牌')
    for fn in (landuse,service,utility,labels):fn(p)
    p.c.save()
    doc=PdfReader(str(f));assert len(doc.pages)==4
    for page in doc.pages:dim(page,297,210)
    print('Four display pages, including 30 removable labels.')

if __name__=='__main__':export()
