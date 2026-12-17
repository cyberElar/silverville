"""Build all phase 1 handouts. The workbook is a separate, optional authoring step."""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED
import re
import subprocess
from pypdf import PdfReader, PdfWriter
import numpy as np
import pypdfium2 as pdfium
from plan import *
import rampsheet
import maps, supplies, patterns, guide, solids, plates, network, analysisbook, riverprint, parkguide, demobook

def validate_paper():
    # Render at four pixels per mm and reconstruct both sets of tiles. Page
    # rasterization can differ by one pixel at clipped paths and fine glyphs.
    from PIL.ImageFilter import MaxFilter, MinFilter
    canvas=np.zeros((H*4,W*4,3),np.uint8)
    for name,w,h,n in [('Master',760,570,1),('A2',420,594,2),('Tiles',210,297,12),
                         ('Patterns',210,297,8),('Key',210,297,2),('Water',210,297,5),('Ramps',210,297,1),('NoiseScreen',210,297,1),('Workshop',210,297,8),('Capacity',210,297,7),('Park',210,297,3),('Demo',210,297,3)]:
        doc=pdfium.PdfDocument(maps.PDF/f'Silverville-{name}.pdf')
        assert len(doc)==n
        reader=PdfReader(maps.PDF/f'Silverville-{name}.pdf')
        if name=='Master':
            labels=reader.pages[0].extract_text()
            assert labels.count('临河公寓')==6
            for entry in [*BLOCKS,*STRIPS,*BRIDGES,*ECO['gardens'],*ECO['fittings']]:
                assert entry['id'] in labels,entry['id']
            assert all(s['id'] in labels for s in DATA['noiseScreens'])
        if name=='NoiseScreen':
            text=reader.pages[0].extract_text()
            for s in DATA['noiseScreens']:
                assert s['id'] in text and f"{s['length']} × {s['h']+s['foot']}" in text
                assert all(home in text for home in s['homes'])
        if name=='Workshop':
            assert 'NoiseScreen' in reader.pages[2].extract_text()
            assert all(s['id'] in reader.pages[5].extract_text() for s in DATA['noiseScreens'])
        if name=='Ramps':
            text=reader.pages[0].extract_text()
            for arm in APPROACHES:
                assert arm['id'] in text and str(round(arm['sheetLength'],1)) in text
            assert b'(50 mm)' in reader.pages[0].get_contents().get_data()
        if name=='Park':
            assert all(b['id'] in reader.pages[0].extract_text() for b in ECO['fittings'])
            assert b'(50 mm)' in reader.pages[0].get_contents().get_data()
        if name=='Key':
            text=reader.pages[1].extract_text()
            assert text.count('临河公寓')==6
            assert all(code in text for code in ('K1','K2','A06','E1B','E2D','E3','E4','T4I','P6'))
        if name=='Capacity':
            assert len(reader.pages[6].get('/Annots',[]))>=8
        if name in ('A2','Tiles','Patterns','Water','Key','NoiseScreen'):
            for page in list(reader.pages)[1 if name=='Key' else 0:]:
                content=page.get_contents().get_data()
                assert b'(50 mm)' in content
                bands=re.findall(rb'n ([-.0-9]+) ([-.0-9]+) m ([-.0-9]+) [-.0-9]+ l ',content)
                assert len(bands)>=5,name
                five=[(float(a),float(b),float(c))for a,b,c in bands[-5:]]
                assert all(abs(c-a-10)<.001 and b==five[0][1] for a,b,c in five),(name,five)
                assert abs(five[-1][2]-five[0][0]-50)<.001
        for page_num in range(n):
            page=doc[page_num]
            assert np.allclose(np.array(page.get_size())*25.4/72,[w,h],atol=.01)
            if name in ['Master','A2','Tiles']:
                bm=page.render(scale=4*25.4/72)
                img=bm.to_pil().convert('RGB')
                if name=='Master':
                    ref=img.crop((0,0,W*4,H*4))
                    low=np.array(ref.filter(MinFilter(5))).astype('int16')
                    high=np.array(ref.filter(MaxFilter(5))).astype('int16')
                else:
                    if name=='A2':dx,dy,x,y,u,v=20,12,380*page_num,0,380,570
                    else:dx,dy,x,y,u,v=10,53.5,page_num//6*380+page_num%2*190,page_num%6//2*190,190,190
                    canvas[4*y:4*(y+v),4*x:4*(x+u)]=np.array(img.crop(tuple(round(a*4) for a in (dx,dy,dx+u,dy+v))))
                bm.close()
            page.close()
        doc.close()
        if name in ('A2','Tiles'):
            mismatches=((canvas<low-25)|(canvas>high+25)).any(axis=2)
            ratio=mismatches.mean()
            print(name,'reassembled, mismatched fraction',round(ratio,6))
            assert ratio<.003
        print(name,n,'pages',w,h)
    for label,n in [('Addresses',343),('Parts',267),('Cutlist',38),('Bridges',5)]:
        with (OUT/f'Silverville-{label}.csv').open(encoding='utf-8-sig') as f:
            rows=list(csv.reader(f))
            assert len(rows)==n+1 and len(set(r[0] for r in rows))==n+1
            if label=='Bridges':
                by_id={r[0]:dict(zip(rows[0],r)) for r in rows[1:]}
                for key in ('T2','T5'):
                    b=by_id[key]
                    assert (b['层数'],b['每层机动车道'],b['全桥机动车道'])==('2','4','8')
                    assert (b['手工桥面片数'],b['手工垫块数'],b['引道纸片数'],b['引道底垫数'])==('2','4','2','2')
                assert sum(int(b['手工桥面片数']) for b in by_id.values())==7

