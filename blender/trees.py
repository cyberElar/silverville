"""Linked, fully geometric Silverville trees. One Blender unit is one model mm."""
from math import cos, sin, tau, sqrt
from random import Random

import bpy
from mathutils import Vector


UP = Vector((0, 0, 1))
PHI = 2.3999632297


def _radial(angle):
    return Vector((cos(angle), sin(angle), 0))


def _paint(name, rgb, foliage=False):
    """The underside of each opaque leaf can pick up warm transmitted light."""
    color = (*rgb, 1)
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = color
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = color
    bsdf.inputs['Roughness'].default_value = .74 if foliage else .9
    if foliage:
        scatter = nodes.new('ShaderNodeBsdfTranslucent')
        scatter.location = (0, -360)
        scatter.inputs['Color'].default_value = (
            min(1, rgb[0] * 1.45), min(1, rgb[1] * 1.22), rgb[2], 1)
        mix = nodes.new('ShaderNodeMixShader')
        mix.location = (315, 100)
        mix.inputs[0].default_value = .26
        output = nodes.get('Material Output')
        output.location = (560, 100)
        links.new(bsdf.outputs[0], mix.inputs[1])
        links.new(scatter.outputs[0], mix.inputs[2])
        links.new(mix.outputs[0], output.inputs['Surface'])
    return mat


class _Tree:
    def __init__(self, seed):
        self.r = Random(seed)
        self.v, self.faces, self.slots = [], [], []

    def _face(self, face, color):
        self.faces.append(face)
        self.slots.append(color)

    def wood(self, p, q, r0, r1, sides=4):
        axis = (q-p).normalized()
        x = axis.orthogonal().normalized()
        y = axis.cross(x)
        start = len(self.v)
        ring = [x*cos(tau*i/sides)+y*sin(tau*i/sides) for i in range(sides)]
        self.v.extend(p+d*r0 for d in ring)
        if p.z == 0:
            for point in self.v[start:]:
                point.z = 0
        self.v.extend(q+d*r1 for d in ring)
        for k in range(sides):
            i, j = start+k, start+(k+1) % sides
            self._face((i,j,j+sides,i+sides), 0)
        if sides > 5:
            self._face(tuple(range(start+sides, start+2*sides)), 0)

    def leaf(self, base, direction, halfwidth, slot, roll):
        """Two triangular faces folded along the midrib, wound toward the sky."""
        side = UP.cross(direction).normalized()
        side = side*cos(roll) + direction.normalized().cross(side)*sin(roll)
        mid = base+direction*.45+UP*(halfwidth*.28)
        i = len(self.v)
        self.v.extend((base, mid-side*halfwidth, base+direction, mid+side*halfwidth))
        self._face((i,i+1,i+2),slot)
        self._face((i,i+2,i+3),slot)

    def deciduous(self, variety):
        u = self.r.uniform
        lean = _radial(u(0,tau))*u(.008,.05)
        p = Vector((0,0,0))
        crown_base = u(.21,.33)
        segments = []
        # Slowly taper the trunk into a canopy with a few higher-reaching leaders.
        for i in range(12):
            z = crown_base+i*(.852-crown_base)/11
            q = lean*z + UP*z + _radial(PHI*i)*(.004+i*.0006)
            self.wood(p,q,.028 if not i else .021-i*.00135,.019-(i+1)*.00125,7)
            segments.append(q)
            p = q
        for j,p in enumerate(segments):
            t = j/11
            a = j*PHI+u(-.37,.37)
            # Displace the lower scaffold branches out and the upper ones up.
            reach = (.22+.03*(variety%3))*sqrt(1-.93*t*t)*u(.78,1.07)
            joint = p+_radial(a)*reach*.52+UP*u(.045,.095)
            self.wood(p,joint,.011-.005*t,.006)
            for m in range(5):
                direction = a+(m-2)*.54+u(-.23,.23)
                end = joint+_radial(direction)*reach*u(.37,.75)+UP*u(.025,.14)
                self.wood(joint,end,.0042,.002)
                for k in range(4):
                    theta = direction+k*PHI+u(-.4,.4)
                    tip = end+_radial(theta)*u(.025,.089)+UP*u(-.05,.069)
                    self.wood(end,tip,.0019,.0008,3)
                    # Stagger leaf origins along each twig rather than making
                    # isolated spherical blobs at its tip.
                    for v in range(10):
                        ang = theta+v*PHI+u(-.45,.45)
                        origin = end.lerp(tip,(v+1)/10)
                        axis = (_radial(ang)+UP*u(-.9,1.15)).normalized()
                        length = u(.037,.084)
                        tone = 1+int(self.r.random()+.44*origin.z>.63)
                        if self.r.random() < .08+.16*t:
                            tone = 3
                        self.leaf(origin,axis*length,length*u(.31,.56),tone,u(-1.2,1.2))

    def evergreen(self, variety):
        u = self.r.uniform
        self.wood(Vector((0,0,0)), UP*.985, .021, .0025, 8)
        bottom = u(.10,.22)
        for i in range(14):
            level = i/13
            height = bottom+(.958-bottom)*level
            count = self.r.randrange(6,10)
            for j in range(count):
                a = i*PHI + tau*j/count+u(-.31,.31)
                start = UP*(height+u(-.017,.017))
                length = u(.18,.25)*(1-.92*level)**(.74+.085*(variety%3))
                # Drooping mature branches, with slightly upswept tips.
                end = start+_radial(a)*length+UP*length*(level*.5-u(.02,.31))
                self.wood(start,end,.0045-.003*level,.0008,3)
                for k in range(7):
                    t = (k+1)/7
                    b = start.lerp(end,t)
                    tilt = (-1 if k%2 else 1)*u(.38,1.15)
                    side = _radial(a+tilt)
                    size = (.066-.025*t)*(1.2-.5*level)
                    twig = b+side*size+UP*size*(level*.7+u(-.48,.66))
                    slot = 1+(self.r.random()+.45*t>.61)
                    self.leaf(b,twig-b,size*.41,slot,tilt*.5)
                    for m in range(4):
                        heading = a+tilt+(m-1.5)*.63
                        shoot = _radial(heading)*size*u(.35,.89)+UP*size*u(-.4,.98)
                        point = b.lerp(twig,.31+m*.23)
                        tone = 3 if self.r.random()<.10+.14*level else slot
                        self.leaf(point,shoot,.19*size,tone,u(-1.3,1.3))

    def mesh(self, name, materials, radius):
        xy = radius / sqrt(max(v.x*v.x+v.y*v.y for v in self.v))
        z = 1/max(v.z for v in self.v)
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([(v.x*xy,v.y*xy,v.z*z) for v in self.v], [], self.faces)
        for mat in materials:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set('material_index',self.slots)
        mesh.update()
        return mesh


