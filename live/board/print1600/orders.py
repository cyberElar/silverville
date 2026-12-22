"""Verify both editions of the 1:1600 shop order, with real P1S slicer results."""
from longboard import *
from fabricate import read,write,path,CLI,FINE,NAMES,EXTRAS,bambu,shop_name
from fit import master,ROWS,BY_ID
from manufacture import archive,csvbytes
import ship
from postflight import verify_job
from zipfile import ZipFile
import hashlib,io,csv

ALT=OUT/'Alternatives'


def getjobs(small=FINE):
    plates=[]
    for n,name in NAMES.items():
        nozzle='0.2'if n in small else '0.4'
        src=path(nozzle,n)
        q=read(src/'review.json')
        verified=read(src/'paths.json')
        assert not verified['failed'] and q['objects']==verified['objects']
        for o in q['entries']:
            trace=verified['paths'][o['id']]
            assert set(trace)==set(o['colors']) and min(v[0]for v in trace.values())==1
            source=BY_ID[o['spareOf']or o['id']]
            assert o['dims']==source['dims'] and o['colors']==source['shades']
        assert q['nozzle']==nozzle and q['layer']==.10 and q['wallLoops']==3 and not q['warning']
        assert q['support']==(n==8)
        q['filename']=shop_name(n,nozzle)
        plates.append(q)
    allparts=[b for q in plates for b in q['entries']]
    assert len(allparts)==365
    assert Counter(b['id']for b in allparts if not b['spareOf'])==Counter(BY_ID.keys())
    assert Counter(b['spareOf']for b in allparts if b['spareOf'])==EXTRAS
    return plates


def message(jobs):
    data=ship.stats(jobs)
    fine='、'.join(f'{b:02}'for b in data['byNozzle']['0.2'])
    thick='、'.join(f'{b:02}'for b in data['byNozzle']['0.4'])
    title='推荐方案 · 按盘分配 0.2 / 0.4 mm 喷嘴'if fine else'备选方案 · 全套 0.4 mm 喷嘴'
    nozzle=(f'  0.2 mm 喷嘴    {fine} 盘\n'if fine else'')+f'  0.4 mm 喷嘴    {thick} 盘'
    return f"""SILVERVILLE    /    长边 1∶1600 R3    /    模型店生产说明
{title}

本版以 08_Ramps_R3_1600_N04.3mf 取代旧引道。若已收到上一套 1∶1600 工程，只换 08，另外十盘不变。
请先复切报价，待确认后开机。本包 11 个 3MF 工程每个各打一盘。
总数 365 件，含 337 件正式件和 28 件已排好的 Spare_ 备件。不要重复加印，不用粘接。
请单独核算普通 PLA、AMS 换色、料塔、支撑清理、工时、分袋、包装、运费和交期。

尺寸与配置
  已制成毫米原大，100% 打印，不要再次放大 125%，不要与 1∶2000 文件混用。
  拓竹 P1S 256 × 256 mm 参考盘。请按实际机型、喷嘴、板材、耗材复切。
{nozzle}
  常规层高 0.10 mm，0.2 喷嘴首层 0.10，0.4 喷嘴首层 0.20。3 圈墙，15% 螺旋体填充。
  Arachne 可变线宽，象脚补偿 0.10 mm。03、04、05 盘外侧防翘边 1.5 mm，间隙 0.15 mm。
  08 盘使用仅接触热床的普通自动支撑，顶距 0.20 mm，请清通四个桥洞。其余盘默认无支撑。
  配色见 Plates.csv。深蓝板面、砖红屋顶和医院红十字按独立色槽保留。请勿拆散同一件的分色体。
  切换机型请重新检查擦料塔、实际可用热床范围以及深色冲浅色的冲刷量。

重点复核
  D001 的尺寸为 4.50 × 5.625 × 5.625 mm。U09 最窄站亭为 5.344 × 1.05 × 1.86 mm。
  城铁 5 段梁和 15 座墩分件。墩帽 8 × 7.25 mm，墩高 9 mm。公路桥上下层分开，层间墩高 3.75 mm。
  轨道与公路桥端的设计接缝约 1.25 mm，由买家平搭胶合。请不要自动合并零件或填平接缝。
  核对风机叶片、拱肋、04 盘高细件、08 盘引道及 09 盘长梁翘曲。请发下板前俯视照片，按盘号分袋。
  03 盘的两种墩请分两小袋，轨道分段保留件号。细小零件套袋，长件和双拱平放硬盒防折。

核查结果
  用 Bambu Studio {data['version']} 重新打开 11 盘，逐件检查了形状尺寸、颜色和分层正向挤出路径。
  预计耗材 {data['grams']:.1f} g，累计约 {ship.hrs(data['minutes'])}。软件估计含已计算的换色与辅助材料。
  机器差异会影响耗时和用量。未实机试印，未附可直接开机的 G-code。请在生产前复核。
"""


