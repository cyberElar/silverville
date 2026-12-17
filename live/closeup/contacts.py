"""Create a compact, ordered contact sheet for the offline viewer."""
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
ALBUM = ROOT/'assets/closeup'


def create(album=ALBUM):
    shots=json.loads((album/'cameras.json').read_text(encoding='utf-8'))
    assert len(shots)==24
    images=[album/'plates'/(s['id']+'.jpg') for s in shots]
    assert all(p.is_file() for p in images)
    work=ROOT/'tmp/live/closeup'
    work.mkdir(exist_ok=True,parents=True)
    catalog=work/'frames.txt'
    catalog.write_text(''.join("file '"+p.as_posix().replace("'","'\\''")+"'\n" for p in images), encoding='utf-8')
    subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-f','concat','-safe','0',
                    '-i',str(catalog),'-vf','scale=384:216:flags=lanczos,tile=6x4',
                    '-frames:v','1','-q:v','2',str(album/'contact.jpg')],check=True)


if __name__=='__main__':
    create()
