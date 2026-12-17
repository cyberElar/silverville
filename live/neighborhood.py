"""Street-aligned houses. Local X follows the curb and -Y faces the road."""
from math import sin, cos, hypot, floor
from random import Random
from urban_utils import Urban, mat


def _palette():
    def paint(label, rgb, rough=.7, metal=0, emit=0):
        return mat('Riverside · ' + label, '#' + rgb, rough, metal, emit)

    def series(label, codes, rough=.7, metal=0):
        return [paint(label + str(i), v, rough, metal) for i, v in enumerate(codes.split())]

    return dict(
        plaster=series('Lime ', 'e8e2d4 d7cebf e2d4bf c9c4b7 c4b7a5 ded9cb'),
        brick=series('Brick ', '965d4b b28165 9e7157 895844 b48971'),
        slate=series('Slate ', '464944 50575b 3f4c54 47484e 62686a', .51, .13),
        tile=series('Tile ', '9b5441 874739 a85d41 855042 775045'),
        door=series('Doors ', '234544 6d382a 946743 334353 803a32'),
        car=series('Enamel ', 'c6c8c6 e4e1db 804539 344557 5f706f', .29, .36),
        plant=series('Boxwood ', '496132 395940 617337 37553e 677a48', .98),
        glass=series('Unlit ', '29414d 354a50 54686e 273941 34444c', .15, .46),
        lit=[paint('Lamp shade', 'ffcf92', .24, .12, 1.04),
             paint('Sitting room', 'ffe1ba', .22, .14, .78),
             paint('Dining room', 'edaf69', .27, .16, .72)],
        frame=paint('Oiled bronze', '584b40', .45, .34),
        pv=paint('Solar cells', '203b51', .17, .46),
        timber=paint('Cedar', '9d7452'), pale=paint('Stone trim', 'dfdbcd'),
        deck=paint('Paving', 'b3ac9e'), zinc=paint('Zinc', '707977', .46, .31),
        charcoal=paint('Cast iron', '303538', .43, .39),
        path=paint('Gravel', 'c7bda7'), stoop=paint('Sandstone', 'baaa92'))