def bridge_quickprint():
    """Two single-sided A4 sheets, identical to the full kit's two cut pages."""
    out=maps.PDF/'Silverville-Bridges.pdf'
    book=PdfWriter()
    for stem,index in [('Water',4),('Ramps',0)]:
        page=PdfReader(maps.PDF/('Silverville-'+stem+'.pdf')).pages[index]
        book.add_page(page)
    book.write(out)
    pages=PdfReader(out).pages
    assert len(pages)==2
    for page in pages:
        assert b'(50 mm)' in page.get_contents().get_data()
        assert abs(float(page.mediabox.width)*25.4/72-210)<.01
        assert abs(float(page.mediabox.height)*25.4/72-297)<.01
    assert 'T2W' in pages[1].extract_text() and 'T5E' in pages[1].extract_text()

def pack(path,files):
    stage=TEMP/path.name
    with ZipFile(stage,'w',ZIP_DEFLATED,compresslevel=8) as z:
        for name,source in sorted(files.items()):
            z.writestr(name,source.read_bytes() if isinstance(source,Path) else source)
    with ZipFile(stage) as z:assert not z.testzip()
    stage.replace(path)

def school():
    with TemporaryDirectory(dir=TEMP) as tmp:
        folder=Path(tmp)
        info=riverprint.generate(folder,ECO['fittings'])
        assert (info['river_parts'],info['test_parts'],info['demo_parts'],info['plates'])==(12,3,5,3)
        parkguide.generate(info)
        files={p.relative_to(folder).as_posix():p for p in folder.rglob('*') if p.is_file()}
        files['Silverville-Park.pdf']=maps.PDF/'Silverville-Park.pdf'
        files['Silverville-Island.png']=OUT/'images/Silverville-Island.png'
        pack(OUT/'Silverville-School.zip',files)
        print('school plate',info)

