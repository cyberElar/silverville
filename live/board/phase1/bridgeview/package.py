"""Build the standalone teacher-friendly viewer and printable ZIP in a fresh directory."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import argparse
import base64
import json
from hashlib import sha256
import subprocess
import re
import struct

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
ARCH_FILES = {'06_T2_Arches.3mf', 'Silverville-T2-Arches.pdf'}
STLS = {
    'Flat_STL/Lower.stl', 'Flat_STL/Upper.stl',
    'Whole_STL/Deck_T2.stl', 'Whole_STL/Deck_T5.stl',
    'Ramp_STL/Ramp125.stl', 'Ramp_STL/RampHead.stl', 'Ramp_STL/RampFoot.stl',
    'Arch_STL/T2_North_High.stl', 'Arch_STL/T2_South_Low.stl',
    *(f'Color_STL/{level}/{item}.stl' for level in ('Lower','Upper')
      for item in ('01_gray','02_white','03_yellow')),
}


def verify_arch_stls(arches, files):
    """Invert archkit's bed-to-deck rotation and compare every STL triangle."""
    assert len(arches)==2 and {part['name'] for part in arches}=={'North','South'}
    for part in arches:
        north = part['name']=='North'
        raw = files['Arch_STL/T2_North_High.stl' if north else 'Arch_STL/T2_South_Low.stl']
        count, = struct.unpack_from('<I',raw,80)
        assert len(raw)==84+count*50 and count==len(part['faces']) and count>0
        # Installed feet begin 0.7 mm from the end. Thickness runs south.
        bed = [(x-.7,z-6.6,(14.85 if north else 1.35)-y) for x,y,z in part['vertices']]
        for j,face in enumerate(part['faces']):
            actual = struct.unpack_from('<9f',raw,96+j*50)
            expected = [v for i in face for v in bed[i]]
            assert all(abs(a-b)<1e-5 for a,b in zip(actual,expected,strict=True)),(part['name'],j)


def package(parts,viewer,target):
    if not parts.is_dir():raise FileNotFoundError(parts)
    if target.exists() or viewer.exists():raise FileExistsError('Choose fresh outputs')
    # Fail before creating the HTML if a tray, paper template or STL is missing.
    expected=set(re.findall(r'data-file="([^"]+)"',(HERE/'index.html').read_text(encoding='utf8')))
    assert len(expected)==10 and ARCH_FILES <= expected
    files={p.relative_to(parts).as_posix():p.read_bytes() for p in sorted(parts.rglob('*'))
           if p.is_file() and p.suffix.lower() in ('.stl','.3mf','.pdf')}
    mismatch=set(files) ^ (expected | STLS)
    if mismatch:raise ValueError(f'Missing or unexpected bridge files: {sorted(mismatch)}')
    arches=json.loads((parts/'preview.json').read_text(encoding='utf8'))['arches']
    verify_arch_stls(arches,files)
    subprocess.run(['node',str(HERE/'build.mjs'),'--parts',str(parts),'--out',str(viewer)],cwd=ROOT,check=True)
    page=viewer.read_bytes()
    embedded=json.loads(re.search(rb'<script type="application/json" id="payload">([^<]+)',page)[1])
    assert len(embedded['meshes'])==7 and len(embedded['mono'])==2
    for key,item in embedded['mono'].items():
        raw=(parts/'Flat_STL'/(key+'.stl')).read_bytes()
        triangles=struct.unpack_from('<I',raw,80)[0]
        assert len(item['faces'])==triangles
        for j,f in enumerate(item['faces']):
            xyz=[q for i in f for q in item['vertices'][i]]
            assert struct.pack('<9f',*xyz)==raw[96+j*50:132+j*50]
    assert set(embedded['assets'])==expected
    assert embedded['arches']==arches
    for name,b64 in embedded['assets'].items():
        assert base64.b64decode(b64,validate=True)==files[name]
    files['Silverville-Bridges.html']=page
    files['00-先读我.txt']=('\ufeff'+(HERE/'PRINT.md').read_text(encoding='utf8')).encode()
    assert len(files)==27
    with ZipFile(target,'x',compression=ZIP_DEFLATED,compresslevel=9) as z:
        for path,content in files.items():z.writestr(path,content)
    with ZipFile(target) as z:
        assert z.testzip() is None
        assert len(z.namelist())==len(files) and all(z.read(n)==b for n,b in files.items())
    print(target,len(files),'entries',target.stat().st_size,'bytes',sha256(target.read_bytes()).hexdigest())


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--parts',type=Path,default=ROOT/'output/bridges')
    cli.add_argument('--html',type=Path,default=ROOT/'output/Silverville-Bridges.html')
    cli.add_argument('--out',type=Path,default=ROOT/'output/Silverville-Bridges-3D.zip')
    args=cli.parse_args()
    package(args.parts.resolve(),args.html.resolve(),args.out.resolve())
