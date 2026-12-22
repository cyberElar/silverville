"""四条引道共用坡脚预告。以展开条的坡脚为原点，负 X 向桥，正 Y 向行车右侧。"""
import math
import shapely as sh


def arrows(lane_width):
    """中心线、线宽、箭头长度，单位 mm。按纸样的圆头、圆角绘制。"""
    for lane in (.5,1.5):
        v=-lane*lane_width
        yield [(-8,v),(-13.4,v)],.31,1.03
    yield [(-13.6,1.67),(-8,1.67)],.31,1.06
    yield [(-11.75,1.67),(-11,1.65),(-10.58,1.36),(-10.58,.54)],.28,.86
    yield [(-13.6,3.77),(-10.85,3.77),(-10.15,3.94),(-9.86,4.29),(-9.86,5.04)],.32,1.04


def surface(approaches):
    """将纸面笔画合并后只三角化一次。西岸绕坡脚转半圈，沿用车道线材质。"""
    (lane,grade),={(r['laneWidth'],r['grade']) for r in approaches}
    ink=[]
    for path,width,head in arrows(lane):
        (x,y),(u,v)=path[-2:]
        angle=math.atan2(v-y,u-x)
        ink.append(sh.LineString(path).buffer(width/2,quad_segs=3))
        ink.append(sh.Polygon([(u,v),*[(u-head*math.cos(angle+t),v-head*math.sin(angle+t))
                                       for t in (-.52,.52)]]))
    paint=sh.union_all(ink)
    assert len(sh.get_parts(paint))==4 and sh.box(-14,-5.3,-7.6,5.3).contains(paint)
    triangles=sh.orient_polygons(sh.constrained_delaunay_triangles(paint))
    scale=1/math.hypot(1,grade)
    vertices={}
    faces=[]
    for tri in sh.get_parts(triangles):
        face=[]
        for u,v in list(tri.exterior.coords)[:3]:
            # 沿斜面量距，抬高 0.015 mm 防止叠面闪烁。只用于展示，不进打印实体。
            xyz=(round(u*scale,6),round(v,6),round(-u*scale*grade+.015,6))
            face.append(vertices.setdefault(xyz,len(vertices)))
        faces.append(face)
    return dict(vertices=list(vertices),faces=faces,slot=5)
