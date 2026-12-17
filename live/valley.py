"""The outer watershed. Blender coordinates in metres, +Y upstream."""
from array import array
from bisect import bisect_right
from collections import defaultdict
import json
from math import ceil, cos, floor, hypot, sin, tau
from pathlib import Path
from random import Random

import bpy
from mathutils.noise import noise
from riverfront.farms import build_farms


def _ease(a, b, x):
    u = min(1., max(0., (x - a) / (b - a)))
    return u*u*(3. - 2.*u)


def _mix(a, b, t):
    return tuple(i + t*(j-i) for i,j in zip(a,b))


def _roads(data):
    # Spatial hash of exclusion capsules around carriageways, rail and walkways.
    size = 64.
    cells = defaultdict(list)
    def reserve(x, y, r):
        for i in range(floor((x-r)/size), floor((x+r)/size)+1):
            for j in range(floor((y-r)/size), floor((y+r)/size)+1):
                cells[i,j].append((x,y,r*r))
    def sample(points, r):
        for (x,y),(xx,yy) in zip(points, points[1:]):
            n = max(1,ceil(hypot(xx-x,yy-y)/10))
            for k in range(n):
                reserve(x+(xx-x)*k/n, y+(yy-y)*k/n, r)
        reserve(*points[-1], r)
    for road in data['roads']:
        sample(road['points'], .5*road['w']+road['sw']+12.)
    sample(data['rail'], 22.)
    for path in data.get('riverside', []):
        sample(path, 12.)
    for lot in data['lots']:
        reserve(lot['x'], lot['y'], .5*hypot(lot['w'],lot['d'])+10.)
    def clear(x,y):
        return all((x-p)**2+(y-q)**2>r for p,q,r in cells.get((floor(x/size),floor(y/size)), ()))
    return clear


def _hillside_material():
    m = bpy.data.materials.new('Watershed • meadow and alpine air')
    m.diffuse_color = (.102,.182,.095,1)
    m.use_nodes = True
    nodes = m.node_tree.nodes
    link = m.node_tree.links.new
    nodes.clear()
    src = nodes.new('ShaderNodeVertexColor')
    src.layer_name = 'Slope'
    src.location = (-540,70)
    diff = nodes.new('ShaderNodeBsdfDiffuse')
    diff.location = (-200,190)
    link(src.outputs['Color'], diff.inputs[0])
    air = nodes.new('ShaderNodeEmission')
    air.location = (-200,-100)
    air.inputs[0].default_value = (.39,.552,.76,1)
    air.inputs[1].default_value = .83
    mix = nodes.new('ShaderNodeMixShader')
    mix.location = (40,70)
    link(src.outputs['Alpha'],mix.inputs[0])
    link(diff.outputs[0],mix.inputs[1])
    link(air.outputs[0],mix.inputs[2])
    out = nodes.new('ShaderNodeOutputMaterial')
    out.location = (275,70)
    link(mix.outputs[0],out.inputs[0])
    if hasattr(m.cycles,'emission_sampling'):
        m.cycles.emission_sampling='NONE'
    return m


