"""Install the close-up edition in the existing city at full scale."""
from math import pi, tau, sin, cos, atan2
from random import Random
from pathlib import Path
import json
import sys

import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/name) for name in ('live/closeup','live','blender')]
from avenues import build_avenues
from promenade import add_promenade
from quayside import read_plan, palette, replace_collection, camera
from streetscape import point
from surfaces import layout_uv
from urban_utils import mat
from parts import City, material
import library, furniture, terrace, walkers, plain, transit


class Streets:
    def __init__(self,city):
        self.city=city
        self.rng=Random(780)
        self.spots={}

    def amenity(self,m,frame,bike,index):
        x,y,nx,ny=frame
        angle=atan2(-nx,ny)
        def at(u,v,z=.12):
            return (x+u*ny+v*nx,y-u*nx+v*ny,z)
        self.spots[index]=(Vector(at(0,0)),angle,bike)
        def add(key,u,v,turn=0,scale=1):
            return self.city.add(key,at(u,v),angle+turn,scale)
        if bike:
            for u in (-1.23,1.23):
                for sign in (-1,1):
                    m.beam(at(u+.312*sign,.195),at(u+.312*sign,.195,.906),.032,
                           material('Rain iron'),14)
                    m.cyl(*at(u+.312*sign,.195,.14),.101,.082,.04,material('Rain iron'),20)
                m.beam(at(u-.332,.195,.904),at(u+.332,.195,.904),.032,material('Rain iron'),14)
            add('Touring bicycle',1.24,-.084,.031)
            if index%3==0:
                add('Touring bicycle',-1.23,-.104,pi-.056)
            else:
                add('Hydrant' if index%2 else 'Faded hydrant',-1.93,-.108)
        else:
            add('Quay bench',-.295,0)
            add('Sorting station',1.315,0)
            if index in (335,358,465,386):
                point(self.city.layer('Avenue lighting'),'Shopfront bounce',
                      at(.64,-1.02,2.74),58,.87,(1,.674,.395))
            if index%2:
                add('Faded hydrant',-1.844,0,.29)
        if index%3!=2:
            mname='weed_plant_02_'+self.rng.choice('abcde')+'_LOD0'
            mesh=self.city.assets[mname]
            verts=mesh.vertices
            cx=sum(v.co.x for v in verts)/len(verts)
            cy=sum(v.co.y for v in verts)/len(verts)
            self.city.add(mname,Vector(at(-.9,.29))-Vector((cx,cy,0)),0)
        # The little inspection hatch is flush with the paving.
        self.city.add('Drain',at(.264,-.938,.12),angle)

    def visitor(self,x,y,z,s,seated):
        angle=0 if s==1 else pi
        if seated:
            self.city.add(self.rng.choice(('man-sitting-on-chair','old-man-sitting-on-bench')),
                          (x+s*.134,y,z),angle,1,'Riverside visitors')
        else:
            kind='korean-man-in-casual-clothes' if z>.5 else self.rng.choice(
                ('hiker-with-backpack','woman-with-shopping-bags','tourist-with-camera','man-drinking-coffee'))
            self.city.add(kind,(x,y,z),angle,layer='Riverside visitors')

    def seat(self,x,y,z,s):
        self.city.add('Quay bench',(x,y,z),s*pi/2,layer='Riverside')

    def lamp(self,x,y):
        self.city.add('street_lamp_01',(x,y,.201),layer='Riverside')
        point(self.city.layer('Riverside'),'Glowing lantern',(x,y,3.518),58,.24)

    def table(self,x,y,col,occupied):
        self.city.add('Terrace setting',(x,y,.256),layer='Riverside')
        self.city.add('Parasol',(x,y+.77,.256),layer='Riverside')
        if occupied:
            self.city.add('man-sitting-on-chair',(x-.528,y,.256),layer='Riverside visitors')

    def remove_previous(self):
        scene=self.city.scene
        for prefix in ('Avenues •','Island •'):
            old=next(c for c in scene.collection.children if c.name.startswith(prefix))
            lights=[o for o in old.objects if o.type=='LIGHT']
            for light in lights:
                self.city.layer('Avenue lighting').objects.link(light)
                old.objects.unlink(light)
            replace_collection(old.name)


