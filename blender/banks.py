"""Fine riparian plants and gravel on Silverville's existing bank profiles."""
from math import sin, cos, hypot, tau
from random import Random

import bpy


def _paint(name, rgb, leaf):
    m = bpy.data.materials.new('Creek | '+name)
    m.diffuse_color = (*rgb,1)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    bsdf = nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (*rgb,1)
    bsdf.inputs['Roughness'].default_value = .76
    if leaf:
        glow = nodes.new('ShaderNodeBsdfTranslucent')
        glow.location = (0,-400)
        glow.inputs[0].default_value = (*[min(1,c*1.45) for c in rgb],1)
        mix = nodes.new('ShaderNodeMixShader')
        mix.location = (300,120)
        mix.inputs[0].default_value = .35
        links.new(bsdf.outputs[0],mix.inputs[1])
        links.new(glow.outputs[0],mix.inputs[2])
        out = nodes.get('Material Output')
        out.location = (510,120)
        links.new(mix.outputs[0],out.inputs[0])
    else:
        noise = nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 6
        noise.location = (-560,-50)
        coord = nodes.new('ShaderNodeTexCoord')
        coord.location = (-780,-50)
        bump = nodes.new('ShaderNodeBump')
        bump.location = (-280,-50)
        bump.inputs['Strength'].default_value = .27
        bump.inputs['Distance'].default_value = .063
        links.new(coord.outputs['Object'],noise.inputs['Vector'])
        links.new(noise.outputs['Fac'],bump.inputs['Height'])
        links.new(bump.outputs['Normal'],bsdf.inputs['Normal'])
    return m


