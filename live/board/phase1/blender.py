"""Run only from Blender in factory background mode. One unit equals one model mm."""
import bpy, bmesh
import json, math, sys
from pathlib import Path
from mathutils import Matrix, Vector
from hashlib import sha256

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output'
BUILD=ROOT/'tmp/live/phase1'
FILE=OUT/'models/Silverville-1200.blend'
source=(OUT/'Silverville-Plan.json').read_text(encoding='utf8').strip()
data=json.loads(source)
kit=json.loads((ROOT/'live/board/workshop.json').read_text(encoding='utf8'))
assert sha256(source.encode()).hexdigest()==kit['layout']
forms=json.loads((BUILD/'forms.json').read_text(encoding='utf8'))
approach_data=json.loads((BUILD/'approaches.json').read_text(encoding='utf8'))
assert approach_data['source']==data['approaches'],'Rebuild approach geometry with solids.meshes()'
ramps=approach_data['meshes']
assert set(ramps)=={r['id'] for r in data['approaches']}=={'T2W','T2E','T5W','T5E'}
parts=[p for p in data['blocks'] if 'row' not in p]+data['strips']
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.name='Silverville • 1-1200'
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=.001
scene.unit_settings.length_unit='MILLIMETERS'
scene['Plan SHA256']=kit['layout']
scene['Board mm']='760 x 570, origin NW. X = x - 380, Y = 285 - y'
scene['Scale']=1200
scene['Homes']=600
scene.render.engine='CYCLES'
scene.cycles.samples=6
scene.cycles.use_denoising=True
scene.render.resolution_x=1440
scene.render.resolution_y=1080
scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new('Studio')
scene.world.color=(.89,.92,.91)
scene.view_settings.exposure=.45
scene.view_settings.view_transform='AgX'
scene.render.image_settings.file_format='PNG'
scene.render.filepath='//Silverville-1200.png'

def group(name):
    c=bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c

land=group('01 • 两板与岸线')
manual=group('02 • 手工白模')
detail=group('03 • 可选打印件')
parks=group('04 • 草地与树丛')
bridges=group('05 • 桥面')
studio=group('06 • 镜头与日光')
approaches=group('07 • 两岸引道与横垫')
screens=group('08 • T6 住宅侧声屏障（可选纸条）')

def mat(name,rgb):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*rgb,1)
    m.roughness=.84
    if m.node_tree is None:m.use_nodes=True
    shader=m.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(*rgb,1)
    shader.inputs['Roughness'].default_value=.84
    return m

chalk=mat('白色模型板',(.91,.884,.804))
blue=mat('光伏',(.044,.12,.213))
grey=mat('层线',(.36,.435,.445))
leaves=[mat('树冠 • '+name,rgb) for name,rgb in (
    ('深绿',(.055,.205,.065)),('嫩绿',(.29,.48,.083)),('苔绿',(.128,.318,.062)))]
trunk=mat('树干',(.205,.104,.046))
timber=mat('木栏与靠背',(.37,.137,.049))
oak=mat('桥板与椅面',(.72,.394,.148))
base=mat('石座与灰缝',(.19,.215,.21))
slate=mat('青灰石',(.33,.397,.405))
granite=mat('浅色块石',(.54,.535,.465))
green=mat('短绒草地',(.3,.53,.132))
edge=mat('板边',(.645,.525,.355))
red=mat('医院十字',(.74,.083,.045))
board=mat('定位图',(.86,.85,.72))
asphalt=mat('车道',(.107,.19,.214))
divider=mat('分向线',(.99,.59,.108))
stripe=mat('车道线与箭头',(.98,.97,.88))
verge=mat('隔离带',(.21,.49,.323))
walk=mat('桥侧步道',(.86,.75,.528))
# Keep the recessed print legible in the upper deck's deep shadow.
for paint in (divider,stripe):
    inputs=paint.node_tree.nodes.get('Principled BSDF').inputs
    inputs['Emission Color'].default_value=paint.diffuse_color
    inputs['Emission Strength'].default_value=.15

