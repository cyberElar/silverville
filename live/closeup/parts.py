"""A library of linked collections for millimetre-scale fittings."""
from collections import Counter
from math import cos, sin, pi, tau

import bpy
from mathutils import Matrix, Vector

from surfaces import layout_uv
from urban_utils import Urban, mat


def shift(x=0,y=0,z=0):
    return Matrix.Translation((x,y,z))


def yaw(angle):
    return Matrix.Rotation(angle,4,'Z')


def material(name):
    return bpy.data.materials['District • '+name]


def place(group, name, xyz, angle=0., scale=1.):
    obj=bpy.data.objects.new(name,None)
    obj.instance_type='COLLECTION'
    obj.instance_collection=group
    obj.location=xyz
    obj.rotation_euler.z=angle
    obj.scale=(scale,)*3 if isinstance(scale,(float,int)) else scale
    obj.empty_display_size=.033
    return obj


class City:
    def __init__(self,scene,assets):
        self.scene=scene
        self.assets=assets
        self.layers={}
        self.groups={}
        self.count=Counter()
        self.locations={}
        self.camera_points={}

    def layer(self,key):
        if key not in self.layers:
            c=bpy.data.collections.new('Close-up | '+key)
            self.scene.collection.children.link(c)
            self.layers[key]=c
        return self.layers[key]

    def asset(self,name):
        if name not in self.groups:
            group=Kit(self,name)
            group.part(name)
            group.finish()
        return self.groups[name]

    def add(self,key,xyz,angle=0.,scale=1.,layer='Avenues'):
        obj=place(self.asset(key),key,xyz,angle,scale)
        self.layer(layer).objects.link(obj)
        self.locations.setdefault(key,[]).append((Vector(xyz),angle))
        self.count[key]+=1
        return obj


class Kit(Urban):
    """All components local to a kit are reused at every placement."""
    def __init__(self,city,name):
        super().__init__('Detail / '+name)
        self.city=city
        self.label=name
        self.brass=material('Aged brass')
        self.steel=material('Rain iron')
        self.wood=material('Walnut')
        self.silver=mat('Brushed aluminium','b0b2ad',.31,.82)
        self.enamel=material('Enamel / 154338')
        self.black=mat('Vulcanised rubber','1b1d1e',.66)
        self.paper=mat('Ivory paper','e5d9b8',.78)
        self.smooth=[]
        self.existing=[]

    def part(self,asset,at=(0,0,0),angle=0,scale=1):
        mesh=self.city.assets[asset]
        obj=bpy.data.objects.new(asset,mesh)
        self.collection.objects.link(obj)
        obj.location=at
        obj.rotation_euler.z=angle
        obj.scale=(scale,)*3 if isinstance(scale,(float,int)) else scale
        self.existing.append(obj)
        return obj

    def include(self,name,xyz,angle=0.,scale=1.):
        obj=place(self.city.asset(name),name,xyz,angle,scale)
        self.collection.objects.link(obj)
        return obj

    def lathe(self, center, profile, ma, n=48,axis='Z'):
        """Revolve an ordered list of (radius,height). Leave hollow sections open."""
        verts=[]
        for r,z in profile:
            for j in range(n):
                a=tau*j/n
                v=Vector((max(r,.00002)*cos(a),max(r,.00002)*sin(a),z))
                if axis=='Y':
                    v=Vector((v.x,v.z,-v.y))
                if axis=='X':
                    v=Vector((v.z,v.x,v.y))
                verts.append(Vector(center)+v)
        fs=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j)
            for i in range(len(profile)-1) for j in range(n)]
        self.smooth.append((len(self.faces),len(fs)))
        self.add(verts,fs,ma)

    def tube(self,points,radius,ma,n=10,closed=False):
        pts=[Vector(p) for p in points]
        cross=Vector((1,0,0))
        v=[]
        for i,p in enumerate(pts):
            a=pts[i-1] if i or closed else p
            b=pts[(i+1)%len(pts)] if i+1<len(pts) or closed else p
            direction=(b-a).normalized()
            orth=cross-direction*cross.dot(direction)
            cross=orth.normalized() if orth.length>.001 else direction.orthogonal().normalized()
            side=direction.cross(cross)
            for j in range(n):
                v.append(p+radius*(cross*cos(tau*j/n)+side*sin(tau*j/n)))
        fs=[]
        for i in range(len(pts) if closed else len(pts)-1):
            nxt=(i+1)%len(pts)
            fs.extend((i*n+j,i*n+(j+1)%n,nxt*n+(j+1)%n,nxt*n+j) for j in range(n))
        self.smooth.append((len(self.faces),len(fs)))
        self.add(v,fs,ma)

    def bolt(self,at,axis=(0,0,1),r=.009):
        p=Vector(at);d=Vector(axis).normalized()
        self.beam(p-d*r*.12,p+d*r*.19,r*1.4,self.silver,16)
        self.beam(p+d*r*.15,p+d*r*.78,r,self.steel,6)
        self.beam(p+d*r*.7,p+d*r*.85,r*.42,self.black,6)

    def inscription(self,words,xyz,size,ma,angle=0.,flat=False):
        f=bpy.data.curves.new('Inscription','FONT')
        f.body=words
        f.align_x='CENTER';f.align_y='CENTER'
        f.size=size;f.space_character=1.07;f.extrude=.0005
        f.bevel_depth=.00013;f.bevel_resolution=2
        f.materials.append(ma)
        ob=bpy.data.objects.new(words,f)
        ob.location=xyz
        ob.rotation_euler=(0 if flat else pi/2,0,angle)
        self.collection.objects.link(ob)
        return ob

    def flush(self):
        if not self.verts:
            return
        super().flush()
        obj=list(self.collection.objects)[-1]
        assert obj.type=='MESH'
        for start,count in self.smooth:
            for i in range(start,start+count):
                obj.data.polygons[i].use_smooth=True
        self.smooth=[]

    def finish(self,bevel=.00125):
        c=super().finish()
        for ob in c.objects:
            if ob.type!='MESH' or ob in self.existing:
                continue
            layout_uv(ob)
            if bevel:
                mod=ob.modifiers.new('Rolled edges','BEVEL')
                mod.width=bevel
                mod.limit_method='ANGLE'
                mod.angle_limit=.55
                mod.segments=3
                mod.harden_normals=True
                mod.show_viewport=False
        self.city.scene.collection.children.unlink(c)
        self.city.groups[self.label]=c
        return c
