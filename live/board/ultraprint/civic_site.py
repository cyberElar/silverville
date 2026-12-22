"""市政广场与 C3 院落。生成共享的世界米制网格及 1∶2000 毫米底图。

本地坐标顺着楼体，+Y 朝后，入口在 -Y。网格使用 Blender 坐标；
图纸原点为左上角，纸面 Y 朝南。每个网格按材质合并。
"""
import json
import gzip
from math import cos, sin, pi, tau
from pathlib import Path
from random import Random


OUT = Path(__file__).resolve().parents[3] / 'tmp/scratch/ultraprint/civic-site.json'
PLACEMENT=json.loads(Path(__file__).with_name('civic-location.json').read_text(encoding='utf8'))
OLD,NEW=[tuple(PLACEMENT[key][v]for v in ('x','y','a'))for key in ('former','new')]
FLOOR = .145 + .76 * .36   # live/city.py + src/civic.js 原市政地砖标高
ROAD = -41.20352           # 支路 33 中心线换算为 C3 本地米制坐标
EDGE = ROAD + 6.7/2 + .001 # 距沥青边缘 1 mm，防止投影量化后压线
COLORS = {
    'Limestone':'#D6CCB8', 'Pearl':'#E8E0CB', 'Paving':'#ADAFA7', 'Edge':'#86968E',
    'Charcoal':'#374E53', 'Copper':'#AD7541', 'Verdigris':'#327D78', 'Glass':'#92BCC0',
    'Timber':'#9D6746', 'Soil':'#795742', 'Bark':'#65533F', 'Lawn':'#96AF78',
    'Hedge':'#557E57', 'Leaf':'#619663', 'Sunlit':'#88AC60', 'Honey':'#F7C963',
    'Asphalt':'#788488', 'Light':'#FFF6D9', 'Stone':'#B7B6A7'
}


