"""河岸第二排办公街区。以精修原楼的实际门缝和人行道确定铺装范围。

世界网格以米为单位，+Y 朝北，Z 朝上。平面图与打印件共用 1∶2000
图纸的左上角坐标。只有铺装伸到人行道，街具均在路缘带之外。
"""
import base64
import gzip
import json
from math import cos, sin, tau, hypot
from pathlib import Path
import re

import shapely as sh
from shapely import LineString, Point, Polygon, box
from shapely.affinity import affine_transform

from civic_site import Site, COLORS


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CFG = HERE/'waterfront.json'
OUT = ROOT/'tmp/scratch/ultraprint/waterfront-site.json'
WEB = ROOT/'assets/closeup/waterfront-site.json.gz'

# 在楼体局部坐标重放 live/facades.py::_building 首层双扇门的中梃。
# 切角楼及开间数为偶数的幕墙，雨棚中心、地块中心、门中心三者并不重合。
ENTRIES = dict(zip([f'O{i:02}'for i in range(1,17)],(
    1.671,2.88109,0.,1.2675,1.321,0.,1.30901,0.,0.,4.02505,
    3.28089,1.2501,5.50130,1.28378,7.84041,0.)))
PLAZAS = {'O14','O06','O08','O12'}
# 原广场高 .145、草地最高 .155、首层底面 .16、路侧人行道 .12。
BASE = .16
PATH = .18
PORCH = .196


def model():
    payload=(ROOT/'output/live/Silverville-Live.html').read_bytes()
    encoded=re.search(rb'<script id="routes"[^>]*>([^<]+)',payload)[1]
    return json.loads(gzip.decompress(base64.b64decode(encoded)))


def transform(b):
    c,s=cos(b['a']),sin(b['a'])
    return c,-s,s,c,b['x'],b['y']


def land(b):
    w,d=b['w']/2,b['d']/2
    return affine_transform(box(-w,-d,w,d),transform(b))


def polys(area):
    for p in sh.get_parts(area):
        if p.geom_type=='Polygon' and p.area>.0001:
            yield sh.orient_polygons(p)


class Context:
    def __init__(self,source,changes):
        self.lots=[dict(b)for b in source['lots']]
        self.keys={}
        for move in changes['moves']:
            key,idx=move['id'],move['source']
            self.lots[idx].update(move['new'])
            if key in ENTRIES:self.keys[key]=idx
        assert self.keys.keys()==ENTRIES.keys()
        self.blocks=[land(b)for b in self.lots]
        self.tree=sh.STRtree(self.blocks)
        moved={r['index']:r['new'][:2]for r in changes['trees']}
        self.trunks=[Point(moved.get(i,t[:2]))for i,t in enumerate(source['trees'])]
        self.wood=sh.STRtree(self.trunks)
        self.streets={b['name']:(LineString(b['points']),b['w']/2,b['sw'])for b in source['roads']}
        self.asphalt=sh.union_all([g.buffer(w)for g,w,sw in self.streets.values()])
        self.asphalt=self.asphalt.buffer(3.1,quad_segs=4).buffer(-3.1,quad_segs=4)
        self.curb=sh.union_all([g.buffer(w+sw)for g,w,sw in self.streets.values()])
        self.curb=self.curb.buffer(4,quad_segs=4).buffer(-4,quad_segs=4)
        self.keep=[]
        self.stats=[]


