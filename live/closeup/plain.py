"""Low alluvial landscape beyond the surveyed city. Coordinates in metres."""
from math import sin, cos, pi, ceil, hypot
from random import Random

import bpy

from urban_utils import Urban, mat
from quayside import replace_collection
from riverfront.farms import build_farms


def banks(y, river):
    """Keep the in-town bank samples. Bend the channel into the distant plain."""
    if abs(y) <= 1700:
        t = (y+1700)/4
        k = min(len(river)-2, int(t))
        a,b = river[k:k+2]
        return tuple(a[i]+(b[i]-a[i])*(t-k) for i in (0,2))
    start = river[-1] if y>0 else river[0]
    d = abs(y)-1700
    side = 1 if y>0 else -1
    # Continue tangent to the last original segment, avoiding a sharp corner.
    f=min(1.,d/387)
    f=f*f*(3-2*f)
    tangent=-.336 if y>0 else .14
    bend=side*(-181*sin(d/340)+46*sin(d/139)+.024*d)
    c=(start[0]+start[2])/2 + (1-f)*tangent*d + f*bend
    half=(start[2]-start[0])/2 + (1-f)*d*(-.064 if y>0 else .067)+f*(9*sin(d/147)+17*(1-cos(d/273)))
    return c-half,c+half


def meadow(name, code):
    m = mat('Plain / '+name,code,.92)
    nodes = m.node_tree.nodes
    link = m.node_tree.links.new
    p = nodes['Principled BSDF']
    geo = nodes.new('ShaderNodeNewGeometry')
    geo.location=(-1150,200)
    grains = nodes.new('ShaderNodeTexNoise')
    grains.location=(-944,302)
    grains.inputs['Scale'].default_value=.132
    grains.inputs['Detail'].default_value=6.2
    link(geo.outputs['Position'],grains.inputs['Vector'])
    r=nodes.new('ShaderNodeValToRGB')
    r.location=(-661,332)
    for e,f in zip(r.color_ramp.elements,(.28,1.64)):
        e.color=(*[v*f for v in m.diffuse_color[:3]],1)
    link(grains.outputs['Fac'],r.inputs[0])
    link(r.outputs[0],p.inputs['Base Color'])
    return m


