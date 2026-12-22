"""Pack web detail in tiled, loss-bounded mesh buffers, not screen-space decals."""
from pathlib import Path
import argparse
import gzip
import hashlib
import io
import json
from collections import defaultdict
import struct
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
DEFAULT=ROOT/'tmp/live/detail'
TARGET=ROOT/'assets/closeup/studio-detail.gz'
# Decimetre-thousandths: 0.1 mm. All material slots must fit in uint16.
SCALE=10000
CELL=128

def batches(folder,manifest):
    chunks=defaultdict(list)
    for i,s in enumerate(manifest['sites']):
        path=folder/s['file']
        if hashlib.sha256(path.read_bytes()).hexdigest()!=s['sha256']:
            raise ValueError(f'Detail changed after compilation: {path}')
        with np.load(path,allow_pickle=False) as group:
            v=group['v'].astype(np.float64)+s['origin']
            f=group['f'];part=group['part'];tier=group['level'];mat=group['mat']
        assert len(v)==s['vertices'] and f.max()<len(v) and len(f)==s['triangles']
        assert mat.max()<len(manifest['materials'])<65536
        # Every member stays intact at cell boundaries and LOD changes.
        owner=np.zeros(len(v),dtype=np.uint32)
        for k in range(3):owner[f[:,k]]=part
        assert (owner[f]==part[:,None]).all()
        representative=np.empty(s['primitives'],dtype=np.int32)
        representative[part]=np.arange(len(part))
        idx=representative[owner]
        colours=mat[idx]
        assert (colours[f]==mat[:,None]).all()
        anchor=v[f[representative,0]]
        coord=np.floor((anchor[:,:2]+CELL/2)/CELL).astype(int)
        keys=np.column_stack((tier[representative],coord))
        for key in np.unique(keys,axis=0):
            keep=(keys==key).all(axis=1)
            use=keep[owner]
            lookup=use.cumsum(dtype=np.int32)-1
            face=lookup[f[keep[part]]]
            if len(face)==0:continue
            verts=v[use]
            # Right-handed Blender Z up to Three's Y up, preserving winding.
            pts=np.rint(verts[:,[0,2,1]]*[SCALE,SCALE,-SCALE]).astype('<i4')
            assert np.all(np.isfinite(verts))
            assert max(np.max(np.abs(pts/SCALE-verts[:,[0,2,1]]*[1,1,-1])),0)<.000051
            chunks[tuple(map(int,key))].append((pts,face,colours[use]))
    return chunks


def pack(folder,target):
    src=(folder/'manifest.json').read_bytes()
    d=json.loads(src)
    grouped=batches(folder,d)
    out=io.BytesIO()
    pts=tris=0
    rows=[]
    for (level,x,y),data in sorted(grouped.items()):
        offsets=np.cumsum([0]+[len(v)for v,f,m in data[:-1]],dtype='<i4')
        v=np.vstack([vs for vs,_,_ in data])
        f=np.vstack([fs+offsets[j] for j,(_,fs,_) in enumerate(data)])
        m=np.concatenate([ms for _,_,ms in data]).astype('<u2')
        # All quantized triangles must retain area and distinct corners.
        q=v[f].astype(np.float64)
        area=np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)
        if area.min()==0:raise ValueError(('Precision insufficient',level,x,y,int((area==0).sum())))
        pos=np.diff(v,axis=0,prepend=np.zeros((1,3),dtype='<i4'))
        ix=np.diff(f.ravel(),prepend=np.zeros(1,dtype='<i4'))
        assert max(abs(ix.min()),ix.max())<32768
        start=out.tell()
        out.write(pos.T.astype('<i4').tobytes())
        out.write(m.tobytes())
        out.write(ix.astype('<i2').tobytes())
        out.write(bytes((-out.tell())%4))
        rows.append([level,x,y,len(v),len(f),start])
        pts+=len(v);tris+=len(f)
    assert tris==d['stats']['triangles']
    doc=dict(version=1,units=SCALE,cell=CELL,rows=rows,materials=d['materials'],stats=d['stats'],
             sha=hashlib.sha256(src).hexdigest(),routes=d['baseRoutesSHA256'])
    blob=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode()
    blob+=b' '*(-len(blob)%4)
    body=struct.pack('<I',len(blob))+blob+out.getvalue()
    data=gzip.compress(body,compresslevel=7,mtime=0)
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_bytes(data)
    print('web detail:',len(rows),'batches,',pts,'vertices,',tris,'triangles,',len(data),'compressed bytes',flush=True)

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--input',type=Path,default=DEFAULT)
    cli.add_argument('--out',type=Path,default=TARGET)
    args=cli.parse_args()
    pack(args.input,args.out)
