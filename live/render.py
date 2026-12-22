"""Send one of the designed viewpoints to Cycles. Re-renders never touch the .blend."""
from pathlib import Path
from mathutils import Vector
from math import *
import bpy,sys,os,time,math
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
root=Path(__file__).resolve().parents[1]
tmp=root/'tmp'/'live'
sc=bpy.context.scene
prefs=bpy.context.preferences.addons['cycles'].preferences
try:
    prefs.compute_device_type='OPTIX'
    prefs.refresh_devices()
    if any(d.type=='OPTIX' for d in prefs.devices):
        for d in prefs.devices:d.use=d.type=='OPTIX'
        sc.cycles.device='GPU'
except Exception as e:print(e)
cams=sorted([obj for obj in sc.objects if obj.type=='CAMERA'],key=lambda o:o.name)
print('Cameras',[a.name for a in cams],flush=True)
def resolution(w,h,samples,threshold):
    sc.cycles.samples=samples
    sc.cycles.adaptive_threshold=threshold
    sc.render.resolution_x=w
    sc.render.resolution_y=h
def switch(id,frame=1):
    sc.camera=cams[id-1]
    sc.frame_set(frame)
def render(path):
    sc.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)
if not args or args[0] in ('draft','poster'):
    final=args and args[0]=='poster'
    resolution(*((2464,1386,26,.025) if final else (1008,567,4,.1)))
    for num in (args[1:]or ['1','3','4','6']):
        index=int(num)
        if index==6:resolution(*((2400,1728,18,.03) if final else (1080,784,4,.1)))
        switch(index,[9,60,30,156,97,1][index-1])
        render(root/f'output/images/Silverville-Live-{index}.png' if final else tmp/f'proof{index}.png')

if args and args[0]=='shots':
    sys.path.insert(0,str(root/'live'))
    from lenses import SHOTS,interpolate
    resolution(720,380,4,.15)
    switch(1)
    cam=sc.camera
    for arg in (args[1:]or [str(i)for i in range(len(SHOTS))]):
        val=float(arg);i=int(val);r=val-i if '.'in arg else .5
        take=SHOTS[i];p,q,fl=interpolate(take,r)
        sc.frame_set(int(1+(take[1]+r*5)*24))
        cam.location=p;cam.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_euler()
        cam.data.lens=fl
        render(tmp/f'shot{arg}.png')

if args and args[0] in ('movie','contact','bench'):
    sys.path.insert(0,str(root/'live'))
    from lenses import SHOTS,interpolate
    import json
    framesdir=tmp/'frames';framesdir.mkdir(exist_ok=True)
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.compression=17
    edit=json.loads((root/'live/edit.json').read_text())
    mode=args[0]
    if mode=='contact':
        resolution(640,336,4,.11)
    else:
        resolution(1920,1080,14,.055)
    def movie_frame(i,t,offset):
        n=edit[i]['shot'];take=SHOTS[n]
        # A travelling shot uses the true clock of this part of the timetable.
        p,q,fl=interpolate(take,t)
        sc.frame_set(1+round((take[1]+t*(edit[i]['seconds']-1/24))*24))
        cam=cams[0];sc.camera=cam
        cam.location=p;cam.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_euler()
        cam.data.lens=fl
        render(offset)
    base=0
    for i,row in enumerate(edit):
        N=round(row['seconds']*24)
        if mode=='contact':
            for j,p in enumerate([0.,.5,1.]):movie_frame(i,p,tmp/f'cut{3*i+j}.png')
        elif mode=='bench':
            if i in (0,2,5):movie_frame(i,.5,tmp/f'sample{i}.png')
        else:
            for j in range(N):
                if len(args)>1 and not int(args[1])<=base+j<int(args[2]):continue
                path=framesdir/f'{base+j:04d}.png'
                if path.is_file() and path.stat().st_size>7000:continue
                movie_frame(i,j/(N-1),path)
        base+=N

if args and args[0]=='school':
    s=next(q for q in bpy.data.scenes if q.name.startswith('02'))
    print('Classroom:',s.name,'Main scene:',sc.name,'Active camera:',s.camera.name,flush=True)
    for a in (sc,s):
        print(a.name,'Objects',len(a.objects),'frames',a.frame_start,a.frame_end,'Cameras',len([x for x in a.objects if x.type=='CAMERA']))
    print('Unpacked images',[p.name for p in bpy.data.images if p.filepath and p.source=='FILE' and not p.packed_file])
    s.render.filepath=str(root/'output/images/Silverville-Classroom.png')
    s.cycles.samples=24
    bpy.ops.render.render(scene=s.name,write_still=True)




