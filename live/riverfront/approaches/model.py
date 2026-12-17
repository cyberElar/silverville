"""四幅独立引道。局部坐标 s 离桥向外，v 向左，h 相对铺装面。"""
from bisect import bisect_left, bisect_right
from collections import defaultdict
from math import ceil, cos, dist, hypot, sin, tau
from functools import lru_cache

import numpy as np


class Palette:
    colors = dict(road='5d6167', steel='284759', trim='db7438', rib='f9faf5',
                  silver='becbd1', white='f3f2ec', yellow='f5dda0', wall='a4afa9',
                  joint='293841', walk='64777a')

    def get(self, name, uv):
        c = bytes.fromhex(self.colors[name])
        metal = name in ('steel', 'silver', 'trim')
        return 'Approach_'+name, dict(pbrMetallicRoughness=dict(
            baseColorFactor=[*(pow(x/255, 2.2) for x in c), 1],
            metallicFactor=.4 if metal else 0, roughnessFactor=.42 if metal else .84))


class Mesh:
    def __init__(self):
        self.tris = defaultdict(list)

    def face(self, mat, vs):
        for j in range(1, len(vs)-1):
            self.tris[mat].append((vs[0], vs[j], vs[j+1]))

    def loft(self, mat, rings):
        last = None
        for ring in rings:
            if last is None:
                self.face(mat, ring[::-1])
            else:
                for i in range(len(ring)):
                    self.face(mat, [last[i-1], last[i], ring[i], ring[i-1]])
            last = ring
        self.face(mat, last)

    def streams(self, code):
        for name, tris in self.tris.items():
            p = np.asarray(tris, dtype=np.float32)
            n = np.cross(p[:, 1]-p[:, 0], p[:, 2]-p[:, 0])
            norm = np.linalg.norm(n, axis=1)
            if norm.min() < 1e-7:
                raise ValueError((code, name, p[norm.argmin()]))
            a = np.zeros((len(p), 3, 12), np.float32)
            a[:, :, :3] = p
            a[:, :, 3:6] = (n/norm[:, None])[:, None, :]
            yield code, name, None, a.reshape(-1, 12)


