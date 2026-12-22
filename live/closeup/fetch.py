"""Download and verify the CC0 glTF resources listed in assets/closeup/models.json."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT/'tmp/live/closeup'
MODELS = json.loads((ROOT/'assets/closeup/models.json').read_text(encoding='utf-8'))


def verify(job, download=False):
    path, item = job
    if not path.resolve().is_relative_to(DEST.resolve()):
        raise ValueError(path)
    if path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest()==item['sha256']:
        return
    if not download:
        raise FileNotFoundError(f'Missing or invalid resource {path}. Run live/closeup/fetch.py.')
    url=urlsplit(item['url'])
    if url.scheme!='https' or url.hostname not in ('mint.gg','dl.polyhaven.org','dl.polyhaven.com'):
        raise ValueError(item['url'])
    path.parent.mkdir(exist_ok=True,parents=True)
    temp=path.with_suffix(path.suffix+'.part')
    subprocess.run(['curl.exe','--fail','--silent','--show-error','--location','--proto','=https',
                    '--retry','2','--connect-timeout','15','--max-time','150',
                    '-A','Silverville/1.0 school city project',item['url'],'-o',str(temp)],check=True)
    if hashlib.sha256(temp.read_bytes()).hexdigest()!=item['sha256']:
        raise ValueError(f'Unexpected download for {path.name}')
    temp.replace(path)


def check(download=False):
    jobs = [(DEST/model/name,file) for model,info in MODELS.items() for name,file in info['files'].items()]
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda job:verify(job,download),jobs))
    print('Verified',len(jobs),'files for',len(MODELS),'CC0 models')


if __name__=='__main__':
    check(True)
