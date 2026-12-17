"""Terrace fittings, ceramics, bookshop displays and pavement furniture."""
from math import cos, sin, pi, tau
from random import Random

import bpy
from mathutils import Vector

from parts import Kit, material
from urban_utils import Urban, mat
from quayside import Frontage
from streetscape import point


def coffee(city):
    k=Kit(city,'Latte')
    ceramic=material('Milk porcelain')
    coffee=mat('Roasted crema','955334',.25)
    foam=mat('Milk foam','fff2d0',.42)
    k.lathe((0,0,0),[(0,0),(.038,0),(.041,.002),(.063,.004),(.077,.009),(.082,.014),
                   (.083,.017),(.081,.019),(.078,.019),(.066,.014),(.049,.009),(.037,.007),(0,.007)],ceramic,72)
    k.lathe((0,0,0),[(0,.007),(.027,.007),(.028,.012),(.033,.017),(.04,.026),(.045,.04),
                   (.048,.059),(.049,.079),(.048,.083),(.046,.084),(.044,.082),(.044,.077),
                   (.043,.056),(.04,.037),(.036,.028),(.03,.023),(0,.023)],ceramic,88)
    k.lathe((0,0,0),[(.043,.074),(.044,.076),(.042,.077),(0,.077)],coffee,80)
    k.tube([(.044+.025*sin(pi*i/24),0,.051+.019*cos(pi*i/24)) for i in range(25)],.0043,ceramic,14)
    k.tube([(.0484*cos(tau*i/88),.0484*sin(tau*i/88),.076) for i in range(88)],.00064,k.brass,6,True)
    for j in range(4):
        w=.024-.004*j
        k.tube([(t*w,.009*j-.024+.011*t*t+.003*sin(abs(t)*pi),.0774)
                for t in [(v-14)/14 for v in range(29)]],.0017,foam,6)
    k.tube([(0,-.027,.078),(0,.02,.078),(.004,.028,.078)],.001,foam,8)
    rng=Random(459)
    for j in range(156):
        a=rng.random()*tau
        r=rng.uniform(.032,.041)
        q=rng.uniform(.00025,.00122)
        k.cyl(r*cos(a),r*sin(a),.07724,q,q*.78,.00037,foam,8)
    k.beam((-.046,-.046,.011),(.056,-.058,.017),.0026,k.silver,12)
    for i in range(6):
        k.beam((.046,-.058+.002*i,.016),(.071,-.059+.002*i,.018),.0018,k.silver,6)
    k.finish(.0003)
    k=Kit(city,'Breakfast plate')
    k.lathe((0,0,0),[(0,0),(.073,0),(.108,.006),(.128,.013),(.131,.017),
                   (.128,.02),(.089,.01),(0,.009)],ceramic,72)
    k.part('croissant',(0,0,.011),.21)
    k.finish()


def chalk(city):
    k=Kit(city,'Sandwich board')
    chalk=mat('Chalk','f0e5c7',.77,0,.09)
    panel=mat('Chalkboard','172826',.83)
    k.box(0,0,.63,.562,.029,.874,panel)
    for x in (-.297,.297):
        k.box(x,0,.561,.043,.047,1.122,k.wood)
        k.beam((x,.437,.019),(x,.025,1.09),.028,k.wood,8)
        k.box(x,.439,.015,.043,.069,.03,k.black)
        k.tube([(x,.042,.42),(x,.162,.357),(x,.279,.42)],.0024,k.brass,8)
        for z in (.185,1.039):
            k.bolt((x,-.026,z),(0,-1,0),.007)
    for z in (.18,1.086):
        k.box(0,0,z,.59,.056,.042,k.wood)
    for line,z,size in [('THE RIVER ROOM',.952,.049),('C O F F E E',.858,.042),('Espresso     3',.725,.042),
                        ('Latte            4',.655,.042),('Croissant    3',.584,.042),('Open daily',.307,.04)]:
        k.inscription(line,(0,-.018,z),size,chalk)
    for z in (.8,.522):
        k.box(0,-.018,z,.425,.002,.003, chalk)
    for j in range(3):
        k.tube([(-.161+.017*i,-.019,.429+j*.018+.011*sin(i*.789)) for i in range(20)],.002, chalk,6)
    k.finish(.0024)


def cafe_set(city):
    """Reorient the kit, widening its passage between the two chairs."""
    k=Kit(city,'Terrace setting')
    k.part('outdoor_table_chair_set_01_table',(.08,.071,.001))
    k.part('outdoor_table_chair_set_01_chair_01',(-.075,-.109,.006),-pi/2)
    k.part('outdoor_table_chair_set_01_chair_02',(.101,.065,.006),-pi/2)
    k.include('Latte',(.193,-.11,.727),.31)
    k.include('Latte',(-.193,.096,.727),2.81)
    k.include('Breakfast plate',(-.061,-.157,.727),-.63)
    k.box(.102,.152,.735,.133,.181,.015,k.paper,-.19)
    k.box(.103,.151,.745,.13,.18,.005,material('Cover 156b69'),-.19)
    k.beam((.027,.185,.753),(.155,.134,.753),.0047,k.brass,10)
    k.finish()


