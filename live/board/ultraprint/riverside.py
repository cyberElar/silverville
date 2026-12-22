"""Ultra 滨水小件。局部 X 向东、Y 向北，单位为沙盘毫米。"""
from math import cos, sqrt

from shapely import box as rectangle

from buildings import item
from forms import M, box, cyl, union


# promenade.site() 的台口与摊位定位线。原场景米转为图纸毫米，
# 保留实际的立面方向。三件的长边都朝南北，码头在西岸步道以东。
_STAGE_X = -8.935083427185647
_STALL_X = (-37.929503054533896, -27.661385923469197)
_CENTRES = {
    'P1-A': (380 + (_STAGE_X - 5.45)/2, 308.4 + 4/2),
    'P1-B': (380 + (_STALL_X[0] + 3.28)/2, 308.4 + 85/2),
    'P1-C': (380 + (_STALL_X[1] + 3.28)/2, 308.4 + 63/2),
    # riparian.shore_detail 的岸端 x=22、平台东缘 x=44.4，
    # 甲板自 y=171.29 延伸至 196.722。此处使用整件外包盒中心。
    'Q1': (380 + (22 + 44.4)/4, 308.4 - (171.29 + 196.722)/4),
}
_STAGE = 5.45, 7.48
_STALL = 3.28, 4.40
_QUAY = 11.2, 12.716


def _bandstand():
    """东侧开口。用连续的拱壳支撑悬挑檐，台内斜收口以减少支撑。"""
    w,d = _STAGE
    terrace = union(box(0,0,0,w-.42*j,d,.6+.3*j) for j in range(3))
    # 与 promenade.bandstand 同向的非对称弧檐，西侧曲面向草坡收拢。
    exterior = [(x,y,.98) for x in (0,4.45) for y in (0,d)]
    alcove = []
    for k in range(17):
        v = k/8 - 1
        crown = .5*(.62 + 5.2 + 1.44*cos(3.32*v) + .85*v) + .15
        for i in range(13):
            t = i/12
            exterior.append((4.45*t, d*(1+v)/2,
                             1.45 + (crown-1.45)*sqrt(t*(2-t))))
        # 开口随南低北高的檐线起伏。内壁退成 45°，留出至少 0.8 mm 顶厚。
        y = d/2 + 2.71*v
        lip = 2.49 + .35*v - .66*v*v
        alcove.extend([(4.45-lip+1.08,y,1.08),(4.45,y,lip),
                       (4.8,y,lip),(4.8,y,1.08)])
    shell = M.hull_points(exterior) - M.hull_points(alcove)
    whole = terrace + shell
    roof, steps = whole.split_by_plane((0,0,1),1.2)
    return whole, dict(Sand=steps,Ivory=roof)


def _kiosk(shade):
    """柜台朝西。把挑檐、遮雨墙和基座合成一件，保留三道顶面分格。"""
    w,d = _STALL
    body = union([box(0,0,0,w,d,.55),
                  box(.71,.26,.51,2.44,3.88,1.34),
                  box(.29,.63,.63,.63,3.14,.36)])
    body -= box(.39,.96,.99,.75,2.48,.81)
    cap = box(.22,.05,1.8,3.06,4.30,.64)
    grooves = union(box(.15,y-.22,2.22,2.38,.44,.3) for y in (1.12,2.2,3.28))
    whole = body + (cap - grooves)
    roof, stand = whole.split_by_plane((0,0,1),1.8)
    return whole, {'Sand':stand,shade:roof}


def _jetty():
    """保留站前栈桥、下行台阶和桩头。平板上的低码头整体抬到 Z=0。"""
    w,d = _QUAY
    # 局部原点在图纸 (391,222.755)。岸端中心 Y=216.15。
    deck = box(w-5.4,0,0,5.4,d,1)
    # 74 块木板归并成八道板带，两边留完整的边枋承托桩头。
    slots = union(box(6.85,j*d/8-.21,.72,3.3,.42,.4) for j in range(1,8))
    deck -= slots
    steps = union(box(0,5.605,0,6.52-.58*j,2,1+.24*j) for j in range(4))
    posts = union(cyl(x,.6+1.92*j,.96,.49,.84,.45,n=16)
                  for x in (6.35,10.65) for j in range(7)
                  if not (x<7 and j==3))
    base = deck + steps
    return base + posts, dict(Sand=base,Clay=posts-base)


def riverside():
    """三件河心岛建筑及一件岸边码头，不新增地址或户数。"""
    for code, title, build in [
        ('P1-A','河心岛音乐亭',_bandstand),
        ('P1-B','南侧售卖亭',lambda: _kiosk('Clay')),
        ('P1-C','北侧售卖亭',lambda: _kiosk('Ivory')),
        ('Q1','站前木码头与台阶',_jetty),
    ]:
        x,y = _CENTRES[code]
        b = dict(id=code,key='riverside',x=x,y=y,side='滨水',units=0,name=title)
        whole, colors = build()
        yield item(b,whole,colors,'Riverside',angle=0,elevation=0,span=code[:2])


def contact_shapes():
    """底图接地框。码头只标西端，接岸框东缘距水面近 1 mm。"""
    result = {}
    for code,(w,d) in [('P1-A',_STAGE),('P1-B',_STALL),('P1-C',_STALL)]:
        x,y = _CENTRES[code]
        result[code] = rectangle(x-w/2,y-d/2,x+w/2,y+d/2)
    result['Q1'] = rectangle(391,215.15,394.9,217.15)
    return result
