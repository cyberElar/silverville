"""Street photography edition. Run in Blender with Silverville-Live.blend open."""
import base64
import gzip
import json
import math
import random
import re
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'blender'), str(ROOT/'live')]
from urban_utils import Urban, mat
from facades import build_facades
from neighborhood import build_neighborhood
from streetscape import Gardens, light_roads, diffuse_sky, foliage, margins
from surfaces import apply_surfaces

scene = bpy.context.scene
RNG = random.Random(784)
PI = math.pi


def read_plan():
    published = (ROOT/'output/live/Silverville-Live.html').read_text(encoding='utf-8')
    encoded = re.search(r'<script id="routes"[^>]*>([^<]+)', published)[1]
    return json.loads(gzip.decompress(base64.b64decode(encoded)))


def glazing():
    m=mat('Shopfront glass','617981',.07,.3)
    if m.get('finish')=='glazing':
        return m
    tree=m.node_tree
    glass=tree.nodes['Principled BSDF']
    glass.inputs['IOR'].default_value=1.49
    # Fresnel is applied by the mix exactly once. A dark dielectric here
    # would square the reflectance and make the storefront disappear.
    glass.inputs['Metallic'].default_value=1
    glass.inputs['Base Color'].default_value=(.73,.818,.88,1)
    glass.inputs['Roughness'].default_value=.064
    clear=tree.nodes.new('ShaderNodeBsdfTransparent')
    clear.location=(0,-320)
    mix=tree.nodes.new('ShaderNodeMixShader')
    mix.location=(310,30)
    fresnel=tree.nodes.new('ShaderNodeFresnel')
    fresnel.location=(10,370)
    fresnel.inputs[0].default_value=1.53
    uv=tree.nodes.new('ShaderNodeUVMap')
    uv.uv_map='Silverville surface'
    uv.location=(-980,-60)
    flecks=tree.nodes.new('ShaderNodeTexVoronoi')
    flecks.location=(-755,-70)
    flecks.voronoi_dimensions='2D'
    flecks.inputs['Scale'].default_value=39.
    tree.links.new(uv.outputs[0],flecks.inputs[0])
    mask=tree.nodes.new('ShaderNodeValToRGB')
    mask.location=(-518,-180)
    mask.color_ramp.elements[0].color=(1,1,1,1)
    mask.color_ramp.elements[1].color=(0,0,0,1)
    mask.color_ramp.elements[1].position=.098
    tree.links.new(flecks.outputs['Distance'],mask.inputs[0])
    distortion=tree.nodes.new('ShaderNodeBump')
    distortion.location=(-216,-174)
    distortion.inputs['Strength'].default_value=.45
    distortion.inputs['Distance'].default_value=.002
    tree.links.new(mask.outputs[0],distortion.inputs['Height'])
    tree.links.new(distortion.outputs[0],glass.inputs['Normal'])
    tree.links.new(distortion.outputs[0],fresnel.inputs['Normal'])
    tree.links.new(fresnel.outputs[0],mix.inputs[0])
    tree.links.new(clear.outputs[0],mix.inputs[1])
    tree.links.new(glass.outputs[0],mix.inputs[2])
    tree.nodes['Material Output'].location=(560,30)
    tree.links.new(mix.outputs[0],tree.nodes['Material Output'].inputs[0])
    return m


