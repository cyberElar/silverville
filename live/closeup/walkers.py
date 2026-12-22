"""Bend the clothed meshes in local metric space. Reuse each cycle along live paths."""
from math import pi, sin, cos, tau
from random import Random

import bpy
import numpy as np

from animate import curves

WALK = (
    'man-in-casual-clothes', 'woman-in-casual-clothes', 'korean-man-in-casual-clothes',
    'young-man-in-leather-jacket', 'realistic-young-woman-in-hoodie', 'man-in-raincoat',
)


def smooth(a,b,x):
    u=np.clip((x-a)/(b-a),0.,1.)
    return u*u*(3-2*u)


def pose(original, phase, name, stride):
    """Settle each shoe on the ground, alternating planted and swing legs.

    Coordinates face forward (+X). The upper and lower leg angles solve the
    ankle target, with a smooth blend near the knee, pelvis and coat hem.
    """
    scale=original[:,2].max()/1.76
    x,y,z=(original/scale).T
    out=original.copy()/scale
    hip=.907
    knee=.491
    ankle=.078
    side=np.sign(y)
    across=np.abs(y)
    hands_in_pockets=name in ('young-man-in-leather-jacket','realistic-young-woman-in-hoodie')
    coat=name=='man-in-raincoat'
    arm=smooth(.164,.244,across)*smooth(.67,.766,z)*(1-smooth(1.31,1.459,z))
    if hands_in_pockets:
        arm*=0.
    stride/=scale
    # Weight transfer lowers the hip on heel contact.
    dip=stride**2*.58*(.42+.58*cos(tau*phase)**2)
    out[:,2]-=dip
    out[:,1]+=.022*sin(tau*phase)
    for s in (-1.,1.):
        t=(phase+(.5 if s<0 else 0))%1.
        if t<.5:
            target=stride*(1-4*t)
            lift=0.
        else:
            u=2*t-1
            target=-stride*cos(pi*u)-.046*sin(tau*u)
            lift=.106*sin(pi*u)**1.4
        upper=hip-knee
        lower=knee-ankle
        dz=hip-dip-ankle-lift
        distance=min(upper+lower-.000001,(target**2+dz**2)**.5)
        flex=np.arccos(np.clip((distance**2+upper**2-lower**2)/(2*distance*upper),-1,1))
        alpha=np.arctan2(target,dz)+flex
        mx=upper*sin(alpha)
        mz=hip-dip-upper*cos(alpha)
        beta=np.arctan2(target-mx,mz-ankle-lift)
        ux=x*cos(alpha)+(hip-z)*sin(alpha)
        uz=hip-dip+x*sin(alpha)-(hip-z)*cos(alpha)
        bend=smooth(.421,.551,z)
        lx=mx+x*cos(beta)+(knee-z)*sin(beta)
        lz=mz+x*sin(beta)-(knee-z)*cos(beta)
        foot=1-smooth(.097,.178,z)
        fx=target+x
        fz=z+lift
        rise=.70 if coat else .816
        sep=(.011+.086*smooth(.565,.889,z))
        mix=smooth(-1,1,s*y/sep)*(1-smooth(rise,1.006,z))*(1-arm)
        if coat:
            mix*=1-.87*smooth(.619,.724,z)
        out[:,0]+=mix*((ux*bend+(lx*(1-foot)+fx*foot)*(1-bend))-x)
        out[:,2]+=mix*((uz*bend+(lz*(1-foot)+fz*foot)*(1-bend))-z+dip)
        # The same world-space shoe velocity is maintained while planted.
        out[:,1]-=mix*side*across*(1-smooth(.49,.855,z))*.26
        swing=-.74*stride*cos(tau*t)
        out[:,0]+=arm*(side==s)*(swing*(1.36-z)+.035*(1-smooth(.89,1.19,z)))
        out[:,2]+=arm*(side==s)*.023*abs(swing)*3.5
    out[:,0]+=.016*sin(tau*phase)*y*smooth(.895,1.265,z)
    out[:,2]-=out[:,2].min()
    return out*scale


def cycle(city,name,offset,period,stride):
    m=city.assets[name].copy()
    m.name='Walking / '+name
    group=bpy.data.collections.new('Gait / '+name)
    ob=bpy.data.objects.new(name,m)
    group.objects.link(ob)
    vs=np.empty((len(m.vertices),3),np.float32)
    m.vertices.foreach_get('co',vs.ravel())
    ob.shape_key_add(name='Rest',from_mix=False)
    count=12
    channels=[]
    for j in range(count):
        block=ob.shape_key_add(name='Stride %02d'%j,from_mix=False)
        data=pose(vs,(j/count+offset)%1,name,stride)
        assert np.isfinite(data).all()
        block.data.foreach_set('co',data.astype(np.float32).ravel())
        channels.append((block.path_from_id('value'),0,
                        [1+period*i/count for i in range(count+1)],
                        [int(i%count==j)for i in range(count+1)],True))
    curves(m.shape_keys,channels)
    return group


def pedestrians(city, data):
    # Anchor the soles at zero and compress/extend the lower leg so the
    # lowest point under the hips lies on the 450 mm seat.
    for key in ('old-man-sitting-on-bench','man-sitting-on-chair'):
        mesh=city.assets[key]
        contact=min(p.co.z for p in mesh.vertices if p.co.x<-.067)
        for p in mesh.vertices:
            p.co.z+=min(1,p.co.z/contact)*(.445-contact)
        mesh.update()
    rng=Random(128)
    groups={}
    walkers=city.scene.collection.children['Movement • foot']
    # Different cohorts have different cruise speeds. Keep the original
    # location, scale, heading, start time and route keyframes intact.
    for ob in walkers.objects:
        slot=int(ob.name.split(' ')[0].replace('person',''))
        name=WALK[slot]
        path=data['motion']['paths'][int(ob['route'])]
        speed=path[-1][5]/path[-1][0]
        pace=round(speed,1)
        bucket=(name,pace)
        if bucket not in groups:
            period=rng.uniform(22.5,25.2)
            stride=min(.328,pace*period/96)
            groups[bucket]=cycle(city,name,rng.random(),period,stride)
        ob.instance_collection=groups[bucket]
    print('Walkers:',len(walkers.objects),'shared gaits:',len(groups),flush=True)
    for layer in ('Movement • road','Movement • bus'):
        for ob in city.scene.collection.children[layer].objects:
            if layer=='Movement • bus':
                ob.data=city.assets['city-transit-bus']
            elif ob.name.startswith(('car2 ','car5 ')):
                ob.data=city.assets['electric-taxi-car']
