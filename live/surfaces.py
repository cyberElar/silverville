"""Material bindings for the full-scale city. Used by the Cycles and web exports."""
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PBR = ROOT/'assets/pbr'
UV = 'Silverville surface'


@dataclass(frozen=True)
class Finish:
    image: str
    width: float         # one UV repeat in metres
    average: tuple       # approximate mean linear reflectance of the colour map
    grain: float         # keep the original building tint
    normal: float
    matte: float         # target dry roughness
    exposure: float = 1
    puddles: float = 0   # scale of water pools, zero for dry and vertical surfaces


# Keys are also exported to the Three.js viewer. Several finishes deliberately
# reuse the same scan with a different sheen, scale or water film.
FINISHES = {
    'road': Finish('asphalt_04', 4.04, (.242,.226,.213), 1, .83, .65, .70, .50),
    'stripe': Finish('asphalt_04', 4.04, (.242,.226,.213), .84, .71, .52, .63, .50),
    'pavement': Finish('rectangular_paving', 2, (.218,.152,.091), 1, .88, .64, .41, .68),
    'stone': Finish('rock_05', 1.5, (.226,.15,.091), .83, .58, .75, .89),
    'ashlar': Finish('old_sandstone_02', 1.53, (.255,.141,.045), .84, .74, .78, .85),
    'granite': Finish('rock_05', 1.18, (.226,.15,.091), .72, .49, .62, .84, .87),
    'stucco': Finish('grey_plaster_03', 1.48, (.329,.252,.165), .88, .64, .78, .85),
    'brick': Finish('red_brick_03', 1.08, (.151,.093,.076), 1, .88, .81, .90),
    'concrete': Finish('concrete_wall_006', 2.55, (.107,.081,.058), .73, .65, .73, .81),
    'roof': Finish('roof_slates_03', 3, (.169,.162,.142), .98, .91, .46, .88),
    'copper': Finish('metal_plate_02', 1.48, (.088,.064,.044), .52, .36, .38, .90),
    'iron': Finish('metal_plate_02', 1.65, (.088,.064,.044), .64, .43, .42, .87),
    'walnut': Finish('fine_grained_wood', .79, (.051,.026,.011), .85, .78, .44, .87),
    'joinery': Finish('wood_peeling_paint_weathered', 1.05, (.068,.054,.039), .38, .39, .40, .97),
    'linen': Finish('rough_linen', .38, (.57,.671,.805), .89, .63, .83, .89),
    'slate': Finish('slate_floor_03', 2, (.121,.065,.029), .76, .75, .57, .88, .63),
    'bark': Finish('tree_bark_03', .91, (.285,.252,.147), .76, .64, .94, .87),
    'gravel': Finish('worn_asphalt', 2, (.059,.037,.024), .81, .78, .82, .68),
    'grass': Finish('leafy_grass', 2, (.158,.207,.074), .76, .5, .93, .88),
}


