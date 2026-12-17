"""Bake occlusion and warm practical light at corners of the six retail lots."""
import math

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def bake_frontage(group):
    # Windows are transparent to the small lights. The bulb and its shade
    # share a pivot, so keep the bulb out of the ray-casting structure.
    meshes = [ob for ob in group.objects if ob.type=='MESH']
    bulbs = [(ob.location.copy(), ob.data.energy) for ob in group.objects if ob.type=='LIGHT']
    vertices, faces = [], []
    for ob in meshes:
        mesh = ob.data
        solid = [m.get('finish')!='glazing' and not m.name.endswith('Tungsten') for m in mesh.materials]
        start = len(vertices)
        vertices.extend([ob.matrix_world@v.co for v in mesh.vertices])
        faces.extend([tuple(start+i for i in f.vertices) for f in mesh.polygons if solid[f.material_index]])
    bvh = BVHTree.FromPolygons(vertices, faces)
    result = {}
    for ob in meshes:
        mesh = ob.data
        points = [ob.matrix_world@v.co for v in mesh.vertices]
        buf = np.empty((len(mesh.loops),2),np.uint8)
        for face in mesh.polygons:
            center = ob.matrix_world@face.center
            normal = face.normal
            tangent = normal.orthogonal().normalized()
            bitangent = normal.cross(tangent)
            rays = [(normal*.54+d*.8417) for d in (tangent, -tangent, bitangent, -bitangent)]
            candidates = [(p,w) for p,w in bulbs if (p-center).length_squared<55 and (p-center).dot(normal)>-.05]
            for corner in face.loop_indices:
                pos = points[mesh.loops[corner].vertex_index].lerp(center,.075)+normal*.002
                ao = 0.
                for direction in rays:
                    dist = bvh.ray_cast(pos,direction,1.65)[3]
                    if dist is not None:
                        ao += max(0,1-dist/1.65)
                lum = 0.
                for point, watts in candidates:
                    ray = point-pos
                    d = ray.length
                    if not .002<d<7.5:
                        continue
                    ray /= d
                    lambert = max(0,normal.dot(ray))
                    if lambert and bvh.ray_cast(pos,ray,d-.05)[0] is None:
                        lum += watts*lambert/(4*math.pi**2*(d*d+.19))
                buf[corner] = (max(0,255-int(52*ao)), min(255,round(117*math.sqrt(lum))))
        result[ob.name] = buf
    return result