def shopfronts(city,lots):
    shops={335:('NORTH QUAY  BOOKS','154338'),358:('THE RIVER ROOM','572b2b'),
           386:('ORCHARD  PRINTS','1a3540'),330:('FOUNDRY  PRESS','263946'),
           465:('ARCH  &  PAPER','293d2a'),346:('SILVER  STUDIO','652f32')}
    scene=city.scene
    mats=palette()
    store={}
    for index,(words,color) in shops.items():
        old=scene.collection.children['Quayside / '+words]
        for ob in list(old.objects):
            if ob.type=='CAMERA':
                scene.collection.objects.link(ob)
                old.objects.unlink(ob)
            else:
                bpy.data.objects.remove(ob,do_unlink=True)
        bpy.data.collections.remove(old)
        street=terrace.CloseFront(lots[index],words,color,mats,index,city)
        street.build()
        street.add_outside()
        store[index]=street
    bpy.context.view_layer.update()
    for c in scene.collection.children:
        if c.name.startswith(('Avenues •','Island •','Ironmongery /','Quayside /','East bank •')):
            for ob in c.objects:
                if ob.type=='MESH':
                    layout_uv(ob)
    return store


def sweaters(city):
    # Only tint dyed green fabric, leaving faces, boots and denim unchanged.
    src=city.groups['man-sitting-on-chair']
    variants=[src]
    for name,color in [('Burgundy',(.36,.063,.047,1)),('Ink',(.05,.12,.19,1))]:
        group=bpy.data.collections.new('Reading / '+name)
        obj=src.objects[0].copy()
        group.objects.link(obj)
        m=obj.material_slots[0].material.copy()
        obj.material_slots[0].link='OBJECT'
        obj.material_slots[0].material=m
        nodes,link=m.node_tree.nodes,m.node_tree.links.new
        p=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
        base=p.inputs['Base Color']
        raw=base.links[0].from_socket
        split=nodes.new('ShaderNodeSeparateColor')
        split.location=(-835,-730)
        link(raw,split.inputs[0])
        rb=nodes.new('ShaderNodeMath')
        rb.location=(-590,-804)
        rb.operation='MAXIMUM'
        link(split.outputs[0],rb.inputs[0])
        link(split.outputs[2],rb.inputs[1])
        excess=nodes.new('ShaderNodeMath')
        excess.location=(-383,-706)
        excess.operation='SUBTRACT'
        link(split.outputs[1],excess.inputs[0])
        link(rb.outputs[0],excess.inputs[1])
        mask=nodes.new('ShaderNodeMath')
        mask.operation='MULTIPLY'
        mask.location=(-213,-711)
        mask.inputs[1].default_value=17
        mask.use_clamp=True
        link(excess.outputs[0],mask.inputs[0])
        dye=nodes.new('ShaderNodeMixRGB')
        dye.location=(5,-604)
        link(mask.outputs[0],dye.inputs[0])
        link(raw,dye.inputs[1])
        dye.inputs[2].default_value=color
        link(dye.outputs[0],base)
        variants.append(group)
    seated=[o for o in city.layer('Riverside visitors').objects if o.instance_collection==src]
    for i,o in enumerate(seated):
        o.instance_collection=variants[i%len(variants)]


