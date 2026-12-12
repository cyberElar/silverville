"""Sample the baked Silverville vehicle timetable without launching Blender.

From the repository root run python -B live/check_motion.py [sample_Hz].
Vehicle envelopes are conservative horizontal boxes inclusive of mirrors.
The spacing test includes articulated coaches. Bridge checks use vertical
clearance in addition to a plan intersection.
"""
import json
import sys
from collections import Counter
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tmp/live-py'))
import numpy as np
import shapely as sh

FOLDER = ROOT / 'tmp/live'
LIMIT = 560.0
CAR = [(4.64,1.87), (4.52,1.89), (4.12,1.80), (4.45,1.92),
       (4.71,1.86), (4.32,1.82), (4.78,1.91)]
SIZE = {'bus': (12.04, 3.12), 'van': (5.45, 2.33),
        'skiff': (6., 2.216), 'ferry': (13., 4.34)}
SIZE.update({'car'+str(i): (l+.04, w+.26) for i,(l,w) in enumerate(CAR)})
SIZE.update({k:(18.75, 3.01) for k in ('railLead','railMid','railTail')})


def tracks(data, times, kinds):
    rows, names, dims, ids = [], [], [], []
    paths = [np.asarray(p) for p in data['paths']]
    for i, actor in enumerate(data['actors']):
        if actor['kind'] not in kinds or not actor.get('visible',True):
            continue
        line = paths[actor['route']]
        t = times + actor['phase']
        if 'cycle' in actor:
            t %= actor['cycle']
        rows.append(np.column_stack([np.interp(t, line[:,0], series,
                                              left=np.nan, right=np.nan)
                                     for series in line[:,1:5].T]))
        names.append('%s#%s/r%s' % (actor['asset'], i, actor['route']))
        dims.append(np.array(SIZE[actor['asset']])*actor.get('k',1.)/2)
        ids.append(i)
    return np.stack(rows,axis=1), np.array(dims), names, ids


def distance_axis(delta, boxes, dims, p, q):
    """Signed separating distances on p's two local axes."""
    yaw=boxes[p,3]
    cosine=np.cos(yaw)
    sine=np.sin(yaw)
    u=abs(delta[:,0]*cosine+delta[:,1]*sine)
    v=abs(delta[:,1]*cosine-delta[:,0]*sine)
    diff=yaw-boxes[q,3]
    dot,cross=abs(np.cos(diff)),abs(np.sin(diff))
    return np.maximum(u-dims[p,0]-dot*dims[q,0]-cross*dims[q,1],
                      v-dims[p,1]-dot*dims[q,1]-cross*dims[q,0])


def vehicle_pairs(data,times,rail=False):
    poses, dims, names, ids = tracks(data,times,{'rail'} if rail else {'road','bus'})
    nearby=20 if rail else 14
    hits=Counter()
    first={}
    min_gap={}
    worst=None
    n_checked=0
    for tm, frame in zip(times,poses):
        active=np.flatnonzero(np.max(abs(frame[:,:2]),axis=1)<=LIMIT)
        x=frame[active,0]
        a,b=np.nonzero(np.triu(abs(x[None,:]-x[:,None])<=nearby,1))
        i,j=active[a],active[b]
        close=abs(frame[i,1]-frame[j,1])<=nearby
        i,j=i[close],j[close]
        if not len(i):continue
        delta=frame[i,:2]-frame[j,:2]
        dist=np.linalg.norm(delta,axis=1)
        margin=np.maximum(distance_axis(delta,frame,dims,i,j),
                          distance_axis(delta,frame,dims,j,i))
        n_checked+=len(i)
        key=np.argmin(margin)
        if worst is None or worst[0]>margin[key]:
            worst=(margin[key],tm,i[key],j[key],frame[i[key],:2])
        bad=np.flatnonzero(margin<0)
        for k in bad:
            pair=(i[k],j[k])
            hits[pair]+=1
            first.setdefault(pair,(tm,frame[i[k],:2],frame[j[k],:2]))
        if rail:
            # Adjacent cars share timetable, direction and start phase.
            for k,(p,q) in enumerate(zip(i,j)):
                one,two=(data['actors'][ids[t]] for t in (p,q))
                same=(one['phase']==two['phase'] and
                      abs(one['route']-two['route'])==1)
                which='adjacent' if same else 'separate'
                if which not in min_gap:min_gap[which]=[np.inf,-np.inf,np.inf]
                interval=min_gap[which]
                interval[0]=min(interval[0],dist[k])
                interval[1]=max(interval[1],dist[k])
                interval[2]=min(interval[2],margin[k])
    print('rail' if rail else 'road', 'actors',len(names),'candidate samples',n_checked,
          'overlapping pairs',len(hits),'overlapping samples',sum(hits.values()))
    if worst:
        gap,t,i,j,xy=worst
        print('minimum SAT separation %.3f m at %.3f s'%(gap,t),names[i],names[j],xy.round(2))
    for pair, count in hits.most_common(10):
        t,a,b=first[pair]
        print('Hit',names[pair[0]],names[pair[1]],count,'samples starting',
              round(t,3),a.round(2),b.round(2))
    for kind,v in min_gap.items():
        print(kind, 'centre min %.3f / max %.3f, minimum SAT gap %.3f m'%tuple(v))