class Arm(Mesh):
    def __init__(self, data, deck, sign, *, grounded=False):
        super().__init__()
        self.grounded = grounded
        self.through = False
        self.data = data
        line = data['line']
        self.length = L = line[-1][0]
        self.half = deck.half
        # 端面直接取主桥断面，避免用近似采样切向拼接。
        s = deck.lo if sign < 0 else deck.hi
        A = deck.upper(s, 0, .07)
        B = deck.upper(s, sign, .07)
        if dist(A, line[0][1:]) > .0001:
            raise ValueError('主桥端点变化，请更新线位')
        self.frames = {}
        for i, (t, x, y, z) in enumerate(line):
            a, b = line[max(0, i-1)], line[min(i+1, len(line)-1)]
            dx, dy = b[1]-a[1], b[2]-a[2]
            n = hypot(dx, dy)
            u, v = -dy/n, dx/n
            if i == 0:
                x, y, z = A
                u, v = B[0]-x, B[1]-y
            self.frames[t] = (x, y, z, u, v)
        self.ts = sorted(self.frames)
        # Ground.turn_paving owns the level junction. The last 12 m are
        # already part of the street, at the same elevation in both models.
        knots = [data['fillStarts'], data['end'], L-12]
        for t in knots:
            if any(abs(t-q)<.002 for q in self.ts):
                continue
            self.frames[t] = self.frame(t)
        self.ts = sorted(self.frames)
        # The grade ends between whole-metre samples. Interpolating across
        # that break can put the first flat section a fraction of a mm high.
        for t in self.ts:
            if t>=data['end']:
                x,y,z,u,v = self.frames[t]
                if abs(z-.07)>.001:
                    raise ValueError('降坡末端与街面高差超过 1 毫米')
                self.frames[t] = x,y,.07,u,v
        self.landing = next(t for t in self.ts if self.frames[t][2]<=.0700001)
        if grounded and not 12 <= L-self.landing <= 15:
            raise ValueError('第一段平坡必须与路口铺装相接')
        if not grounded:
            self.simplify()
        self.frame = lru_cache(maxsize=8192)(self.frame)

    def simplify(self):
        """端面与竖曲线优先。两边线插值误差限平面 25 mm、高程 1 mm。"""
        ts = np.asarray(self.ts)
        sections = np.array([[self.pt(t,v) for v in (-9.5,9.5)] for t in ts])
        keep = {0, 30, self.data['start'], self.data['fillStarts'], self.data['end']}
        keep.update(t for t in ts if t >= self.length-12)
        def split(i,j):
            if j-i < 2:
                return
            f = ((ts[i:j]-ts[i])/(ts[j]-ts[i]))[:,None,None]
            delta = (sections[i:j]-sections[i]) - f*(sections[j]-sections[i])
            gap = np.maximum(np.linalg.norm(delta[:,:,:2],axis=2)/.025,
                             np.abs(delta[:,:,2])/.001).max(axis=1)
            if gap.max() > 1:
                mid = i+int(gap.argmax())
                keep.add(ts[mid])
                split(i,mid)
                split(mid,j)
        indices = np.searchsorted(ts,sorted(keep))
        for a,b in zip(indices,indices[1:]):
            split(a,b)
        self.frames = {float(t):self.frame(t) for t in keep}
        self.ts = sorted(self.frames)

    def frame(self, s):
        if s in self.frames:
            return self.frames[s]
        i = bisect_right(self.ts, s)
        a, b = self.ts[i-1], self.ts[i]
        f = (s-a)/(b-a)
        return tuple(x+(y-x)*f for x, y in zip(self.frames[a], self.frames[b]))

    def pt(self, s, v, h=0):
        x, y, z, nx, ny = self.frame(s)
        return x+nx*v, y+ny*v, z+h

    def width(self, s):
        return 7.5 + (self.half-7.5)*max(0, 1-s/30)

    def run(self, a, b):
        # Web 合包按毫米量化，避免边界处多出不足一毫米的三角形。
        return [a]+self.ts[bisect_right(self.ts, a+.002):bisect_left(self.ts, b-.002)]+[b]

    def band(self, mat, a, b, offset, w, h, thick):
        def ring(s):
            v = offset(s) if callable(offset) else offset
            return [self.pt(s, v+i*w/2, h+j*thick) for i, j in
                    ((-1, 0), (1, 0), (1, 1), (-1, 1))]
        self.loft(mat, map(ring, self.run(a, b)))

    def paint(self, mat, a, b, v, w, h=.016):
        last = None
        for s in self.run(a, b):
            u = v(s) if callable(v) else v
            l, r = self.pt(s, u+w/2, h), self.pt(s, u-w/2, h)
            if last:
                self.face(mat, [last[0], r, l, last[1]])
            last = r, l

    def body(self):
        L, fill = self.length, self.data['fillStarts']
        def slab(s):
            w = self.width(s)
            # 信号面朝向来车。局部收薄首段底板，不将下层绿箭头埋进钢梁。
            k = min(1, s/4) if self.grounded else 1
            return [self.pt(s, v, -.08+(z+.08)*k) for v, z in (
                (-w,-.67), (-4.8,-.84), (-3.2,-.96), (3.2,-.96),
                (4.8,-.84), (w,-.67), (w,-.08), (-w,-.08))]
        # 下层信号板从原端面向外突出。板底留退距，铺装连续。
        self.loft('steel', map(slab, self.run(.35, fill)))
        def wall(s):
            w = self.width(s)
            z = -self.frame(s)[2]-.14
            return [self.pt(s, v, h) for v,h in ((-w,z),(w,z),(w,-.08),(-w,-.08))]
        self.loft('wall', map(wall, self.run(fill, self.landing)))
        self.loft('road', ([self.pt(s, side*self.width(s), h) for side,h in
                           ((-1,-.08),(1,-.08),(1,0),(-1,0))] for s in self.run(0, self.landing)))
        for side in (-1, 1):
            def edge(s):
                return side*(self.width(s)-.16)
            self.band('rib', 0, fill, edge, .30, -.74, .6)
            self.band('trim', 0, fill, lambda s: side*(self.width(s)-.02), .06, -.625, .095)
            self.loft('silver', ([self.pt(s, side*(self.width(s) if i else 6.3), h)
                       for i,h in ((0,0),(1,0),(1,.05),(0,.05))[::side]]
                       for s in self.run(0, L-12)))
            self.band('steel', 0, L-12, edge, .305, .047, .308)
            top = 1.268 if self.grounded else 1.135
            self.band('silver', 0, L-12, edge, .12, top, .12)
            self.band('steel', 0, L-12, edge, .08, .717, .09)
            self.band('silver', 0, L-12, side*6.43, .19, .04, .165)
            self.band('steel', 0, L-12, side*6.43, .155, .63, .2)
            self.paint('rib', 0, L-12, side*6.43, .155, .834)
            count = ceil((L-12.1)/3.5)
            for i in range(1, count+1):
                s = (L-12.1)*i/count
                self.band('steel', s-.06, s+.06, edge, .106, .325, top-.315)
                self.band('steel', s-.06, s+.06, side*6.43, .102, .178, .47)
                if i%4 == 0 or i == count:
                    self.band('trim', s-.08, s+.08, side*6.43, .18, .83, .055)
        for s in [0, fill, *[p['s'] for p in self.data['supports']][::2]]:
            self.paint('joint', s, s+.135, 0, 12.59, .006)
            self.paint('silver', s+.05, s+.08, 0, 12.59, .009)

    def supports(self):
        for item in self.data['supports']:
            s, pads = item['s'], item['pads']
            x, y, z, u, v = self.frame(s)
            offsets = [(a-x)*u+(b-y)*v for a,b in pads]
            lo, hi = min(-7, min(offsets)-.63), max(7, max(offsets)+.63)
            # 横梁底略高于箱梁底，避免重合面。
            def beam(a):
                return [self.pt(a, b, h) for b,h in
                        ((lo,-.945),(hi,-.945),(hi,-.34),(lo,-.34))]
            if item.get('skew'):
                # On the level western landing the quay bends into the
                # bank junction. Align the crosshead with both bearings.
                (x0,y0),(x1,y1) = pads
                L = hypot(x1-x0,y1-y0)
                u0,v0 = (x1-x0)/L,(y1-y0)/L
                assert min(self.frame(s+d)[2] for d in (-2,0,2)) == z == 7.03
                def cap(d):
                    return [(x0+u0*t+v0*d,y0+v0*t-u0*d,z+h) for t,h in
                            ((-.82,-.945),(L+.82,-.945),(L+.82,-.34),(-.82,-.34))]
                self.loft('rib', [cap(-.57),cap(.57)])
            else:
                self.loft('rib', [beam(s-.57), beam(s+.57)])
            for a, b in pads:
                def ring(h, r):
                    return [(a+r*cos(i*tau/12), b+r*sin(i*tau/12), h) for i in range(12)]
                self.loft('wall', [ring(-.10,.77), ring(.28,.77), ring(.43,.58),
                                   ring(z-1.65,.58), ring(z-1.16,.77)])
                self.loft('steel', [ring(z-1.16,.78), ring(z-.89,.78)])
                self.loft('trim', [ring(.29,.75), ring(.363,.675)])

    def arrow(self, s, v, turn=0):
        # 双向靠右通行。出口两车道在末端分别左转、右转。
        sign = -1 if v > 0 else 1
        def part(*points):
            self.face('white', [self.pt(s+sign*x, v+sign*y, .018) for x,y in points])
        if not turn:
            part((-1.9,-.11), (1,-.11), (1,.11), (-1.9,.11))
            part((1.9,0), (.57,.55), (.97,0))
            part((1.9,0), (.97,0), (.57,-.55))
        else:
            part((-1.9,-.115), (.59,-.115), (.59,.115), (-1.9,.115))
            bend = [(.59,-.115), (.83,-.06), (1.02,.06), (1.14,.23), (1.18,.44)]
            inside = [(.59,.115), (.75,.16), (.85,.23), (.92,.33), (.94,.44)]
            for i in range(1,len(bend)):
                quad = [bend[i-1],bend[i],inside[i],inside[i-1]]
                part(*[(x,y*turn) for x,y in quad[::turn]])
            part((1.06,1.32*turn), (1.06-.56*turn,.44*turn), (1.06+.56*turn,.44*turn))

    def markings(self):
        L = self.length
        for side in (-1, 1):
            self.paint('yellow', 0, L-10.45, side*.144, .13)
            self.paint('white', 0, L-10.45, side*6, .14)
            for a in range(3, int(L-(43 if side>0 and not self.grounded else 30)), 7):
                self.paint('white', a, a+2.8, side*3, .15)
            for s in np.linspace(24, L-65, ceil((L-89)/83)+1):
                for v in (1.5, 4.5):
                    self.arrow(s, side*v)
        self.paint('white', L-27, L-10.45, -3, .15)
        self.arrow(L-17, -1.5, 0 if self.through else 1)
        if self.through:
            # 对侧有接续支路，内侧车道在直行箭头后补左转箭头。
            self.arrow(L-22, -1.5, 1)
        self.arrow(L-17, -4.5, -1)
        self.paint('white', L-10.9, L-10.45, -3.05, 5.72)
        self.paint('walk', L-9.8, L-7.2, 0, 14.96, .006)
        for i in range(-7, 8):
            self.paint('white', L-9.7, L-7.3, i*.78, .39)
        if self.grounded:
            self.paint('white', L-27, L-10.45, 3, .15)
            for v in (1.5,4.5):
                self.arrow(L-17,v)
            return
        # 早期长线位的单车道入口，仅供旧版对照。
        self.paint('white', L-41, L-10.45, lambda s: 6-2.58*(s-L+41)/30.55, .16)
        for i in range(1, 11):
            a = L-41+i*2.8
            w = 2.58*(a-L+41)/30.55-.2
            self.face('white', [self.pt(s,v,.016) for s,v in
                      ((a,5.91-w),(a+.38,5.91-w),(a+w+.38,5.91),(a+w,5.91))])
        self.arrow(L-19, 1.62)