def add_trees(items):
    """Add trees from absolute [x, z, height, ground, style] source rows."""
    collection = bpy.data.collections.new('Silverville | Woodland')
    bpy.context.scene.collection.children.link(collection)
    # Linear RGB. One mesh and three foliage tones per cultivar, reused for
    # the entire valley. Autumn-coloured specimens are occasional accents.
    broad = [(.15,.33,.052),(.22,.39,.062),(.11,.28,.076),
             (.29,.43,.066),(.095,.31,.104),(.41,.244,.034)]
    fir = [(.044,.174,.092),(.068,.223,.103),(.093,.24,.065),
           (.053,.215,.151),(.108,.224,.074)]
    bark = _paint('Woodland · Bark', (.138,.079,.039))
    rng = Random(832774)
    library = {}
    for index,(x,z,h,ground,style) in enumerate(items):
        if h<=0:
            continue
        conifer = style == 1
        variety = rng.randrange(5)
        if not conifer and rng.random()<.035:
            variety = 5
        key = conifer,variety
        if key not in library:
            species = ('Fir' if conifer else 'Maple')+' %02d'%(variety+1)
            base = (fir if conifer else broad)[variety]
            materials = [bark]
            for tone,offset in enumerate((.72,1,1.32),1):
                rgb = (base[0]*offset**1.5,base[1]*offset,base[2]*offset)
                materials.append(_paint(species+' · Leaf '+str(tone),rgb,True))
            shape = _Tree((700 if conifer else 100)+variety)
            if conifer:
                shape.evergreen(variety)
            else:
                shape.deciduous(variety)
            library[key]=shape.mesh(species,materials,.23 if conifer else .33)
        mesh = library[key]
        obj = bpy.data.objects.new(mesh.name+' · %04d'%index,mesh)
        obj.location = (x,-z,ground)
        obj.scale = (h*rng.uniform(.88,1),h*rng.uniform(.88,1),h)
        obj.rotation_euler.z = rng.uniform(0,tau)
        collection.objects.link(obj)
    return collection
