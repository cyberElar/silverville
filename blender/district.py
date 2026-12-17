"""City-scale variation. Reuse the teaching neighbourhood and expand along public transport."""
import sys,math,random,bpy
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'blender'))
from urban_utils import mat,Urban
from metropolis import add_downtown
from rail import add_rail
from trees import add_trees
from math import sin,cos,pi
r=random.Random(371)
pick=r.choice
rn=r.uniform
scene=bpy.context.scene
prefs=bpy.context.preferences.addons['cycles'].preferences
try:
    prefs.compute_device_type='OPTIX'
    prefs.refresh_devices()
    if any(d.type=='OPTIX' for d in prefs.devices):
        for d in prefs.devices:d.use=d.type=='OPTIX'
        scene.cycles.device='GPU'
except Exception as exc:print(exc)
draft='--draft' in sys.argv
scene.unit_settings.scale_length=1
scene.unit_settings.length_unit='METERS'
scene['Model']='Silverville | speculative metropolitan study'
scene['Cameras']='04 valley, 05 embankment, 06 station; first 3 cameras from reference study.'
# Move scenery to the far edge of the developed valley.
for ob in bpy.data.collections['Silverville • distant watershed'].objects:
    ob.location.y+=620
    ob.scale=(2.20,1.33,1.58)
m=Urban('06   Basin   |   道路与滨水街区')
grass=mat('Grass','#637844')
pale=mat('Curb','#a39f95')
road=mat('Road','#48484a')
stripe=mat('Paint','#e6dabc')
stone=mat('River wall','#776e5a')
wood=mat('Planks','#ab855f')
glass=mat('Lake glass','#285066',.17,.67)
window=mat('Lake lights','#ffd99b',.35,.06,1.48)
lamp=mat('Lamp','#ffae50',.24,.02,6.5)
dark=mat('Iron','#353d40',.35,.6)
bright=mat('Pearl','#ccd4ce')
tiles=mat('Tile','#8f5034')
red=mat('Rear markers','#ff2609',.24,.1,2)
facades=[mat('Outer '+t,t) for t in ('#d6c8b1','#cdcdbe','#88949b','#9a8266','#998079','#a68a78','#baa07e','#835545')]
def mark(p,q,w,d,z,material):
    m.box(p,q,z-.06,w,d,.12,material)
def path(points,width,z,material):
    for ((x,y),(u,v)) in zip(points,points[1:]):
        dx=u-x;dy=v-y
        m.box((x+u)*.5,(y+v)*.5,z-.075,math.hypot(dx,dy)+.48,width,.15,material,math.atan2(dy,dx))
# Additional river course above and below the reference area, including two curving quays.
trees=[]
def tree(x,y,h=9,g=0):
    trees.append([x,-y,h,g,1 if r.random()<.18 else 0])
river=bpy.data.objects.get('Silver Creek  |  银溪').data.materials[0]
for s in [1,-1]:
    def cross(y):
        t=min(1,(y-225)/34)
        if s==1:
            x=(-10)*(1-t)+t*(11*sin((y-265)/106)-4)
            w=(20*(1-t)+t*(36+4*sin((y-265)/48)))
        else:
            x=14+65*sin((y-225)/116)
            w=22+t*26
        return (x-w,x+w)
    for y in range(225,1135,5):
        (l,h),(l2,h2)=cross(y),cross(y+5)
        # Outside land and river are joined, without a visible baseboard edge.
        for a,b,side in [(l,l2,-1),(h,h2,1)]:
            end=side*1710
            m.face([(a,s*y,-.10),(end,s*y,-.10),(end,s*(y+5),-.10),(b,s*(y+5),-.10)][::side*s],grass)
            m.face([(a,s*y,-.1),(b,s*(y+5),-.1),(b,s*(y+5),-4),(a,s*y,-4)],stone)
            path([(a+side*3,s*y),(b+side*3,s*(y+5))],5,.02,pale)
            if y%15==0:
                m.cyl(a+side, s*y,1.58,.081,.05,3.2,dark,6);m.cyl(a+side,s*y,3.27,.14,.14,.41,lamp,8)
            if y%10==0 and y>283 and y<860:tree(a+side*9,s*y,rn(7,14))
        m.face([(l,s*y,-3.2),(h,s*y,-3.2),(h2,s*(y+5),-3.2),(l2,s*(y+5),-3.2)][::s],river)
for side in (-1,1):
    mark(side*1005,0,1410,450,-.10,grass)