def floodplain(scene, data):
    """Extend the original river and both banks without a surrounding skyline."""
    for name in ('07b   Silver watershed   •   山麓林场','Silverville • distant watershed'):
        replace_collection(name)
    scene['Terrain']='NE site • alluvial plain • river flows south • prevailing wind north'
    river=data['river']
    assert (river[0][1],river[1][1],river[-1][1])==(-1700,-1696,1700)
    rng=Random(813)
    u=Urban('Floodplain | meadow, oxbows and fields')
    fields=[meadow('Parcel '+str(i),code) for i,code in enumerate(
        ('687345','72843c','95814b','526d3e','867955','6c7c4b','83874f','6c6639'))]
    green=meadow('Sedge','5f7939')
    grass=meadow('Flood meadow','687e48')
    clay=meadow('Silt','594d31')
    willow=[mat('Plain / willow '+v,v,.93) for v in ('344b32','465d2d','476547','59723b')]
    trunk=mat('Plain / poplar trunk','4a4436')
    lane=mat('Plain / trail','948464')
    water=mat('Plain / water','2d5559',.11,.21)
    river_water=scene.objects['Running water'].data.materials[0]
    channel=Urban('Plain | meander')
    wp=water.node_tree.nodes['Principled BSDF']
    wp.inputs['Coat Weight'].default_value=.67
    wp.inputs['Coat IOR'].default_value=1.333
    wp.inputs['Coat Roughness'].default_value=.061
    def grove(x,y,z,size=1):
        h=rng.uniform(4.1,11.4)*size
        u.cyl(x,y,z+.19*h,.023*h,.012*h,h*.38,trunk,5)
        color=rng.choice(willow)
        for i in range(3):
            a=2*i+x*.016
            u.cyl(x+cos(a)*.108*h,y+sin(a)*.108*h,z+h*(.53+.09*i),
                  h*rng.uniform(.15,.22),.075*h,h*rng.uniform(.36,.58),color,6)
    # Strips meet on the same XY boundary as the original water. Small changes
    # in elevation are confined to the countryside outside the street network.
    for side in (-1,1):
        for start,end,step in ((-8500,-1700,25),(-1700,-1020,4),(-1020,1020,20),
                                (1020,1700,4),(1700,8500,25)):
            def section(y):
                edge=banks(y,river)[side==1]
                outer=abs(y)>1700
                if start==-1020:
                    edge=side*1170
                width=11+4*sin(y/51)+6*cos(y/28)
                boundary=1.02*abs(edge)+width
                parcel=max(398+21*sin(y/117),boundary+130)
                low=.014 if not outer else max(-1.85,.014-(abs(y)-1700)*.008)
                # Transition from the low bank to grass and arable ground.
                a=[(edge,low),(edge+side*width,.021),(side*parcel,.018)]
                for j in range(1,39):
                    d=parcel+(8500-parcel)*j/38
                    offset=24*sin(y/245+j*.92)+11*sin(y/110-2*j)
                    h=.037 if abs(y)<1700 and d<1850 else .6+.51*sin(d/220+y/180)+.22*sin(y/122)
                    a.append((side*(d+offset),h))
                return a
            batch=[rng.choice(fields) for j in range(44)]
            for y in range(start,end,step):
                a,b=section(y),section(y+step)
                if side==1 and (y < -1700 or y >= 1700):
                    l,r=banks(y,river)
                    ll,rr=banks(y+step,river)
                    channel.face([(l,y,-2.6),(r,y,-2.6),(rr,y+step,-2.6),(ll,y+step,-2.6)],river_water)
                if start!=-1020:
                    u.face([(a[0][0],y,-2.6),(a[0][0],y,a[0][1]),
                            (b[0][0],y+step,b[0][1]),(b[0][0],y+step,-2.6)][::side],clay)
                for j in range(len(a)-1):
                    x,z=a[j]
                    x1,z1=b[j]
                    if rng.random()<step/350:
                        batch[j]=rng.choice(fields)
                    # Keep consuming the same random stream on both banks so
                    # the groves, wet margins and backwaters never move.
                    edge=green if j==0 else grass if y<1020 else fields[4] if j==1 else batch[j]
                    u.face([(x,y,z),(a[j+1][0],y,a[j+1][1]),
                            (b[j+1][0],y+step,b[j+1][1]),(x1,y+step,z1)][::side],edge)
                    if y>=1020 and j>=2 and j%3==0:
                        u.face([(x,y,z+.034),(x+3.2,y,z+.034),(x1+3.2,y+step,z1+.034),
                                (x1,y+step,z1+.034)],lane)
                    if max(abs(x),abs(y))>4300:
                        continue
                    if j>1 and rng.random()<step/28:
                        grove(x+side*rng.uniform(5,18),y+rng.random()*5,z,.92)
                    if j==1 and start!=-1020 and rng.random()<step/9:
                        for _ in range(3):
                            grove(x+side*rng.uniform(6,52), y+rng.random()*8,z,rng.uniform(.64,1.11))
                # A continuous, irregular wet margin. Dense here, more open
                # in front of the public river walk.
                if start!=-1020 and abs(y)<3350:
                    for _ in range(12):
                        t=rng.uniform(.04,.94)
                        sy=y+step*t
                        lo,hi=banks(sy,river)
                        w=side*rng.uniform(.45,10)
                        x=(hi if side==1 else lo)+w
                        bottom=a[0][1]*(1-t)+b[0][1]*t
                        bottom=bottom+(.02-bottom)*min(1,abs(w)/max(5,abs(a[1][0]-a[0][0])))
                        size=rng.uniform(.61,1.87)
                        u.cyl(x,sy,bottom+size*.34,size*.66,size*.29,
                              size*.94,rng.choice(willow),6)
    for north in (-1,1):
        for side in (-1,1):
            for j in range(6):
                cy=north*(1310+j*354+rng.uniform(-44,60))
                mid=banks(cy,river)[side==1]+side*rng.uniform(125,247)
                radius=rng.uniform(17,38)
                length=rng.uniform(140,243)
                for k in range(33):
                    t=k/32
                    y=cy+north*(t-.5)*length
                    x=mid+side*(47*sin(t*pi)+13*sin(5*t))
                    r=radius*max(0,sin(t*pi))**.57
                    a,b=(x-r,y,.075),(x+r,y,.075)
                    if k:
                        u.face([old[0],old[1],b,a][::north],water)
                    old=(a,b)
                    if k%2==0:
                        grove(x+side*(r+2),y,.0,rng.uniform(.37,.89))
                    for t in (-1,1):
                        u.cyl(x+t*(r+.79),y,.56,2.7,1.29,1.08,rng.choice(willow),6)
    # Shelterbelts are separated from both riverbanks.
    for _ in range(175):
        side=rng.choice((-1,1))
        x=side*rng.uniform(175,2050)
        y=rng.choice((-1,1))*rng.uniform(1200,3020)
        begin,end=banks(y,river)
        if begin-170<x<end+170:
            continue
        for i in range(rng.randint(9,34)):
            grove(x+(i-13)*7.4+rng.uniform(-2,2),y+rng.uniform(-5,6),.0,.92)
    for ob in channel.finish().objects:
        mesh=ob.data
        coords=mesh.uv_layers.new(name='SurfaceUV')
        coords.uv.foreach_set('vector',[val for loop in mesh.loops for val in mesh.vertices[loop.vertex_index].co[:2]])
    result=u.finish()
    result.hide_viewport=True
    build_farms(scene,data)
    # Keep a long atmospheric transition over level ground. This leaves
    # architecture at street distances and the HDR sky essentially untouched.
    fog=scene.world.mist_settings
    fog.depth=14200
    nt=scene.compositing_node_group
    mist=next(n for n in nt.nodes if n.label=='Haze along the river')
    screen=next(n for n in nt.nodes if n.type=='MIX')
    ramp=mist.color_ramp
    ramp.elements[1].position=.68
    ramp.elements[1].color=(.965,.965,.965,1)
    for pos,amount in ((.034,.092),(.108,.239),(.202,.516),(.361,.859),(.96,.993)):
        ramp.elements.new(pos).color=(amount,amount,amount,1)
    tone=nt.nodes.new('ShaderNodeValToRGB')
    tone.label='Blue air to sunlit plain'
    tone.location=(-534,-527)
    tone.color_ramp.elements[0].color=(.135,.176,.219,1)
    tone.color_ramp.elements[1].position=.437
    tone.color_ramp.elements[1].color=(.78,.636,.484,1)
    nt.links.new(mist.inputs[0].links[0].from_socket,tone.inputs[0])
    nt.links.new(tone.outputs[0],screen.inputs[7])
    print('Plain:',len(result.objects),'layers',flush=True)