# A little fibre relief on the raised turf, in model mm across both panels.
nodes=green.node_tree.nodes
link=green.node_tree.links.new
grain=nodes.new('ShaderNodeTexNoise')
grain.inputs['Scale'].default_value=3.2
grain.inputs['Detail'].default_value=2
link(nodes.new('ShaderNodeTexCoord').outputs['Object'],grain.inputs['Vector'])
bump=nodes.new('ShaderNodeBump')
bump.inputs['Strength'].default_value=.42
bump.inputs['Distance'].default_value=.09
link(grain.outputs['Fac'],bump.inputs['Height'])
link(bump.outputs['Normal'],nodes.get('Principled BSDF').inputs['Normal'])

tex=board.node_tree.nodes.new('ShaderNodeTexImage')
tex.image=bpy.data.images.load(str(BUILD/'blender.png'))
tex.image.pack()
tex.image.filepath='//blender.png'
board.node_tree.links.new(tex.outputs['Color'],board.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])

def obj(c,name,mesh):
    o=bpy.data.objects.new(name,mesh)
    c.objects.link(o)
    return o

def mesh(name,points,faces,material):
    m=bpy.data.meshes.new(name)
    m.from_pydata(points,[],faces)
    m.materials.append(material)
    m.update()
    return m

def polygon(c,name,pts,lo,hi,material):
    v=[(x-380,285-y) for x,y in pts]
    n=len(v)
    if sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(v,v[1:]+v[:1]))<0:v.reverse()
    faces=[list(range(n)),list(range(2*n-1,n-1,-1))]
    faces+=[(j,j+n,(j+1)%n+n,(j+1)%n) for j in range(n)]
    m=mesh(name,[(x,y,z)for z in (hi,lo) for x,y in v],faces,material)
    m.materials.append(edge)
    for f in list(m.polygons)[1:]:f.material_index=1
    if material==board:
        uv=m.uv_layers.new()
        for loop in m.loops:
            x,y,z=m.vertices[loop.vertex_index].co
            uv.data[loop.index].uv=((x+380)/760,(y+285)/570)
    return obj(c,name,m)

def rect(x,y,w,d):
    return [(x-w/2,y-d/2),(x+w/2,y-d/2),(x+w/2,y+d/2),(x-w/2,y+d/2)]

# One folded card per run. Both view layers share it, independent of the
# removable span and the inventory of buildings and printable components.
violet=mat('声屏障 • 折面',(.087,.063,.216))
lavender=mat('声屏障 • 粘脚',(.701,.672,.831))
for strip in data['noiseScreens']:
    t,h,d=strip['thickness'],strip['h'],strip['foot']
    sign=1 if strip['side']=='N' else -1
    profile=[(0,0),(d,0),(d,t),(t,t),(t,h),(0,h)]
    pts=[(x,sign*y,z) for x in (0,strip['length']) for y,z in profile]
    faces=[list(reversed(range(6))),list(range(6,12))]
    faces.extend([j,(j+1)%6,(j+1)%6+6,j+6] for j in range(6))
    if sign<0:faces=[f[::-1] for f in faces]
    card=mesh(strip['id'],pts,faces,violet)
    card.materials.append(lavender)
    for j in (2,3,4):card.polygons[j].material_index=1
    ob=obj(screens,strip['id'],card)
    ob.location=(strip['x1']-380,285-strip['y'],0)
    ob['展开尺寸 mm']=[strip['length'],h+d]

footbridges=[b for b in data['bridges'] if b.get('access')=='walk']
roads=[b for b in data['bridges'] if b.get('lanes')]
assert {b['id'] for b in roads}=={'T2','T5'} and kit['bridges']==data['bridges']
road_materials=(edge,asphalt,walk,verge,divider,stripe,timber)

