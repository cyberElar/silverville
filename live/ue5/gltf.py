"""Small deterministic, indexed glTF 2.0 writer for Silverville's static meshes.

The arrays here use Blender coordinates in metres. Only the writer changes
basis to Y-up, on both the local vertices and their node transforms.
"""
from collections import defaultdict
from pathlib import Path
import hashlib
import json
import re
import numpy as np

BASIS = np.array([[1,0,0,0], [0,0,1,0], [0,-1,0,0], [0,0,0,1]], np.float64)
I = np.eye(4)


def clean(text):
    result = re.sub('[^A-Za-z0-9]+','_',text).strip('_')[:55]
    return result or 'Section'


def write_json(path, data, *, pretty=False):
    txt = json.dumps(data, ensure_ascii=False, allow_nan=False,
                     indent=2 if pretty else None, separators=None if pretty else (',',':'))
    path.write_text(txt+'\n', encoding='utf-8')


def sha(path):
    with path.open('rb') as fp:
        return hashlib.file_digest(fp,'sha256').hexdigest()


def bounds(xyz):
    return [xyz.min(axis=0).tolist(),xyz.max(axis=0).tolist()]


def transformed(xyz,matrix):
    return xyz@matrix[:3,:3].T + matrix[:3,3]


def unit(v):
    length=np.linalg.norm(v,axis=1,keepdims=True)
    return v/np.maximum(length,1e-20)


def indexed(corners):
    """Deduplicate exactly, retaining split normals and both sides of UV seams."""
    data=np.ascontiguousarray(corners,dtype='<f4')
    data[data==0]=0  # collapse signed zeros
    rows=data.view(np.dtype((np.void,data.strides[0]))).ravel()
    _,first,inv=np.unique(rows,return_index=True,return_inverse=True)
    # Preserve traversal locality, rather than numeric float-byte order.
    order=np.argsort(first)
    remap=np.empty(len(order),dtype=np.uint32)
    remap[order]=np.arange(len(order),dtype=np.uint32)
    return data[first[order]],remap[inv.ravel()]


