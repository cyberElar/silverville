"""Check the actual print files, including the relocated bridges and the seam."""
from longboard import *
from fabricate import read,write
from inspect_kit import world,load
from forms import union
import manifold3d as mf
import trimesh
from functools import lru_cache
import shapely as sh
import hashlib


ROWS=read(TMP/'rows.json')
BY_ID={r['id']:r for r in ROWS}
@lru_cache(None)
def master(code):
    r=BY_ID[code]
    return load((OUT/'Single_3MF'/r['fileGroup']/(code+'.3mf')).read_bytes())[code]


@lru_cache(None)
def assembled(code):
    r=BY_ID[code];volumes=[]
    for _,v,f in master(code):
        g=mf.Manifold(mf.Mesh64(np.ascontiguousarray(world(v,r)),np.ascontiguousarray(f,dtype='u8')))
        assert g.status()==mf.Error.NoError
        volumes.append(g)
    return union(volumes)


def cut(k,z):
    p=Polygon()
    for ring in assembled(k).slice(z).to_polygons():
        p=p.symmetric_difference(Polygon(ring))
    assert p.is_valid and p.area>0,(k,z)
    return p


def bearings():
    import bridges
    gaps={};common=[];bearing_road=[]
    extra=.35
    def joint(name,left,right):
        dist=left.distance(right)
        gaps[name]=round(dist,4)
        assert dist>1.04 and left.buffer(extra).disjoint(right.buffer(extra)),(name,dist)
    ht=K*rail.PIER
    station=cut('T1',ht+.04)
    track={k:cut(k,ht+.04)for k in RAIL_IDS}
    previous=None
    for key in ['T6C','T1','T6D','T6','T6F','T6G']:
        shape=station if key=='T1'else track[key]
        if previous:
            joint(previous+' / '+key,station if previous=='T1'else track[previous],shape)
        previous=key
    for code in ('T6C','T6D'):
        seat=track[code].intersection(cut('T1',ht-.04))
        assert seat.area>20,(code,seat.area)
    for i,key in PIERS.items():
        landing=cut(key,ht-.06)
        for span,ids in SUPPORTS.items():
            if i in ids:
                patch=landing.buffer(-extra).intersection(track[span].buffer(-extra))
                common.append(patch.area)
                assert patch.area>14,(key,span,patch.area)
        section=cut(key,.02)
        flat=sh.affinity.affine_transform(section,[1,0,0,-1,0,570])
        assert flat.symmetric_difference(FOOT[key]).area<.001,key
    assert len(common)==18
    lower=bridges.SLAB*K;top=bridges.TOP*K;rise=bridges.RISE*K
    for group in ('T2','T5'):
        l=cut(group+'_L',lower-.05)
        h=cut(group+'_U',rise+.04)
        for i in range(1,5):
            k=group+'P'+str(i)
            a=cut(k,lower+.05)
            b=cut(k,rise-.04)
            bearing_road.extend([a.intersection(l).area,b.intersection(h).area])
            assert abs(assembled(k).bounding_box()[2]-lower)<.0001 and abs(assembled(k).bounding_box()[5]-rise)<.0001
        for suffix in 'WE':
            k=group+suffix
            joint(group+' / '+k,cut(group+'_U',top-.7),cut(k,top-.7))
            assert abs(assembled(k).bounding_box()[5]-top)<.0001
    for code in ('T2_North','T2_South'):
        assert abs(assembled(code).bounding_box()[2]-top)<.0001
        assert cut(code,top+.04).intersection(cut('T2_U',top-.04)).area>60
    for k in ('T3W','T3E'):
        p=sh.affinity.affine_transform(cut(k,.01),[1,0,0,-1,0,570])
        assert p.intersection(ISLAND).area>4.6
        for piece in sh.get_parts(pads()[k]):assert p.buffer(.001).covers(piece)
    assert min(bearing_road)>11
    for k,g in pads().items():
        face=sh.affinity.affine_transform(cut(k,.00125),[1,0,0,-1,0,570])
        assert face.buffer(.002).covers(g),(k,g.difference(face).area)
    return dict(gapsMm=gaps,nominalMm=1.25,smallestMm=min(gaps.values()),assumedOverrunEachMm=extra,
                minimumRemainingMm=round(min(gaps.values())-2*extra,4),railSeats=len(common),
                railMinContactAfterAllowanceMm2=round(min(common),3),roadMinContactMm2=round(min(bearing_road),3),
                footprints=len(pads()),bridgeBodyTopMm=top,railTopMm=round(K*rail.TOP,4))


def audit():
    validate()
    solids={};bounds={};spans=[];errors=[]
    for r in ROWS:
        k=r['id'];m=trimesh.load_mesh(OUT/'Single_STL'/r['fileGroup']/(k+'.stl'),process=True)
        assert m.is_watertight and m.is_volume and m.is_winding_consistent,k
        assert np.allclose(m.extents,r['dims'],atol=.00005)
        v=world(np.asarray(m.vertices),r)
        if v[:,0].min()<380<v[:,0].max():spans.append(k)
        assert v[:,2].min()>-.0001 and v[:,0].min()>24 and v[:,0].max()<736 and v[:,1].min()>8 and v[:,1].max()<562,k
        whole=mf.Manifold(mf.Mesh64(np.ascontiguousarray(v),np.ascontiguousarray(m.faces,dtype='u8')))
        assert whole.status()==mf.Error.NoError and len(whole.decompose())==1,k
        assert abs(whole.volume()-r['volume'])<max(.002,r['volume']*.00001),k
        bounds[k]=np.array(whole.bounding_box())
        solids[k]=whole
        if k in SHAPES:
            region=sh.convex_hull(sh.multipoints(np.column_stack([v[:,0],570-v[:,1]])))
            assert SHAPES[k].buffer(.0002).covers(region),k
    assert spans==['B2'],spans
    assert ISLAND.intersects(SEAM)
    assert all(ISLAND.covers(pads()[k])for k in JOIN_IDS[1:])
    maxvol=0.;details=0
    for key in sorted(solids):
        a=bounds[key]
        for other in solids:
            if key<=other:continue
            b=bounds[other]
            if (a[3:]<b[:3]).any() or (b[3:]<a[:3]).any():continue
            details+=1
            v=(solids[key]^solids[other]).volume()
            assert v<.001,(key,other,v)
            maxvol=max(maxvol,v)
    margin=min((min(abs(t[0]-380),abs(t[3]-380)),k)for k,t in bounds.items()if k!='B2')
    assert margin[0]>1.8,margin
    report=dict(parts=len(solids),pairs=len(solids)*(len(solids)-1)//2,detailed=details,
        crossSeam=spans,sharedIsland=JOIN_IDS[1:],otherSeamClearanceMm=round(float(margin[0]),4),
        maxInterferenceMm3=round(float(maxvol),7),minBoardEdgeMm=round(float(min(min(b[0],b[1],760-b[3],570-b[4])for b in bounds.values())),4),
        contact= bearings())
    write(TMP/'fit.json',report)
    print(report)


if __name__=='__main__':audit()
