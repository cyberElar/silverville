"""Make editable, sliced-and-tested Bambu Studio projects for the print shop.

Requires an extracted copy of Bambu Studio for Windows. All slicing, application
data, machine motion instructions and scratch projects stay under tmp/. Only
unsliced editable projects and the validation summary are handed to the shop.
"""
import argparse
from collections import Counter
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
import subprocess
import time
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import numpy as np

from buildings import PALETTE,buildings
from bridges import all_bridges
from elevated import railway
from layout import OUT,STAGE
from manufacture import plate,layout,archive,csvbytes
from riverside import riverside
from shelters import shelters


BAMBU=Path(os.environ.get('BAMBU_STUDIO',str(STAGE/'bambu'/'bambu-studio.exe'))).resolve()
CLI=STAGE/'production-v2'
VERSION='02.09.02.65'
PROFILE=BAMBU.parent/'resources'/'profiles'/'BBL'
# Repeat loss-prone parts on the same job; no second setup/changeover.
SPARES={'D001':3,'D002':6,'D003':3,'T6P01':4,'T2P1':4,'T2_North':1,'T2_South':1,
        'U04':2,'U09':2,'P1-B':1,'P1-C':1}
NAMES={
  1:'Houses',2:'Terraces',3:'Stone',4:'Ivory',5:'Sand',6:'Station',
  7:'Road_decks',8:'Ramps',9:'Rail_PV',10:'Shelters_Hall',11:'Island_Quay'}
DESC={1:'独栋',2:'联排',3:'高楼、工业和两种独立桥墩',4:'公寓、医院、风机与双拱',
      5:'商业、酒店、学校和步行桥',6:'银溪站',7:'双层车桥桥面',
      8:'弯引道',9:'高架轨道、地面光伏和羁押所',10:'公交亭和市政厅',11:'河心岛和码头'}


def category(item):
    code=item['id']
    if item['group']=='Houses':return 1
    if code.startswith('L'):return 2
    if code=='T1':return 6
    if item.get('railDeck') or code in ('E2','C3'):return 9
    if item['group']=='Shelters' or code=='C1':return 10
    if item['group']=='Riverside':return 11
    if item.get('deck'):return 7
    if item.get('ramp'):return 8
    return {'Stone':3,'Ivory':4,'Sand':5}[next(iter(item['colors']))]


def sheets():
    jobs={i:[]for i in NAMES}
    main=[*buildings(),*all_bridges(),*railway(),*riverside(),*shelters()]
    for item in main:
        j=category(item)
        jobs[j].append(item)
        code=item['id']
        for n in range(SPARES.get(code,0)):
            jobs[j].append(dict(item,id=f'Spare_{code}_{n+1}',spareOf=code))
    assert len(main)==356 and sum(len(v)for v in jobs.values())==356+sum(SPARES.values())
    for k,rows in jobs.items():
        # A 180 mm square inside the P1S plate. Prime tower is outside it.
        placed,=layout(rows)
        materials=[key for key in PALETTE if any(key in r['colors']for r in rows)]
        assert len(materials)<=4
        yield k,placed,materials


def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))


def fetch(section,name):
    # Resolve inherits and all bundled templates like the CLI's *_full preset.
    raw=read(PROFILE/section/(name+'.json'))
    parent=raw.pop('inherits',None)
    profile=fetch(section,parent)if parent else {}
    for inc in raw.pop('include',[]):profile.update(fetch(section,inc))
    return profile|raw


def invoke(directory,args,result_name='result'):
    local=CLI/'runtime'
    env=dict(os.environ,APPDATA=str(local/'roaming'),LOCALAPPDATA=str(local/'local'))
    for key in ('APPDATA','LOCALAPPDATA'):Path(env[key]).mkdir(parents=True,exist_ok=True)
    target=directory/'result.json'
    if target.exists():target.unlink()
    cmd=[str(BAMBU),'--debug','2','--outputdir',str(directory),*args]
    proc=subprocess.run(cmd,cwd=directory,env=env,creationflags=subprocess.CREATE_NO_WINDOW,
                        stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=600)
    (directory/(result_name+'.log')).write_bytes(proc.stdout)
    report=read(target)if target.exists()else {}
    (directory/(result_name+'-log.json')).write_text(json.dumps(report,indent=2),encoding='utf8')
    if proc.returncode or report.get('return_code',0)!=0:
        raise RuntimeError((directory.name,proc.returncode,report.get('error_string'),str(report.get('sliced_plates',''))[:400]))
    return report