def road_bridge(b):
    # Both view layers share one connected mesh. Colour the engraved faces
    # directly, without coplanar overlays or paint protruding into the gap.
    code=b['id']
    vs,faces=forms['Deck_'+code]
    pts=[(x-b['w']/2,b['d']/2-y,z) for x,y,z in vs]
    m=mesh(code,pts,[f[::-1] for f in faces],edge)
    for material in road_materials[1:]:
        m.materials.append(material)
    for face in m.polygons:
        _,y,z=face.center
        if face.normal.z<.99:
            if b['deckThickness']<z<b['deckRise']:face.material_index=6
            continue
        if abs(y)>b['d']/2-b['walkWidth']:
            face.material_index=2
        elif abs(y)>2*b['laneWidth']:
            face.material_index=3
        elif min(abs(z-top) for top in (b['deckThickness'],b['h']))<.001:
            face.material_index=1
        else:
            face.material_index=4 if abs(y)<.26 else 5
    ob=obj(bridges,code,m)
    ob.location=(b['x']-380,285-b['y'],0)
    ob.rotation_euler.z=b['a']
    ob['Lanes per deck']=b['lanesPerDeck']
    ob['Clear height mm']=b['clearHeight']
    lines=[line for (line,_),path in zip(data['services'],data['bus'],strict=True)
           if any(abs(y-b['y'])<.001 and abs(v-b['y'])<.001 and min(x,u)<b['x']<max(x,u)
                  for (x,y),(u,v) in zip(path,path[1:]))]
    assert lines and b['upperBus'] and b['upperConnected'] and b['lowerAccess']=='bank',code
    ob['Upper deck']='直行及跨河公交 '+' / '.join(lines)
    ob['Lower deck']='沿河道路及两岸本地交通'

# The ink belongs to the display card in both view layers. Keep the original
# printable solids, their dimensions and the four transverse pads unchanged.
def painted_card(card,r):
    paint=data['rampPaint']
    x,y,_=r['points'][-1]
    sign=1 if x>r['points'][0][0] else -1
    first=len(card['vertices'])
    return dict(vertices=card['vertices']+[[x+sign*u,y+sign*v,z] for u,v,z in paint['vertices']],
                faces=card['faces']+[[first+i for i in face] for face in paint['faces']],
                slots=card['slots']+[paint['slot']]*len(paint['faces']))

# Keep the cards and spacers independent of the five removable bridge groups.
for r in data['approaches']:
    code=r['id']
    ramps[code]['card']=painted_card(ramps[code]['card'],r)
    for kind,name in [('card',code),('pad',code+' 横垫')]:
        shape=ramps[code][kind]
        pts=[(x-380,285-y,z) for x,y,z in shape['vertices']]
        m=mesh(name,pts,[f[::-1] for f in shape['faces']],edge)
        for material in road_materials[1:]:m.materials.append(material)
        for face,slot in zip(m.polygons,shape['slots'],strict=True):face.material_index=slot
        ob=obj(approaches,name,m)
        ob['Approach']=code
        ob['Part']=kind
        if kind=='card':
            ob['展开长 mm']=r['sheetLength']
            ob['折线距桥端 mm']=r['flat']
            ob['坡度']=r['grade']

for i in range(2):
    polygon(land,['西板','东板'][i],rect(180+400*i,285,399.92,600),-6,-1.04,chalk)
    # The packed plan depicts a deck too. Sample the adjacent water in the
    # submerged strip so a second painted deck cannot show beneath the real one.
    spans=roads+[b for b in footbridges if int(b['x']>380)==i]
    cuts=[0]
    for b in sorted(spans,key=lambda b:b['y']):
        half=b['d']/2+.45
        cuts.extend((b['y']-half,b['y']+half))
    cuts.append(570)
    for j,(y0,y1) in enumerate(zip(cuts,cuts[1:])):
        water=polygon(land,'河面 %d-%d'%(i,j),rect(190+380*i,(y0+y1)/2,379.96,y1-y0),-1.04,-1,board)
        if j%2:
            for uv in water.data.uv_layers.active.data:uv.uv.y=1-(y0-.5)/570
for j,p in enumerate(kit['panels']):polygon(land,'岸与岛 %d'%j,p,-1,0,board)
# Shared by both view layers. The kit already includes the turn of each bench.
fittings=kit['details']
walks={b['id'] for b in footbridges}
assert walks=={i for i,d in fittings.items() if d['kind']=='walk'}=={'T3W','T3E'}
assert len(fittings)==12 and set(fittings)==walks|{b['id'] for b in data['ecology']['fittings']}
assert all(fittings[b['id']]['kind']==b['kind'] for b in data['ecology']['fittings'])
for b in data['bridges']:
    if b['id'] in walks:continue
    if b in roads:road_bridge(b)
    else:polygon(bridges,b['id'],rect(b['x'],b['y'],b['w'],b['d']),0,b['h'],board)