def build_valley(data):
    """Generate a low-poly terrain belt in an independent scene collection."""
    coll = bpy.data.collections.new('07b   Silver watershed   •   山麓林场')
    bpy.context.scene.collection.children.link(coll)
    rng = Random(5501)
    material = _hillside_material()

    def build(label, vs, fs, colors):
        m = bpy.data.meshes.new(label)
        m.from_pydata(vs,[],fs)
        m.update()
        m.materials.append(material)
        m.polygons.foreach_set('use_smooth',[True]*len(fs))
        c = m.color_attributes.new('Slope','FLOAT_COLOR','POINT')
        c.data.foreach_set('color',colors)
        o = bpy.data.objects.new(label,m)
        coll.objects.link(o)
        return o

    river = data['river']
    def bank_distance(x,y):
        # Extend the bank curve slightly past both upstream and downstream ends.
        t = min(len(river)-1., max(0., (y-river[0][1])/(river[1][1]-river[0][1])))
        k = min(len(river)-2, int(t))
        xa,_,xb = river[k]
        ua,_,ub = river[k+1]
        return max(xa+(ua-xa)*(t-k)-x, x-xb-(ub-xb)*(t-k))

    # A cut across paths is tapered along the slope, avoiding stepped cliffs
    # where roads leave the frame. The largest street lot ends at x=1150.
    main_routes = []
    for points,r in ([(road['points'],road['w']/2+road['sw']) for road in data['roads']]
                     + [(data['rail'],12.)]):
        for (x,y),(u,v) in zip(points,points[1:]):
            if max(abs(x),abs(y),abs(u),abs(v)) < 670:
                continue
            n = max(1,ceil(hypot(u-x,v-y)/22))
            for j in range(n+1):
                p, q = x+(u-x)*j/n, y+(v-y)*j/n
                if not main_routes or (p-main_routes[-1][0])**2+(q-main_routes[-1][1])**2>160:
                    main_routes.append((p,q,r))
    # Distances up to 210 m matter. Larger ones have no effect on the surface.
    near = defaultdict(list)
    for x,y,r in main_routes:
        i,j = floor(x/210),floor(y/210)
        for a in (i-1,i,i+1):
            for b in (j-1,j,j+1):
                near[a,b].append((x,y,r))
    def ground(x,y):
        r = hypot(x,y)
        # A smooth transition from the existing north range to the surrounding
        # ridges, with an open central V above the upper river.
        valley = _ease(350,1550,y)*_ease(2.75, .56, abs(x)/max(y,1))
        outer = _ease(900,1870,r)
        fold = noise((x/390,y/420,1.8))*.30 + noise((x/150,y/183,2.7))*.105
        fold += noise((x/93,y/93,3.8))*.045
        amplitude = 1+.20*sin(x/215+y/324)+fold
        rise = (165*outer+121*_ease(1630,2600,r))*amplitude
        high = (373+271*noise((x/710,y/734,1.1))+150*noise((x/270,y/262,7.)))
        rise += _ease(2200,4000,r)*high*(1-.94*valley)
        rise *= 1-.6*valley*_ease(1.3,0.,abs(x)/max(y,1))
        # Keep every vertex of a triangle spanning the river below the water
        # plane. Bring the ground back above grade only beyond the river ends.
        beyond = _ease(1790,2050,abs(y))
        setback = bank_distance(x,y)
        rise *= max(beyond,_ease(76,273,setback))
        if r<2010:
            d = min((hypot(p-x,q-y)-w for p,q,w in near.get((floor(x/210),floor(y/210)), ())), default=300)
            rise *= _ease(72,190,d)
        # Leave the existing street datum intact even at diagonal edge parcels.
        rise *= _ease(810,1170,max(abs(x),abs(y)+30))
        margin = max(abs(x)-1170, abs(y)-975)
        rise *= _ease(13,140,margin)
        return rise-.38-4.6*(1.-beyond)*(1.-_ease(66,93,setback))

    # Finer spacing at the edge of town. Every terrain quad is explicitly
    # triangulated so tree roots can be interpolated on the matching facet.
    positive = list(range(0,1729,36))+list(range(1780,2650,74))+list(range(2750,5200,170))
    axis = [-x for x in reversed(positive[1:])]+positive
    n = len(axis)
    vs,fs,colors = [],[],array('f')
    for j,y in enumerate(axis):
        for i,x in enumerate(axis):
            d = hypot(x,y)
            z = ground(x,y)
            vs.append((x,y,z))
            patch = .5+noise((x/156,y/175,1.24))*.65+noise((x/68,y/65,2.5))*.28
            rgb = _mix((.043,.103,.053),(.19,.247,.125),_ease(-.16,1.1,patch))
            rgb = _mix(rgb,(.061,.132,.113),_ease(1280,2620,d)*.89)
            rgb = _mix(rgb,(.195,.234,.245),_ease(315,673,z))
            haze = .028+.096*_ease(1040,2090,d)+.22*_ease(2070,4400,d)
            colors.extend((*rgb,haze))
            if i and j and max(abs(x),abs(y))>730:
                v = j*n+i
                fs.extend(((v-n-1,v-n,v),(v-n-1,v,v-1)))
    build('Valley • rolling terrain',vs,fs,colors)

    def sample_z(x,y):
        i,j = bisect_right(axis,x)-1,bisect_right(axis,y)-1
        s = (x-axis[i])/(axis[i+1]-axis[i])
        t = (y-axis[j])/(axis[j+1]-axis[j])
        k = j*n+i
        value = vs[k][2]*(1-max(s,t)) + vs[k+n+1][2]*min(s,t)
        return max(0, value + vs[k+(1 if s>t else n)][2] * abs(s-t))

    # Different patch sizes create meadow clearings and ridgeline silhouettes.
    clear = _roads(data)
    trees,faces,shades = [],[],array('f')
    quota = (118500-len(fs))//5
    def fir(x,y,h):
        base = len(trees)
        z = sample_z(x,y)
        light = rng.random()
        tint = _mix((.018,.058,.035),(.112,.183,.064),light)
        haze = .018+.13*_ease(770,2340,hypot(x,y))
        r = h*rng.uniform(.18,.32)
        rot = rng.random()*tau
        for k in range(5):
            a = rot+tau*k/5
            rad = r*rng.uniform(.85,1.12)
            trees.append((x+rad*cos(a),y+rad*sin(a),z-h*rng.uniform(.015,.18)))
            shades.extend((*tint,haze))
            faces.append((base+k,base+(k+1)%5,base+5))
        trees.append((x+rng.uniform(-.8,.8),y+rng.uniform(-.8,.8),z+h))
        shades.extend((tint[0]*1.45,tint[1]*1.32,tint[2]*1.18,haze))

    # A larger share on the north and west banks fills the approach visible
    # behind the city from the main camera. Keep a setback along both banks.
    for step in range(17000):
        if len(faces)//5>=quota:
            break
        if step%4<2:
            u,v=rng.uniform(-1720,1260),rng.uniform(520,1660)
        else:
            theta=rng.random()*tau
            r=rng.uniform(770,2260)
            u,v=r*cos(theta),r*sin(theta)
        density = noise((u/192,v/168,4.05))+.4*noise((u/62,v/85,1.4))
        if density<-.21 and rng.random()>.15:
            continue
        for _ in range(rng.randint(5,13)):
            x,y = rng.gauss(u,39),rng.gauss(v,31)
            if max(abs(x),abs(y))<578 and y<515:
                continue
            if bank_distance(x,y)<13 or not clear(x,y):
                continue
            height = rng.uniform(8.3,19.7)*(1+.45*_ease(960,1800,hypot(x,y)))
            fir(x,y,height)
            if len(faces)//5>=quota:
                break
    ob=build('Valley • forest stands',trees,faces,shades)
    # The viewport and the compact browser mesh read the base colour directly.
    fir_mat = material.copy()
    fir_mat.name='Watershed • hillside spruce'
    fir_mat.diffuse_color=(.044,.117,.063,1.)
    ob.data.materials[0]=fir_mat
    if data.get('riverfront', {}).get('farms'):
        # city.py has already written the final street planting, but adds
        # Blender's tree instances only after baking the standalone web mesh.
        plants = Path(__file__).resolve().parents[1]/'tmp/live/plants.json'
        planting = data.get('trees')
        if planting is None and plants.exists():
            planting = json.loads(plants.read_bytes())
        build_farms(bpy.context.scene, data, planting)
    return coll
