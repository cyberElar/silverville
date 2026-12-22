"""Pack the actual physical pieces in the integrated A2 viewer's internal frame.

Each R label refers to a subset of the faces in one common L row. Nothing
is duplicated or cut across vertical faces. The viewer draws each use category
as one mesh, but it requires all 348 address names to remain present.
"""
from collections import defaultdict
import base64
import gzip
import json
import struct

import numpy as np
import pypdfium2 as pdfium
from reportlab.lib.units import mm

from boardmap import Draw,draw_board,rng
from inspect_kit import world
from layout import ROOT,STAGE,BLOCKS
from buildings import PALETTE

ASSETS=ROOT/'assets/closeup'


def textures():
    # Original centred 840 x 594 viewport. Crop from our 760 x 570 artwork
    # with the inverse 0.90 factor instead of stretching the two aspect ratios.
    for mode,name in [('place','drawing'),(False,'landscape')]:
        dest=STAGE/(name+'.pdf')
        p=Draw(dest,(756,534.6))
        p.begin(-2,-17.7)
        rng.seed(82)
        draw_board(p,mode,[],atlas=True)
        p.end();p.c.save()
        with pdfium.PdfDocument(dest)as d:
            image=d[0].render(scale=5/mm*(1-1.e-6)).to_pil().convert('RGB')
            assert image.size==(3780,2673)
            image.save(ASSETS/('print-'+name+'.webp'),format='WEBP',quality=95,method=5)


def chunk(title,key,components):
    header=json.dumps(dict(name=title,kind=0,surface='',printID=key),ensure_ascii=False,
                      separators=(',',':')).encode('utf8')
    header+=b' '*((-len(header))%4)
    xyz=[];colors=[];faces=[]
    n=0
    for positions,shade,triangles in components:
        rgb=bytes.fromhex(PALETTE[shade][1][1:]) + bytes([0])
        xyz.append(np.rint(positions*1000).astype('<i4').tobytes())
        colors.append(rgb*len(positions))
        faces.append((triangles+n).astype('<u4').tobytes())
        n+=len(positions)
    tri=b''.join(faces)
    assert n>2 and len(tri)>0
    return struct.pack('<III',len(header),n,len(tri)//12)+header+b''.join(xyz)+b''.join(colors)+tri


def parts():
    data=json.loads((STAGE/'view.json').read_text(encoding='utf8'))
    names=set()
    pieces=[]
    tri=0
    for row in data['rows']:
        key=row['id']
        members=row.get('members',[key])
        by=defaultdict(list)
        for c in data['meshes'][key]:
            v=np.frombuffer(base64.b64decode(c['xyz']),dtype='<f4').reshape(-1,3).astype('f8')
            f=np.frombuffer(base64.b64decode(c['tri']),dtype='<u2').reshape(-1,3).astype('i4')
            coords=world(v,row)
            pos=np.column_stack((coords[:,0]-380,coords[:,2],285-coords[:,1]))/.9
            if len(members)==1:
                by[members[0]].append((pos,c['shade'],f))
            else:
                group=np.clip(np.floor(v[f,0].mean(axis=1)*len(members)/row['dims'][0]),0,len(members)-1)
                for j,k in enumerate(members):
                    faces=f[group==j]
                    if len(faces):
                        sub,mapped=np.unique(faces.ravel(),return_inverse=True)
                        by[k].append((pos[sub],c['shade'],mapped.reshape(-1,3)))
            tri+=len(f)
        assert set(by)==set(members)
        for code,chunks in by.items():
            if row['group'] in ('Buildings','Houses'):
                title=code+'  '+row['name']+' · Print'
                names.add(code)
            else:
                category=dict(Bridges='bridge',Railway='rail',Riverside='park',Shelters='bus')[row['group']]
                title='@'+category+' '+code
            pieces.append(chunk(title,key,chunks))
    assert names==set(BLOCKS)
    assert len(pieces)==348+83
    file=ASSETS/'print-finish.gz'
    file.write_bytes(gzip.compress(b''.join(pieces),mtime=0))
    print('Atlas print meshes:',len(pieces),'names;',tri,'triangles;',file.stat().st_size,'bytes')


if __name__=='__main__':
    parts();textures()