def add_banks(layout, *, clear=None):
    """Optional clear(x, y, radius, *, tuft=False) uses mesh XY after the Y flip."""
    coll=bpy.data.collections.new('Silverville | Riparian habitat')
    bpy.context.scene.collection.children.link(coll)
    rng=Random(52673)
    u,r=rng.uniform,rng.random
    colors=[
        ('Sedge',(.09,.235,.032)), ('Meadow',(.174,.323,.048)),
        ('Rush',(.24,.33,.055)), ('New tips',(.344,.425,.078)),
        ('Reed',(.312,.298,.084)), ('Plume',(.65,.495,.208)),
        ('Seed',(.74,.57,.283)), ('Cream',(.88,.775,.499)),
        ('Buttercup',(.91,.435,.026)), ('Willowherb',(.491,.181,.315)),
        ('Shale',(.167,.158,.13)), ('Flint',(.265,.254,.205)),
        ('Sunstone',(.393,.314,.205)), ('Moss',(.139,.171,.061)),
        ('Quartz',(.479,.46,.398))]
    palette=[_paint(n,c,i<10) for i,(n,c) in enumerate(colors)]
    verts,faces,slots=[],[],[]

    def mesh(name):
        data=bpy.data.meshes.new(name)
        data.from_pydata(verts, [], faces)
        for material in palette:
            data.materials.append(material)
        data.polygons.foreach_set('material_index',slots)
        data.update()
        obj=bpy.data.objects.new(name,data)
        coll.objects.link(obj)
        verts.clear()
        faces.clear()
        slots.clear()

    def blade(x,y,z,h,a,reach,width,tone):
        dx,dy = cos(a)*reach,sin(a)*reach
        wx,wy = -sin(a)*width,cos(a)*width
        i=len(verts)
        endpoint=h*(1.05-.68*reach/h)
        verts.extend(((x-wx,y-wy,z),(x+wx,y+wy,z),
                      (x+.31*dx+.7*wx,y+.31*dy+.7*wy,z+h*.64),
                      (x+.31*dx-.7*wx,y+.31*dy-.7*wy,z+h*.64),
                      (x+dx,y+dy,z+endpoint)))
        faces.extend(((i,i+1,i+2,i+3),(i+3,i+2,i+4)))
        slots.extend((tone,tone))

    def plume(x,y,z,h,a,tone):
        dx,dy = cos(a)*h*.14,sin(a)*h*.14
        wx,wy = -sin(a)*.017,cos(a)*.017
        i=len(verts)
        verts.extend(((x-wx,y-wy,z),(x+wx,y+wy,z),
                      (x+dx+wx,y+dy+wy,z+h),(x+dx-wx,y+dy-wy,z+h)))
        faces.append((i,i+1,i+2,i+3))
        slots.append(2)
        for j in range(5):
            t=.82+j*.04
            angle=a+j*2.4
            i=len(verts)
            bx,by,bz=x+t*dx,y+t*dy,z+t*h
            vx,vy=cos(angle)*.085,sin(angle)*.085
            verts.extend(((bx,by,bz),
                          (bx+vx-vy*.43,by+vy+vx*.43,bz+.065),
                          (bx+vx+vy*.43,by+vy-vx*.43,bz+.08),
                          (bx+1.6*vx,by+1.6*vy,bz+.18)))
            faces.extend(((i,i+2,i+1),(i+1,i+2,i+3)))
            slots.extend((tone,tone))

    def tuft(x,y,z,h,reed):
        start,face_start=len(verts),len(faces)
        tone=rng.choice((0,0,1,1,2,2,3,4))
        for j in range(rng.randint(17,27)):
            a=2.4*j+u(-.35,.35)
            spread=u(.035,.25)*h
            height=u(.57,1.16)*h
            blade(x+spread*cos(a),y+spread*sin(a),z,height,a,
                  height*u(.12,.65 if reed else .95),u(.025,.072),
                  tone if r()<.64 else rng.randrange(5))
        if reed or r()<.13:
            accent=rng.choice((5,6,6,7,7,8,9))
            for j in range(rng.randint(2,4)):
                plume(x+u(-.18,.18),y+u(-.18,.18),z,h*u(1,1.36),u(0,tau),accent)
        # Include leaning blades and plumes. Discard the complete tuft only
        # after sampling so later plants retain their original random stream.
        if clear is not None:
            radius=max(hypot(vx-x,vy-y) for vx,vy,_ in verts[start:])
            if not clear(x,y,radius,tuft=True):
                del verts[start:]
                del faces[face_start:]
                del slots[face_start:]

    def pebble(x,y,z,radius):
        i=len(verts)
        a=u(0,tau)
        w,h=radius*u(.59,1.14),radius*u(.53,1.2)
        for j in range(6):
            t=a+j*tau/6+u(-.23,.23)
            verts.append((x+radius*cos(t),y+w*sin(t),z+h*u(-.23,.23)))
        verts.extend(((x+radius*.1,y-w*.16,z+h),(x,y,z-h)))
        color=rng.choice((10,10,11,11,12,13,14))
        if clear is not None and not clear(x,y,max(radius,w)):
            del verts[i:]
            return
        for j in range(6):
            k,m=i+j,i+(j+1)%6
            faces.extend(((k,m,i+6),(m,k,i+7)))
            slots.extend((color,color))

    for inner,path in [(False,layout['banks']),(True,layout['island'])]:
        for side in (0,2):
            # Outward is toward open water. Sample by arc length, not by Y,
            # so the rounded southern point of the island also gets coverage.
            outward=(1 if side==0 else -1)*(-1 if inner else 1)
            for p,q in zip(path,path[1:]):
                dx,dy=q[side]-p[side],p[1]-q[1]
                length=(dx*dx+dy*dy)**.5
                close=(inner and side==2 and p[1]>35) or (not inner and side==2 and 58<p[1]<160)
                density=2.8 if close else (1.5 if inner else .75)
                for j in range(int(length*density+r())):
                    t=r()
                    line=p[side]+dx*t
                    y=-p[1]+dy*t
                    if abs(y)>223 or abs(y+83.5)<4.2 or abs(y-74.5)<7:
                        continue
                    if not inner and (abs(y+180)<3 or abs(line)>75):
                        continue
                    # Plant in the first two millimetres of turf. The island
                    # walk lies 5 mm inland with cross-paths at z=2 and z=112.
                    cap=inner and (abs(y+2)<2 or abs(y+112)<2)
                    distance=u(.12,1.05 if cap else 2.25)
                    x=line-outward*distance
                    if inner and abs(y+42)<13 and abs(x+12)<12.6:
                        continue
                    if inner and (y>10 or y< -123):
                        x=line-outward*u(.1,.48)
                    patch=.59+.23*sin(y*.174)+.18*sin(x*.82-y*.47)
                    if r()<patch+(0.23 if close else .09):
                        reed=r()<.23 and not cap
                        h=u(1.05,1.88) if reed else u(.38,.99)
                        tuft(x,y,-.057,h,reed)
                    # Soil and stone fragments continue just below the lip
                    # into the existing large boulders, never into open water.
                    for k in range(4 if close else 2):
                        size=u(.10,.37)
                        d=u(-.56,1.10)
                        pebble(line+outward*d,y+u(-.23,.23),-.075-.39*max(0,d),size)
                    if r()<.57:
                        size=u(.23,.61)
                        pebble(line+outward*u(.62,1.16),y,u(-1.62,-.43),size)
                    if inner and y<-122:
                        # Wrap the headland where a horizontal offset would
                        # otherwise leave the flat end of the cutout visible.
                        for k in range(4):
                            pebble(line+outward*.53,y-.49,-.48-k*.72,u(.56,.96))
        mesh('Park • island margin' if inner else 'River • sedges and gravel')
    return coll
