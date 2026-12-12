import bpy
from math import sin,cos,tau
from mathutils import Vector
def mat(name,hexcolor,rough=.55,metal=.0,emit=0):
    name='District • '+str(name)
    if name in bpy.data.materials:return bpy.data.materials[name]
    c=hexcolor.lstrip('#')
    color=tuple((int(c[i:i+2],16)/255.)**2.2 for i in (0,2,4))+(1.,)
    m=bpy.data.materials.new(name);m.diffuse_color=color;m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=color;p.inputs['Roughness'].default_value=rough
    p.inputs['Metallic'].default_value=metal
    p.inputs['Emission Color'].default_value=color;p.inputs['Emission Strength'].default_value=emit
    return m
class Urban:
    def __init__(self,name):
        self.collection=bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(self.collection)
        self.name=name
        self.verts=[];self.faces=[];self.mats={};self.idx=[]
    def add(self,vs,fs,material):
        i=len(self.verts);self.verts.extend(vs)
        self.faces.extend([tuple(i+k for k in f) for f in fs])
        self.idx.extend([self.mats.setdefault(material,len(self.mats))]*len(fs))
        if len(self.verts)>78000:self.flush()
    def box(self,x,y,z,w,d,h,material,rotation=0):
        co,si=cos(rotation),sin(rotation)
        c=[(x+u*co-v*si,y+u*si+v*co) for u,v in ((-w*.5,-d*.5),(w*.5,-d*.5),(w*.5,d*.5),(-w*.5,d*.5))]
        self.add([(u,v,t) for t in (z-h*.5,z+h*.5) for u,v in c],
          [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],material)
    def face(self,points,material):
        self.add(points,[tuple(range(len(points)))],material)
    def cyl(self,x,y,z,bottom_r,top_r,height,material,sides=12):
        circle=[(cos(tau*i/sides),sin(tau*i/sides)) for i in range(sides)]
        coords=[(x+u*r,y+v*r,Z) for Z,r in ((z-.5*height,bottom_r),(z+.5*height,top_r)) for u,v in circle]
        self.rings(coords,sides,material)
    def rings(self,coords,n,material):
        fs=[tuple(reversed(range(n))),tuple(range(n,2*n))]
        fs+=[(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)]
        self.add(coords,fs,material)
    def beam(self,p1,p2,radius,material,sides=6):
        a=Vector(p1);b=Vector(p2);v=(b-a).normalized()
        x=v.orthogonal().normalized()*radius;y=v.cross(x)
        coords=[tuple(p+x*cos(i*tau/sides)+y*sin(i*tau/sides)) for p in (a,b) for i in range(sides)]
        self.rings(coords,sides,material)
    def flush(self):
        if not self.verts:return
        mesh=bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.verts,[],self.faces)
        for m in self.mats:mesh.materials.append(m)
        mesh.polygons.foreach_set('material_index',self.idx)
        mesh.update();obj=bpy.data.objects.new(self.name,mesh);self.collection.objects.link(obj)
        self.verts=[];self.faces=[];self.mats={};self.idx=[]
    def finish(self):
        self.flush()
        return self.collection

