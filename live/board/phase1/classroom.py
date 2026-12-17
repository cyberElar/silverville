"""Make and verify the small, offline laptop handoff after building the HTML."""
from pathlib import Path
from zipfile import ZipFile
from base64 import b64decode
from hashlib import sha256
import re
import gzip
from plan import ROOT,OUT,TEMP
from build import pack

def handoff():
    board=ROOT/'Silverville-A2.html'
    html=board.read_text(encoding='utf8')
    def asset(name):
        return b64decode(re.search('<script id="'+name+'"[^>]*>([^<]+)</script>',html)[1])
    assert gzip.decompress(asset('capData'))==(ROOT/'Silverville-Capacity.html').read_bytes()
    assert asset('downloadSchoolData')==(OUT/'Silverville-School.zip').read_bytes()
    assert asset('downloadDemoData')==(OUT/'pdf/Silverville-Demo.pdf').read_bytes()
    assert asset('archive')==(OUT/'Silverville-Workshop.zip').read_bytes()
    assert '@@'+'GUIDE@@' not in html
    with ZipFile(OUT/'Silverville-Scratch.docx') as doc:
        assert not doc.testzip()
        assert b'1,650' in doc.read('word/document.xml')
    files={p.name:p for p in [board,OUT/'Silverville-Scratch.docx',OUT/'pdf/Silverville-Demo.pdf',
        OUT/'images/Silverville-Island.png',OUT/'images/Silverville-Desk.jpg']}
    files['START-HERE.txt']="""Silverville   /   Teacher check-in

Extract the folder first. Open Silverville-A2.html in Chrome or Edge.
Press L for English, then T to start the eight-stop tour.
N and P go forward and back. Esc returns from a study or exits the tour.
Try stop 4 for the trip to City Hall. In a short meeting go to stops 1, 4 and 7.
Silverville-Demo.pdf has the controls, eight prompts and a page to record feedback.
Silverville-Scratch.docx is an editable planning draft. The estimates are classroom scenarios.
If the browser cannot load, use the two pictures and the guide. Web references need internet.

请先解压。双击 Silverville-A2.html，按 L 切英文，按 T 进入讲解。
N 下一站，P 上一站，Esc 返回。时间紧选第 1、4、7 站。
核对稿第 1 页列出四个决定。演示指南第 3 页可记录老师反馈。
图纸、采购表和打印件可从网页右上角“打印底图”入口取出。
两人共同研究、搭建和讲解。三个职业只用于组织视角，还需问老师怎样签合约。
"""
    filename=OUT/'Silverville-Teacher.zip'
    pack(filename,files)
    with ZipFile(filename)as z:
        for n,p in files.items():
            if isinstance(p,Path):assert p.read_bytes()==z.read(n)
    print(filename,len(files),'files',sha256(filename.read_bytes()).hexdigest())

if __name__=='__main__':handoff()
