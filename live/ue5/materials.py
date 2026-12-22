"""Map Closeup's packed Blender materials to portable glTF 2.0 metal/rough PBR."""
from hashlib import sha256
import re
from pathlib import Path
import shutil
import struct
import subprocess
import zlib

import numpy as np


def _slug(text):
    return re.sub('[^a-zA-Z0-9]+', '_', text).strip('_')[:48] or 'Surface'


def _unit(value):
    return max(0.0, min(1.0, float(value)))


def _rgb(values):
    return [_unit(v) for v in values[:3]]


def _source(sock):
    return sock.links[0].from_node if sock.is_linked else None


def _image(sock, depth=0):
    """Follow normal maps and glTF channel separation to their packed source."""
    node = _source(sock)
    if node is None or depth > 6:
        return None
    if node.type == 'TEX_IMAGE':
        return node.image
    # These nodes have colour and scalar inputs. Do not follow a mask instead
    # of the base-colour image (the two seated sweater recolours use this).
    for s in node.inputs:
        if s.enabled and s.is_linked and s.name not in ('Factor', 'Fac', 'Strength'):
            img = _image(s, depth+1)
            if img is not None:
                return img
    return None


def _input_factor(sock):
    """A linked scalar channel defaults to a factor of 1, unlike the UI value."""
    node = _source(sock)
    if node is None:
        return _unit(sock.default_value)
    if node.type == 'MATH' and node.operation == 'MULTIPLY':
        return next((_unit(s.default_value) for s in node.inputs[:2] if not s.is_linked), 1.)
    return 1.


def _pixels(image):
    # Blender's float pixels are linear, bottom up. Reorient the image here;
    # the mesh writer converts Blender UVs to glTF's top-left origin.
    w, h = image.size
    data = np.empty(len(image.pixels), np.float32)
    image.pixels.foreach_get(data)
    return data.reshape(h, w, -1)[::-1, :, :3]


def _png(rgb):
    """Lossless 8-bit RGB packing for linear roughness and metallic channels."""
    h, w, _ = rgb.shape
    def chunk(kind, data):
        return struct.pack('>I', len(data))+kind+data+struct.pack('>I', zlib.crc32(kind+data))
    rows = np.zeros((h, 1+3*w), np.uint8)
    rows[:, 1:] = rgb.reshape(h, -1)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w,h,8,2,0,0,0))
            + chunk(b'IDAT', zlib.compress(rows.tobytes(), 3)) + chunk(b'IEND', b''))


def _srgb(linear):
    a = np.clip(linear, 0., 1.)
    return np.rint(np.where(a < .0031308, a*12.92, 1.055*a**(1./2.4)-.055)*255).astype(np.uint8)


def _albedo_file(rgb):
    """JPEG colour only. Use a lossless PNG if the optional encoder is absent."""
    encoder = shutil.which('ffmpeg')
    if not encoder:
        return _png(rgb)
    h, w, _ = rgb.shape
    command = [encoder, '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
               '-s', f'{w}x{h}', '-i', 'pipe:0', '-frames:v', '1', '-threads', '1',
               '-c:v', 'mjpeg', '-q:v', '2', '-pix_fmt', 'yuvj444p', '-f', 'image2pipe', 'pipe:1']
    return subprocess.run(command, input=rgb.tobytes(), stdout=subprocess.PIPE, check=True).stdout