def pack(jobs,dest):
    # Items.csv is in plate order, not the geographic order in Parts.csv.
    files={'00-Print.txt':message(jobs).replace('\n','\r\n').encode('utf-8-sig'),
           'Plates.csv':ship.summary_table(jobs),'Items.csv':ship.item_table(jobs)}
    for job in jobs:
        data=(path(job['nozzle'],job['number'])/(job['name']+'.3mf')).read_bytes()
        assert hashlib.sha256(data).hexdigest()==job['sha256']
        with ZipFile(io.BytesIO(data))as z:
            for name in ['Metadata/project_settings.config','Metadata/model_settings.config','3D/3dmodel.model']:
                raw=z.read(name).lower()
                assert not any(marker in raw for marker in (b':/projects/',b'\\projects\\',b'users\\',b'/users/',b'@gmail.'))
        files['3MF/'+job['filename']]=data
    data=archive(files)
    total=0;maxerr=0.;tris=0;colors=0
    with ZipFile(io.BytesIO(data))as z:
        labels=list(csv.reader(io.StringIO(z.read('Items.csv').decode('utf-8-sig'))))[1:]
        for f in sorted(s for s in z.namelist()if s.endswith('.3mf')):
            items={t[2]:t for t in labels if t[1]==Path(f).name}
            count,err,tri,col=verify_job(z.read(f),items,masters=master,catalog=BY_ID)
            total+=count;maxerr=max(maxerr,err);tris+=tri;colors+=col
        assert len(z.namelist())==14 and total==len(labels)==365
    dest.write_bytes(data)
    assert dest.read_bytes()==data
    check=ship.stats(jobs)
    check.update(maxGeometryErrorMm=round(maxerr,8),triangles=tris,materialBodies=colors,
                 sha256=hashlib.sha256(data).hexdigest())
    print(dest.name,check)
    return check,files


def main():
    ALT.mkdir(exist_ok=True)
    good,docs=pack(getjobs(),OUT/'Silverville-Bambu-1600.zip')
    alt,_=pack(getjobs(set()),ALT/'Silverville-Bambu-1600-Only04.zip')
    for f in ('Items.csv','Plates.csv'):(OUT/('Bambu-'+f)).write_bytes(docs[f])
    # The only replacement production job in R3. For an order already queued
    # there is no reason to re-run any other plate or include alternative jobs.
    name='3MF/'+shop_name(8,'0.4')
    tip="""只替换 1∶1600 旧版的 08 引道盘，若已使用 R3 整包请勿重复打印。
请先核对旧工程名称。与 1∶1200、1∶2000 套件不能混用。
仅打印本包一盘四件，T2W、T2E、T5W、T5E，尺寸按 100%，保留深灰和黄色两色。
P1S 参考配置用普通 PLA、0.4 mm 喷嘴、0.10 mm 常规层高、3 圈墙、15% 螺旋体填充。
仅从热床生成支撑，顶距 0.20 mm。请复核桥底支撑和桥头贴地面，清干净四件内部通道。
T2E 桥顶下有永久加劲肋，请保留。请勿封闭桥洞、填充底部或将四条引道粘合。
请先复切并确认含支撑清理、包装和运费的报价。待买家确认后开机。
"""
    subset={name:docs[name],'00-Replace-08.txt':tip.replace('\n','\r\n').encode('utf-8-sig')}
    for f in ('Items.csv','Plates.csv'):
        data=list(csv.reader(io.StringIO(docs[f].decode('utf-8-sig'))))
        subset[f]=csvbytes([data[0]]+[r for r in data[1:]if r[0]=='08'])
    dst=OUT/'Silverville-R3-Only-08.zip'
    dst.write_bytes(archive(subset))
    with ZipFile(dst)as test:
        assert test.testzip()is None and test.read(name)==docs[name] and len(test.namelist())==4
    write(TMP/'orders.json',dict(recommended=good,only04=alt,plate08=hashlib.sha256(dst.read_bytes()).hexdigest()))
    msg="""你好，想询价一套 1∶1600 R3 学校城市沙盘，11 个拓竹 3MF 工程各一盘，共 365 件，已含 28 个备用件。
第 08 盘请认准文件名里的 R3。如果之前收过旧工程，其他十盘沿用，只替换 08 盘，请勿重复计费。
普通 PLA、AMS 多色，常规层高 0.1 mm，小件希望 0.2 mm 喷嘴，大件用 0.4 mm。文件已经按毫米原大排好，100% 打印，别再放大。
独栋是 4.5 × 5.625 × 5.625 mm，最窄公交亭宽约 1.05 mm。桥面、桥墩和引道请分开打，保留约 1.25 mm 的设计接缝。
只有一次制作机会，麻烦先看下站亭 U09、屋顶、风机、拱肋、长轨道和引道支撑的切片预览。请清通桥洞但保留 T2E 桥底加劲肋。
能否按盘编号分袋、下板前拍张俯视照片？请报含换色废料、料塔、清支撑、包装及运费的总价，以及多台机器一起做最快什么时候发货。
请先报价，等确认再开机，谢谢。"""
    (OUT/'询价消息.txt').write_text(msg,encoding='utf-8-sig')


if __name__=='__main__':main()