# Extend the boulevard around both banks; add real connections to the external streets.
for s in [-1,1]:
    for y in [-153.5,-74.5,83.5,162.5]:
        path([(282*s,y),(320*s,y)],7,.065,road)
    for x in [90,282]:
        for a,b in [(162.5,245),(-153.5,-246)]:
            if b<0 and x==90:continue
            x0=x*s
            path([(x0,a),(x0,b)],8,.09,road)
            path([(x0,a),(x0,b)],.17,.18,stripe)
# Build individually articulated apartment streets on both sides of the rail district.
def midrise(x,y,w,d,h,z,angle=0):
    base=pick(facades); trim=pick([bright,dark,base])
    def local(dx,dy,cz,ww,dep,ht,c):
        m.box(x+cos(angle)*dx-sin(angle)*dy,y+sin(angle)*dx+cos(angle)*dy,z+cz,ww,dep,ht,c,angle)
    local(0,0,h/2,w,d,h,base)
    local(0,0,h+.23,w+.65,d+.6,.46,trim)
    local(-w*.15,1,h+1.51,w*.37,d*.38,2.5,base)
    for k in range(2):
        local(w*.24,k*3.2-2,h+.97,2.5,2.5,1.3,dark)
    stories=round(h/3.48)
    for j in range(stories):
        zz=1.7+j*3.48
        if zz+1>h:break
        local(0,0,zz,w+.18,d+.18,1.86,glass)
        if j%4==2:local(0,0,zz-1.16,w+1.2,d+1.2,.26,trim)
        # Centre between the actual vertical ribs, keeping seams on both edges.
        for sign in [-1,1]:
            if r.random()<.61:
                bay=int(r.random()*4)-1.5
                local(bay*.215*w,sign*(d*.5+.104),zz,.215*w-1.16,.032,1.78,window)
            if r.random()<.3:
                bay=int(r.random()*4)-1.5
                local(sign*(w*.5+.104),bay*.215*d,zz,.032,.215*d-.90,1.78,window)
    for sign in [-1,1]:
        for k in range(-2,3):
            local(k*w*.215,d*.5*sign,h*.5,1.05,.48,h,trim)
            local(w*.5*sign,k*d*.215,h*.5,.48,.79,h,trim)
def sedan(x,y,along=True):
    w,d=(4.5,1.91) if along else (1.91,4.5)
    mark(x,y,w,d,1.0,pick([bright,facades[3],dark,glass]))
    m.box(x,y,.6,w,d,.74,dark)
    m.box(x,y,1.23,w*.74,d*.74,.69,glass)
    m.box(x,y,1.57,w*.72,d*.72,.13,pick([bright,facades[4],dark]))
    m.box(x+w/2,y,.7,.1,d*.73,.15,lamp)
# Reference grid bends and becomes lower at the far slopes.
for s in (-1,1):
    for i in range(10):
        x1=320+84*i
        for j in range(12):
            y1=-570+j*82
            if y1<288 and y1+82>230:continue
            if s==-1 and x1<448 and y1>290:continue
            if r.random()<.11:continue
            u=s*(x1+42);v=y1+41
            path([(s*x1,y1),(s*x1,y1+82)],10,.025,road)
            path([(s*x1,y1),(s*(x1+84),y1)],10,.035,road)
            mark(u,v,70,68,.04,pale)
            for k in range(4):
                tree(u+rn(-29,29),v-31,rn(5,12)); tree(u+31,v+rn(-29,29),rn(4,11))
                m.cyl(u-33+k*19,y1+6,2.76,.096,.072,5.5,dark,6)
                m.box(u-33+k*19,y1+6,5.6,.63,.63,.44,lamp)
                sedan(u-29+k*19,y1+pick([2,-2]))
            for dx,dy in [(-16,-15),(-16,15),(16,-15),(16,15)]:
                floors=pick([3,4,4,5,6,7,9,10,11,14]) if i<6 else pick([2,3,4,5])
                if i<3 and j in [7,8,11] and r.random()<.48:floors=r.randint(12,24)
                midrise(u+dx,v+dy,rn(17,26),rn(15,23),floors*3.48,.1)

for x in [-273,-187,177,261]:
    for y in (-282,-365,-448,-531):
        if x==177 and y<-300:continue
        mark(x,y,76,73,.04,pale)
        path([(x-42,y-42),(x+42,y-42)],9,.08,road)
        path([(x-42,y-42),(x-42,y+42)],9,.08,road)
        for i in [-17,17]:
            for j in [-17,17]:
                midrise(x+i,y+j,25,24,3.48*r.randint(3,7),.09)
                tree(x+i*1.88,y+j,8.4)