def base_preset(nozzle,count):
    tmp=CLI/f'profile-{nozzle}-{count}'
    tmp.mkdir(parents=True,exist_ok=True)
    name=tmp/'basis.3mf'
    if not name.exists():
        machine='Bambu Lab P1S '+nozzle+' nozzle'
        process='0.10mm High Quality @BBL X1C 0.2 nozzle'if nozzle=='0.2' else '0.12mm High Quality @BBL X1C'
        filament='Bambu PLA Basic @BBL X1C'+(' 0.2 nozzle'if nozzle=='0.2'else '')
        for sec,key in [('machine',machine),('process',process),('filament',filament)]:
            (tmp/(sec+'.json')).write_text(json.dumps(fetch(sec,key)),encoding='utf8')
        invoke(tmp,['--load-settings','machine.json;process.json','--load-filaments',
                    ';'.join(['filament.json']*count),'--export-3mf',name.name,
                    str(OUT/'Single_STL/B_Houses/D001.stl')])
    with ZipFile(name)as z:
        assert b'BambuStudio-'+VERSION.encode() in z.read('3D/3dmodel.model')
        config=json.loads(z.read('Metadata/project_settings.config'))
    assert config['nozzle_diameter']==[nozzle] and len(config['filament_type'])==count
    return config


def calibrated_config(nozzle,palette,number):
    p=base_preset(nozzle,len(palette))
    n=len(palette)
    p.update(filament_colour=[PALETTE[k][1]for k in palette],
             wipe_tower_x=['16'],wipe_tower_y=['92'],
             flush_volumes_matrix=[str(0 if a==b else 280)for a in range(n)for b in range(n)],
             flush_volumes_vector=['140']*(n*2),curr_bed_type='Textured PEI Plate',
             layer_height='0.10',wall_generator='arachne',wall_loops='3',sparse_infill_density='15%',
             sparse_infill_pattern='gyroid',brim_type='no_brim',elefant_foot_compensation='0.10')
    # Avoid merging tiny items. Apply automatic supports only on the plate
    # with the four rising approaches and their open underpasses.
    if number in (3,4,5):
        p.update(brim_type='outer_only',brim_width='1.5',brim_object_gap='0.15')
    if number==8:
        p.update(enable_support='1',support_type='normal(auto)',support_on_build_plate_only='1',
                 support_threshold_angle='30',support_top_z_distance='0.20')
    return p


def project(source,config,title,offset=(65,38)):
    """Add extruder-to-volume bindings. Core 3MF display colours alone do not
    assign AMS slots. The temporary file is re-exported by Bambu Studio itself.
    """
    with ZipFile(io.BytesIO(source))as z:parts={f:z.read(f)for f in z.namelist()}
    xml=parts['3D/3dmodel.model'].replace(b'<model unit=',b'<model xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" unit=')
    xml=xml.replace(b'<resources>',('<metadata name="Application">BambuStudio-'+VERSION+'</metadata>'+
               '<metadata name="BambuStudio:3mfVersion">1</metadata><resources>').encode('utf8'))
    root=ET.fromstring(xml)
    assert [v.get('displaycolor')[:7]for v in root.findall('.//{*}base')]==config['filament_colour']
    settings=ET.Element('config')
    objects={v.get('id'):v for v in root.findall('.//{*}object')}
    ids=[]
    def tag(el,k,v):ET.SubElement(el,'metadata',key=k,value=str(v))
    for it in root.findall('.//{*}item'):
        oid=it.get('objectid')
        ids.append(oid)
        record=ET.SubElement(settings,'object',id=oid)
        tag(record,'name',it.get('partnumber'))
        for i,ref in enumerate(objects[oid].findall('.//{*}component')):
            sub=objects[ref.get('objectid')]
            slot=1+int(sub.get('pindex'))
            if i==0:tag(record,'extruder',slot)
            volume=ET.SubElement(record,'part',id=sub.get('id'),subtype='normal_part')
            tag(volume,'name',sub.get('name'));tag(volume,'extruder',slot)
            ET.SubElement(volume,'mesh_stat',face_count=str(len(sub.findall('.//{*}triangle'))),
                          edges_fixed='0',degenerate_facets='0',facets_removed='0',facets_reversed='0',backwards_edges='0')
    pl=ET.SubElement(settings,'plate')
    for k,v in [('plater_id',1),('plater_name',title),('locked','false'),('filament_map_mode','Auto For Flush'),
                ('filament_maps',' '.join('1'for _ in config['filament_colour'])),
                ('filament_volume_maps',' '.join('0'for _ in config['filament_colour']))]:tag(pl,k,v)
    for i,key in enumerate(ids):
        instance=ET.SubElement(pl,'model_instance')
        tag(instance,'object_id',key);tag(instance,'instance_id',0);tag(instance,'identify_id',i+1)
    ET.SubElement(settings,'assemble')
    # Leave a dedicated vertical strip for the AMS prime tower on a P1S.
    def shift(m):
        return (' 1 '+str(round(float(m[1])+offset[0],5))+' '+str(round(float(m[2])+offset[1],5))+' 0"').encode()
    parts['3D/3dmodel.model']=re.sub(rb' 1 ([0-9.]+) ([0-9.]+) 0"',shift,xml)
    parts['Metadata/model_settings.config']=ET.tostring(settings,encoding='UTF-8',xml_declaration=True)
    parts['Metadata/project_settings.config']=json.dumps(config,ensure_ascii=False).encode('utf8')
    return archive(parts)