def canopy(city):
    k=Kit(city,'Parasol')
    cloth=material('Awning fabric / ivory')
    red=material('Awning fabric / 652f32')
    k.lathe((0,0,0),[(0,.001),(.308,.001),(.308,.098),(.288,.121),(.11,.121),
          (.051,.16),(.043,.347),(.036,.37),(.036,2.861),(.023,2.91),(0,2.94)],k.steel,48)
    def pt(j,u,v):
        a=tau*(j+v)/12
        radius=1.61*u
        return (cos(a)*radius,sin(a)*radius,2.792-.451*u-.052*u*sin(pi*v))
    for j in range(12):
        ma=cloth if j%3 else red
        k.beam((0,0,2.67),pt(j,1,0),.013,k.brass,10)
        k.beam((0,0,2.072),pt(j,.56,0),.009,k.brass,10)
        for l in range(8):
            a,b=pt(j,1,l/8),pt(j,1,(l+1)/8)
            k.face([(0,0,2.79),a,b],ma)
            k.face([a,b,(*b[:2],b[2]-.15),(*a[:2],a[2]-.15)],ma)
            k.beam((*b[:2],b[2]-.15),(*a[:2],a[2]-.15),.004,red,6)
    k.finish()


def build(city):
    coffee(city)
    chalk(city)
    cafe_set(city)
    canopy(city)
    k=Kit(city,'Bibliography')
    for i in range(1,21):
        k.part(f'book_encyclopedia_set_01_book{i:02d}',(-.257,.024,.001))
    k.finish()
    k=Kit(city,'Reading stack')
    for i in range(3):
        k.box(0,0,.022+i*.045,.234,.311,.037,k.paper,i*.14)
        for dz in (0,.041):
            k.box(0,0,.002+i*.045+dz,.241,.322,.004,material('Cover '+('57404d','156b69','88392a')[i]),i*.14)
    k.finish(.0008)


class CloseFront(Frontage):
    display_books=True
    def __init__(self,lot,title,color,materials,index,city):
        super().__init__(lot,title,color,materials,index)
        self.city=city

    def fixture(self,key,x,y,z,rot=0,scale=1):
        return self.city.add(key,self.pt(x,y,z),self.a+rot,scale,'Shopfronts')

    def cafe(self,x,y):
        self.fixture('Terrace setting',x,y,.031,rot=-.035 if x<0 else .04)
        if x>0:
            self.fixture('Sandwich board',x+1.315,-1.828,.031,-.12)

    def cup(self,x,y,z):
        self.fixture('Latte',x,y,z-.006,self.proof.uniform(-.88,.85))

    def flowerpot(self,x,y,r,z=0):
        self.fixture('Philodendron',x,y,z if z else .031,self.proof.random()*pi,r*4.63)

    def lantern(self,x,z):
        self.fixture('street_lamp_02',x,-.231,z-.356,0,.545)
        self.light(x,-.601,z,58,.226)

    def interior(self,x,width,i):
        super().interior(x,width,i)
        if i==2:
            return
        if self.index in (335,465):
            self.fixture('Bibliography',x-.398,.618,.849,-.04,1.16)
            self.fixture('Reading stack',x+.237,.537,.849,.181,.885)
        elif self.index in (358,346):
            self.fixture('Breakfast plate',x-.21,.713,.849,-.22,.815)

    def add_outside(self):
        gap=self.w/5
        for s in (-1,1):
            self.fixture('industrial_wall_lamp',s*(self.w/2-.71),-.052,4.621,0,.74)
            # Small bursts of ground cover at the end of each pavement strip.
            for j in range(3):
                tag='flower_gazania_'+self.proof.choice('cdefgh')+'_LOD0'
                ob=self.city.assets[tag]
                verts=ob.vertices
                x=sum(v.co.x for v in verts)/len(verts)
                y=sum(v.co.y for v in verts)/len(verts)
                self.fixture(tag,s*(self.w/2-.278)-x,-.23-j*.26-y,.031)
        if self.index in (358,346):
            self.fixture('man-drinking-coffee',-1.477*gap,-1.43,.031,pi*.19)
            if self.index==358:
                self.fixture('woman-with-shopping-bags',.33,-.88,.031,1.14)
        if self.index==335:
            self.fixture('woman-in-raincoat',.945,-1.19,.031,1.95)
        if self.index==386:
            self.fixture('tourist-with-camera',-.861*gap,-1.176,.031,-1.73)
        if self.index==330:
            self.fixture('walking-pedestrian-man',1.43*gap,-1.65,.031,.039)
        # Hinges, door locks, mouldings and canopy stitching are real geometry.
        detail=Urban('Ironmongery / '+self.title)
        for side in (-1,1):
            x=side*(gap*.5-.132)
            for z in (.52,1.475,2.62):
                detail.cyl(*self.pt(x,-.122,z),.017,.017,.168,self.p['brass'],20)
                for dz in (-.049,.048):
                    detail.box(*self.pt(x,-.096,z+dz),.162,.024,.044,self.p['steel'],self.a)
                    for dx in (-.06,.06):
                        detail.beam(self.pt(x+dx,-.102,z+dz),self.pt(x+dx,-.119,z+dz),.007,self.p['brass'],12)
        detail.beam(self.pt(.102,-.102,.862),self.pt(.102,-.154,.862),.043,self.p['brass'],32)
        detail.box(*self.pt(.102,-.157,.861),.026,.013,.009,self.p['steel'],self.a)
        detail.finish()