for i,item in fittings.items():
    kind=item['kind']
    vs,faces=item['mesh']
    palette={'walk':(timber,oak),'seat':(base,oak,timber),'stone':(base,slate,granite)}[kind]
    m=mesh(i,[(x,-y,z) for x,y,z in vs],[f[::-1] for f in faces],palette[0])
    for material in palette[1:]:m.materials.append(material)
    # Colour entire tiers, including the tapered sides, without splitting the print mesh.
    for f in m.polygons:
        top=max(vs[j][2] for j in f.vertices)
        if kind=='walk':f.material_index=int(top<=.8)
        elif top>.6:f.material_index=2 if top>1 else 1
    ob=obj(bridges if kind=='walk' else parks,i,m)
    ob.location=(item['left']-380,285-item['north'],0)
    ob['Fitting']=kind

grass=[polygon(parks,g['id'],g['points'],0,.5,green) for g in data['grass']]
def canopy(j):
    # A single reusable model tree, with a shaded lower crown and a sunlit tip.
    bm=bmesh.new()
    bmesh.ops.create_cone(bm,cap_ends=True,segments=8,radius1=.16,radius2=.1,depth=1.55,
                          matrix=Matrix.Translation((0,0,.775)))
    for x,y,z,r,slot in [(-.24,0,1.32,.76,1),(.32,.08,1.54,.66,2),(.01,-.15,1.99,.64,3)]:
        crown=bmesh.ops.create_icosphere(bm,subdivisions=2,radius=r,matrix=Matrix.Translation((x,y,z)))
        for v in crown['verts']:
            for f in v.link_faces:f.material_index=slot
    m=bpy.data.meshes.new('树冠 %d'%j)
    for material in (trunk,leaves[0],leaves[2],leaves[j]):m.materials.append(material)
    bm.to_mesh(m)
    bm.free()
    return m
trees=[canopy(j) for j in (1,2)]
for j,(x,y,r) in enumerate(data['trees']):
    t=obj(parks,'树丛 %02d'%(j+1),trees[j%len(trees)])
    # Some shade trees are planted directly on the board, others on 0.5 mm turf.
    on_grass=any(g.ray_cast((x-380,285-y,1),(0,0,-1))[0] for g in grass)
    t.location=(x-380,285-y,.5 if on_grass else 0)
    t.scale=(r,r*.94,r*(.86+.08*(j%4)))
    t.rotation_euler.z=j*2.4

cache={}
def template(b,fine):
    w,d,h,key,code=[b[a]for a in ('w','d','h','key','model')]
    k=('print ' if fine else 'paper ')+code
    if k in cache:return cache[k]
    if fine or key in ('E1','E2'):
        pts,tri=forms[code]
        pts=[(x-w/2,d/2-y,z)for x,y,z in pts]
        tri=[t[::-1] for t in tri]
    else:
        pts=[(x,y,z) for z in (0,h) for x,y in rect(0,0,w,d)]
        tri=[(3,2,1,0),(4,5,6,7)]+[(j,(j+1)%4,(j+1)%4+4,j+4) for j in range(4)]
    m=mesh(k,pts,tri,chalk)
    if key in ('E2','C4') or b['id']=='S3':
        m.materials.append(red if key=='C4' else blue)
        for f in m.polygons:
            if fine or key=='E2':
                if f.center.z>(.82 if key=='E2' else h*.93):f.material_index=1
    cache[k]=m
    return m

def mark(parent,dx,dy,z,w,d,h,material):
    # Small independent paper marks are local children, so moving a strip
    # carries all of its household divisions.
    pts=[(x,y,t) for t in (z,z+h) for x,y in rect(dx,dy,w,d)]
    faces=[(3,2,1,0),(4,5,6,7)]+[(j,(j+1)%4,(j+1)%4+4,j+4) for j in range(4)]
    tag=obj(manual,'mark '+parent.name,mesh('paper mark',pts,faces,material))
    tag.parent=parent