class Materials:
    """Returns (stable ASCII name, material). The writer resolves path indices."""
    def __init__(self, out_dir: Path):
        self.folder = Path(out_dir)/'Textures'
        self.folder.mkdir(parents=True, exist_ok=True)
        self._materials = {}
        self._maps = {}
        self._uris = {}

    def _store(self, label, data):
        digest = sha256(data).hexdigest()
        if digest not in self._uris:
            if data.startswith(b'\xff\xd8\xff'):
                ext = '.jpg'
            elif data.startswith(b'\x89PNG\r\n\x1a\n'):
                ext = '.png'
            else:
                raise ValueError(f'Unsupported texture encoding: {label}')
            name = 'T_'+_slug(label)+'_'+digest[:12]+ext
            path = self.folder/name
            if not path.exists() or sha256(path.read_bytes()).hexdigest() != digest:
                path.write_bytes(data)
            self._uris[digest] = 'Textures/'+name
        return self._uris[digest]

    def _raw(self, image):
        key = ('image', image.name)
        if key not in self._maps:
            if image.packed_file is None:
                raise ValueError('Expected packed image: '+image.name)
            self._maps[key] = self._store(image.name, image.packed_file.data)
        return self._maps[key]

    def _diffuse(self, mat, p, image):
        """Retain the two recoloured fabric variants on the riverfront."""
        mix = _source(p.inputs['Base Color'])
        if (mix.type == 'MIX_RGB' and mix.blend_type == 'MIX'
                and mat.name.startswith('Portrait / man-sitting-on-chair.')):
            key = ('sweater', mat.name)
            if key not in self._maps:
                rgb = _pixels(image)
                # Same green excess mask as live/closeup/city_details.py.
                excess = rgb[:,:,1]-np.maximum(rgb[:,:,0], rgb[:,:,2])
                factor = np.clip(excess*17.,0.,1.)[:,:,None]
                dye = np.asarray(mix.inputs[2].default_value[:3],np.float32)
                rgb += (dye-rgb)*factor
                self._maps[key] = self._store(mat.name, _albedo_file(_srgb(rgb)))
            return self._maps[key]
        return self._raw(image)

    def _finish(self, nodes, kind, material):
        """Bake the scan balance once per finish, retaining distinct building tints."""
        labels = {n.label:n for n in nodes if n.label}
        color, normal, rough = [labels[k].image for k in ('sRGB','+Y','Roughness')]
        tint_node = next(n for n in nodes if n.type == 'MIX_RGB' and not n.label)
        neutral = np.asarray(tint_node.inputs[1].default_value[:3], np.float32)
        grain = tint_node.inputs[0].default_value
        balance = np.asarray(labels['Balance scan and original paint'].inputs[1].default_value[:3],
                             np.float32)
        average = np.divide(neutral, balance, out=np.ones_like(neutral), where=balance>0)
        wet = 'Water film' in labels
        # Static approximation to the dry/wet blend. Preserve spatial scan detail.
        fraction = .42 if wet else 0.
        key = ('finish', kind, color.name)
        if key not in self._maps:
            contrast = next(n for n in nodes if n.type=='MATH' and n.operation=='MULTIPLY'
                            and _source(n.inputs[0]) == labels['Roughness'])
            matte = next(n for n in nodes if n.type=='MATH' and n.operation=='ADD'
                         and _source(n.inputs[0]) == contrast)
            micro = _pixels(rough)[:,:,0]
            r = micro*contrast.inputs[1].default_value + matte.inputs[1].default_value
            if wet:
                # Retain the aggregate's roughness variation while bringing
                # the smoother patches closer to the water-film roughness.
                wetness = np.clip(fraction + 1.6*(micro.mean()-micro), 0., .9)
                r += wetness*(.047-r)
            orm = np.full((*r.shape,3),255,np.uint8)
            orm[:,:,1] = np.rint(np.clip(r,0,1)*255).astype(np.uint8)
            mr = self._store(kind+'_MR', _png(orm))
            # High-albedo tints must fit in glTF's [0,1] factors. Reserving some
            # headroom in the shared scan also retains fine highlights.
            scale = .65
            rgb = _pixels(color)
            rgb /= average
            rgb *= grain*scale
            rgb += (1-grain)*scale
            tex = self._store(kind+'_BaseColor',_albedo_file(_srgb(rgb)))
            self._maps[key] = (tex, mr, scale)
        tex, mr, scale = self._maps[key]
        pbr = material['pbrMetallicRoughness']
        pbr['baseColorFactor'] = _rgb(neutral*(.897/scale)*(1-fraction*np.array([.51,.455,.39])))+[1.]
        pbr['baseColorTexture'] = {'index':tex}
        pbr['metallicRoughnessTexture'] = {'index':mr}
        pbr['roughnessFactor'] = 1.
        if 'OpenGL tangent normal' in labels:
            sock = labels['OpenGL tangent normal'].inputs['Strength']
            scale_n = _input_factor(sock)*(1.025-fraction if wet else 1.)
            material['normalTexture'] = {'index':self._raw(normal), 'scale':scale_n}

    def get(self, mat, has_uv: bool):
        source = mat.name if mat else 'Default'
        key = (source, bool(has_uv))
        if key in self._materials:
            return self._materials[key]
        name = 'M_'+_slug(source)+'_'+sha256((source+str(key[1])).encode()).hexdigest()[:10]
        nodes = mat.node_tree.nodes if mat and mat.node_tree else []
        p = next((n for n in nodes if n.type=='BSDF_PRINCIPLED'),None)
        kind = mat.get('finish','') if mat else ''
        base = _rgb(mat.diffuse_color) if mat else [.5]*3
        if p and not p.inputs['Base Color'].is_linked:
            base = _rgb(p.inputs['Base Color'].default_value)
        alpha = _unit(p.inputs['Alpha'].default_value) if p else 1.
        pbr = dict(baseColorFactor=base+[alpha],
                   metallicFactor=_unit(p.inputs['Metallic'].default_value) if p else 0.,
                   roughnessFactor=_unit(p.inputs['Roughness'].default_value) if p else .74)
        result = dict(name=name, pbrMetallicRoughness=pbr, doubleSided=True,
                      extras=dict(blenderMaterial=source, finish=kind))
        power = max(0.,float(p.inputs['Emission Strength'].default_value)) if p else 0.
        emit = _rgb(p.inputs['Emission Color'].default_value) if p else [0.]*3
        if kind=='glazing' or source.endswith('Stop screen'):
            result['alphaMode']='BLEND'
            pbr.update(baseColorFactor=[.47,.67,.72,.115 if kind=='glazing' else .175],
                       metallicFactor=.04, roughnessFactor=.084 if kind=='glazing' else .18)
        elif kind in ('window','room') and has_uv:
            atlas = next(n.image for n in nodes if n.type=='TEX_IMAGE')
            result['emissiveTexture'] = {'index':self._raw(atlas)}
            source_mix = _source(p.inputs['Emission Color'])
            f = source_mix.inputs[0].default_value
            emit = [(1-f)+f*v for v in source_mix.inputs[2].default_value[:3]]
            pbr['baseColorFactor'] = ([.025,.032,.037] if kind=='room'
                                       else [v*.31 for v in base])+[1.]
        elif has_uv and any(n.label=='Balance scan and original paint' for n in nodes):
            self._finish(nodes, kind, result)
        elif p and has_uv:
            albedo = _image(p.inputs['Base Color'])
            if albedo:
                pbr['baseColorTexture']={'index':self._diffuse(mat,p,albedo)}
                pbr['baseColorFactor']=[1.,1.,1.,alpha]
            if source.startswith('street_lamp_') and source.endswith('_glass'):
                # The glass diffuse is a JPEG without a separate alpha plane.
                pbr['baseColorFactor'][3]=.65
                result['alphaMode']='BLEND'
            elif p.inputs['Alpha'].is_linked or alpha<1:
                result['alphaMode']='BLEND' if mat.surface_render_method=='BLENDED' else 'MASK'
            mr = _image(p.inputs['Roughness'])
            if mr:
                pbr['metallicRoughnessTexture']={'index':self._raw(mr)}
                pbr['roughnessFactor']=_input_factor(p.inputs['Roughness'])
                pbr['metallicFactor']=_input_factor(p.inputs['Metallic'])
            normal = _source(p.inputs['Normal'])
            if normal and normal.type=='NORMAL_MAP':
                image = _image(normal.inputs['Color'])
                if image:
                    result['normalTexture']={'index':self._raw(image),
                                             'scale':_input_factor(normal.inputs['Strength'])}
            emitted = _image(p.inputs['Emission Color'])
            if emitted and power:
                result['emissiveTexture']={'index':self._raw(emitted)}
                emit = [1.,1.,1.]
        if power:
            # Preserve hue at glTF core's unit limit. Keep the Blender value
            # available to Unreal material instances without requiring extensions.
            result['emissiveFactor']=[_unit(c*min(power,1.)) for c in emit]
            result['extras']['emissionStrength']=power
        self._materials[key] = name,result
        return name,result