def verify_export(f,placed,materials):
    by_id={r['id']:r for r,_,_ in placed}
    with ZipFile(f)as z:
        assert z.testzip()is None
        assert not any('.gcode'in key for key in z.namelist())
        assert b'BambuStudio-'+VERSION.encode()in z.read('3D/3dmodel.model')
        settings=json.loads(z.read('Metadata/project_settings.config'))
        assert [s.upper()for s in settings['filament_colour']]==[PALETTE[k][1]for k in materials]
        cfg=ET.fromstring(z.read('Metadata/model_settings.config'))
        def get(el,k):return el.find(f'metadata[@key="{k}"]').get('value')
        assert len(cfg.findall('object'))==len(placed)
        for obj in cfg.findall('object'):
            code=get(obj,'name')
            row=by_id[code]
            assert len(obj.findall('part'))==len(row['colors'])
            for part,shade in zip(obj.findall('part'),row['colors']):
                assert get(part,'name')==code+'_'+shade
                slot=get(part,'extruder') if part.find('metadata[@key="extruder"]') is not None else get(obj,'extruder')
                assert materials[int(slot)-1]==shade
                mesh=part.find('mesh_stat')
                assert all(int(n)==0 for k,n in mesh.attrib.items()if k!='face_count'),(code,mesh.attrib)
        return settings


def process(number,placed,materials,nozzle,*,scale=2000,side=180,offset=(65,38)):
    name=f'{number:02}_{NAMES[number]}'
    tmp=CLI/nozzle/name
    tmp.mkdir(parents=True,exist_ok=True)
    cfg=calibrated_config(nozzle,materials,number)
    generic=plate(name,placed,scale=scale,side=side)
    (tmp/'source.3mf').write_bytes(project(generic,cfg,name,offset))
    # Two independent passes. Publish only the re-openable, unsliced export.
    file=tmp/(name+'.3mf')
    invoke(tmp,['--export-3mf',file.name,'source.3mf'],'export')
    settings=verify_export(file,placed,materials)
    q=invoke(tmp,['--slice','0',file.name],'slice')
    page,=q['sliced_plates']
    actual={r['name']:r for r in page['objects']}
    assert len(page['objects'])==len(actual)==len(placed),(name,len(actual),len(placed))
    entries=[]
    for r,x,y in placed:
        obj=actual[r['id']]
        b=obj['bbox']
        assert np.allclose([b['width'],b['depth'],b['height']],r['dims'],rtol=0,atol=.0002),(r['id'],b,r['dims'])
        assert np.allclose([b['x'],b['y'],b['z']],[x+offset[0],y+offset[1],0],atol=.001),(r['id'],b)
        entries.append(dict(id=r['id'],name=r['name'],spareOf=r.get('spareOf'),x=x+offset[0],y=y+offset[1],
                            dims=r['dims'],colors=list(r['colors'])))
    ids=[v['id']for v in page['filaments'] if v['main_used_g']>0]
    assert sorted(ids)==list(range(1,len(materials)+1)),(name,materials,ids)
    assert abs(q['layer_height']-float(settings['layer_height']))<.001
    gc=tmp/'plate_1.gcode'
    with gc.open(encoding='utf8')as h:
        header=''.join(next(h)for _ in range(12))
    layers=int(re.search(r'total layer number: (\d+)',header)[1])
    assert abs(layers*float(settings['layer_height'])-max(r['dims'][2]for r,_,_ in placed))<.3
    summary=dict(number=number,name=name,description=DESC[number],nozzle=nozzle,version=VERSION,
                 objects=len(entries),spares=sum(bool(q['spareOf'])for q in entries),
                 colors=materials,layers=layers,layer=round(q['layer_height'],3),
                 minutes=round(page['total_predication']/60,2),changes=page['filament_change_times'],
                 materialGrams=round(sum(v['total_used_g']for v in page['filaments']),3),
                 partGrams=round(sum(v['main_used_g']for v in page['filaments']),3),
                 warning=page.get('warning_message'),sha256=hashlib.sha256(file.read_bytes()).hexdigest(),
                 support=settings['enable_support']=='1',wallLoops=q['wall_loops'],entries=entries)
    (tmp/'review.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf8')
    print(name,nozzle,len(entries),'models',layers,'layers',summary['minutes'],'min',summary['materialGrams'],
          'g',summary['changes'],'swaps',summary['warning'],flush=True)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--diameter',default='0.2',choices=['0.2','0.4'])
    parser.add_argument('--only',type=int,nargs='+')
    args=parser.parse_args()
    failures=[]
    for k,placed,materials in sheets():
        if args.only and k not in args.only:continue
        try:process(k,placed,materials,args.diameter)
        except Exception as e:
            import traceback
            traceback.print_exc()
            failures.append(k)
    if failures:raise RuntimeError(f'Please review plates {failures}')


if __name__=='__main__':main()
