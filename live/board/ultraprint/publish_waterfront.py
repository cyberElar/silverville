"""Publish the checked C3 + waterfront scene without replacing hand-edited art."""
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
from layout import ROOT,STAGE,OUT


def digest(f):
    with f.open('rb')as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def publish():
    case=STAGE/'officeblend'
    checks=json.loads((case/'audit.json').read_text(encoding='utf8'))
    dest=OUT/'Silverville-Ultra-Civic.blend'
    source=case/'Silverville-Ultra-River.blend'
    prior=STAGE/'blendcity'/dest.name
    assert checks['reopened'] and checks['homes']==600 and checks['timelineCameras']==48
    assert not checks['legacyTreesInside'] and not checks['cameraEnvelopeHits']
    assert checks['planSHA256']==digest(Path(__file__).with_name('waterfront.json'))
    assert checks['groundSHA256']==hashlib.sha256(
        gzip.decompress((ROOT/'assets/closeup/waterfront-site.json.gz').read_bytes())).hexdigest()
    assert digest(source)==checks['sha256']
    if dest.exists():
        existing=digest(dest)
        if existing==checks['sha256']:return
        if existing!=checks['sourceSHA256']:
            raise FileExistsError('Save the existing modified file before publishing '+str(dest))
        if not prior.exists():
            shutil.copy2(dest,prior)
    assert digest(prior)==checks['sourceSHA256']
    with tempfile.NamedTemporaryFile(dir=OUT,prefix='.river-',suffix='.part',delete=False)as tmp:
        tmp_path=Path(tmp.name)
        with source.open('rb')as stream:shutil.copyfileobj(stream,tmp,1024*1024)
    assert digest(tmp_path)==checks['sha256']
    tmp_path.replace(dest)
    assert digest(dest)==checks['sha256']
    print('Published',dest,checks['sha256'])


if __name__=='__main__':publish()
