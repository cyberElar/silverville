"""E3 教学模型外观。与旧公共地块分离，局部 +Y 为背面，尺寸为米。"""
from math import cos, isfinite, sin, tau

NAME = 'E3 Microstation'
BASE = .145
SIZE = (30, 43, 15)
# 名称前缀由 surfaces.finish_for 识别。最后一项是轮廓允许选取的外壳。
PALETTE = {
    'plaza': ('Sandstone · E3', 'c9c9bc', False),
    'ivory': ('Oyster plaster E3', 'f3efdd', True),
    'blue': ('City frame E3', '24649a', True),
    'gold': ('City frame E3 gold', 'f6ad37', True),
    'pane': ('Glass · E3', '326679', False),
}
HALL_FRONT, HALL_BACK = -12., 18.
LOBBY_FRONT = -18.
ROOF = 14.48


def site(plan):
    lot = plan['riverfront']['nuclear']
    if (lot['id'] != 'E3' or tuple(lot[k] for k in ('w', 'd', 'h')) != SIZE
            or not all(isfinite(lot[k]) for k in ('x', 'y', 'a')) or lot['y'] >= 0):
        raise ValueError('Expected the downstream E3 site in metres with a lot angle in radians')
    return lot


def shell():
    """同一份局部三角网供 Blender 和用途审核重放，避免依赖四边形拆分次序。"""
    vertices, faces, paints = [], [], []

    def add(points, triangles, paint):
        offset = len(vertices)
        vertices.extend(points)
        for tri in triangles:
            faces.append(tuple(offset+i for i in tri))
            paints.append(paint)

    def prism(profile, front, back, paint):
        # XZ 逆时针凸轮廓，正面朝 -Y。
        n = len(profile)
        tris = []
        for i in range(1, n-1):
            tris.extend([(0, i, i+1), (n, n+i+1, n+i)])
        for i in range(n):
            j = (i+1) % n
            tris.extend([(i, i+n, j+n), (i, j+n, j)])
        add([(x,y,z) for y in (front,back) for x,z in profile], tris, paint)

    def box(left, right, front, back, low, high, paint):
        prism([(left,low),(right,low),(right,high),(left,high)], front, back, paint)

    # 整体台基、折边大厅、深蓝屋盖与较低的入口廊。
    w, d, h = SIZE
    box(-w/2,w/2,-d/2,d/2,-BASE,.18,'plaza')
    prism([(-12,.18),(12,.18),(12,11),(9,14),(-9,14),(-12,11)],
          HALL_FRONT,HALL_BACK,'ivory')
    prism([(-9.5,14),(9.5,14),(9,ROOF),(-9,ROOF)],HALL_FRONT-.5,HALL_BACK+.5,'blue')
    box(-12.08,12.08,HALL_FRONT-.08,HALL_BACK+.08,8.4,10.3,'pane')
    box(-12.18,12.18,HALL_FRONT-.18,HALL_BACK+.18,8.05,8.4,'blue')
    box(-10,10,LOBBY_FRONT,HALL_FRONT,.18,4.5,'blue')
    box(-10.8,10.8,-19.2,HALL_FRONT,4.5,4.94,'ivory')
    box(-10.8,10.8,-19.2,HALL_FRONT,4.94,5.12,'gold')
    box(-7.5,7.5,-18.09,LOBBY_FRONT,.18,3.92,'pane')
    # 入口上方立体 E3，纯几何字形也能在白模中投影。
    box(-3,3,-12.24,HALL_FRONT,5.35,7.95,'blue')
    for side in (-1,1):
        x = 1.08*side
        for z in (5.8,6.65,7.5):
            box(x-.77,x+.77,-12.36,-12.24,z-.14,z+.14,'ivory')
        for z in (5.94,6.79):
            u = x+.63*side
            box(u-.14,u+.14,-12.36,-12.24,z,z+.57,'ivory')

    # 屋面原子图案，分层让三条轨道在俯视和斜视中都可辨认。
    steps = 48
    for layer in range(3):
        angle = layer*tau/6
        z = ROOF + layer*.085
        points, tris = [], []
        for i in range(steps):
            t = i*tau/steps
            for dr, dz in ((-.24,0),(.24,0),(.24,.085),(-.24,.085)):
                u,v = (7.4+dr)*cos(t), (2.6+dr)*sin(t)
                points.append((u*cos(angle)-v*sin(angle),3+u*sin(angle)+v*cos(angle),z+dz))
            for j in range(4):
                a, b = 4*i+j, 4*i+(j+1)%4
                c, e = (a+4)%(4*steps), (b+4)%(4*steps)
                tris.extend([(a,c,e),(a,e,b)])
        add(points,tris,'ivory')
    box(-1,1,2,4,ROOF,h-BASE,'gold')
    return vertices, faces, paints


def retire_yard(obj):
    """只改已追加的副本。先复核行号选择器所依赖的源码和整批局部三角面。"""
    import hashlib
    import json
    from pathlib import Path
    import subprocess
    import bmesh
    import numpy as np
    from closeup.uses.baseline import SOURCES

    root = Path(__file__).resolve().parents[2]
    for name in ('src/energy.js','src/civic.js','src/blocks.js','src/data.js'):
        text = (root/name).read_text(encoding='utf-8')
        if (len(text.splitlines()), hashlib.sha256(text.encode()).hexdigest()) != SOURCES[name]:
            raise ValueError(f'Review civic.mjs line selectors before using {name}')
    source = json.loads(subprocess.check_output(
        ['node', str(root/'live/closeup/uses/civic.mjs'), '--industry'], cwd=root))['industry']
    original = np.asarray(source['points'])
    retired = np.asarray(source['sites']) == 'retired'
    mesh = obj.data

    def verify(expected):
        xyz = np.asarray([v.co[:] for v in mesh.vertices])
        actual = xyz[[p.vertices[:] for p in mesh.polygons]]
        if actual.shape != expected.shape or not np.allclose(actual, expected, rtol=0, atol=.0001):
            raise ValueError('industry: original triangle order or vertices changed')

    verify(original)
    slots = [f.material_index for f, remove in zip(mesh.polygons, retired) if not remove]
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[int(i)] for i in np.flatnonzero(retired)], context='FACES')
        bm.to_mesh(mesh)
    finally:
        bm.free()
    mesh.update()
    verify(original[~retired])
    if [f.material_index for f in mesh.polygons] != slots:
        raise ValueError('industry: retained material slots changed')


def add_station(collection, plan):
    import bpy
    from urban_utils import mat

    lot = site(plan)
    vertices, faces, paints = shell()
    mesh = bpy.data.meshes.new(NAME)
    mesh.from_pydata(vertices, [], faces)
    for name, color, _ in PALETTE.values():
        mesh.materials.append(mat(name, color))
    slots = {key:i for i,key in enumerate(PALETTE)}
    mesh.polygons.foreach_set('material_index', [slots[key] for key in paints])
    mesh.update()
    obj = bpy.data.objects.new(NAME, mesh)
    obj.location = (lot['x'],lot['y'],BASE)
    obj.rotation_euler.z = lot['a']
    obj['id'] = lot['id']
    obj['concept'] = '微型核电站 · Nuclear microreactor | classroom siting study'
    collection.objects.link(obj)
    return obj