def bank_poly(points):
    points=np.array(points)
    return sh.Polygon(np.vstack([points[:,[0,1]],points[::-1,[2,1]]]))


def boats(data,plan,times):
    poses,dims,names,ids=tracks(data,times,{'water'})
    wet=bank_poly(plan['river']).difference(bank_poly(plan['island']))
    sh.prepare(wet)
    starts=plan['walkEnds']
    # Use the full bridge extent, including the island, as a bounding envelope.
    foot=sh.box(starts[0][0]+8,-48.2,starts[1][0]-8,-41.8)
    for i,name in enumerate(names):
        x,y,z,angle=poses[:,i].T
        half=dims[i]
        u,v=(np.array([[-1,-1],[1,-1],[1,1],[-1,1]])*half).T
        c,s=np.cos(angle[:,None]),np.sin(angle[:,None])
        corners=np.stack([x[:,None]+u*c-v*s,y[:,None]+u*s+v*c],axis=-1)
        hull=sh.polygons(corners)
        ashore=~sh.covers(wet,hull)
        under=sh.intersects(foot,hull)
        actor=data['actors'][ids[i]]
        ceiling=-.182  # low edge of the side member
        gap=ceiling-z-actor['k']*(2.2885 if actor['asset']=='skiff' else 4.553)
        contact=under & (gap<0)
        nearest=sh.distance(wet.boundary,hull)
        k=np.argmin(nearest)
        print(name,'ashore %d, closest %.3f m at %.2f s (%.1f,%.1f)'%
              (ashore.sum(),nearest[k],times[k],x[k],y[k]),'footbridge contacts',contact.sum())
        if under.any():
            print('passage %.2f to %.2f s, clearance %.3f m'%
                  (times[under].min(),times[under].max(),gap[under].min()))
        for j in np.flatnonzero(ashore|contact)[:1]:
            print('first contact',times[j],x[j],y[j])


def seam(data):
    """Compare end/start populations, allowing identical assets to swap IDs."""
    for kinds in ({'bus','road'}, {'rail'}, {'water'}):
        poses, _, names, ids = tracks(data,np.array([0.,data['period']]),kinds)
        core=np.max(abs(poses[:,:,:2]),axis=2)<=LIMIT
        misses=Counter()
        for frame in (0,1):
            for index in np.flatnonzero(core[frame]):
                asset=data['actors'][ids[index]]['asset']
                delta=poses[1-frame,:,:2]-poses[frame,index,:2]
                overlap=np.flatnonzero(np.linalg.norm(delta,axis=1)<.05)
                if not any(data['actors'][ids[j]]['asset']==asset for j in overlap):
                    misses[frame]+=1
        print('global wrap only',sorted(kinds),'unmatched at start/end',
              misses[0],misses[1],'of',core.sum(axis=1).tolist())


def main():
    start=perf_counter()
    data=json.loads((FOLDER/'movement.json').read_text(encoding='utf8'))
    plan=json.loads((FOLDER/'plan.json').read_text(encoding='utf8'))
    hz=int(sys.argv[1]) if len(sys.argv)>1 else 20
    times=np.arange(0,data['period']*hz)/hz
    print('period',data['period'],'s;',hz,'Hz;',len(times),'samples; core +/-',LIMIT,'m')
    vehicle_pairs(data,times)
    vehicle_pairs(data,times,rail=True)
    boats(data,plan,times)
    seam(data)
    print('Elapsed %.2f s'%(perf_counter()-start))


if __name__=='__main__':
    main()
