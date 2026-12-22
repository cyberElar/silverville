"""Rebuild the source point sets in memory, without importing Blender or running exporters."""
import ast
import math
import random
import sys
from types import SimpleNamespace

import numpy as np

SHOPS = {
    335: 'NORTH QUAY  BOOKS', 358: 'THE RIVER ROOM', 386: 'ORCHARD  PRINTS',
    330: 'FOUNDRY  PRESS', 465: 'ARCH  &  PAPER', 346: 'SILVER  STUDIO',
}
EXTRAS = ('T1', 'bandstand', 'kiosk85', 'kiosk63')


def definitions(sources, name, **hooks):
    """Load only class/function definitions and math imports from checked sources."""
    tree = ast.parse(sources[name], name)
    tree.body = [node for node in tree.body if
                 isinstance(node, (ast.ClassDef, ast.FunctionDef)) or
                 isinstance(node, ast.ImportFrom) and node.module in ('math', 'random', 'bisect')]
    env = dict(math=math, random=random)
    exec(compile(tree, name, 'exec'), env)
    env.update(mat=lambda label, *a, **kw: label, **hooks)
    return SimpleNamespace(**env)


class Points:
    def __init__(self, size):
        self.points = []
        self.labels = []
        self.expected = np.zeros(size, dtype=np.int64)

    def add(self, vertices, faces, material):
        self.points.extend(vertices)
        self.labels.extend([self.label] * len(vertices))
        self.expected[self.label] += sum(len(face) - 2 for face in faces)

    def index(self):
        # Blender stores float32. street_export.py rotates axes and rounds to millimetres.
        xyz = np.asarray(self.points, dtype='f4').astype('f8')[:, [0, 2, 1]]
        mm = np.rint(xyz * [1000, 1000, -1000]).astype('<i4')

        def keys(points):
            return np.ascontiguousarray(points).view('V12').ravel()

        raw = keys(mm)
        order = raw.argsort()
        sorted_keys = raw[order]
        labels = np.asarray(self.labels)[order]
        if np.any((sorted_keys[1:] == sorted_keys[:-1]) & (labels[1:] != labels[:-1])):
            raise ValueError('Two buildings share a millimetre vertex')

        def lookup(points):
            query = keys(points)
            j = sorted_keys.searchsorted(query).clip(max=len(sorted_keys)-1)
            return np.where(sorted_keys[j] == query, labels[j], -1)

        return lookup, self.expected


def ignore(*args, **kwargs):
    pass


def replay(sources, model, homes):
    urban = definitions(sources, 'blender/urban_utils.py').Urban
    gardens = definitions(sources, 'live/streetscape.py', point=ignore).Gardens
    houses = definitions(sources, 'live/neighborhood.py')
    facades = definitions(sources, 'live/facades.py')
    lots = model['lots']

    roofs = Points(len(lots))

    class Mesh(Points, urban):
        residential_roof = False

        def add(self, vertices, faces, material):
            super().add(vertices, faces, material)
            if self.residential_roof and material != 'Riverside · Solar cells':
                roofs.label = self.label
                roofs.add(vertices, faces, material)

    class Home(houses._Lot):
        # Record the actual construction calls instead of selecting all metalwork.
        def roof(self, *args):
            self.model.residential_roof = True
            super().roof(*args)
            self.model.residential_roof = False

        def box(self, x, y, z, w, d, h, material):
            # Apartment setback deck, upper slab and lift-room cap. Exclude railings,
            # balcony planters, handles, front canopy and individual balcony floors.
            before = self.model.residential_roof
            if self.apartment_lot and w >= 5.5 and d >= 4 and h <= .28:
                self.model.residential_roof = True
            super().box(x, y, z, w, d, h, material)
            self.model.residential_roof = before

        def pad(self, x, y, w, d, material, z=.022):
            before = self.model.residential_roof
            if self.apartment_lot and material == self.c['zinc']:
                self.model.residential_roof = True
            super().pad(x, y, w, d, material, z)
            self.model.residential_roof = before

    class Street(gardens):
        # No Blender lights or hedge objects. Their random stream only affects materials.
        def __init__(self):
            self.rail, self.light, self.group = 'rail', 'light', None
            self.random = random.Random(504)

        hedge = ignore

    mesh = Mesh(len(lots) + len(EXTRAS))
    street = Street()
    hp, fp = houses._palette(), facades._palette()
    for i, lot in enumerate(lots):
        if i < 8 or i in SHOPS:
            continue
        mesh.label = i
        if i in homes:
            house = Home(mesh, hp, lot, street)
            house.apartment_lot = lot['type'] == 'apartment'
            if house.apartment_lot:
                house.apartment()
            else:
                house.house(lot['type'] == 'row')
        else:
            facades._building(mesh, lot, fp)

    class Fixtures(urban):
        # WARNING: selected call sites in railway.py and promenade.py.
        # Only roof, station core, stage canopy and kiosk shells. No benches or occupants.
        def add(self, vertices, faces, material):
            frame = sys._getframe(1)
            while frame and frame.f_code.co_name not in ('_station', 'kiosk', 'bandstand'):
                frame = frame.f_back
            if not frame:
                return
            line, func = frame.f_lineno, frame.f_code.co_name
            if func == '_station' and line in (219, 221, 224, 244, 246, 247, 248, 249):
                tag = 'T1'
            elif func == 'bandstand' and line == 240:
                tag = 'bandstand'
            elif func == 'kiosk' and line in (272, 274, 276, 279, 280, 283, 285, 287):
                tag = {-85: 'kiosk85', -63: 'kiosk63'}[frame.f_locals['y']]
            else:
                return
            mesh.label = len(lots) + EXTRAS.index(tag)
            mesh.add(vertices, faces, material)

        __init__ = beam = cyl = finish = ignore

    rail = definitions(sources, 'live/railway.py')
    rail._station(Fixtures(), rail._paint())
    park = definitions(sources, 'live/promenade.py', Urban=Fixtures)
    details = SimpleNamespace(visitor=ignore, seat=ignore, lamp=ignore, table=ignore)
    park.add_promenade(model['island'], model['walkway'], [], details)
    return mesh.index(), roofs.index()