def portraits(city,store,streets):
    scene=city.scene
    shots=[]
    def local(key,code,eye,look,lens,aperture=5.6):
        origin,angle,_=streets.spots[key]
        def pt(pos):
            x,y,z=pos
            return origin+Vector((x*cos(angle)-y*sin(angle),x*sin(angle)+y*cos(angle),z))
        ob=camera(code,pt(eye),pt(look),lens)
        ob.data.dof.use_dof=True
        ob.data.dof.focus_distance=(pt(look)-ob.location).length
        ob.data.dof.aperture_fstop=aperture
        shots.append(ob)
    for key,(pt,angle,bike) in streets.spots.items():
        print('SPOT',key,'bike' if bike else 'seat',[round(v,2) for v in pt],round(angle,2))
    bench=min((k for k in streets.spots if not streets.spots[k][2]),
              key=lambda k:(streets.spots[k][0]-store[335].origin).length)
    bike=min((k for k in streets.spots if streets.spots[k][2]),
             key=lambda k:(streets.spots[k][0]-store[465].origin).length)
    local(bench,'D1 • The street bench',(2.95,-3.68,1.24),(.39,0,.594),42)
    local(bike,'D2 • Two wheels',(-.28,-2.47,1.04),(1.21,-.106,.591),40)
    gap=store[358].w/5
    shots.append(store[358].camera('D3 • Morning china',(-gap+.43,-1.91,1.2),(-gap,-1.207,.797),55,9))
    shots.append(store[335].camera('D4 • Under glass',(-4.107,-1.29,1.31),(-3.921,.63,1.038),54,6.3))
    shots.append(camera('D5 • Wetland edge',(-92,1100,91),(112,2250,0),31))
    shots.append(camera('D6 • Across the plain',(185,-379,147),(-54,104,29),29))
    shots.append(store[335].camera('D7 • Window shopping',(-3.5,-2.39,1.417),
                                  (1.141,-1.16,1.285),56,4.5))
    shots.append(store[358].camera('D8 • The terrace',(-1.74,-3.16,1.5),
                                  (-4.2,-1.35,1.4),43,4.5))
    local(bench,'D9 • Sort and recycle',(2.68,-1.56,.966),(1.32,.1,.742),59,6.3)
    shots.append(camera('D10 • By the bandstand',(2,-11.55,1.29),(6,-8,1.034),60))
    shots.append(camera('D11 • Waiting for the 6A',(188,129,1.62),(197,121,1.77),45))
    shots.append(store[358].camera('D12 • Window light',(-8,-5,1.70),(-2,1,1.94),34,6.3))
    for j,ob in enumerate(shots):
        ob['gallery']=12+j
        cut=scene.timeline_markers.new(ob.name,frame=121+j*240)
        cut.camera=ob
    return shots


def make():
    scene=bpy.context.scene
    assert scene.name=='01 • Silverville After Rain'
    plan=read_plan()
    city=City(scene,library.load())
    furniture.build(city)
    terrace.build(city)
    streets=Streets(city)
    streets.remove_previous()
    build_avenues(plan,streets.amenity)
    add_promenade(plan['island'],plan['walkway'],[],streets)
    transit.install(city,plan)
    store=shopfronts(city,plan['lots'])
    walkers.pedestrians(city,plan)
    sweaters(city)
    plain.floodplain(scene,plan)
    portraits(city,store,streets)
    print('DETAILS',dict(city.count),flush=True)
    scene.name='01 • Silverville | Floodplain'
    scene['Geometry']='Full-scale river plain • 24 fps • 120 s'
    scene['Detail inventory']=json.dumps(city.count,ensure_ascii=False)
    scene.cycles.samples=128
    scene.cycles.adaptive_threshold=.021
    scene.frame_set(121)
    scene['Camera guide']='F12 • D1 bench 121, D3 breakfast 601, D5 plain 1081, D9 bins 2041, D10 promenade 2281'
    scene.render.filepath='//renders/closeup-'
    bpy.context.view_layer.update()
    assert all(i.packed_file for i in bpy.data.images if i.source=='FILE')
    bpy.context.preferences.filepaths.save_version=0
    output=ROOT/'output/models/Silverville-Closeup.blend'
    if '--proof' in sys.argv:
        output=ROOT/'tmp/scratch/detail'/sys.argv[sys.argv.index('--proof')+1]
    bpy.ops.wm.save_as_mainfile(filepath=str(output),compress=True)


if __name__=='__main__':
    make()