for b in parts:
    i=b['id']
    for fine,c in [(False,manual),(True,detail)]:
        ob=obj(c,('3D-' if fine else '')+i,template(b,fine))
        ob.location=(b['x']-380,285-b['y'],0)
        ob.rotation_euler.z=b['a']
        ob['Code']=i
        ob['Type']=b['cn']
        ob['Households']=b.get('units',0)
        ob['Members']=' '.join(b.get('members',[]))
        ob['Model']=b['model']
        ob['Board XY mm']=[float(b['x']),float(b['y'])]
        if fine:continue
        if b['key']=='R':
            for j in range(1,b['units']):mark(ob,-b['w']/2+j*4.5,0,b['h'],.14,b['d'],.02,grey)
        if b['key']=='A':
            for j in range(1,10):mark(ob,0,0,j*3,b['w']+.04,b['d']+.04,.1,grey)
        if i=='C4':
            mark(ob,0,0,30,12,4,.025,red)
            mark(ob,0,0,30,4,12,.03,red)
        if i=='S3':
            for sign in [-1,1]:mark(ob,sign*6.5,0,15,12,5,.02,blue)

def camera(name,loc,target,scale):
    lens=bpy.data.cameras.new(name)
    lens.type='ORTHO'
    lens.ortho_scale=scale
    lens.clip_end=5000
    o=obj(studio,name,lens)
    o.location=loc
    o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    return o
scene.camera=camera('总览',(74,-770,1080),(0,0,1),898)
camera('北向定位',(0,0,1140),(0,0,0),814)
camera('河心岛',(-100,-390,390),(0,13,3),247)
island_camera='林荫步桥'
camera(island_camera,(10,-181,102),(0,12,1),112.5)
camera('西南风光场',(-239,-540,230),(-218,-222,8),359)
for b in roads:
    target=Vector((b['x']-380,285-b['y'],b['h']/2))
    camera(b['id']+' • 双层桥侧视',target+Vector((28,-240,54)),target,93)
    # Keep the entire route visible past the apartment roofs. The separate
    # low side camera shows the gap, card thickness and transverse spacers.
    camera(b['id']+' • 两岸引道',target+Vector((0,-12,570)),target,(b['w']+2*b['approachLength'])*1.1)
sun=bpy.data.lights.new('柔光','SUN')
sun.energy=2.3
sun.angle=.115
light=obj(studio,'柔光',sun)
light.rotation_euler=(.48,-.5,-.27)
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        a=area.spaces.active
        a.region_3d.view_perspective='CAMERA'
        a.overlay.show_overlays=False
        a.clip_end=5000
        a.shading.type='SOLID'
        a.shading.color_type='TEXTURE'
        a.shading.show_cavity=True
        a.shading.show_shadows=True