class Module:
    def __init__(self,folder,label,role,mats):
        self.folder=folder
        self.name='SVB_'+label
        self.role=role
        self.mats=mats
        self.bin=bytearray()
        self.images={}
        self.materials={}
        self.sources=set()
        self.mesh_counts=[]
        self.mesh_extents=[]
        self.ranges=[]
        self.expected=[]
        self.dropped=0
        self.json=dict(asset={'version':'2.0','generator':'Silverville Base / 1',
                             'copyright':'Silverville and CC0 contributors. See SOURCES.md.'},
                       scene=0, scenes=[dict(name=self.name,nodes=[])],nodes=[],meshes=[],
                       accessors=[],bufferViews=[],materials=[],textures=[],images=[])

    def texture_numbers(self,value):
        if isinstance(value,list):
            return [self.texture_numbers(item) for item in value]
        if not isinstance(value,dict):
            return value
        record={k:self.texture_numbers(v) for k,v in value.items()}
        if isinstance(record.get('index'),str):
            uri=record['index']
            assert uri.startswith('Textures/') and '..' not in uri and (self.folder/uri).is_file(),uri
            if uri not in self.images:
                idx=len(self.images)
                self.images[uri]=idx
                self.json['images'].append({'uri':uri,'name':Path(uri).stem})
                self.json['textures'].append({'source':idx,'name':Path(uri).stem})
            record['index']=self.images[uri]
        return record

    def material(self,name,desc):
        if name not in self.materials:
            self.materials[name]=len(self.materials)
            item=self.texture_numbers(desc)
            item['name']=name
            self.json['materials'].append(item)
        return self.materials[name]

    def accessor(self,a,kind,position=False):
        array=np.ascontiguousarray(a)
        component={np.dtype('<u2'):5123,np.dtype('<u4'):5125,np.dtype('<f4'):5126}[array.dtype]
        offset=len(self.bin)
        assert offset%4==0 and np.isfinite(array).all()
        view=dict(buffer=0,byteOffset=offset,byteLength=array.nbytes,
                  target=34963 if kind=='SCALAR' else 34962)
        acc=dict(bufferView=len(self.json['bufferViews']),componentType=component,
                 count=len(a),type=kind)
        if position:
            acc['min'],acc['max']=bounds(array)
        self.bin.extend(array.tobytes())
        self.bin.extend(b'\x00'*(-len(self.bin)%4))
        self.json['bufferViews'].append(view)
        self.json['accessors'].append(acc)
        return len(self.json['accessors'])-1

    def mesh(self,label,pieces):
        """Merge only within the current mesh and material. Keep true local pivots."""
        groups=defaultdict(list)
        descs={}
        for src,ma,uv,stream in pieces:
            self.sources.add(src)
            name,mat=self.mats.get(ma,uv)
            if name in descs:
                assert descs[name]==mat, name
            descs[name]=mat
            groups[name].append(stream)
        prims=[]
        threshold=1e-20  # squared double area in m^4, below 0.00005 mm²
        low=np.full(3,np.inf)
        high=-low
        count=0
        for key,streams in sorted(groups.items()):
            # Each stream consists of rows [XYZ, normal XYZ, UV, tangent XYZW].
            row=np.concatenate(streams) if len(streams)>1 else streams[0].copy()
            pos=row[:,:3].reshape(-1,3,3)
            cross=np.cross(pos[:,1]-pos[:,0],pos[:,2]-pos[:,0])
            area=np.einsum('ij,ij->i',cross,cross)
            good=area>threshold
            self.dropped+=int((~good).sum())
            if not good.any():
                continue
            if not good.all():
                row=row.reshape(-1,3,12)[good].reshape(-1,12)
            desc=descs[key]
            normalmap='normalTexture' in desc
            textured=any(k.endswith('Texture') for k in desc) or any(
                k.endswith('Texture')for k in desc.get('pbrMetallicRoughness',{}))
            data,indices=indexed(row[:,:12 if normalmap else 8 if textured else 6])
            low=np.minimum(low,data[:,:3].min(axis=0))
            high=np.maximum(high,data[:,:3].max(axis=0))
            for first in ([0,3,8] if normalmap else [0,3]):
                data[:,first+1:first+3]=data[:,[first+2,first+1]]*[1,-1]
            attrs={'POSITION':self.accessor(data[:,:3],'VEC3',True),
                   'NORMAL':self.accessor(data[:,3:6],'VEC3')}
            if textured:
                attrs['TEXCOORD_0']=self.accessor(data[:,6:8],'VEC2')
            if normalmap:
                attrs['TANGENT']=self.accessor(data[:,8:12],'VEC4')
            indices=indices.astype('<u2' if len(data)<65536 else '<u4')
            prims.append(dict(material=self.material(key,desc),attributes=attrs,
                              indices=self.accessor(indices,'SCALAR'),mode=4))
            count+=len(indices)//3
        if not prims:
            return None
        i=len(self.mesh_counts)
        self.mesh_counts.append(count)
        self.mesh_extents.append([low,high])
        self.json['meshes'].append(dict(name=f'{self.name}_{i:03d}_{clean(label)}',primitives=prims))
        return i

    def add(self,mesh,label,matrix=I):
        if mesh is None:
            return
        index=len(self.json['nodes'])
        m=BASIS@matrix@BASIS.T
        node=dict(name=f'{self.name}_n{index:05d}_{clean(label)}',mesh=mesh,extras={'source':label})
        if not np.array_equal(m,I):
            node['matrix']=m.T.ravel().tolist()
        self.json['nodes'].append(node)
        self.json['scenes'][0]['nodes'].append(index)
        lo,hi=self.mesh_extents[mesh]
        center=(lo+hi)/2
        distance=np.abs(matrix[:3,:3])@((hi-lo)/2)
        center=matrix[:3,:3]@center+matrix[:3,3]
        self.ranges.extend((center-distance,center+distance))
        self.expected.append((mesh,matrix))

    def write(self):
        if not self.mesh_counts:
            return None
        meta=self.json
        meta['buffers']=[{'byteLength':len(self.bin),'uri':self.name+'.bin'}]
        if not self.images:
            del meta['images'],meta['textures']
        extensions=set()
        for m in meta['materials']:
            extensions.update(m.get('extensions',{}))
        if extensions:
            meta['extensionsUsed']=sorted(extensions)
        path=self.folder/(self.name+'.gltf')
        binary=path.with_suffix('.bin')
        binary.write_bytes(self.bin)
        write_json(path,meta)
        digest=dict(module=self.name,role=self.role,file=path.name,buffer=binary.name,
                    bytes=path.stat().st_size+len(self.bin),
                    nodes=len(meta['nodes']),meshes=len(meta['meshes']),
                    primitives=sum(len(m['primitives']) for m in meta['meshes']),
                    storedTriangles=sum(self.mesh_counts),
                    placedTriangles=sum(self.mesh_counts[m]for m,_ in self.expected),
                    droppedDegenerates=self.dropped,
                    boundsBlenderM=bounds(np.array(self.ranges)),materials=len(self.materials),
                    textures=sorted(self.images),sources=sorted(self.sources),
                    sha256=sha(path),bufferSHA256=sha(binary))
        print('Wrote',self.name,digest['storedTriangles'],digest['nodes'],digest['bytes'],flush=True)
        return digest
