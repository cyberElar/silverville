"""精细城区双层桥上层接线。仅使用随 plan 传入的四条规划线位。"""
from math import dist, isfinite

from .model import Arm
from .signs import guide


MATERIALS = dict(road='road', steel='steel', trim='ochre', rib='rib', silver='satin',
                 white='white', yellow='yellow', wall='satin', joint='steel', walk='steel',
                 reflective='reflective')
CODES = ('T2W', 'T2E', 'T5W', 'T5E')


def _profile(code, arm):
    line = arm['line']
    if (len(line) < 3 or any(len(row) != 4 or not all(map(isfinite,row)) for row in line)
            or line[0][0] != 0 or abs(line[0][3]-7.03) > .001 or line[-1][0] < 90
            or any(abs(row[3]-.07) > .001 for row in line if row[0]>=line[-1][0]-12)
            or any(a[0] >= b[0] or dist(a[1:3],b[1:3]) < .001 for a,b in zip(line,line[1:]))):
        raise ValueError(code+' 引道里程、坐标或接地高程有误')
    # 由研究线位的分段线性纵断面求 Z=2.2 的挡墙起点，不另读 audit。
    i = next(i for i,p in enumerate(line) if p[3] <= 2.2)
    a,b = line[i-1],line[i]
    fill = a[0]+(b[0]-a[0])*(a[3]-2.2)/(a[3]-b[3])
    if any(not p['pads'] or not 0 < p['s'] < fill for p in arm['supports']):
        raise ValueError(code+' 支点必须位于高架段')
    return dict(arm, fillStarts=arm.get('fillStarts',fill))


def _on_road(x,y,roads):
    for road in roads:
        points = road['points']
        for (a,b),(c,d) in zip(points,points[1:]):
            u,v = c-a,d-b
            if u or v:
                t = max(0,min(1,((x-a)*u+(y-b)*v)/(u*u+v*v)))
                if dist((x,y),(a+t*u,b+t*v)) <= .001:
                    return True
    return False


def _continuation(arm, roads):
    """识别正对引道的既有支路端点，例如 T2 东侧 parkway 对面的 lane 62。"""
    x,y,_,u,v = arm.frame(arm.length)
    for road in roads:
        p = road['points']
        for a,b in ((p[0],p[1]),(p[-1],p[-2])):
            if dist((x,y),a)<.5 and (b[0]-a[0])*v-(b[1]-a[1])*u > .8*dist(a,b):
                return True
    return False


def _approaches(data):
    # 延迟导入，允许 crossings 在模块顶层导入本接口。
    from crossings import _Deck
    riverfront = data['riverfront']
    arms = riverfront['approaches']['arms']
    if set(arms) != set(CODES):
        raise ValueError('需要 T2W、T2E、T5W、T5E 四段引道')
    roads = {r['name']:r for r in data['roads']}
    result = {}
    for code in CODES:
        spec = riverfront['bridges'][code[:2]]
        deck = _Deck(None,None,roads[spec['road']],data['river'],spec)
        arm = Arm(_profile(code,arms[code]),deck,-1 if code[-1]=='W' else 1,grounded=True)
        # 与 live/board/layout.py 的精细城区图框一致。拒绝旧的板外长线位。
        for s in arm.ts:
            for v in (-arm.width(s),arm.width(s)):
                x,y,_ = arm.pt(s,v)
                if not (14 <= 420+x/1.8 <= 826 and 12 <= 323-y/1.8 <= 582):
                    raise ValueError(f'{code} 在 s={s:.2f} 处越出双 A2 图框')
        if not _on_road(*arm.pt(arm.length,0)[:2],data['roads']):
            raise ValueError(code+' 落点未接上当前规划道路中心线')
        arm.through = _continuation(arm,data['roads'])
        result[code] = arm
    return result


def _append(mesh, material, triangles):
    # Urban.add 使用本批局部索引。只在同一材质、同一批次内共享顶点，
    # 允许 Urban 在任意两批之间自动换网格。保留生成时的三角形对角线。
    for i in range(0,len(triangles),4096):
        batch = triangles[i:i+4096]
        vertices = {}
        faces = [tuple(vertices.setdefault(p,len(vertices)) for p in tri) for tri in batch]
        mesh.add(list(vertices),faces,material)


def build_approaches(mesh, palette, data):
    """只追加四段接线。由调用方处理主桥、终端、行人桥和 mesh.finish()。"""
    arms = _approaches(data)
    colors = {key:palette[name] for key,name in MATERIALS.items()}
    counts = {}
    for code,arm in arms.items():
        arm.body()
        arm.supports()
        guide(arm, code)
        counts[code] = sum(map(len,arm.tris.values()))
        for name,triangles in arm.tris.items():
            _append(mesh,colors[name],triangles)
        arm.tris.clear()
    return counts