paper_layer=scene.view_layers[0]
paper_layer.name='01 手工'
printed=scene.view_layers.new('02 打印')
paper_layer.layer_collection.children[detail.name].exclude=True
printed.layer_collection.children[manual.name].exclude=True
scene.render.use_single_layer=True
bpy.context.window.view_layer=paper_layer
bpy.context.preferences.filepaths.save_version=0
bridge_group=bridges.name
approach_group=approaches.name
bpy.ops.wm.save_as_mainfile(filepath=str(FILE),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(FILE))
s=bpy.context.scene
assert s['Plan SHA256']==kit['layout']
assert {o.name for o in s.collection.children[bridge_group].objects}=={b['id'] for b in data['bridges']}
assert len(s.collection.children[approach_group].objects)==8
for prefix,layer in zip(['','3D-'],s.view_layers):
    objects=[ob for ob in layer.objects if 'Code' in ob]
    assert len(objects)==267 and sum(o['Households'] for o in objects)==600
    for b in parts:
        ob=layer.objects[prefix+b['id']]
        assert abs(ob.location.x+380-b['x'])<.001 and abs(285-ob.location.y-b['y'])<.001
        assert abs(ob.rotation_euler.z-b['a'])<.0001
        assert max(abs(u-b[v]) for u,v in zip(ob.dimensions,'wdh'))<.001,(ob.name,ob.dimensions)
    assert all(b['id'] in layer.objects for b in data['bridges'])
    for strip in data['noiseScreens']:
        ob=layer.objects[strip['id']]
        dims=(strip['length'],strip['foot'],strip['h'])
        assert (ob.dimensions-Vector(dims)).length<.001
        assert (ob.location-Vector((strip['x1']-380,285-strip['y'],0))).length<.001
    for r in data['approaches']:
        code=r['id']
        for kind,name in [('card',code),('pad',code+' 横垫')]:
            ob=layer.objects[name]
            shape=ramps[code][kind]
            assert ob['Approach']==code and ob['Part']==kind
            dims=(r['flat']+r['run'],r['width'],r['points'][0][2]) if kind=='card' else r['padSize']
            assert max(abs(u-v) for u,v in zip(ob.dimensions,dims))<.001,name
            for v,(x,y,z) in zip(ob.data.vertices,shape['vertices'],strict=True):
                assert (ob.matrix_world @ v.co-Vector((x-380,285-y,z))).length<.001,name
            for f,tri,slot in zip(ob.data.polygons,shape['faces'],shape['slots'],strict=True):
                assert list(f.vertices)==tri[::-1] and f.material_index==slot,name
    for b in roads:
        ob=layer.objects[b['id']]
        vs,faces=forms['Deck_'+b['id']]
        assert max(abs(u-b[v]) for u,v in zip(ob.dimensions,'wdh'))<.001,b['id']
        assert len(ob.data.polygons)==len(faces)
        for vertex,(x,y,z) in zip(ob.data.vertices,vs,strict=True):
            target=Vector((b['x']-380+x-b['w']/2,285-b['y']+b['d']/2-y,z))
            assert (ob.matrix_world @ vertex.co-target).length<.001,b['id']
        assert all(list(f.vertices)==t[::-1] for f,t in zip(ob.data.polygons,faces))
        for top in (b['deckThickness'],b['h']):
            slots={f.material_index for f in ob.data.polygons if abs(f.center.z-top+.2)<.001}
            assert {3,4,5}<=slots,b['id']
    assert {o.name for o in layer.objects if 'Fitting' in o}==set(fittings)
    for i,item in fittings.items():
        ob=layer.objects[i]
        vs,faces=item['mesh']
        assert ob['Fitting']==item['kind'] and len(ob.data.polygons)==len(faces)
        for v,(x,y,z) in zip(ob.data.vertices,vs,strict=True):
            target=Vector((item['left']+x-380,285-item['north']-y,z))
            assert (ob.matrix_world @ v.co-target).length<.001,i
        assert all(list(f.vertices)==t[::-1] for f,t in zip(ob.data.polygons,faces)),i
    print(layer.name,len(objects),'buildings,',len(data['bridges']),'bridges,',
          len(fittings)-len(walks),'park fittings OK')
assert all(im.packed_file for im in bpy.data.images if im.source=='FILE')
assert len(s.view_layers)==2 and s.camera
if '--' in sys.argv and '--no-render' in sys.argv[sys.argv.index('--')+1:]:
    print('Saved and verified both view layers. Rendering skipped.')
    sys.exit(0)
s.render.resolution_percentage=100
(OUT/'images').mkdir(exist_ok=True)
s.render.filepath=str(OUT/'images/Silverville-1200.png')
bpy.ops.render.render(write_still=True,layer=s.view_layers[0].name)

def render_island(scene,path):
    # Only this shot gets the warmer, broader daylight. Keep the desk lighting intact.
    sun=scene.objects['柔光']
    old=(scene.camera,scene.render.resolution_x,scene.render.resolution_y,scene.cycles.samples,
         sun.rotation_euler.copy(),sun.data.angle,sun.data.color[:],scene.view_settings.exposure,
         scene.render.filepath)
    try:
        scene.camera=scene.objects[island_camera]
        scene.render.resolution_x=1600
        scene.render.resolution_y=1000
        scene.cycles.samples=48
        sun.rotation_euler=(.79,-.18,.52)
        sun.data.angle=.24
        sun.data.color=(1,.93,.81)
        scene.view_settings.exposure=1.2
        scene.render.filepath=str(path)
        bpy.ops.render.render(write_still=True,layer=scene.view_layers[1].name)
    finally:
        (scene.camera,scene.render.resolution_x,scene.render.resolution_y,scene.cycles.samples,
         sun.rotation_euler,sun.data.angle,sun.data.color,scene.view_settings.exposure,
         scene.render.filepath)=old

render_island(s,OUT/'images/Silverville-Island.png')
import runpy
runpy.run_path(str(Path(__file__).with_name('tabletop.py')))['render'](s,OUT/'images/Silverville-Desk.jpg',mat)