def packages():
    supply=OUT/'Silverville-Supplies.xlsx'
    with ZipFile(supply) as z:
        contents=b''.join(z.read(x) for x in z.namelist() if x.endswith('.xml'))
        for marker in ('1∶1200','桥垫 8 块','5 组共 7 片','4 × 1.5 mm','引道底垫 4 块','T6 声屏障纸样','NoiseScreen'):
            assert marker.encode() in contents, 'regenerate purchase.mjs: '+marker
    with TemporaryDirectory(dir=TEMP) as folder:
        folder=Path(folder)
        volume=plates.generate(folder,1)
        assert len(list(folder.glob('STL/*.stl')))==43 and len(list(folder.glob('3MF/*.3mf')))==14
        savecsv(folder/'模板数量.csv',['模板名','总件数','件号'],((k+'.stl',len(v),' '.join(v))for k,v in sorted(solids.STYLES.items())))
        parts={p.relative_to(folder).as_posix():p for p in folder.rglob('*') if p.is_file()}
        parts['先读我.txt']=f"""Silverville 首期 1∶1200  |  可选 3D 打印
整套可用纸板制作。只在需要时从这里挑几件替换，避免重复下料。
STL 有 38 款主体和 5 个桥组文件，数量见模板数量.csv。
3MF 是同一套零件按 200 × 200 mm 排盘，13 盘正式件共 267 件主体和 5 组桥，T2、T5 各打印成一件。四条上层引道另用 Ramps 纸样，裁直条折一次。
00_Test_Only 是另外 7 件试印样本。正式盘减去采用的样件，勿重复打印。
正式件封闭实体体积合计约 {volume:.1f} cm³，仅作体积参考。耗材和工时请看切片机。
以毫米为单位、原大载入。D001 为 6 × 7.5 × 7.5 mm，A01 高 30 mm。底面朝下。
按打印机实用平台和裙边调整排版。风叶下端可能悬空，请在切片预览中检查支撑。
最长光伏 181.5 mm。小平台优先剪纸风机和光伏纸样。光伏面涂蓝，桥面贴图。
文件经过网格和 3MF 回读检查，未实机试印。
"""
        pack(OUT/'Silverville-Print.zip',parts)
        print('volume cm3',round(volume,2))
    kit={'00 从这里开始.txt':f"""Silverville   |   银溪平原首期   |   1∶1200
先看 Workshop 指南和 Supplies 采购表，整组共用一份。
01 定位图选 A2 两页或 Tiles 十二页。按实际大小 100% 单面打印，先核对 50 mm 校准线。
02 配件印 Patterns、Key 和一张 Ramps。立体河岸印 Water 第 1–3、5 页，平贴只印第 5 页。
   可选的北桥双拱见 Silverville-T2-Arches.pdf。按 100% 描在透明片上或剪卡纸，北高南低，四个拱脚对准桥墩，整桥只固定一岸。
   T6 住宅侧保留底图五段紫线即可。选做立体声屏障时，采购表 G36 选“是”，另印一张 Silverville-NoiseScreen.pdf。
   沿黑框剪五条，折起 3 mm，留 2 mm 朝住宅粘贴。避开站台、道口、铁路桥和中缝。纸条不计入主体或桥梁。
03 表格中 Parts 是 267 件主体，Addresses 是 343 个编号，Cutlist 按模板汇总，Bridges 另计 5 组桥。手工共 7 片桥面、8 个垫块，双层车桥各可整桥打印一件。另从 Ramps 裁四条同样的 125.2 × 15 mm 纸坡和四块底垫，每条距桥端 15 mm 折一次。
   {supplies.board_summary('左')}
   {supplies.board_summary('右')}
   六栋公寓均临河。A02、A03、A05、A06 各有小路直通滨河步道，A01、A04 从邻街接入。
   B2 位于银溪站以西，8 栋 O 号办公楼分布在城区东西外围。
04 总图用于核对，不要缩印后直接下料。有效图幅 760 × 570 mm，原点在左上角，X 向右，Y 向下。
05 可选打印件可单独解压。学校优先开 School 包。先试 00 小样，01 是河岸正式盘，99 是五件建筑示范。注意木桥与大盘重复。
06 承载力资料可离线查看，包含通勤、逐时用电、住宅、食水、邻城协作与真实案例。
需在课堂和邻组交流时，可单印 Capacity 第 6 页填入协商条件。
""",'Silverville-Supplies.xlsx':supply,'05 可选打印/Silverville-Print.zip':OUT/'Silverville-Print.zip'}
    for tag,where in [('Workshop',''),('A2','01 定位图二选一/'),('Tiles','01 定位图二选一/'),('Patterns','02 配件/'),('Key','02 配件/'),('Water','02 配件/'),('Ramps','02 配件/'),('NoiseScreen','02 配件/'),('Master','04 核对/')] :
        src=maps.PDF/f'Silverville-{tag}.pdf'
        kit[where+src.name]=src
    for stem in ['Parts.csv','Cutlist.csv','Addresses.csv','Bridges.csv','Plan.png','River.png','Plan.json','Overview.png']:
        src=OUT/('Silverville-'+stem)
        kit[('03 表格/' if stem.endswith('csv') else '04 核对/')+src.name]=src
    kit['05 可选打印/Silverville-School.zip']=OUT/'Silverville-School.zip'
    kit['02 配件/Silverville-T2-Arches.pdf']=maps.PDF/'Silverville-T2-Arches.pdf'
    kit['02 配件/Silverville-Park.pdf']=maps.PDF/'Silverville-Park.pdf'
    kit['Silverville-Demo.pdf']=maps.PDF/'Silverville-Demo.pdf'
    kit['04 核对/Silverville-Desk.jpg']=OUT/'images/Silverville-Desk.jpg'
    kit['06 承载力/Silverville-Capacity.html']=ROOT/'Silverville-Capacity.html'
    kit['06 承载力/Silverville-Capacity.pdf']=maps.PDF/'Silverville-Capacity.pdf'
    kit['04 核对/设计依据与参考入口.txt']='''实体要求按课堂项目书《Unit 6 Powerville Project 2026–27》第 2、4–5 页核对。
600 户的分类来自项目书。6 栋各 50 套、站区和岛、三台风机、光伏面积、分期和南风均为小组方案。
面积按有效图幅量算，每平方毫米代表 1.44 平方米。用地、发电量和负荷是三个不同的量。
以下为参考入口，制作答辩材料时请按实际采用的页面和版本写 APA 引用。
记录所用 AI 工具、试切结果、组员自己的选择与修订，勿宣称已做现场评估。

'''+'\n\n'.join(t+'\n'+url for t,url in LINKS)
    pack(OUT/'Silverville-Workshop.zip',kit)

if __name__=='__main__':
    prepare()
    maps.generate()
    supplies.export()
    solids.meshes()
    patterns.patterns()
    patterns.water()
    rampsheet.generate()
    patterns.key()
    guide.generate()
    (TEMP/'routes.json').write_text(dump(network.study()),encoding='utf8')
    subprocess.run(['node',str(HERE/'report.mjs')],cwd=ROOT,check=True)
    analysisbook.generate()
    school()
    demobook.generate()
    validate_paper()
    bridge_quickprint()
    import archkit
    archkit.paper(maps.PDF)
    packages()