class _Lot:
    def __init__(self, model, colors, lot, street=None):
        self.model, self.c = model, colors
        self.street = street
        self.x, self.y = lot['x'], lot['y']
        self.w, self.d = lot['w'], lot['d']
        self.a = lot['a']
        self.co, self.si = cos(self.a), sin(self.a)
        self.r = Random(lot['seed'])
        self.detail = bool(lot.get('lod', 1))

    def pt(self, x, y, z):
        return (self.x + x*self.co - y*self.si, self.y + x*self.si + y*self.co, z+.16)

    def box(self, x, y, z, w, d, h, material):
        if self.street and material in self.c['plant']:
            self.street.hedge(self, x, y, z, w, d, h)
            w, d, h = .79*w, .51*d, .68*h
        self.model.box(*self.pt(x, y, z), w, d, h, material, self.a)

    def face(self, material, *points):
        self.model.face([self.pt(*p) for p in points], material)

    def pad(self, x, y, w, d, material, z=.022):
        if self.street and z < .1:
            self.box(x,y,z-.10,w,d,.20,material)
            return
        l, r, b, t = x-w/2, x+w/2, y-d/2, y+d/2
        self.face(material, (l,b,z), (r,b,z), (r,t,z), (l,t,z))

    def facade(self, start, end, base, h, finish, n, ratio, door=-1, tall=False):
        """Tile one actual wall around recessed openings, in CCW perimeter order."""
        c, rng = self.c, self.r
        dx, dy = end[0]-start[0], end[1]-start[1]
        length = hypot(dx, dy)
        dx, dy = dx/length, dy/length
        pitch = length/n
        sill, head = (.43 if tall else .82), h-.55
        trim = c['frame']

        def at(u, v, inset=0):
            return (start[0] + dx*u - dy*inset, start[1] + dy*u + dx*inset, base+v)

        def plane(l, r, bottom, top, material, depth=0):
            self.face(material, at(l,bottom,depth), at(r,bottom,depth),
                      at(r,top,depth), at(l,top,depth))

        plane(0,length,head,h,finish)
        last = 0
        for j in range(n):
            mid = (j+.5)*pitch
            entry = j == door
            width = min(pitch*ratio, 1.22 if entry and not tall else 2.4 if entry else 4.8)
            l, r = mid-width/2, mid+width/2
            low = .09 if entry else sill
            plane(last,l,0,head,finish)
            plane(l,r,0,low,finish)
            corners = [(l,low),(r,low),(r,head),(l,head)]
            for i, u in enumerate(corners):
                v = corners[(i+1)%4]
                self.face(trim,at(*u),at(*v),at(*v,.12),at(*u,.12))
            if entry:
                plane(l,r,low,head,rng.choice(c['door']),.12)
                if self.street:
                    self.street.door(self, at, mid, low, head, width, tall)
            else:
                # Each lit surface replaces a pane, never a second surface in front.
                pane = rng.choice(c['lit'] if rng.random() < .28 else c['glass'])
                if self.street:
                    # A single picture behind both halves of a divided window.
                    plane(l,r,low,head,pane,.12)
                    if width > 1.32:
                        split = mid + (.07*width if j%2 else -.07*width)
                        plane(split-.032,split+.032,low,head,trim,.067)
                    self.street.sill(self, at, mid, low, head, width, dx, dy)
                elif width > 1.32:
                    split = mid + (.07*width if j%2 else -.07*width)
                    plane(l,split-.04,low,head,pane,.12)
                    plane(split-.04,split+.04,low,head,trim,.12)
                    plane(split+.04,r,low,head,pane,.12)
                else:
                    plane(l,r,low,head,pane,.12)
            last = r
        plane(last,length,0,head,finish)

    def roof(self, x, y, w, d, h, style, roof, finish, row):
        c, rng = self.c, self.r
        eave = 0 if row else .24
        if style == 'flat':
            self.box(x,y,h+.12,w+2*eave,d+.42,.24,c['pale'])
            self.pad(x,y,w-.26,d-.16,roof,h+.25)
            self.box(x-w*.24,y+d*.2,h+.52,w*.27,d*.26,.55,c['zinc'])
            self.pad(x+w*.21,y,w*.38,d*.8,c['pv'],h+.3)
            return
        # Coordinates follow the roof ridge. Rotating the basis by 90 degrees
        # lets both street-facing and side-facing gables share the same detail.
        turn = style == 'cross'
        a,b = (d/2+.25,w/2+eave) if turn else (w/2+eave,d/2+.25)
        hip = min(a*.65,b*.78) if style == 'hip' else 0
        rise = min(2.65, b*(.51 if row else rng.uniform(.41,.72)))
        ridge = 0 if row or hip else b*rng.uniform(-.22,.22)

        def pt(u,v,z):
            return (x-v,y+u,h+z) if turn else (x+u,y+v,h+z)

        l, r = pt(-a+hip,ridge,rise), pt(a-hip,ridge,rise)
        sw,se,ne,nw = pt(-a,-b,0),pt(a,-b,0),pt(a,b,0),pt(-a,b,0)
        self.face(roof,sw,se,r,l)
        self.face(roof,nw,l,r,ne)
        self.face(roof if hip else finish,sw,l,nw)
        self.face(roof if hip else finish,se,ne,r)
        self.face(c['frame'],sw,nw,ne,se)
        self.face(c['frame'],sw,pt(-a,-b,-.135),pt(a,-b,-.135),se)
        self.face(c['frame'],ne,pt(a,b,-.135),pt(-a,b,-.135),nw)
        if rng.random() < .40:
            # PV strips are parallel to the roof plane, clear of the hips.
            span = a-hip-.20
            for j in range(3):
                p,q = -span+2*span*j/3, -span+2*span*(j+1)/3-.04
                def pv(u,t):
                    return pt(u,-b+(ridge+b)*t,rise*t+.046)
                self.face(c['pv'],pv(p,.18),pv(q,.18),pv(q,.80),pv(p,.80))
        if row or rng.random() < .53:
            u,v,_ = pt(a*.33, ridge+(b-ridge)*.36,0)
            self.box(u,v,h+rise*.76,.59,.57,rise*.64+.62,rng.choice(c['brick']))

    def car(self, x, y):
        c, rng = self.c, self.r
        body = rng.choice(c['car'])
        self.box(x,y,.52,1.73,4.05,.72,body)
        base = [(x+i*.81,y+j*1.46,.88) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
        top = [(x+i*.68,y+j*1.03+.14,1.48) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
        for j in range(4):
            self.face(c['glass'][3],base[j-1],base[j],top[j],top[j-1])
        self.face(body,*top)
        for side in [-1,1]:
            for axle in [-1.24,1.24]:
                wheel = [(x+side*.88,y+axle+.29*cos(i*.785398),.32+.29*sin(i*.785398))
                         for i in range(8)]
                self.face(c['charcoal'],*(wheel if side > 0 else wheel[::-1]))

    def house(self, row, *, gardens=True):
        c, rng, w, d = self.c, self.r, self.w, self.d
        # A shared neighbourhood phase keeps nearby terraces close in vintage.
        phase = floor(self.x/53 + self.y/73)
        garage = not row and w >= 9.6 and rng.random() < .55
        style = ('ridge' if phase%4 else 'flat') if row else rng.choice(
            ('ridge','ridge','hip','cross','cross','flat'))
        floors = (3 if phase%5 == 0 else 2) if row else (1 if rng.random()<.18 else 2)
        sh = 3.04 if row else rng.uniform(2.88,3.16)
        bw = w-.012 if row else w-3.54 if garage else w*rng.uniform(.68,.80)
        bd = d*.65 if row else min(9.8,d*rng.uniform(.57,.66))
        cx = 0 if row else -1.01 if garage else rng.uniform(-.25,.25)
        cy = 0 if row else d*rng.uniform(-.035,.052)
        l,r,f,b = cx-bw/2,cx+bw/2,cy-bd/2,cy+bd/2
        wall = rng.choice(c['brick'] if row and phase%3 else c['plaster'])
        roof = rng.choice(c['slate'] if style=='flat' or phase%3 or rng.random()<.35 else c['tile'])
        upper = rng.choice(c['plaster']) if not row and rng.random()<.47 else wall
        first = rng.choice(c['brick']) if not row and rng.random()<.33 else wall
        door = rng.randrange(2)
        for level in range(floors):
            skin = upper if level else first
            self.facade((l,f),(r,f),sh*level,sh,skin,2,.68,door if not level else -1)
            self.facade((r,b),(l,b),sh*level,sh,skin,2,.59)
        for i,(s,t) in enumerate([((r,f),(r,b)),((l,b),(l,f))]):
            if not row and self.detail:
                self.facade(s,t,0,sh,first,2,.42)
                if floors == 1:
                    continue
                low = sh
            else:
                low = 0
            self.face(upper,(*s,low),(*t,low),(*t,sh*floors),(*s,sh*floors))
        self.roof(cx,cy,bw,bd,sh*floors,style,roof,upper,row)
        if not gardens:
            return
        px = cx + (door-.5)*bw/2
        self.box(px,f-.43,sh-.36,1.68,.86,.15,c['frame'])
        self.pad(px,(f-d/2)/2,1.23,f+d/2,c['path'])
        self.pad(cx,b+(d/2-b)*.32,bw*.81,(d/2-b)*.64,c['deck'])
        if garage:
            gx = w/2-1.32
            self.pad(gx,-d*.16,2.43,d*.68,c['deck'])
            if rng.random()<.68:
                self.car(gx,-d/2+2.48)
        if not row and d>12 and rng.random()<.34:
            # Board-and-batten garden store on the far side of the patio.
            sx = l+1.04
            self.box(sx,d/2-.93,.94,1.78,1.5,1.88,c['timber'])
            self.box(sx,d/2-.93,1.98,1.94,1.65,.20,roof)
        if rng.random()<.85:
            self.box(cx+(1-2*door)*bw*.238,-d/2+.37,.39,bw*.39,.53,.78,rng.choice(c['plant']))
        if not row and not garage and rng.random()<.68:
            self.box(w/2-.29,cy,.54,.38,bd+.75,1.08,rng.choice(c['plant']))
        if self.detail and rng.random()<.52:
            post = px + (1-2*door)*.80
            self.box(post,-d/2+.24,.49,.09,.09,.98,c['charcoal'])
            self.box(post,-d/2+.24,1.03,.37,.29,.24,rng.choice(c['door']))

    def apartment(self):
        c, rng, w, d = self.c, self.r, self.w, self.d
        span = min(w-4, 25.5)
        front, rear = -d/2+3.25, min(d/2-2.1, 8.6)
        center = (front+rear)/2
        level_h = rng.uniform(3.06,3.45)
        setback = rng.randrange(6,10)
        stone, brick = rng.choice(c['plaster']), rng.choice(c['brick'])
        trim = rng.choice([c['pale'],c['zinc'],c['frame']])
        self.pad(0,front-1.625,3.8,3.25,c['path'])
        self.pad(0,rear+.86,span*.68,1.72,c['deck'])
        for level in range(10):
            z = level*level_h
            retreat = 1.32 if level >= setback else 0
            low, high = front+retreat, rear-retreat
            skin = brick if level < 2 or level >= setback else stone
            for face in [-1,1]:
                y, edge = (low if face<0 else high), span*face/2
                self.facade((edge,y),(-edge,y),z,level_h,skin,5,.78,
                            2 if face<0 and level==0 else -1,True)
                self.facade((-edge,y),(-edge,high if face<0 else low),z,level_h,
                            skin,3,.49,tall=True)
                if not level:
                    continue
                wide = level == setback
                width = span if wide else span*.58
                depth = 1.52 + (retreat if wide else 0)
                x = 0 if wide else span*.21*face*(1 if level%6<3 else -1)
                self.box(x,y+face*depth/2,z+.055,width,depth,.21,trim)
                lip = y+face*(depth-.08)
                self.box(x,lip,z+1.18,width,.075,.09,c['frame'])
                self.face(self.street.rail if self.street else c['glass'][2],
                          (x+face*width/2,lip,z+.16),(x-face*width/2,lip,z+.16),
                          (x-face*width/2,lip,z+1.10),(x+face*width/2,lip,z+1.10))
                for side in [-1,1]:
                    ex = x+side*(width/2-.05)
                    self.box(ex,y+face*depth/2,z+1.18,.08,depth,.09,c['frame'])
                    self.face(c['frame'],(ex,lip-.04,z+.14),(ex,lip+.04,z+.14),
                              (ex,lip+.04,z+1.2),(ex,lip-.04,z+1.2))
                if wide or rng.random()<.55:
                    end = x + face*(width/2-1.8)
                    self.box(end,lip-face*.42,z+.46,3.23,.65,.64,c['timber'])
                    self.box(end,lip-face*.42,z+.95,3.19,.64,.46,rng.choice(c['plant']))
            if level == setback:
                self.box(0,center,z-.06,span+.46,rear-front+.32,.12,trim)
        top = 10*level_h
        self.box(0,front-.93,2.78,4.42,1.86,.25,trim)
        self.box(0,center,top+.14,span+.48,high-low+.5,.28,trim)
        self.pad(0,center,span-.20,high-low-.20,c['zinc'],top+.295)
        self.box(-span*.27,center,top+1.6,5.28,4.1,2.67,stone)
        self.box(-span*.27,center,top+2.99,5.53,4.29,.22,trim)
        for dx in [-2.0,0,2.0]:
            x = -span*.27+dx
            self.face(c['charcoal'],(x-.55,center-2.07,top+.88),(x+.55,center-2.07,top+.88),
                      (x+.55,center-2.07,top+2.26),(x-.55,center-2.07,top+2.26))
        for i in range(4):
            for sign in [-1,1]:
                self.pad((i+.5)*span*.113,center+sign*(high-low)*.212,span*.106,
                         (high-low)*.36,c['pv'],top+.42)
        for side in [-1,1]:
            self.box(side*span*.30,front-1.8,.44,span*.32,1.30,.87,rng.choice(c['plant']))


def build_neighborhood(lots, street=None):
    model = Urban('Riverside | 河湾住宅')
    colors = _palette()
    for lot in lots:
        home = _Lot(model, colors, lot, street)
        if lot['type'] == 'apartment':
            home.apartment()
        elif lot['type'] in ('row','detached'):
            home.house(lot['type'] == 'row')
        else:
            raise ValueError('Unknown residential lot type ' + str(lot['type']))
    return model.finish()
