"""Regenerate exact façade and LOD ownership for the 16 numbered offices.

Run with python -B live/studio/waterfront_index.py after compiling the original
Ultra detail manifest. Rebuilding the offline viewer itself needs only Node.
"""
import gzip
import json
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'live/closeup/uses'))
sys.path.insert(0,str(ROOT/'live/detail'))
import rebuild
from replay import Points,definitions
import geometry
import numpy as np
import web


def offices():
    board=gzip.decompress((ROOT/'assets/closeup/studio-board.gz').read_bytes())
    data=json.loads(re.search(rb'<script id="data"[^>]*>([^<]+)',board)[1])
    ids={b['id']:b['source'] for b in data['blocks'] if re.fullmatch('O[0-9]{2}',b['id'])}
    assert len(ids)==len(set(ids.values()))==16
    layout=ROOT/'live/board/ultraprint/waterfront.json'
    for move in json.loads(layout.read_bytes())['moves']:
        key=move['id']
        if key.startswith('X'):
            assert key=='X'+str(move['source'])
            ids[key]=move['source']
        else:
            assert ids[key]==move['source']
    assert len(ids)==len(set(ids.values()))
    return ids


def base(ids):
    sources=rebuild.checked_sources(ROOT)
    assets=geometry.inputs(ROOT)
    digest=rebuild.check_hashes(assets)
    lots=json.loads(assets['routes'])['lots']
    facades=definitions(sources,'live/facades.py')
    urban=definitions(sources,'blender/urban_utils.py').Urban

    class City(Points,urban):
        pass

    recorder=City(len(lots))
    palette=facades._palette()
    for index in ids.values():
        recorder.label=index
        facades._building(recorder,lots[index],palette)
    lookup,expected=recorder.index()
    counts=np.zeros_like(expected)
    # Replay every registered vertex at the same integer-mm precision as the
    # archive. This covers glass, entrance awnings, planters and roof equipment.
    result=[]
    for b in geometry.batches(assets['district'],rebuild.baseline.PROTECTED):
        if not b.name.startswith('City | '):
            continue
        vertex=lookup(b.xyz)
        labels=vertex[b.faces]
        assert np.all(labels==labels[:,:1]),b.name
        labels=labels[:,0]
        counts+=np.bincount(labels[labels>=0],minlength=len(lots))
        limits=[0,*(np.flatnonzero(np.diff(labels))+1).tolist(),len(labels)]
        runs=[[x,y-x,int(labels[x])]for x,y in zip(limits,limits[1:]) if labels[x]>=0]
        if runs:result.append([b.name,len(b.faces),runs])
    assert np.array_equal(expected,counts)
    assert all(counts[index]>0 for index in ids.values())
    return digest,result


def detail(ids):
    raw=gzip.decompress((ROOT/'assets/closeup/studio-detail.gz').read_bytes())
    p=int.from_bytes(raw[:4],'little')+4
    header=json.loads(raw[4:p])
    manifest=(web.DEFAULT/'manifest.json').read_bytes()
    assert geometry.digest(manifest)==header['sha']
    data=json.loads(manifest)
    rows={(l,x,y):(n,f,p+start)for l,x,y,n,f,start in header['rows']}
    result=[]
    for s in data['sites']:
        if s['id'] not in ids:continue
        assert s['lot']==ids[s['id']]
        from_source=web.batches(web.DEFAULT,{**data,'sites':[s]})
        seen=[0,0,0]
        for key,((points,faces,colours),) in from_source.items():
            n,f,pos=rows[key]
            vertices=np.frombuffer(raw,'<i4',n*3,pos).reshape(3,n).T.cumsum(axis=0).astype('<i4')
            slots=np.frombuffer(raw,'<u2',n,pos+12*n)
            tris=np.frombuffer(raw,'<i2',3*f,pos+14*n).cumsum().reshape(f,3)
            start=vertices.tobytes().find(points.tobytes())
            assert start>=0 and start%12==0
            first=start//12
            selected=(tris>=first)&(tris<first+len(points))
            assert np.all(selected==selected[:,:1])
            idx=np.flatnonzero(selected[:,0])
            assert idx.size==len(faces) and idx[-1]-idx[0]+1==len(faces)
            assert np.array_equal(tris[idx]-first,faces)
            assert np.array_equal(slots[first:first+len(points)],colours)
            seen[key[0]]+=len(faces)
            result.append([*key,first,len(points),int(idx[0]),len(faces),s['lot']])
        assert seen==s['tierTriangles']
    assert {row[-1] for row in result}==set(ids.values())
    return geometry.digest(raw),sorted(result)


if __name__=='__main__':
    ids=offices()
    district,groups=base(ids)
    high,rows=detail(ids)
    output=dict(district=district,detail=high,ids=ids,groups=groups,rows=rows)
    Path(__file__).with_name('waterfront-index.json').write_text(
        json.dumps(output,separators=(',',':'))+'\n',encoding='utf8')
    print('Base faces',sum(n for _,_,runs in groups for _,n,_ in runs))
    print('Detail faces',sum(row[6]for row in rows),'via',len(rows),'site-cell ranges')