# Linear neighbourhoods climb towards the foothills.
for row in range(6):
    y=325+row*81
    path([(68,y-35),(765,y-35)],10,.07,road)
    for j in range(8):
        x=101+79*j
        if x>320 and y<420:continue
        mark(x,y,66,57,.11,pale)
        path([(x-39,y-38),(x-39,y+48)],9,.07,road)
        for d in (-1,1):
            ny=y+rn(-4,4)
            midrise(x+d*15,ny,22,rn(23,35),3.48*r.randint(5,18 if row<3 else 9),.18)
            for k in range(5):tree(x+d*rn(3,33),y+pick([1,-1])*24,rn(6,12))
for i in range(1540):
    x,y=rn(-1100,1100),rn(440,842)
    if y<640 and -459<x<775:continue
    if y>615 and x<-60 and x>-820 and i%3==0:midrise(x,y,16,12,r.randint(2,4)*3.48,0)
    else:tree(x,y,rn(6,19))
# Link the foot of the business district across the river.
for ab in (-1,1):
    path([(68*ab,289),(68*ab,700)],9,.065,road)
    path([(61*ab,289),(61*ab,700)],2,.06,pale)
    for i in range(32):tree(54*ab,303+i*12,rn(7,11))
for y in [414,612]:
    m.box(0,y,1,146,13,1.6,stone)
    m.box(0,y,1.9,146,10,.3,road)
    for x in [-36,36]:
        m.box(x,y,-1,2,11,5,stone)
    for s in (-1,1):
        m.box(0,y+s*6,2.47,146,.29,.96,dark)
        m.box(0,y+s*6,3,146,.25,.1,lamp)
        for x in range(-65,67,15):m.cyl(x,y+s*6,4.18,.07,.05,4.7,dark)
m.finish()
add_downtown()
add_rail()
add_trees(trees)
# Contrast decreases with distance in the clear mountain air.
def cam(name,location,look,focal):
    data=bpy.data.cameras.new(name);data.lens=focal;data.clip_end=11000;data.clip_start=.26
    ob=bpy.data.objects.new(name,data);scene.collection.objects.link(ob)
    ob.location=location;ob.rotation_euler=(Vector(look)-Vector(location)).to_track_quat('-Z','Y').to_euler()
    return ob
views={
    'city':cam('04  The valley',(112,-471,131),(-71,183,58),31),
    'waterfront':cam('05  Waterside',(11,-162,10),(-51,35,30),21.5),
    'station':cam('06  Evening express',(98,141,52),(-111,350,61),30)
}
scene.camera=views['city']
scene.render.resolution_x,scene.render.resolution_y=(1152,608) if draft else (2880,1520)
scene.cycles.samples=5 if draft else 32
scene.cycles.adaptive_threshold=.08 if draft else .025
# Scatter sunlight into the distant streets. The mist pass is distance-based.
scene.view_layers[0].use_pass_mist=True
ms=scene.world.mist_settings
ms.start=130;ms.depth=2100;ms.falloff='LINEAR'
nt=scene.compositing_node_group
rl=next(n for n in nt.nodes if n.type=='R_LAYERS')
out=next(n for n in nt.nodes if n.type=='GROUP_OUTPUT')
mist=nt.nodes.new('ShaderNodeMix');mist.data_type='RGBA'
mist.inputs[7].default_value=(.131,.185,.253,1.0)
mist.location=(205,-150);out.location=(490,140)
atten=nt.nodes.new('ShaderNodeMath');atten.operation='MULTIPLY';atten.inputs[1].default_value=.39
atten.location=(-100,-250)
nt.links.new(rl.outputs['Mist'],atten.inputs[0])
nt.links.new(atten.outputs[0],mist.inputs[0])
nt.links.new(out.inputs[0].links[0].from_socket,mist.inputs[6])
nt.links.new(mist.outputs[2],out.inputs[0])
for name,obj in views.items():
    scene.camera=obj
    scene.render.filepath=str(root/('tmp' if draft else 'output/images')/('Silverville-'+name+'.png'))
    if name=='city' and not draft:
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(root/'output/models/Silverville-City.blend'),compress=True)
    bpy.ops.render.render(write_still=True)