def finish_for(m):
    """Assign by the authored role. Never classify a window by its brightness."""
    name = m.name.removeprefix('District • ')
    if name.startswith('Press /'):
        return 'ink'
    if name.startswith(('City room ', 'Riverside · Lamp shade', 'Riverside · Sitting room',
                        'Riverside · Dining room', 'Linen / warm')):
        return 'room'
    if name.startswith(('City glass ', 'Riverside · Unlit ', 'Window shadow')):
        return 'window'
    if name.startswith('Shopfront glass'):
        return 'glazing'
    if name.startswith(('Glass · ', 'Stops • glass', 'Balcony glazing', 'Regional / Roof glazing', 'Park / Window',
                        'Riverside · Solar cells')):
        return 'glass'
    if name.startswith('Limewash · '):
        if name in ('Limewash · ecc17b', 'Limewash · ffdbad'):
            return 'room'
        if m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value > .01:
            return ''
        r, g, b = m.diffuse_color[:3]
        if g > 1.23*r and g > 1.4*b:
            return 'grass'
        if r > 1.65*g and r > 2*b:
            return 'brick'
        return 'stucco' if r+g+b > .85 else 'iron'
    if name == 'Clean asphalt':
        return 'road'
    if name.startswith(('Street / White paint', 'Street / Ivory divider')):
        return 'stripe'
    if name.startswith(('Sandstone · ', 'Regional / Pavement', 'Riverside · Paving',
                        'Playing fields / Permeable paving')):
        return 'pavement'
    if name.startswith(('Wet paver ', 'Kerbstone', 'Water edge', 'Park / Pale granite',
                        'Park / Honed stone', 'Riverside · Sandstone')):
        return 'granite'
    if name.startswith(('Ashlar ', 'Sandstone trim', 'Weathered joint', 'Stone #', 'Creek | Shale',
                        'Creek | Quartz', 'Creek | Flint', 'Creek | Sunstone')):
        return 'stone'
    if name.startswith(('Basalt riverwall', 'Stone return', 'City stone 1', 'City stone 5')):
        return 'ashlar'
    if name.startswith(('Oyster plaster', 'Riverside · Lime ', 'City stone 3', 'City stone 0')):
        return 'stucco'
    if name.startswith(('City masonry ', 'Riverside · Brick ', 'Ceramic · ')):
        return 'brick'
    if name.startswith(('City stone ', 'Riverside · Stone trim', 'Regional / Cast concrete',
                        'City roof ', 'Park / Joints', 'Bridge • ceramic white')):
        return 'concrete'
    if name.startswith(('Riverside · Slate ', 'Riverside · Tile ')):
        return 'roof'
    if name.startswith(('Aged brass', 'Gilded letters', 'Street / Brushed brass',
                        'Riverside · Oiled bronze', 'Park / Champagne')):
        return 'copper'
    if name.startswith(('Street / Teak', 'Walnut', 'Riverside · Cedar', 'Park / Ash ribs',
                        'Park / Cedar', 'Park / Elm', 'Bridge • plank', 'Playing fields / Bench slats',
                        'Stops • bench', 'Regional / Red cedar', 'Landing stage')):
        return 'walnut'
    if name.startswith(('Enamel / ', 'Riverside · Doors ', 'Red lacquer', 'City awning ')):
        return 'joinery'
    if name.startswith(('Cover ', 'Twilight curtain', 'Awning fabric', 'Park / Canvas', 'Park / Denim')):
        return 'linen'
    if name.startswith(('Slate', 'Stone walkway')):
        return 'slate'
    if name.startswith(('Riverside · Gravel', 'Potting soil', 'Playing fields / Clay sport surface',
                        'Playing fields / Blue sport surface')):
        return 'gravel'
    if name.startswith(('City plant ', 'Riverside · Boxwood', 'Playing fields / Grass',
                        'Playing fields / Shrub', 'Playing fields / Meadow', 'Park / Garden',
                        'Meadow · ')):
        return 'grass'
    if name.startswith(('Rain iron', 'City frame ', 'Street / Deep blue steel', 'Riverside · Zinc',
                        'Riverside · Cast iron', 'Dock metal', 'Regional / Satin alloy', 'Regional / Carbon',
                        'Regional / Polished rail', 'Regional / Pacific teal', 'Regional / Pearl roofing',
                        'Regional / Frost enamel', 'Bridge • ', 'Stops • ', 'Playing fields / Powdercoat',
                        'Park / Anodised steel', 'Shop fittings')):
        return 'iron' if not name.endswith(('strip', 'light')) else ''
    if name == 'Woodland · Bark':
        return 'bark'
    return ''


