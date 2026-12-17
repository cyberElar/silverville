"""双层桥上层四车示意。在 actor_animation 之后调用，不向原交通库追加记录。

upperflow.json 与 studio/upperflow.js 共用。源为已核对的接地版四条轨迹，
按时间线性插值精简采样。沿右侧内车道行驶，距路口中心 15 m 处淡入淡出。
"""
import json
from pathlib import Path

import bpy
import numpy as np

from animate import curves, FPS


GROUP = 'Movement • upperflow'  # UE5 静态导出按 Movement • 前缀排除。


def _alignment(data, code):
    """与网页同序折叠两端线位和主跨节点。接受原始五位和 plan 四位小数。"""
    front = data['riverfront']
    arms = front['approaches']['arms']
    west, east = (arms[code+side]['line'] for side in 'WE')
    spec = front['bridges'][code]
    if (spec['deckRise'], spec['laneWidth'], spec['lanesPerDeck']) != (6.96, 3, 4):
        raise ValueError(f'{code} 桥面断面已改变，请复核上层轨迹')
    road = next(r for r in data['roads'] if r['name'] == spec['road'])
    span = [p for p in road['points'] if west[0][1] < p[0] < east[0][1]]
    h = 2166136261
    for row in west + span + east:
        for value in row:
            h = ((h ^ round(value*100000)) * 16777619) & 0xffffffff
    return h


def _fade_material(source):
    # 一个原材质只派生一次。透明度取各自的 Object Info Alpha，
    # 不修改共享车身网格、源材质或原有演员的动画。
    mat = source.copy()
    tree = mat.node_tree
    output = next(n for n in tree.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
    surface = output.inputs['Surface']
    shader = surface.links[0].from_socket
    mix = tree.nodes.new('ShaderNodeMixShader')
    transparent = tree.nodes.new('ShaderNodeBsdfTransparent')
    info = tree.nodes.new('ShaderNodeObjectInfo')
    tree.links.new(info.outputs['Alpha'], mix.inputs[0])
    tree.links.new(transparent.outputs[0], mix.inputs[1])
    tree.links.new(shader, mix.inputs[2])
    tree.links.new(mix.outputs[0], surface)
    return mat


def _animate(car, keys, fade):
    # 局部 +X 向前，世界 +Z 向上。抬头为绕局部 Y 的负角。
    seconds, x, y, z, yaw, pitch = np.asarray(keys).T
    frames = 1 + FPS*seconds
    start, end = frames[0], frames[-1]
    u = np.linspace(0, 1, 25)
    alpha = u*u*(3-2*u)
    fade_frames = np.r_[start + u*fade*FPS, end - (1-u)*fade*FPS]
    car.rotation_mode = 'XYZ'
    channels = [('location', i, frames, values, False) for i, values in enumerate((x,y,z))]
    channels.extend([
        ('rotation_euler', 1, frames, -pitch, False),
        ('rotation_euler', 2, frames, yaw, False),
        ('color', 3, fade_frames, np.r_[alpha, 1-alpha], False),
    ])
    # 实体视图不显示着色器透明度。保留四分之一帧的键距，避免 Blender 合并相邻键。
    for prop in ('hide_viewport', 'hide_render'):
        channels.append((prop, 0, [start-.25, start, end, end+.25], [1,0,0,1], False))
    curves(car, channels)


def build_upper_flow(scene, data):
    """返回独立的顶层动画集合。旧版无接地引道时跳过，返回 None。"""
    if not data.get('riverfront', {}).get('approaches'):
        return None
    flow = json.loads(Path(__file__).with_suffix('.json').read_bytes())
    if scene.render.fps / scene.render.fps_base != FPS or FPS != 24 or flow['period'] != 120:
        raise ValueError('上层试片使用 24 fps、120 秒的 Live 时间轴')
    for code, allowed in flow['alignment'].items():
        if _alignment(data, code) not in allowed:
            raise ValueError(f'{code} 线位与 upperflow.json 不符，请复核上层轨迹')
    existing = scene.collection.children.get(GROUP)
    if existing is not None:
        return existing
    road = scene.collection.children.get('Movement • road')
    if road is None:
        raise ValueError('请先调用 actor_animation 创建道路车辆')
    models = {ob.name.split(' • ')[0]: ob.data for ob in road.objects if ob.type == 'MESH'}
    missing = {c['asset'] for c in flow['clips']} - models.keys()
    if missing:
        raise ValueError(f'上层试片缺少道路车辆 {sorted(missing)}')

    group = bpy.data.collections.new(GROUP)
    materials = {}
    for clip in flow['clips']:
        car = bpy.data.objects.new('Upper • '+clip['id'], models[clip['asset']])
        group.objects.link(car)
        car['skip_web'] = True  # 即使提前调用，也不写入 geometry.gz 或 district.gz。
        car['upper_flow'] = clip['id']
        for slot in car.material_slots:
            source = slot.material
            if source not in materials:
                materials[source] = _fade_material(source)
            slot.link = 'OBJECT'
            slot.material = materials[source]
        _animate(car, clip['keys'], flow['fade'])
    scene.collection.children.link(group)
    return group
