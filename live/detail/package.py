"""Assemble and CRC-test the self-contained static UE5 preparation package."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT/'output/UE5'
EXTRA = ROOT/'assets/closeup'
BUILD = ROOT/'tmp/live/detail'
CHECK = ROOT/'tmp/scratch/detail-roundtrip/report.json'


def digest(path):
    h=sha256()
    with path.open('rb') as src:
        for chunk in iter(lambda:src.read(1024*1024),b''):
            h.update(chunk)
    return h.hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def put(name,content):
    path=OUT/name
    if isinstance(content,str):
        content=content.encode('utf8')
    if path.exists() and path.read_bytes()!=content:
        raise FileExistsError(f'Preserving {path}. Stage the published documents separately before replacing.')
    if not path.exists():
        with path.open('xb') as f:f.write(content)


def confirm(ok,detail):
    if not ok:raise ValueError(detail)


def preflight():
    report=read(CHECK)['summary']
    base=read(OUT/'Base/manifest.json')
    source=read(OUT/'Base/source_check.json')
    confirm(base['layout']=='legacy-closeup-348' and base['revision']=='riverfront' and source['ok'] and read(OUT/'Base/validation.json')['ok'],'Base sources')
    confirm(base['sourceSHA256']==source['sourceSHA256']==digest(ROOT/'output/models/Silverville-Closeup.blend'),'Base version')
    confirm(digest(OUT/'Detail/Silverville_Detail.glb')==report['sha256'] and report['passed'],'Stale round-trip result')
    for k in ('glb','manifest'):report.pop(k,None)
    for row in base['modules']:
        for name,key in [('file','sha256'),('buffer','bufferSHA256')]:
            confirm(digest(OUT/'Base'/row[name])==row[key],row[name])
    for row in base['textures']:
        confirm(digest(OUT/'Base'/row['file'])==row['sha256'],row['file'])
    compiled=read(BUILD/'manifest.json')
    totals=[]
    for i,path in enumerate(['Detail','LOD/LOD1','LOD/LOD2']):
        plan=read(OUT/path/'placements.json')
        confirm(plan['maxLevel']==2-i and len(plan['assets'])==85,path)
        identifiers={Path(a['file']).name for a in plan['assets']}
        confirm(len(identifiers)==len(plan['assets']),path+' duplicate tiles')
        if not i:
            high_tiles=identifiers
        confirm(identifiers==high_tiles,path+' tile index')
        confirm(plan['manifestSha256']==digest(BUILD/'manifest.json') and
                plan['routesSha256']==compiled['baseRoutesSHA256'],path+' manifest')
        confirm(plan['triangles']==sum(compiled['stats']['tierTriangles'][:3-i]),path+' count')
        for a in plan['assets']:
            confirm(digest(OUT/path/a['file'])==a['sha256'],a['file'])
        totals.append(plan['triangles'])
    confirm(report['triangles']==totals[0],'Mismatched high-detail mesh count')
    proxy=read(OUT/'Proxies/cores.json')
    confirm(len(proxy['boxes'])==306 and not proxy['collisionConfigured'] and
            digest(OUT/'Proxies/cores.glb')==proxy['preview']['sha256'],'Proxy mesh')
    confirm(len(read(EXTRA/'detail-views.json'))==24,'Camera count')
    audit={'format':'Silverville static city and geometry add-ons','testedInUnrealEditor':False,
        'base':base['totals'],'detail':compiled['stats'],'lodTriangles':totals,
        'detailRoundTrip':report,'housingProxies':len(proxy['boxes']),'collisionConfigured':False,
        'cameraCount':24,'cameraSha256':digest(EXTRA/'detail-views.json'),
        'sample':{'file':'Try_M02_Ultra.glb','sha256':digest(OUT/'Try_M02_Ultra.glb')},
        'limitations':['The glTF scene is static. Materials and animations require engine setup.',
                       'LOD sets are independent alternatives. Match materials by name.',
                       'The stricter 0.1 degree imported split-normal check is separate from the 1 degree acceptance limit.']}
    put('validation.json',json.dumps(audit,ensure_ascii=False,allow_nan=False,indent=2)+'\n')


def documents():
    put('README.md',(HERE/'OFFLINE.md').read_text(encoding='utf8'))
    for name in ('unreal_import.py','unreal_cameras.py','ASSETS.md'):
        put(name,(HERE/name).read_bytes())
    put('detail-views.json',(EXTRA/'detail-views.json').read_bytes())
    for name in ('UE5.md','CAMERAS.md'):
        text=(HERE/name).read_text(encoding='utf8')
        text=text.replace('在仓库根目录用 PowerShell 运行','在解压后的 Silverville-UE5 目录用 PowerShell 运行')
        text=text.replace('output/UE5/Detail/','Detail/').replace('live/detail/unreal_','unreal_')
        text=text.replace('assets/closeup/detail-views.json','detail-views.json')
        text=text.replace(r'D:\projects\silverville\live\detail',r'D:\Silverville-UE5')
        text=text.replace(r'D:\Silverville\Detail',r'D:\Silverville-UE5\Detail')
        text=text.replace('../../output/UE5/Base/README.md','Base/README.md')
        text=text.replace('依据见 [Base 坐标转换](../ue5/gltf.py) 和 [分层组装](../ue5/assemble.py)。','')
        put(name,text)
    for script in ('unreal_import.py','unreal_cameras.py'):
        subprocess.run([sys.executable,'-B',str(OUT/script),'--dry-run','--limit','1'],cwd=OUT,check=True)


def files():
    permitted={'.gltf','.bin','.glb','.json','.csv','.jpg','.md','.py','.png','.txt'}
    for path in sorted(OUT.rglob('*')):
        if path.is_dir():continue
        rel=path.relative_to(OUT).as_posix()
        confirm(path.suffix.lower() in permitted and path.resolve().is_relative_to(OUT) and
                not path.is_symlink() and not any(k.startswith('.') for k in path.relative_to(OUT).parts),rel)
        if path.suffix.lower() in ('.json','.gltf','.csv','.md','.py','.txt'):
            value=path.read_text(encoding='utf8')
            confirm(not re.search(r'[a-zA-Z]:[\\/]+(?:Users|projects)[\\/]',value,re.I),rel+' has machine paths')
            if path.suffix=='.md':
                for link in re.findall(r'\]\(([^)#]+)(?:#[^)]*)?\)',value):
                    if '://' in link or link=='SHA256SUMS.txt':continue
                    resolved=(path.parent/link).resolve()
                    scoped=resolved.is_relative_to(OUT) or (rel.startswith('Base/') and link.startswith('../../../')
                                                           and resolved.is_relative_to(ROOT))
                    confirm(scoped and resolved.is_file(),rel+' has missing link '+link)
        yield rel,path


def pack(output):
    preflight()
    documents()
    items=dict(files())
    items.pop('SHA256SUMS.txt',None)
    put('SHA256SUMS.txt',''.join(f'{digest(p)}  {k}\n' for k,p in sorted(items.items())))
    items['SHA256SUMS.txt']=OUT/'SHA256SUMS.txt'
    if output is None:
        print('Checked',len(items),'files, ready to archive')
        return
    output=output.resolve()
    confirm(output.parent==OUT.parent or output.is_relative_to(ROOT/'tmp/scratch'),'Archive outside project outputs')
    confirm(output.suffix.lower()=='.zip','Expected ZIP output')
    # Base links to the source repository still work in the workspace. In the
    # archive keep the reference names, with no links outside the package.
    changed={}
    for key in ('Base/README.md','Base/SOURCES.md'):
        text=items[key].read_text(encoding='utf8')
        portable=re.sub(r'\[([^\]]+)\]\(\.\./\.\./\.\./([^)]+)\)',r'\1（源仓库 `\2`）',text)
        changed[key]=(portable+'\n\n[离线包说明](../README.md) · [素材与许可](../ASSETS.md)\n').encode()
    hashes=[]
    for key,p in sorted(items.items()):
        if key=='SHA256SUMS.txt':continue
        h=sha256(changed[key]).hexdigest() if key in changed else digest(p)
        hashes.append(f'{h}  {key}\n')
    changed['SHA256SUMS.txt']=''.join(hashes).encode('utf8')
    with ZipFile(output,'x',compression=ZIP_DEFLATED,compresslevel=5) as z:
        for rel,p in sorted(items.items()):
            if rel in changed:
                z.writestr('Silverville-UE5/'+rel,changed[rel])
            else:
                z.write(p,'Silverville-UE5/'+rel,compress_type=ZIP_STORED if p.suffix in ('.jpg','.png') else ZIP_DEFLATED)
    with ZipFile(output) as z:
        confirm(z.testzip() is None and len(z.namelist())==len(items),'Archive CRC failed')
        for line in z.read('Silverville-UE5/SHA256SUMS.txt').decode().splitlines():
            checksum,name=line.split('  ',1)
            confirm(sha256(z.read('Silverville-UE5/'+name)).hexdigest()==checksum,'Archive checksum '+name)
    print(output.name,len(items),'files,',output.stat().st_size,'bytes',digest(output))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--zip',type=Path,help='New archive under output/ or tmp/scratch/. Without this option assemble the directory only.')
    pack(parser.parse_args().zip)