def layout_uv(obj):
    """Metre-scale tangent basis per polygon, with Z always up on facades.

    Wall segments line up with their neighbours even when they are separate
    quads or a road turns. A roof follows its own slope. Window IDs come from
    the original quad, so split/storey faces cannot spill emissive light.
    """
    mesh = obj.data
    poly, loops = mesh.polygons, mesh.loops
    if not len(loops) or mesh.uv_layers.get(UV):
        return
    kinds = [m.get('finish', '') if m else '' for m in mesh.materials]
    if not any(kinds):
        return
    def read(items, field, width=1, dtype=np.int32):
        raw = np.empty(len(items)*width, dtype)
        items.foreach_get(field, raw)
        return raw if width == 1 else raw.reshape((-1, width))

    vertices = read(mesh.vertices, 'co', 3, np.float32)
    wi = np.array(obj.matrix_world)
    xyz = vertices @ wi[:3, :3].T + wi[:3, 3]
    n = read(poly, 'normal', 3, np.float32) @ np.linalg.inv(wi[:3,:3])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), .00001)
    u = np.column_stack((-n[:,1], n[:,0], np.zeros(len(poly))))
    u[np.abs(n[:,2])>.99995] = [1,0,0]
    u /= np.maximum(np.linalg.norm(u, axis=1, keepdims=True), .00001)
    v = np.cross(n, u)
    index = read(poly, 'material_index')
    widths = np.array([FINISHES[k].width if k in FINISHES else 1 for k in kinds])[index]
    counts = read(poly, 'loop_total')
    points = xyz[read(loops, 'vertex_index')]
    def project(axis):
        return np.einsum('ij,ij->i', points, np.repeat(axis / widths[:,None], counts, axis=0))
    uv = np.column_stack((project(u), project(v)))
    # Long shop rails and posts should show grain along their longest edge.
    timber = np.array([k in ('joinery','walnut') for k in kinds])[index]
    if timber.any():
        starts = read(poly, 'loop_start')
        extent = np.maximum.reduceat(uv, starts, axis=0) - np.minimum.reduceat(uv, starts, axis=0)
        swap = np.repeat(timber & ((extent[:,1] > extent[:,0]) ==
                                  np.array([k == 'joinery' for k in kinds])[index]), counts)
        uv[swap] = uv[swap][:, ::-1] * [1,-1]
    openings = np.array([k in ('room','window') for k in kinds])[index]
    def project_rooms(corners):
        origins = points[corners[:,0]]
        tile = np.mod(np.rint(origins @ [173, 71, 43]).astype(int), 16)
        coords = uv[corners]
        coords -= coords.min(axis=1, keepdims=True)
        coords /= np.maximum(coords.max(axis=1, keepdims=True), .001)
        offset = np.column_stack((tile % 4, tile // 4))
        uv[corners] = (offset[:,None,:] + .012 + coords*.976) * .25
    if openings.any():
        starts = read(poly, 'loop_start')
        quads = openings & (counts == 4)
        if quads.any():
            project_rooms(starts[quads, None] + np.arange(4))
        # The imported landmarks triangulate every pane. Give both triangles
        # one rectangle in the room atlas, including the shared diagonal.
        tri = np.flatnonzero(openings & (counts == 3))
        if tri.size:
            pairs = tri.reshape(-1,2)
            assert np.all(index[pairs[:,0]] == index[pairs[:,1]])
            assert np.all(np.sum(n[pairs[:,0]]*n[pairs[:,1]], axis=1) > .999)
            corners = (starts[tri,None]+np.arange(3)).reshape(-1,6)
            ids = read(loops,'vertex_index')[corners]
            assert all(len(set(pair)) == 4 for pair in ids)
            project_rooms(corners)
        assert np.all((counts[openings]==3) | (counts[openings]==4))
    for i, kind in enumerate(kinds):
        if kind != 'ink':
            continue
        x, y, w, h = mesh.materials[i]['sheet']
        corners = read(poly, 'loop_start')[index == i, None] + np.arange(4)
        uv[corners] = np.array([(x+2, 2050-y-h), (x+w-2, 2050-y-h),
                                (x+w-2, 2046-y), (x+2, 2046-y)]) / 2048
    assert np.isfinite(uv).all()
    layer = mesh.uv_layers.new(name=UV, do_init=False)
    layer.uv.foreach_set('vector', np.asarray(uv, np.float32).ravel())
    mesh.update()


@lru_cache(None)
def packed(path, data=False):
    image = bpy.data.images.load(str(path), check_existing=True)
    if data:
        image.colorspace_settings.name = 'Non-Color'
    if not image.packed_file:
        image.pack()
    image.filepath = '//' + path.relative_to(ROOT).as_posix()
    return image


class Nodes:
    def __init__(self, material):
        self.tree = material.node_tree
        self.link = self.tree.links.new
        self.bsdf = self.tree.nodes.get('Principled BSDF')
        self.bsdf.location = (410, 140)
        self.tree.nodes['Material Output'].location = (760, 140)
        for node in list(self.tree.nodes):
            if node.type not in {'BSDF_PRINCIPLED','OUTPUT_MATERIAL'}:
                self.tree.nodes.remove(node)
        self.uv = self.new('UVMap', -1730, 180)
        self.uv.uv_map = UV
        self.geo = self.new('NewGeometry', -1730, -520)

    def new(self, kind, x, y, label=''):
        node = self.tree.nodes.new('ShaderNode'+kind)
        node.location = (x,y)
        node.label = label
        return node

    def feed(self, node, key, arg):
        if isinstance(arg, bpy.types.NodeSocket):
            self.link(arg, node.inputs[key])
        else:
            node.inputs[key].default_value = arg

    def image(self, path, y, label, data=False, coord=None):
        node = self.new('TexImage', -1480, y, label)
        node.image = packed(path, data)
        self.link(coord if coord is not None else self.uv.outputs[0], node.inputs[0])
        return node.outputs[0]

    def mix(self, kind, f, a, b, x, y, label=''):
        node = self.new('MixRGB', x, y, label)
        node.blend_type = kind
        for i, v in enumerate((f, a, b)):
            self.feed(node, i, v)
        return node.outputs[0]

    def math(self, op, a, b, x, y, label=''):
        node = self.new('Math', x, y, label)
        node.operation = op
        self.feed(node, 0, a)
        self.feed(node, 1, b)
        return node.outputs[0]

    def noise(self, scale, x, y, label, detail=5):
        node = self.new('TexNoise', x, y, label)
        self.link(self.geo.outputs['Position'], node.inputs['Vector'])
        node.inputs['Scale'].default_value = scale
        node.inputs['Detail'].default_value = detail
        node.inputs['Roughness'].default_value = .65
        return node.outputs['Fac']

    def ramp(self, height, low, high, x, y, label=''):
        node = self.new('ValToRGB', x, y, label)
        node.color_ramp.interpolation = 'EASE'
        for e, (pos, val) in zip(node.color_ramp.elements, (low, high)):
            e.position = pos
            e.color = (val, val, val, 1)
        self.link(height, node.inputs[0])
        return node.outputs[0]


def layer(m, key):
    spec = FINISHES[key]
    n = Nodes(m)
    p = n.bsdf
    paths = [PBR/'streets'/f'{spec.image}_{role}.jpg' for role in ('color','normal','roughness')]
    if spec.image == 'leafy_grass':
        paths = [PBR/f'leafy_grass_{part}_1k.jpg' for part in ('diff','nor_gl','rough')]
    coords = None
    if key == 'bark':
        # Trunks are repeated instances with different scales. Don't duplicate
        # their large crown meshes or add a UV layer to every individual leaf.
        coords = n.geo.outputs['Position']
    color, normal, rough = [n.image(path, 650-i*350, part, i>0, coords)
                             for i, (path, part) in enumerate(zip(paths, ('sRGB', '+Y', 'Roughness')))]
    base = tuple(m.diffuse_color[:3])
    if key == 'road':
        base = (.076, .082, .088)
    if key == 'grass' and m.name.startswith('Meadow · '):
        base = (.112,.205,.057)
    neutral = (*[spec.exposure*v for v in base],1)
    balance = (*[value / mean for value, mean in zip(neutral, spec.average)],1)
    corrected = n.new('VectorMath', -1130, 670, 'Balance scan and original paint')
    corrected.operation = 'MULTIPLY'
    n.link(color, corrected.inputs[0])
    corrected.inputs[1].default_value = balance[:3]
    albedo = n.mix('MIX', spec.grain, neutral, corrected.outputs[0], -900, 670)
    # Broad moisture stains hide repeated tiles. Water pools share their field
    # with the marking paint and curb so the reflection crosses seams.
    variation = n.noise(.29 if key in ('brick','ashlar','concrete','stucco') else 1.33,
                        -1160, -286, 'Exposure and grime')
    stain = n.ramp(variation, (.29, .59), (.68, 1.16), -931, -292)
    albedo = n.mix('MULTIPLY', .83, albedo, stain, -610, 641, 'Weathering')
    strength = spec.normal
    # Keep the PBR roughness microstructure, centre it around the specified finish.
    contrast = .54 if key in ('iron','copper','joinery','walnut','road') else .39
    matte = n.math('MULTIPLY', rough, contrast, -1123, -16)
    mean_rough = {'walnut':.89,'iron':.66,'copper':.66,'road':.93,
                  'granite':.52,'stone':.52,'roof':1,'stucco':.59,'brick':.53}.get(key,.81)
    matte = n.math('ADD', matte, spec.matte - contrast*mean_rough, -866, -16)
    if spec.puddles:
        field = n.noise(spec.puddles, -1481, -520, 'Standing water', 6)
        film = n.ramp(field, (.411, 1), (.533, 0), -1120, -643, 'Wet to dry')
        strength = n.math('MULTIPLY', n.math('SUBTRACT', 1.025, film, -797,-662),
                          strength, -545,-672, 'Water fills the relief')
        matte = n.mix('MIX', film, matte, (.047,.047,.047,1), -461,-108, 'Water film')
        albedo = n.mix('MULTIPLY', film, albedo, (.49,.545,.61,1), -355,626, 'Damp colour')
        p.inputs['Coat IOR'].default_value = 1.333
        coat = n.math('MULTIPLY', film, .85, -460,-927)
        n.link(n.math('ADD', coat, .15, -215,-918), p.inputs['Coat Weight'])
        n.link(matte, p.inputs['Coat Roughness'])
    if key == 'joinery':
        # Paint left on the wood. The lighter streaks reveal a little raw timber.
        wear = n.ramp(color, (.115,0), (.25,.54), -592, 342, 'Worn-through paint')
        albedo = n.mix('MIX', wear, albedo, (.30,.139,.062,1), -276, 469)
        p.inputs['Metallic'].default_value = 0
        p.inputs['Coat Weight'].default_value = .21
        p.inputs['Coat Roughness'].default_value = .32
    if key == 'linen':
        p.inputs['Sheen Weight'].default_value = .25
        p.inputs['Metallic'].default_value = 0
    if key in ('concrete','brick','stucco','ashlar','stone','joinery','iron'):
        z = n.new('SeparateXYZ', -806, -702, 'Height')
        n.link(n.geo.outputs['Position'], z.inputs[0])
        factor = n.ramp(z.outputs['Z'], (.11,.52), (.92,1), -583, -682, 'Rain splash at base')
        albedo = n.mix('MULTIPLY', .77, albedo, factor, -51,564)
    n.link(albedo, p.inputs['Base Color'])
    n.link(matte, p.inputs['Roughness'])
    if key == 'bark':
        # World-space box projection is stable when the tree instance is scaled.
        for item in n.tree.nodes:
            if item.type == 'TEX_IMAGE':
                item.projection = 'BOX'
                item.projection_blend = .28
        bump = n.new('Bump', -260,-338)
        bump.inputs['Distance'].default_value = .025
        n.link(color, bump.inputs['Height'])
    else:
        bump = n.new('NormalMap', -181,-335, 'OpenGL tangent normal')
        bump.uv_map = UV
        n.feed(bump, 'Strength', strength)
        n.link(normal, bump.inputs['Color'])
    n.link(bump.outputs[0], p.inputs['Normal'])


def window(m, key):
    n = Nodes(m)
    p = n.bsdf
    p.inputs['Roughness'].default_value = .109
    p.inputs['Metallic'].default_value = .25
    p.inputs['IOR'].default_value = 1.48
    p.inputs['Coat Weight'].default_value = .73
    p.inputs['Coat Roughness'].default_value = .061
    if key == 'glass':
        return
    atlas = n.image(PBR/'rooms.jpg', 520, '16 room studies')
    lit = key == 'room'
    base = (.04,.051,.057,1) if lit else tuple(.42*a for a in m.diffuse_color[:3])+(1,)
    color = n.mix('MULTIPLY', .74 if lit else .47, base, atlas, -987, 506)
    n.link(color, p.inputs['Base Color'])
    if lit:
        tint = tuple(m.diffuse_color[:3])+(1,)
        warm = n.mix('MULTIPLY', .62, atlas, tint, -945, 165)
        n.link(warm, p.inputs['Emission Color'])
        p.inputs['Emission Strength'].default_value *= 1.33
    else:
        # Indirect light in quiet rooms is much weaker than an occupied one.
        n.link(n.mix('MULTIPLY', 1, atlas, (.36,.59,.8,1), -945,165), p.inputs['Emission Color'])
        p.inputs['Emission Strength'].default_value = .045


def apply_surfaces(scene):
    selected = {}
    for collection in scene.collection.children:
        if collection.name.startswith(('Movement', 'Water trail','Preview','Silverville • distant','Street planting',
                                       '07b','07 ', 'Silverville | Woodland')):
            continue
        for obj in collection.objects:
            if obj.type == 'MESH':
                selected[obj.data] = obj
    materials = {m for mesh in selected for m in mesh.materials if m}
    materials.add(bpy.data.materials['Woodland · Bark'])
    summary = Counter()
    for m in sorted(materials, key=lambda s: s.name):
        key = finish_for(m)
        if not key:
            continue
        m['finish'] = key
        summary[key] += 1
        if key in FINISHES:
            layer(m, key)
        elif key == 'ink':
            n = Nodes(m)
            n.link(n.image(PBR/'press.png', 380, 'Silverville imprint'), n.bsdf.inputs['Base Color'])
        elif key != 'glazing':
            window(m, key)
    bpy.context.view_layer.update()
    for obj in selected.values():
        layout_uv(obj)
    print('Street surfaces', dict(summary), flush=True)
    assert set(FINISHES).issubset(summary)
    scene['Surface bindings'] = sum(summary.values())