class Court(Site):
    def __init__(self,ctx,key,objects,plan):
        self.key=key
        self.ctx=ctx
        self.idx=ctx.keys[key]
        self.lot=b=ctx.lots[self.idx]
        super().__init__((380+b['x']/2,308.4-b['y']/2,b['a']),objects,plan)
        self.rng.seed(b['seed'])
        self.half=b['w']/2
        self.front=-b['d']/2
        self.door=ENTRIES[key]
        self.high=key in PLAZAS
        self.features=[]
        # 地块、行道树和路缘的实际轮廓投影到本栋局部坐标。
        near=Point(self.X,self.Y).buffer(100)
        self.neighbours=sh.union_all([ctx.blocks[j] for j in ctx.tree.query(near)
                                      if j!=self.idx])
        self.trees=sh.union_all([ctx.trunks[j]for j in ctx.wood.query(near)])
        blocks=self.neighbours.buffer(.29,quad_segs=3)
        obstacles=sh.union_all([blocks,self.trees.buffer(.61,quad_segs=4),
                               ctx.asphalt.intersection(near).buffer(.75,quad_segs=4),
                               *[q.buffer(.07)for q in ctx.keep if q.intersects(near)]])
        self.forbidden=self.local(obstacles)
        self.sidewalk=self.local(ctx.curb.intersection(near))
        host,w,sw=ctx.streets[b['road']]
        self.host=self.local(host)
        self.edge=w+sw
        self.at=Point(self.door,self.front)
        self.street=self.host.interpolate(self.host.project(self.at))
        self.reach=self.at.distance(self.street)-self.edge
        assert self.street.y<self.front-1 and self.reach>.6,(key,self.street,self.reach)
        self.start=Point(self.door,self.front+1.74)
        self.occupied=[]

    def local(self,shape):
        return affine_transform(shape,(self.c,self.s,-self.s,self.c,
                -self.c*self.X-self.s*self.Y,self.s*self.X-self.c*self.Y))

    def global_shape(self,shape):
        return affine_transform(shape,transform(self.lot))

    def slab(self,area,bottom,top,material,print_color=None):
        # 斜角、树穴和临街曲线直接裁切。共享边与顶面顶点保证单片闭合。
        obj=self.objects.setdefault(material,dict(name='Waterfront '+material,
                              color=COLORS[material],vertices=[],faces=[]))
        for poly in polys(sh.set_precision(area,.001)):
            indices={}
            triangles=list(sh.get_parts(sh.constrained_delaunay_triangles(poly)))
            def point(p):
                if p not in indices:
                    x,y=self.world(*p)
                    indices[p]=len(obj['vertices'])
                    obj['vertices'].extend([[round(x,5),round(y,5),h]for h in (bottom,top)])
                return indices[p]
            for ring in [poly.exterior,*poly.interiors]:
                uv=list(ring.coords)
                for p,q in zip(uv,uv[1:]):
                    a,b=point(p),point(q)
                    obj['faces'].extend([[a,b,b+1],[a,b+1,a+1]])
            for t in triangles:
                a,b,c=map(point,list(sh.orient_polygons(t).exterior.coords)[:-1])
                obj['faces'].extend([[a,c,b],[a+1,b+1,c+1]])
            if print_color:
                for t in triangles if poly.interiors else (poly,):
                    self.paint(list(t.exterior.coords)[:-1],print_color)

    def connection(self):
        # 首选正对门的步道。树穴落在轴线时，在楼前的檐下横向调整。
        station=self.host.project(self.at)
        best=None
        for offset in (0,-2,2,-4,4,-6,6,-8,8,-10,10):
            r=self.host.interpolate(station+offset)
            toward=self.at.distance(r)-self.edge+.52
            toe=LineString([self.at,r]).interpolate(toward)
            corridor=LineString([self.start,self.at,toe])
            if self.host.distance(toe)>self.edge-.15:continue
            # At the pavement the obstacle is parallel to the flat end cap.
            # Measure width across the path instead of the end-to-kerb distance.
            clearance=next((w for w in (2.16,1.74,1.48,1.28,1.08,.96)
                            if corridor.buffer(w,cap_style='flat',join_style='bevel')
                            .disjoint(self.forbidden)),0.)
            score=clearance-abs(offset)*.034
            if best is None or score>best[0]:
                best=score,corridor,clearance
        assert best and best[2]>.9,(self.key,best)
        self.spine=best[1]
        self.width=min(best[2]-.04,2.16 if self.high else 1.74)
        self.aisle=self.spine.buffer(self.width,cap_style='flat',join_style='bevel')
        assert self.aisle.intersection(self.sidewalk).area>.18,self.key

    def paving(self):
        self.connection()
        x,y=self.half,self.front
        margin=1.15
        base=box(-x-margin,y-2.86,x+margin,-y+.85)
        # 塔楼的 3D 底面大于纸样。外露的边圈作为人行铺地，避免地面裸露。
        extent=x-.25 if self.high else x*.68
        apron=box(-extent,y-self.reach-.08,extent,y-.25)
        corner=apron.buffer(-.56).buffer(.56,quad_segs=4)
        all_paving=sh.union_all([base,corner,self.aisle])
        centre=Point(0,0)
        self.pad=next(p for p in polys(all_paving-self.forbidden)if p.contains(centre))
        assert self.pad.buffer(.002).covers(self.aisle),self.key
        self.slab(self.pad,-.02,BASE,'Limestone','Limestone')
        self.slab(self.aisle,BASE,PATH,'Pearl','Pearl')
        # 细窄金属收边只进近景。纸图保留一条可辨识的入口色块。
        for sign in (-1,1):
            edge=self.spine.offset_curve(sign*(self.width-.19))
            mark=edge.buffer(.038,cap_style='flat').intersection(self.aisle)
            self.slab(mark,PATH,PATH+.006,'Copper')
        # 商业层前的浅色横向步廊与主路相接，外缘留出座椅区。
        arcade=box(-x+.1,y-2.32,x-.1,y-.32)
        self.slab((arcade&self.pad)-self.aisle,BASE,PATH,'Pearl','Pearl')
        for k in range(1,round((2*x)/1.55)):
            u=-x+k*(2*x/round(2*x/1.55))
            seam=box(u-.017,y-2.30,u+.017,y-.34)
            if arcade.covers(seam)and self.pad.contains(seam)and seam.disjoint(self.aisle):
                self.slab(seam,PATH,PATH+.004,'Edge')
        # 预留主路和穿行步廊。停靠点、树池、灯具均在人行道红线内侧。
        self.free=(self.pad.buffer(-.19)-self.sidewalk.buffer(.31)-
                   self.aisle.buffer(.43)-box(-x-2,y-2.4,x+2,-y+2))
        self.free=self.free-self.local(self.trees).buffer(1.12)
        self.ctx.keep.append(self.global_shape(self.pad))

    def reserve(self,x,y,w,d):
        q=box(x-w/2,y-d/2,x+w/2,y+d/2)
        if not self.free.contains(q)or any(q.distance(f)<.24 for f in self.occupied):
            return False
        self.occupied.append(q)
        return True

    def garden(self,x,y,sign):
        if self.reach<7.5:
            if not self.reserve(x,y,3.04,2.68):return False
            self.rect(x,y,2.97,2.58,BASE,PORCH,'Paving',True)
            self.rect(x+sign*.55,y,1.44,2.43,PORCH,.66,'Stone',True)
            self.rect(x+sign*.55,y,1.17,2.19,.66,.686,'Soil')
            for j in (-1,0,1):
                self.leaves(x+sign*.55,y+j*.714,.93,.59,.505,.425,
                            'Leaf' if j else 'Sunlit',True)
            self.bench(x-sign*.80,y,PORCH,sign)
            self.features.append('garden')
            return True
        if not self.reserve(x,y,3.82,4.54):return False
        self.rect(x,y,3.66,4.36,BASE,PORCH,'Paving',True)
        self.rect(x+sign*.58,y,1.90,3.94,PORCH,.54,'Stone',True)
        self.rect(x+sign*.58,y,2.01,4.02,.54,.64,'Pearl',True)
        self.rect(x+sign*.58,y,1.73,3.72,.64,.657,'Soil',True)
        for z in (-1,1):
            self.leaves(x+sign*.58,y+1.28*z,.905,.81,.50,.44,'Hedge',True)
        self.tree(x+sign*.58,y,.657,.76)
        self.bench(x-sign*.975,y,PORCH,sign)
        self.features.append('garden')
        return True

    def rack(self,x,y):
        if not self.reserve(x,y,3.12,1.86):return False
        self.rect(x,y,3.0,1.74,BASE,PORCH,'Edge',True)
        for i in (-1,0,1):
            u=x+i*.97
            for sign in (-1,1):
                self.round(u,y+sign*.42,.087,PORCH,.226,'Charcoal',n=8)
                self.round(u,y+sign*.42,.03,.226,.962,'Charcoal',n=8)
            self.rect(u,y,.062,.91,.96,1.024,'Charcoal')
            self.rect(u,y,.074,.22,.95,1.034,'Honey')
            self.rect(u-.36,y,.065,1.51,PORCH,.207,'Pearl')
        self.features.append('cycle')
        return True

    def cafe(self,x,y):
        if not self.reserve(x,y,3.6,3.56):return False
        self.round(x,y,1.66,BASE,PORCH,'Stone',True)
        self.round(x,y,.25,PORCH,.25,'Charcoal',n=12)
        self.round(x,y,.06,.25,.905,'Charcoal',n=10)
        self.round(x,y,.495,.905,.98,'Timber')
        self.round(x,y,.035,.98,2.80,'Charcoal',n=10)
        for i in (-1,1):
            self.round(x+i*.91,y,.085,PORCH,.569,'Charcoal',n=10)
            self.round(x+i*.91,y,.262,.569,.64,'Timber',n=12)
            self.rect(x+i*1.13,y,.084,.413,.64,1.024,'Timber')
        for k in range(8):
            a,b=k*tau/8,(k+1)*tau/8
            pts=[(.058,2.87,a),(1.46,2.46,a),(1.46,2.46,b),(.058,2.87,b)]
            self.stack([[(x+r*cos(t),y+r*sin(t),z+h)for r,z,t in pts]
                        for h in (0,.068)],'Verdigris' if k%2 else 'Pearl')
        self.round(x,y,.078,2.8,2.98,'Copper',n=10)
        self.paint([(x+1.46*cos(tau*k/8),y+1.46*sin(tau*k/8))for k in range(8)],'Verdigris')
        self.features.append('cafe')
        return True

    def green(self,x,y):
        if not self.reserve(x,y,2.66,1.39):return False
        self.rect(x,y,2.52,1.22,BASE,.486,'Stone',True)
        self.rect(x,y,2.27,1.01,.486,.50,'Soil')
        for i in (-1,0,1):
            self.leaves(x+i*.741,y,.72,.51,.48,.46 if i else .55,'Hedge'if i else 'Leaf',True)
        self.features.append('bed')
        return True

    def furnish(self):
        xs=[u*.5 for u in range(-int(2*self.half),int(2*self.half)+1)]
        middle=self.front-(self.reach+2.4)/2
        positions=[(u,self.front-2.5-.5*i)for i in range(max(1,int(2*self.reach)-4))for u in xs]
        def put(fun,x,y):
            for a,b in sorted(positions,key=lambda p:hypot(p[0]-x,p[1]-y)):
                if fun(a,b):return True
            return False
        if self.high:
            for sign in (-1,1):
                put(lambda x,y:self.garden(x,y,sign),sign*self.half*.73,middle)
            put(self.cafe,-self.half*.4,self.front-4.4)
            put(self.cafe,self.half*.42,self.front-4.4)
            # 两座退界最深的塔楼用两排花池围合咖啡座，保留中部直行。
            if self.reach>16:
                for sign in (-1,1):
                    put(lambda x,y:self.garden(x,y,sign),sign*self.half*.72,self.front-self.reach+3.7)
                    put(self.cafe,sign*self.half*.62,self.front-8.3)
        put(self.rack,-self.half*.55,self.front-self.reach+1.87)
        for sign in (1,-1):
            put(self.green,self.half*.46*sign,middle)
        if self.high:
            for sign in (-1,1):
                def lamp(x,y):
                    if not self.reserve(x,y,.64,.64):return False
                    self.lamp(x,y,BASE)
                    return True
                put(lamp,sign*(self.half-1.35),middle)
        self.ctx.stats.append((self.key,round(self.reach,2),round(2*self.width,2),self.features))


def build(changes=None,*,report=False):
    if changes is None:changes=json.loads(CFG.read_text(encoding='utf8'))
    ctx=Context(model(),changes)
    objects,plan={},[]
    for code in sorted(ctx.keys,key=lambda k:(k not in PLAZAS,k)):
        site=Court(ctx,code,objects,plan)
        site.paving()
        site.furnish()
    for o in objects.values():
        o['name']=o['name'].replace('Civic ','Waterfront ')
    data=dict(objects=list(objects.values()),plan=plan)
    return (data,ctx) if report else data


if __name__=='__main__':
    data,ctx=build(report=True)
    OUT.parent.mkdir(parents=True,exist_ok=True)
    raw=json.dumps(data,separators=(',',':'),ensure_ascii=False).encode('utf8')
    OUT.write_bytes(raw)
    WEB.write_bytes(gzip.compress(raw,mtime=0))
    assert gzip.decompress(WEB.read_bytes())==raw
    for row in sorted(ctx.stats):print(row)
    print('Waterfront:',len(data['objects']),'materials,',
          sum(len(o['faces'])for o in data['objects']),'triangles,',len(data['plan']),'map shapes')