class Site:
    def __init__(self, center, objects, plan):
        x, y, a = center
        self.X, self.Y, self.c, self.s = 2*(x-380), 2*(308.4-y), cos(a), sin(a)
        self.objects, self.plan = objects, plan
        self.rng = Random(811)

    def world(self, x, y):
        return self.X + self.c*x - self.s*y, self.Y + self.s*x + self.c*y

    def paint(self, ring, mat):
        xy = [self.world(x, y) for x, y in ring]
        self.plan.append(dict(xy=[[round(380+u/2, 5), round(308.4-v/2, 5)]for u,v in xy],
                              fill=COLORS[mat]))

    def stack(self, rings, mat, plan=False):
        """凸底、逆时针绕序，每组截面配对，闭合底面与顶面。"""
        obj = self.objects.setdefault(mat, dict(name='Civic '+mat, color=COLORS[mat],
                                                vertices=[], faces=[]))
        n = len(rings[0])
        first = len(obj['vertices'])
        faces = obj['faces']
        for ring in rings:
            assert len(ring)==n
            for x,y,z in ring:
                u,v = self.world(x,y)
                obj['vertices'].append([round(u,5),round(v,5),round(z,5)])
        last = first+(len(rings)-1)*n
        for i in range(1,n-1):
            faces.extend([[first,first+i+1,first+i],[last,last+i,last+i+1]])
        for offset in range(first,last,n):
            for i in range(n):
                a,b = offset+i,offset+(i+1)%n
                faces.extend([[a,b,b+n],[a,b+n,a+n]])
        if plan:
            self.paint([(x,y)for x,y,z in rings[-1]],mat)

    def rect(self, x,y,w,d,z0,z1,mat,plan=False,slope=0):
        outline=[(x+i*w/2,y+j*d/2)for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
        self.stack([[(u,v,z0)for u,v in outline],
                    [(u,v,z1+slope*(v-y)/d)for u,v in outline]],mat,plan)

    def round(self,x,y,r,z0,z1,mat,plan=False,n=18):
        self.stack([[(x+r*cos(i*tau/n),y+r*sin(i*tau/n),z)for i in range(n)]
                    for z in (z0,z1)],mat,plan)

    def leaves(self,x,y,z,w,d,h,mat,plan=False):
        ring=[]
        for s,r in [(-1,.28),(-.45,.86),(.21,1),(.76,.64),(1,.23)]:
            ring.append([(x+w*r*cos(i*pi/4),y+d*r*sin(i*pi/4),z+s*h)for i in range(8)])
        self.stack(ring,mat)
        if plan:self.paint([(u,v)for u,v,t in ring[2]],mat)

    def tree(self,x,y,floor,scale=1):
        rng=self.rng
        self.round(x,y,.125*scale,floor,floor+3.55*scale,'Bark',n=10)
        self.leaves(x,y,floor+3.35*scale,1.37*scale,1.34*scale,1.36*scale,'Hedge',True)
        for i in range(6):
            a=i*tau/6
            r=scale*rng.uniform(.6,.87)
            self.leaves(x+r*cos(a),y+r*sin(a),floor+scale*rng.uniform(3.51,4.17),
                        .88*scale,.87*scale,scale*rng.uniform(.82,1.25),
                        'Leaf' if i%3 else 'Sunlit',True)
        self.leaves(x,y,floor+4.64*scale,1.02*scale,.99*scale,1.02*scale,'Sunlit',True)

    def bench(self,x,y,z,sign):
        # 面朝中央步道，靠背在外侧。
        for v in (-.78,.78):
            self.rect(x,y+v,.47,.10,z,z+.41,'Charcoal')
            self.rect(x+sign*.24,y+v,.06,.09,z+.29,z+.88,'Charcoal')
        for i in range(5):
            self.rect(x+sign*(.11*i-.22),y,.093,2.12,z+.41,z+.47,'Timber')
        for i in range(3):
            self.rect(x+sign*.19,y,.045,2.12,z+.55+.115*i,z+.65+.115*i,'Timber')
        self.paint([(x+u,y+v) for u,v in ((-.29,-1.07),(.29,-1.07),(.29,1.07),(-.29,1.07))],'Timber')

    def lamp(self,x,y,z):
        self.round(x,y,.14,z,z+.24,'Charcoal',n=12)
        self.round(x,y,.052,z+.24,z+3.05,'Charcoal',n=10)
        self.round(x,y,.21,z+3.05,z+3.14,'Copper',n=12)
        self.round(x,y,.176,z+3.14,z+3.44,'Light',n=12)
        self.round(x,y,.24,z+3.44,z+3.52,'Charcoal',n=12)


def plaza(s):
    # 原 city 的 82×65 模块保留。新铺装距市政厅基座超过 3 m；
    # 两端置矮花台，纵横轴均留通过空间。
    z=FLOOR+.038
    s.rect(0,0,14.8,15.4,FLOOR-.011,z-.022,'Edge',True)
    for i in range(12):
        for j in range(12):
            mat='Limestone' if (i+j*3)%5 else 'Pearl'
            if min(i,j,11-i,11-j)==0:mat='Paving'
            s.rect((i-5.5)*1.22,(j-5.5)*1.27,1.197,1.247,z-.022,z,mat)
    s.paint([(-7.28,-7.53),(7.28,-7.53),(7.28,7.53),(-7.28,7.53)],'Paving')
    s.paint([(-6.10,-6.35),(6.10,-6.35),(6.10,6.35),(-6.10,6.35)],'Limestone')
    # 齐平嵌铜罗盘。下层实心、上层嵌片，中心没有阻挡人行的高物件。
    for index,(r,mat) in enumerate(((2.6,'Verdigris'),(2.47,'Copper'),(2.35,'Pearl'))):
        s.round(0,0,r,z+.004*index,z+.004*(index+1),mat,True,48)
    for i in range(8):
        a=i*pi/4
        for side,mat in ((-1,'Copper'),(1,'Verdigris')):
            pts=[(0.,0.),(2.24 if i%2==0 else 1.77,0.),(.81,side*.32)]
            if side<0:pts.reverse()
            pts=[(u*cos(a)-v*sin(a),u*sin(a)+v*cos(a))for u,v in pts]
            s.stack([[(u,v,h)for u,v in pts]for h in (z+.012,z+.016)],mat,True)
    s.round(0,0,.41,z+.016,z+.020,'Verdigris',True,24)
    for i in (-1,1):
        for j in (-1,1):
            x,y=5.39*i,4.63*j
            s.rect(x,y,2.1,3.75,z,z+.35,'Stone',True)
            s.rect(x,y,2.19,3.83,z+.35,z+.44,'Pearl',True)
            s.rect(x,y,1.84,3.49,z+.44,z+.46,'Soil',True)
            for q in (-1,1):
                s.leaves(x,y+q*1.14,z+.71,.78,.50,.36,'Leaf',True)
            s.tree(x,y,z+.46,.84 if i==j else .96)
            s.bench(i*3.78,y,z,i)
            s.lamp(i*6.56,j*2.14,z)


def yard(s):
    # 44×40 m 地块，外缘留绿化带。首层门槛与原楼的城市地砖顶齐平。
    s.rect(0,0,44,40,-.02,.123,'Lawn',True)
    s.rect(0,0,36.2,33.2,.123,.164,'Paving',True)
    s.rect(0,0,23.6,21.6,.164,.178,'Limestone',True)
    s.rect(0,-1.05,15.2,16.9,.178,FLOOR,'Pearl',True)
    # 门前无台阶坡道。入口中心顺原 C3 局部 -Y，坡道止于门廊柱之间。
    s.rect(0,-11.5,3.18,4,.16,(.195+FLOOR)/2,'Pearl',True,slope=FLOOR-.195)
    # 支路 33 正常路缘高 .135 m，车行出入口为抬升的连续人行道。
    # 车行线与步行线平行，步行线接人行道外缘，车辆线接路缘。
    left=-4.12
    for x,width,begin,end,mat in ((left,2.12,EDGE+2.15,-13.15,'Pearl'),
                                  (.35,5.75,EDGE,-13.88,'Asphalt')):
        s.rect(x,(begin+end)*.5,width,end-begin,-.02,.17,mat,True)
    s.rect(-2.79,(EDGE+2.4-16.65)/2,.49,-16.65-EDGE-2.4,.095,.197,'Stone',True)
    for k in range(4):
        s.rect(.35,EDGE+3.7+4*k,.095,1.91,.17,.18,'Light')
    # 车辆在西侧入口后转入南侧落客区。步道在门廊前接入。
    s.rect(9.135,-12.04,14.27,8.29,.16,.186,'Asphalt',True)
    s.rect(-1.98,-13.67,6.38,2.16,.17,.195,'Pearl',True)
    for i in range(4):
        s.rect(.42,-14.47+.51*i,3.02,.284,.195,.201,'Light')
    for i in range(4):
        s.rect(6.85+i*2.75,-10.48,.108,4.62,.186,.196,'Light')
    # 周边低石基及竖向深色栏杆，正面分开人行和车行缺口。
    def screen(x,y,length,vertical):
        def run(dist,w,d,a,b,label,plan=False):
            if vertical:s.rect(x,y+dist,d,w,a,b,label,plan)
            else:s.rect(x+dist,y,w,d,a,b,label,plan)
        run(0,length,.36,.123,.68,'Stone',True)
        run(0,length,.24,.68,.754,'Pearl')
        for z in (.89,2.16):run(0,length,.093,z,z+.086,'Charcoal')
        n=max(1,round(length/2.58))
        for k in range(n+1):
            run(-length/2+k*length/n,.137,.137,.752,2.32,'Charcoal')
        for k in range(n*11):
            run(-length/2+(k+.5)*length/(11*n),.036,.041,.85,2.24,'Edge')
    for sign in (-1,1):
        screen(sign*18,0,33,True)
    screen(0,16.5,36,False)
    for a,b in ((-18,-5.42),(-2.91,-2.63),(3.46,18)):
        screen((a+b)*.5,-16.5,b-a,False)
    for x in (-5.42,-2.91,-2.63,3.46):
        s.rect(x,-16.5,.26,.45,.16,2.45,'Charcoal')
        s.rect(x,-16.5,.27,.46,2.45,2.56,'Honey')
    for sign in (-1,1):
        s.rect(sign*20.12,0,2.08,34.14,.12,.66,'Hedge',True)
        for y in (-13.,-5.,4.,13.):
            s.tree(sign*20.12,y,.66,.87+.115*s.rng.random())
        s.rect(sign*11.75,-18.37,10.18,1.46,.123,.68,'Hedge',True)
        s.lamp(sign*6.46,-14.64,.164)
    s.rect(0,18.33,36.51,1.65,.123,.84,'Hedge',True)
    for x in (-14.,-6.,3.,12.):
        s.tree(x,18.33,.84,.91)
    for x in (-13.52,13.52):
        s.rect(x,11.22,6.04,6.74,.164,.28,'Lawn',True)
        s.tree(x,11.22,.28)
    for y in (-8.6,-3.7):
        s.bench(-14.38,y,.164,-1)
    s.lamp(-15.8,2.4,.164)
    s.lamp(15.8,2.4,.164)


def build():
    objects, plan = {}, []
    plaza(Site(OLD,objects,plan))
    yard(Site(NEW,objects,plan))
    return dict(objects=list(objects.values()),plan=plan)


if __name__=='__main__':
    data=build()
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(data,separators=(',',':'),ensure_ascii=False),encoding='utf8')
    web=Path(__file__).resolve().parents[3]/'assets/closeup/civic-site.json.gz'
    web.write_bytes(gzip.compress(OUT.read_bytes(),mtime=0))
    assert json.loads(gzip.decompress(web.read_bytes()))==data
    print('Civic site:',len(data['objects']),'materials,',
          sum(len(o['faces'])for o in data['objects']),'triangles,',len(data['plan']),'map shapes')
