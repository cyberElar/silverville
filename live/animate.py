"""Single trajectory database, native Blender animation and browser instances."""
import bpy, math, sys
import numpy as np
from pathlib import Path
from mathutils import Vector
from fleet import make_fleet
from people import make_people
from railway import make_train
from math import pi
FPS=24
END=120*FPS
def curves(target,channels):
    action=bpy.data.actions.new('Movement • '+target.name)
    slot=action.slots.new(target.id_type,target.name)
    anim=target.animation_data_create()
    anim.action=action;anim.action_slot=slot
    bag=action.layers.new('Trajectory').strips.new(type='KEYFRAME').channelbag(slot,ensure=True)
    for attr,idx,frames,vals,loop in channels:
        fc=bag.fcurves.new(attr,index=idx)
        points=fc.keyframe_points
        points.add(len(frames))
        keys=np.stack([frames,vals],axis=1).astype(np.float32)
        points.foreach_set('co',keys.reshape(-1))
        points.foreach_set('interpolation',np.ones(len(frames),dtype=np.int32))
        fc.update()
        if loop:fc.modifiers.new('CYCLES')

def gait(assets):
    for i in range(6):
        root='person'+str(i)
        obj=assets[root+'_0']
        obj.shape_key_add(name='Rest',from_mix=False)
        target=obj.data.shape_keys
        fields=[]
        cycle=[23,24,25,23,24,24][i]
        ticks=[1+cycle*j/8 for j in range(9)]
        for j in range(1,8):
            pose=assets[root+'_'+str(j)].data
            if len(pose.vertices)!=len(obj.data.vertices):raise ValueError('Inconsistent pose topology')
            key=obj.shape_key_add(name='Step '+str(j),from_mix=False)
            buf=np.empty(3*len(pose.vertices),np.float32);pose.vertices.foreach_get('co',buf)
            key.data.foreach_set('co',buf)
            fields.append((key.path_from_id('value'),0,[1,ticks[j-1],ticks[j],ticks[j+1],1+cycle] if j not in (1,7) else sorted(set([1,ticks[j-1],ticks[j],ticks[j+1],1+cycle])),[0,0,1,0,0] if j not in (1,7) else ([0,1,0,0] if j==1 else [0,0,1,0]),True))
        curves(target,fields)
        assets[root]=obj

def instance_walker(obj, prototype):
    # One shape-key evaluation per walking cycle. Each traveller still follows
    # an independent route, with an individual heading and scale.
    obj.instance_type = 'COLLECTION'
    obj.instance_collection = prototype
    obj.empty_display_size = .14


def actor_animation(motion,library):
    assets={key:list(value.objects)[0]for key,value in library.items()}
    gait(assets)
    scene=bpy.context.scene
    groups={}
    tables=[np.array(p) for p in motion['paths']]
    for i,actor in enumerate(motion['actors']):
        path=tables[actor['route']]
        period=actor.get('cycle')
        offset=actor['phase']
        segment=actor['kind']
        control=actor['asset']
        if segment not in groups:
            group=bpy.data.collections.new('Movement • '+segment)
            scene.collection.children.link(group)
            groups[segment]=group
        frame_step=8 if segment in ('road','bus','rail') else 13
        frames=np.r_[np.arange(1,END+1,frame_step),END+1]
        times=(frames-1)/FPS+offset
        if period: times=times%period
        keep=(times>=0)&(times<=path[-1,0])
        found=np.flatnonzero(keep)
        if not len(found):continue
        # Avoid jumps through the city when a distant line exits or a circuit turns over.
        extra=[]
        if period:
            for k in np.flatnonzero(np.diff(times)<0):
                k0=frames[k]+(period-times[k])*FPS
                extra+=[k0-.002,k0+.002]
        else:
            for k0 in [1-offset*FPS,1+(path[-1,0]-offset)*FPS]:
                if 1<k0<END:extra+=[k0-.002,k0+.002]
        if extra:frames=np.unique(np.r_[frames,extra])
        times=(frames-1)/FPS+offset
        if period:times=times%period
        keep=(times>=0)&(times<=path[-1,0])
        mesh = None if segment == 'foot' else assets[control].data
        obj=bpy.data.objects.new('%s • %04d'%(control,i),mesh)
        if segment == 'foot':
            instance_walker(obj, library[control + '_0'])
        groups[segment].objects.link(obj)
        obj.scale=(actor['k'],)*3
        obj['route']=actor['route']
        data=[np.interp(times,path[:,0],path[:,col]) for col in range(1,5)]
        data[2][~keep]=-120
        angle=np.unwrap(data[3])
        obj.rotation_euler.z=angle[0]
        obj.location=(data[0][0],data[1][0],data[2][0])
        tracks=[]
        for chan in range(4):
            a=angle if chan==3 else data[chan]
            if np.ptp(a)<.0001:continue
            key=np.ones(len(a),bool)
            # Keep sharp stop markers, but cull near-identical straight-line samples.
            slope=np.diff(a)/np.maximum(.0001,np.diff(frames))
            key[1:-1]=np.abs(np.diff(slope))>(.000002 if chan==3 else .00005)
            tracks.append(('rotation_euler' if chan==3 else 'location',min(chan,2),frames[key],a[key],False))
        curves(obj,tracks)
    return groups

def prototypes():
    library={**make_fleet(),**make_people(),**make_train()}
    for key,coll in library.items():
        bpy.context.scene.collection.children.unlink(coll)
        assert len(coll.objects)==1
        coll.use_fake_user=True
    return library