def palette():
    colors={
        'lime':mat('Sandstone trim','c3af92'),
        'mortar':mat('Weathered joint','595552'),
        'plaster':mat('Oyster plaster','e1ceab'),
        'return':mat('Stone return','ab9276'),
        'wood':mat('Walnut','955734'),
        'slate':mat('Slate','434c56'),
        'canvas':mat('Awning fabric / ivory','ddc9a4'),
        'steel':mat('Rain iron','253234',.28,.66),
        'brass':mat('Aged brass','cc9455',.26,.71),
        'lamp':mat('Tungsten','ffbf72',.4,0,7),
        'letter':mat('Gilded letters','f7d39d',.34,.4,.6),
        'glass':glazing(),
        'ceramic':mat('Milk porcelain','fce7c5',.24),
        'coffee':mat('Espresso','27180e',.17),
        'bottle':mat('Bottle green','254136',.11,.34),
        'red':mat('Red lacquer','8a2b21',.27,.17),
        'soil':mat('Potting soil','382d23'),
        'stone':[mat('Ashlar '+str(i),v) for i,v in enumerate(
            ['96836d','ab9276','a18b74','a9937c','8e806e','ad967d'])],
        'tile':[mat('Wet paver '+str(i),v) for i,v in enumerate(
            ['696966','817b72','686665','877e75'])],
        'books':[mat('Cover '+v,v) for v in ('88392a','d3ab6b','156b69','f2dec4','4b5a66','b36a43','57404d')],
        'plants':[mat('Leaf '+v,v) for v in ('32492a','607834','455e38','6e8246')]
    }
    for role, count, columns, height, top in (
        ('Books',16,16,768,0), ('Prints',10,5,520,768), ('Labels',8,8,240,1808)):
        colors[role]=[]
        w=408 if role=='Prints' else 2048//columns
        for i in range(count):
            ink=mat(f'Press / {role} {i}', 'ead8bc', .62)
            ink['sheet']=(i%columns*w, top+i//columns*height, w, height)
            colors[role].append(ink)
    return colors


class Frontage:
    """Metres, X along street, positive Y behind the storefront."""
    def __init__(self, lot, title, color, materials, index):
        self.a=lot['a']
        self.c,self.s=math.cos(self.a),math.sin(self.a)
        self.w,self.d=lot['w']-.85,lot['d']-1.08
        self.origin=Vector((lot['x']+self.s*self.d/2,lot['y']-self.c*self.d/2,.15))
        self.m=Urban('Quayside / '+title)
        self.p=materials
        self.paint=mat('Enamel / '+color,color,.33,.19)
        self.fabric=mat('Awning fabric / '+color,color,.78)
        self.title=title
        self.index=index
        self.height=lot['h']
        self.proof=random.Random(index+884)

    def pt(self,x,y,z):
        return self.origin+Vector((x*self.c-y*self.s,x*self.s+y*self.c,z))

    def box(self,x,y,z,w,d,h,m):
        self.m.box(*self.pt(x,y,z),w,d,h,m,self.a)

    def beam(self,a,b,r,m):
        self.m.beam(self.pt(*a),self.pt(*b),r,m,8)

    def cylinder(self,x,y,z,r0,r1,h,m,n=14):
        self.m.cyl(*self.pt(x,y,z),r0,r1,h,m,n)

    def pane(self,x,y,z,w,h,ma):
        self.m.face([self.pt(x+u,y,z+v) for u,v in
                     ((-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2))],ma)

    def sign(self,x,y,z,words,size,ma,angle=0):
        text=bpy.data.curves.new(words,'FONT')
        text.body=words
        text.align_x=text.align_y='CENTER'
        text.space_character=1.19
        text.size=size
        text.extrude=.009
        text.bevel_depth=.002
        text.bevel_resolution=2
        text.materials.append(ma)
        obj=bpy.data.objects.new(words,text)
        self.m.collection.objects.link(obj)
        obj.location=self.pt(x,y,z)
        obj.rotation_euler=(PI/2,0,self.a+angle)

    def cup(self,x,y,z):
        p=self.p
        self.cylinder(x,y,z+.004,.078,.081,.01,p['ceramic'],20)
        self.cylinder(x,y,z+.052,.032,.052,.092,p['ceramic'],20)
        self.cylinder(x,y,z+.099,.045,.045,.002,p['coffee'],20)
        for j in range(8):
            def rim(k):
                t=PI*k/8
                return x+.042+.032*math.sin(t),y,z+.057+.029*math.cos(t)
            self.beam(rim(j),rim(j+1),.006,p['ceramic'])

    def cafe(self,x,y):
        p=self.p
        self.cylinder(x,y,.758,.45,.45,.045,p['wood'],28)
        self.cylinder(x,y,.386,.054,.035,.716,p['steel'])
        self.cylinder(x,y,.05,.28,.105,.07,p['steel'])
        self.cup(x+.185,y-.06,.781)
        self.cup(x-.181,y+.05,.781)
        self.cylinder(x,y,.892,.044,.047,.22,p['bottle'])
        self.cylinder(x,y,1.035,.027,.022,.074,p['bottle'])
        for sign in (-1,1):
            u=x+.659*sign
            self.cylinder(u,y,.473,.19,.19,.06,p['wood'],22)
            for side in (-1,1):
                for turn in (-1,1):
                    self.beam((u+.152*side,y+.157*turn,.032),(u+.11*side,y+.115*turn,.452),.015,p['steel'])
                self.beam((u+.132*sign,y+.132*side,.46),(u+.209*sign,y+.148*side,.884),.021,p['wood'])
            self.box(u+.209*sign,y,.85,.047,.36,.113,p['wood'])

    def prints(self,x,y,z,w,h):
        p=self.p
        self.box(x,y,z,w,.055,h,p['steel'])
        self.pane(x,y-.03,z,w-.047,h-.047,p['plaster'])
        self.pane(x,y-.034,z,w*.91,h*.91,self.proof.choice(p['Prints']))

    def light(self,x,y,z,watts,radius):
        data=bpy.data.lights.new('Warm pool','POINT')
        data.energy=watts
        data.color=(1,.51,.22)
        data.shadow_soft_size=radius
        obj=bpy.data.objects.new(self.title+' / lamp',data)
        obj.location=self.pt(x,y,z)
        self.m.collection.objects.link(obj)

    def flowerpot(self,x,y,r,z=0):
        p=self.p
        self.cylinder(x,y,z+r,.71*r,r,2*r,p['slate'])
        self.cylinder(x,y,z+2*r,.91*r,.91*r,.04,p['soil'])
        for _ in range(60):
            a=RNG.random()*2*PI
            reach=r*RNG.uniform(.35,1.26)
            h=r*RNG.uniform(.6,2.16)
            points=[(x+u*math.cos(a)-v*math.sin(a),y+u*math.sin(a)+v*math.cos(a),z+2*r+t)
                    for u,v,t in [(0,0,0),(reach*.55,r*.13,h*.91),(reach,0,h), (reach*.56,-r*.13,h*.84)]]
            self.m.face([self.pt(*q) for q in points],RNG.choice(p['plants']))

    def lantern(self,x,z):
        p=self.p
        self.beam((x,0,z+.47),(x,-.69,z+.47),.032,p['steel'])
        self.beam((x,-.68,z+.48),(x,-.68,z+.21),.03,p['steel'])
        self.cylinder(x,-.68,z+.23,.225,.044,.15,p['steel'])
        self.cylinder(x,-.68,z,.131,.155,.36,p['lamp'],6)
        self.cylinder(x,-.68,z-.22,.05,.16,.11,p['steel'])
        for j in range(6):
            theta=j*PI/3+self.a
            u=x+.15*math.cos(theta)
            v=-.68+.15*math.sin(theta)
            self.beam((u,v,z-.18),(u,v,z+.19),.013,p['steel'])
        self.light(x,-.76,z,58,.25)

    def interior(self,x,width,i):
        p=self.p
        box=self.box
        cafe=self.index in (358,346)
        prints=self.index in (386,330)
        box(x,3.4,1.75,width,.14,3.5,p['wood'])
        box(x,1.68,.039,width,3.33,.07,p['wood'])
        if prints:
            for dx in (-.31,0,.31):
                self.prints(x+dx*width,3.21,1.63,width*.269,1.37)
        for j in range(0 if prints else 6):
            base=.4+j*.39
            box(x,3.13,base,width,.46,.055,p['wood'])
            if cafe:
                for k in range(-7,8):
                    if RNG.random()<.21:continue
                    u=x+k*width/16
                    ma=RNG.choice([p['bottle'],p['bottle'],p['red'],p['brass']])
                    self.cylinder(u,3.02,base+.135,.055,.055,.21,ma)
                    self.cylinder(u,3.02,base+.281,.026,.021,.083,ma)
                    self.cylinder(u,3.02,base+.153,.056,.056,.08,p['ceramic'])
                    self.pane(u,2.962,base+.153,.08,.077,self.proof.choice(p['Labels']))
                continue
            u=-width*.48
            while u<width*.46:
                w=RNG.uniform(.045,.125)
                h=RNG.uniform(.2,.335)
                box(x+u+w/2,3.04,base+.026+h/2,w-.006,.19,h,RNG.choice(p['books']))
                if self.proof.random()<.84:
                    self.pane(x+u+w/2,2.942,base+.026+h/2,w-.008,h-.004,self.proof.choice(p['Books']))
                elif RNG.random()<.34:
                    box(x+u+w/2,2.941,base+.10,w-.014,.01,.015,p['brass'])
                u+=w
        for dx in (-.32,0,.32):
            u=x+width*dx
            self.beam((u,.98,3.39),(u,.98,2.48),.012,p['steel'])
            self.cylinder(u,.98,2.43,.23,.055,.23,p['brass'])
            self.cylinder(u,.98,2.29,.089,.11,.12,p['lamp'])
        self.light(x,1.55,2.4,148,.46)
        if i!=2:
            box(x,.57,.8,width*.82,.72,.095,p['wood'])
            for j in (-1,1):
                box(x+j*width*.35,.57,.39,.075,.58,.78,p['steel'])
            if prints:
                self.prints(x,.55,1.26,.58,.81)
            if cafe:
                for j in range(-2,3):
                    self.cup(x+.29*j,.42,.855)
            for j in range(0 if cafe or prints or getattr(self,'display_books',False) else 6):
                u=x+width*RNG.uniform(-.31,.31)
                for k in range(RNG.randrange(1,5)):
                    box(u,.56,.88+k*.058,.225,.29,.055,RNG.choice(p['books']))
                    box(u,.556,.88+k*.058,.218,.299,.038,p['plaster'])
            self.flowerpot(x+.31*width,.67,.143,.85)

    def upper(self):
        p=self.p
        box=self.box
        levels=max(2,round((self.height-4.4)/3.43))
        step=(self.height-4.4)/levels
        bays=round(self.w/2.98)
        gap=self.w/bays
        for floor in range(levels):
            base=4.04+step*floor
            # Real recessed openings between rusticated piers and sill courses.
            for i in range(bays):
                x=(i+.5)*gap-self.w/2
                w=gap*.53
                low=base+.7
                high=base+step-.46
                mid=(low+high)/2
                box(x,.57,base+.35,gap,.85,.7,p['mortar'])
                box(x,.57,high+.23,gap,.85,.46,p['mortar'])
                for side in [-1,1]:
                    u=x+side*(gap+w)/4
                    box(u,.58,mid,(gap-w)/2,.8,high-low,p['mortar'])
                    for j in range(9):
                        height=step/9
                        box(u,.109,base+(j+.5)*height,(gap-w)/2-.013,.23+RNG.random()*.025,height-.014,RNG.choice(p['stone']))
                    box(x+side*(w/2+.057),-.026,mid,.138,.252,high-low+.076,p['lime'])
                for j in range(3):
                    box(x,.082,base+.113+j*.235,w-.01,.189,.224,RNG.choice(p['stone']))
                box(x,.07,high+.236,w,.21,.46,p['stone'][1])
                box(x,-.068,low,w+.44,.44,.163,p['lime'])
                box(x,-.036,high+.098,w+.4,.38,.201,p['lime'])
                box(x,-.05,high+.247,w+.55,.405,.098,p['lime'])
                for dx in (-.49,0,.49):
                    box(x+w*dx,.165,mid,.064,.1,high-low,p['steel'])
                for dz in (-.49,-.06,.49):
                    box(x,.162,mid+dz*(high-low),w,.12,.071,p['steel'])
                self.pane(x,.23,mid,w,high-low,p['glass'])
                lit=RNG.random()<.42
                backdrop=mat('Window shadow','232932') if not lit else mat('Linen / warm','ffc783',.8,0,.32)
                box(x,1.02,mid,w,.08,high-low,backdrop)
                for sign in (-1,1):
                    for k in range(RNG.randint(3,7)):
                        box(x+sign*(w*.47-.048*k),.45+.028*(k%2),mid,.049,.055,high-low,
                            p['plaster'] if not lit else mat('Twilight curtain','e4b885',.88,0,.14))
                if floor==0 and i%2==0:
                    box(x,-.28,low-.11,w+.24,.65,.13,p['lime'])
                    for j in range(13):
                        u=x+(j/12-.5)*(w+.19)
                        self.beam((u,-.568,low),(u,-.568,low+.82),.019,p['steel'])
                    box(x,-.57,low+.82,w+.3,.06,.075,p['steel'])
            for z,h,y in [(0,.12,-.05),(.11,.085,-.08)]:
                box(0,y,base+z,self.w+.19,.25,h,p['lime'])
        roof=self.height-.36
        for i in range(4):
            box(0,self.d/2,roof+i*.115,self.w+.23*i,self.d+.22*i,.118,p['lime'] if i<3 else p['slate'])
        for i in range(int(self.w/.38)):
            box(i*.38-self.w*.5+.19,-.09,roof-.13,.19,.34,.29,p['lime'])
        for side in (-1,1):
            x=side*(self.w/2-.16)
            self.cylinder(x,-.22,roof/2,.072,.072,roof,p['steel'])
            for j in range(1,int(roof),2):
                self.cylinder(x,-.22,j,.089,.089,.07,p['brass'])

    def build(self):
        p=self.p
        box=self.box
        # Rear core and street-level commercial units.
        box(0,(self.d+3.44)/2,self.height*.5,self.w,self.d-3.44,self.height,p['return'])
        box(0,2.14,(4+self.height)/2,self.w,2.38,self.height-4,p['stone'][2])
        for side in (-1,1):
            box(side*(self.w/2-.08),1.81,self.height*.5,.16,3.39,self.height,p['lime'])
        gap=self.w/5
        box(0,1.48,3.75,self.w,3.66,.65,self.paint)
        box(0,-.36,3.59,self.w+.11,.28,.88,self.paint)
        for z in (3.12,3.21,4.0,4.075):
            box(0,-.42,z,self.w+.18,.33,.063,p['brass'] if z==3.21 else p['steel'])
        self.sign(0,-.55,3.61,self.title,.598,p['letter'])
        for u,word in ((-.39,'EST.  1986'),(.39,'SILVERVILLE')):
            self.sign(u*self.w,-.55,3.63,word,.165,p['letter'])
        for sign in (-1,1):
            x=sign*(self.w*.5-.42)
            self.beam((x,-.12,4.54),(x,-1.56,4.54),.044,p['steel'])
            box(x,-1.03,3.82,.111,.922,1.12,p['brass'])
            box(x,-1.03,3.82,.128,.875,1.06,self.paint)
            for face in (-1,1):
                self.sign(x+.071*face,-1.03,3.86,str(self.index%100),.46,p['letter'],face*PI/2)
        if self.index in (358,346):
            for sign in (-1,1):
                self.cafe(sign*gap,-1.17)
        for j in range(6):
            u=(j-2.5)*gap
            box(u,-.028,1.56,.27,.42,3.13,self.paint)
            for dx in (-.106,.106):
                box(u+dx,-.259,1.703,.026,.052,2.28,self.paint)
            for z in (.56,2.82):
                box(u,-.26,z,.218,.049,.034,self.paint)
            box(u,-.205,.144,.39,.267,.288,p['slate'])
            for z,h,w in [(.22,.44,.36),(.47,.09,.39),(2.93,.124,.36),(3.04,.12,.47)]:
                box(u,-.058,z,w,.53,h,self.paint)
            if j in (0,2,3,5):self.lantern(u,2.35)
        for i in range(5):
            x=(i-2)*gap
            self.interior(x,gap-.16,i)
            self.pane(x,.037,1.53,gap-.26,3.05,p['glass'])
            for dz in (.46,2.58,2.96):
                box(x,-.01,dz,gap,.15,.076,self.paint)
            for dx in (-.25,0,.25):
                box(x+gap*dx,-.014,1.5,.047,.13,3,self.paint)
            if i==2:
                box(x,1.6,.038,gap,3.42,.062,p['slate'])
                for side in (-1,1):
                    u=x+.096*side
                    for z in (1.02,1.45):
                        box(u,-.131,z,.08,.101,.066,p['brass'])
                    self.beam((u,-.177,1.02),(u,-.177,1.45),.021,p['brass'])
                self.sign(x,-.115,2.077,'09  —  20',.071,p['letter'])
                self.sign(x,-.114,2.26,'OPEN',.149,p['letter'])
            else:
                box(x,-.034,.225,gap,.18,.45,self.paint)
                box(x,-.145,.437,gap,.16,.08,p['brass'])
                for j in range(12):
                    u=x+((j+.5)/12-.5)*(gap-.25)
                    w=(gap-.25)/12
                    fabric=self.fabric if j%6 not in (0,5) else p['canvas']
                    self.m.face([self.pt(u+dx,y,z)for dx,y,z in [(-w/2,-.3,3.04),(w/2,-.3,3.04),(w/2,-1.58,2.68),(-w/2,-1.58,2.68)]],fabric)
                    box(u,-1.58,2.614,w,.027,.142,fabric)
                    box(u,-1.581,2.558,w,.033,.017,p['canvas'])
                for sign in (-1,1):
                    u=x+sign*(gap-.25)/2
                    self.beam((u,-.14,2.22),(u,-1.56,2.68),.02,p['brass'])
        for x in (-gap*1.49,gap*1.5):
            self.flowerpot(x,-.49,.31)
        # Front paving and rain channels.
        count=round(self.w/.78)
        w=self.w/count
        for i in range(count):
            for j in range(6):
                box((i+.5)*w-self.w/2,-.222-j*.45,.013,w-.009,.443,.035,RNG.choice(p['tile']))
        for x in (-gap*.78,gap*.78):
            self.cylinder(x,-.71,.38,.065,.054,.76,p['steel'])
            self.cylinder(x,-.71,.725,.06,.064,.061,p['brass'])
        for sign in (-1,1):
            x=sign*(self.w/2-.6)
            box(x,-2.1,.032,.43,.4,.025,p['steel'])
            for j in range(11):
                box(x-.186+.037*j,-2.1,.046,.019,.37,.019,p['slate'])
        for j in range(95):
            x=RNG.uniform(-self.w/2,self.w/2)
            y=-.24-RNG.random()**3*2.36 if j%2 else RNG.uniform(-2.64,-2.39)
            direction=RNG.random()*2*PI
            length=RNG.uniform(.036,.092)
            points=[self.pt(x+length*(u*math.cos(direction)-v*math.sin(direction)),
                            y+length*(v*math.cos(direction)+u*math.sin(direction)),.034+h)
                    for u,v,h in [(0,0,0),(.45,.35,.006),(1,0,.002),(.46,-.42,.008)]]
            self.m.face(points,RNG.choice([p['wood'],p['books'][1],p['red']]))
        self.upper()
        self.m.finish()
        for ob in self.m.collection.objects:
            if ob.type=='MESH':
                bevel=ob.modifiers.new('Edge highlights','BEVEL')
                bevel.width=.009
                bevel.segments=2
                bevel.limit_method='ANGLE'
                bevel.show_viewport=False

    def camera(self,title,start,end,lens,aperture=5.6):
        data=bpy.data.cameras.new(title)
        obj=bpy.data.objects.new(title,data)
        self.m.collection.objects.link(obj)
        obj.location=self.pt(*start)
        direction=self.pt(*end)-obj.location
        obj.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
        data.lens=lens
        data.clip_end=9000
        data.dof.use_dof=True
        data.dof.focus_distance=direction.length
        data.dof.aperture_fstop=aperture
        return obj


def replace_collection(name):
    # Only the derivative file receives these changes. Remove both old batches
    # and their meshes so they do not get saved as unused geometry.
    group=bpy.data.collections[name]
    old=list(group.objects)
    scene.collection.children.unlink(group)
    if group.users:
        return
    bpy.data.collections.remove(group)
    for ob in old:
        if ob.users==0:
            mesh=ob.data
            bpy.data.objects.remove(ob)
            if mesh.users==0:
                bpy.data.meshes.remove(mesh)


def camera(name,at,target,lens):
    data=bpy.data.cameras.new(name)
    data.lens=lens
    data.clip_end=10500
    obj=bpy.data.objects.new(name,data)
    obj.location=at
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
    scene.collection.objects.link(obj)
    return obj


def make():
    assert scene.name.startswith('01') and 'Silverville | Architecture' in bpy.data.collections
    lots=read_plan()['lots']
    shops={335:('NORTH QUAY  BOOKS','154338'),358:('THE RIVER ROOM','572b2b'),
           386:('ORCHARD  PRINTS','1a3540'),330:('FOUNDRY  PRESS','263946'),
           465:('ARCH  &  PAPER','293d2a'),346:('SILVER  STUDIO','652f32')}
    replace_collection('Silverville | Architecture')
    replace_collection('Riverside | 河湾住宅')
    homes=[lot for lot in lots if lot['type'] in ('row','detached','apartment')]
    assert len(homes)==306
    build_neighborhood(homes,Gardens())
    # The first eight sites are civic buildings. All dwellings (including the
    # 300 low-rise homes after the towers) already have Riverside meshes.
    other = [lot for i,lot in enumerate(lots) if i>=8 and i not in shops
             and lot['type'] not in ('row','detached','apartment')]
    assert len(other)+8+len(shops)+306 == len(lots)
    build_facades(other)
    materials=palette()
    store={}
    for index,(words,paint) in shops.items():
        street=Frontage(lots[index],words,paint,materials,index)
        street.build()
        store[index]=street
    light_roads(scene)
    margins(scene)
    foliage(scene)
    apply_surfaces(scene)
    diffuse_sky(scene)
    for obj in scene.objects:
        if obj.type=='LIGHT' and obj.data.type=='SUN':
            obj.data.energy=.39
            obj.data.angle=.16
    scene.world.node_tree.nodes['Background'].inputs[1].default_value=.185
    scene.view_settings.exposure=.44
    scene.cycles.samples=96
    scene.cycles.adaptive_threshold=.022
    scene.cycles.max_bounces=6
    scene.cycles.transparent_max_bounces=10
    scene.render.resolution_x=2560
    scene.render.resolution_y=1440
    scene.render.filepath='//renders/quay-'
    scene.name='01 • Silverville After Rain'
    shots=[
        store[335].camera('Q1 • The bookshop',(-10,-8,1.5),(0,.1,2.75),30),
        store[358].camera('Q2 • Blue hour',(7.7,-4.25,1.54),(-1.7,.34,2.03),30),
        store[465].camera('Q3 • The arcade',(-14,-6.5,1.23),(6,-.4,3.24),32),
        store[335].camera('Q4 • Under the awning',(5.8,-2.38,1.62),(1,-.25,1.61),45,3.2),
        store[386].camera('Q5 • Across the road',(-7,-19,3.1),(0,1,5.85),34),
        store[330].camera('Q6 • River walk',(-10,-3.7,1.58),(9,-.36,2.73),29),
    ]
    # Keep every original cut. Fit one new view between consecutive cuts.
    lot=lots[35]
    def terrace(x,y,z):
        a=lot['a']
        y-=lot['d']*.5
        return (lot['x']+x*math.cos(a)-y*math.sin(a),lot['y']+x*math.sin(a)+y*math.cos(a),z)
    extra=[
        camera('Q7 • The terraces',terrace(-12,-6,1.61),terrace(8,1,3.8),33),
        camera('Q8 • North crossing',(-62,101,2),(-7,101,6),38),
        camera('Q9 • Island gardens',(-57,-142,11),(-9,36,11),24),
        camera('Q10 • Last train',(74,157,31),(0,247,22),32),
        camera('Q11 • Silver Creek',(-66,-198,20),(-96,79,37),24),
        store[386].camera('Q12 • The print room',(6,-3,1.53),(-2,3,1.6),47,4.5)
    ]
    order=[shots[2],shots[0],shots[1],*shots[3:],*extra]
    for index,cam in enumerate(order):
        cam['gallery']=index
        frame=1+index%6*480+240*(index//6)
        mark=scene.timeline_markers.new(cam.name,frame=frame)
        mark.camera=cam
    scene.camera=shots[2]
    scene.frame_set(84)
    bpy.context.view_layer.update()
    bpy.context.preferences.filepaths.save_version=0
    output = ROOT/'output/models/Silverville-After-Rain.blend'
    if '--proof' in sys.argv:
        output = ROOT/'tmp/scratch'/sys.argv[sys.argv.index('--proof')+1]
    bpy.ops.wm.save_as_mainfile(filepath=str(output),compress=True)


if __name__=='__main__':
    make()
