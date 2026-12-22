"""Separate 3D and paper-vendor handoffs, without pre-sliced machine code."""
from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZipFile

from layout import STAGE,OUT
from bambu import CLI,NAMES,VERSION,SPARES,read
from manufacture import archive,csvbytes
from buildings import PALETTE

RECOMMENDED={1,2,6,7,9,10,11}
ALT=OUT/'Alternatives'
KEYS={1:'独栋',2:'联排',3:'灰色楼体、独立墩',4:'公寓、风机、双拱、医院',
      5:'学校、商业、步行桥',6:'银溪站',7:'公路桥面',8:'高架弯引道',9:'轨道、光伏、C3',
      10:'光伏站亭、市政厅',11:'河心岛与码头'}


def directory(job):
    return CLI/job['nozzle']/job['name']


def plates(fine=RECOMMENDED):
    rows=[]
    for n,title in NAMES.items():
        folder=CLI/('0.2' if n in fine else '0.4')/f'{n:02}_{title}'
        row=read(folder/'review.json')
        paths=read(folder/'paths.json')
        assert not paths['failed'] and paths['objects']==row['objects']
        assert all(set(paths['paths'][e['id']])==set(e['colors'])for e in row['entries'])
        assert row['layer']==.1 and row['wallLoops']==3 and not row['warning']
        row['filename']=f"{row['name']}_N{row['nozzle'].replace('.','')}.3mf"
        rows.append(row)
    all_parts=read(STAGE/'rows.json')
    ids={r['id']:r for r in all_parts}
    pieces=[r for p in rows for r in p['entries']]
    assert len(pieces)==384
    assert Counter(r['id']for r in pieces if not r.get('spareOf'))==Counter(ids.keys())
    assert Counter(r['spareOf']for r in pieces if r.get('spareOf'))==Counter(SPARES)
    for r in pieces:
        body=ids[r.get('spareOf')or r['id']]
        assert body['dims']==r['dims'] and body['shades']==r['colors'],r['id']
    return rows


def stats(rows):
    return dict(version=VERSION,projects=len(rows),objects=sum(q['objects']for q in rows),
                backup=sum(q['spares'] for q in rows),grams=round(sum(q['materialGrams']for q in rows),3),
                modelGrams=round(sum(q['partGrams']for q in rows),3),
                minutes=round(sum(q['minutes']for q in rows),1),changes=sum(q['changes']for q in rows),
                byNozzle={q:[x['number']for x in rows if x['nozzle']==q]for q in ('0.2','0.4')},
                checkedToolpaths=sum(q['objects'] for q in rows))


def hrs(v):
    h,j=divmod(round(v),60)
    return f'{h}小时{j:02}分' if h else f'{j}分'


def summary_table(rows):
    result=[['盘号','文件','喷嘴mm','层高mm','用途','正式件','备用件','盘内总数','槽位颜色（从1开始）','预计总克数','模型克数','估算分钟','换色次数','支撑','防翘边','校验SHA256']]
    for r in rows:
        n=r['number']
        result.append([f'{n:02}',r['filename'],r['nozzle'],'0.10',r['description'],r['objects']-r['spares'],
                   r['spares'],r['objects'],' / '.join(PALETTE[s][0]+' '+PALETTE[s][1]for s in r['colors']),
                   r['materialGrams'],r['partGrams'],r['minutes'],r['changes'],'仅热床'if r['support']else'关',
                   '外侧 1.5 mm' if n in (3,4,5)else'关',r['sha256']])
    return csvbytes(result)


def item_table(rows):
    result=[['盘号','Bambu项目','打印件号','用途','类型','与哪件相同','数量','颜色顺序','打印宽mm','打印深mm','打印高mm',
             '热床左下角Xmm','热床左下角Ymm','模型首层至末层 / 分色层数']]
    for r in rows:
        paths=read(directory(r)/'paths.json')['paths']
        for q in r['entries']:
            cycles=['{} {}–{} / {}'.format(PALETTE[k][0],*v)for k,v in paths[q['id']].items()]
            result.append([f"{r['number']:02}",r['filename'],q['id'],q['name'],'备件'if q['spareOf']else'正式',
                           q['spareOf']or'',1,' / '.join(PALETTE[k][0]for k in q['colors']),*q['dims'],
                           round(q['x'],4),round(q['y'],4),' | '.join(cycles)])
    return csvbytes(result)


def order(rows):
    s=stats(rows)
    nozzles='\n'.join(f"  {d} mm 喷嘴   " + '、'.join(f'{v:02}'for v in groups)+' 盘'
                     for d,groups in s['byNozzle'].items()if groups)
    return f"""SILVERVILLE   /   1:2000   /   3D 打印询价与生产要求
{'推荐方案 · 两种喷嘴分机并行' if s['byNozzle']['0.2'] else '备选方案 · 商家仅有 0.4 mm 喷嘴时选用'}   |   本包独立成套，请勿与其他版本重复生产

请先报价，确认后再开机。请报含耗材、AMS 冲刷与料塔、工时、支撑清理、分袋、包装和运费的总价及交期。
请用普通 PLA，AMS 按盘分色。每个 3MF 各生产一次，11 盘合计 384 件。
其中 356 件正式件、28 件 Spare_ 备件。备用件已放在盘内，不用加倍打印。无需组装或粘接。
每盘独立装袋并标盘号，拍照留存下板前的俯视图。03 盘桥墩分两袋，09 盘请保留轨道件序号。
小件请套袋，双拱和轨道平放防折。08 盘引道底部通道需清理，勿掰坏薄边。

项目与尺寸
  可编辑 Bambu Studio 工程，按原比例 100% 毫米打印，单位与比例不再换算。
  机器参照 P1S 256 × 256 mm。请按实际机器、喷嘴、成型板和耗材重新切片。
{nozzles}
  统一常规层高 0.10 mm，0.2 喷嘴首层 0.10，0.4 喷嘴首层 0.20。
  Arachne 可变线宽，3 圈墙，15% 螺旋体填充，首层象脚补偿 0.10 mm。
  03、04、05 盘外侧防翘边 1.5 mm，间隙 0.15 mm。08 盘普通自动支撑，限接触热床，顶距 0.20 mm。
  其余盘默认不开支撑。勿自动合并物件、拆散同一件的各颜色或将屋顶单独落到热床上。
  请按实际库存用接近的颜色。核对 01 盘暖白墙和陶瓦红屋顶、09 盘深蓝光伏、10 盘深蓝站棚。

最小件与配合
  D001 独栋 3.60 × 4.50 × 4.50 mm。U09 薄站亭 4.275 × 0.84 × 1.488 mm，核查座台和屋顶都有走线。
  城铁墩脚 3.6 × 4.6，墩帽 6.4 × 5.8，高 7.2 mm。车桥层间墩 4 × 1.8 × 3 mm。
  桥面、引道和墩均为分件平搭胶合。轨道接头、车站入口和公路桥端预留约 1 mm，不要自动补齐。
  08 盘请核对四段引道的支撑可拆。09 盘请防止长梁翘曲。请确认首层附着、深色冲浅色和小特征后再生产。
  如需改变尺寸、分件、材料或省略细节，请先联系确认。

本地核查
  用 Bambu Studio {VERSION} 导出后逐盘重新打开切片，检查了 384 件的尺寸、层路径及耗材槽。
  本次模拟合计约 {s['grams']:.1f} g、累计 {hrs(s['minutes'])}，包含软件计入的冲刷、支撑与料塔。无实机试印。
  具体耗材、支撑策略、并行交期和报价以贵店设备复切为准。包内没有可直接开机的 G-code。
  盘号与备件明细在 Plates.csv 和 Items.csv。N02 表示 0.2 mm 喷嘴，N04 表示 0.4 mm。
"""


def build_zip(rows,out):
    files={'00-Print.txt':order(rows).replace('\n','\r\n').encode('utf-8-sig'),
           'Plates.csv':summary_table(rows),'Items.csv':item_table(rows)}
    for r in rows:
        payload=(directory(r)/(r['name']+'.3mf')).read_bytes()
        assert hashlib.sha256(payload).hexdigest()==r['sha256']
        with ZipFile(io.BytesIO(payload))as z:
            assert z.testzip()is None
            assert not any('.gcode'in n for n in z.namelist())
            for k in ('Metadata/project_settings.config','Metadata/model_settings.config','3D/3dmodel.model'):
                blob=z.read(k).lower()
                assert not any(v in blob for v in (b'd:/projects',b'\\projects\\',b'users\\',b'@gmail.',b'09021\\'))
        files['3MF/'+r['filename']]=payload
    path=out
    path.write_bytes(archive(files))
    with ZipFile(path)as z:
        assert len([k for k in z.namelist()if k.endswith('.3mf')])==11
        assert z.testzip()is None
        assert len(list(csv.reader(io.StringIO(z.read('Items.csv').decode('utf-8-sig')))))==385
    return stats(rows)


def main():
    ALT.mkdir(exist_ok=True)
    primary=plates()
    results={'recommended':build_zip(primary,OUT/'Silverville-Bambu-2000.zip'),
             'only04':build_zip(plates(set()),ALT/'Silverville-Bambu-Only04.zip')}
    (OUT/'Bambu-Plates.csv').write_bytes(summary_table(primary))
    (OUT/'Bambu-Items.csv').write_bytes(item_table(primary))
    msg=f"""你好，想询价一套 1∶2000 城市沙盘，11 个拓竹工程各一盘，共 384 件，已含 28 件备件。普通 PLA，AMS 多色，常规层高 0.10 mm，按工程 100% 毫米尺寸。小件希望用 0.2 mm 喷嘴，大件用 0.4 mm。最小的 U09 站亭宽度约 0.84 mm，D001 小房子是 3.6 × 4.5 × 4.5 mm。桥墩、桥面、引道分开打，保留设计的 1 mm 接缝。

我们只有一次制作机会，可以请你先复切看一下 U09、独栋屋顶、桥拱、轨道及引道底部支撑的预览吗？麻烦按盘分袋标号，拍一下下板前的照片。请报包含换色废料、料塔、清支撑、分袋和运费的总价，以及多机并行最快什么时候能发货。先报价，确认后再开机，谢谢。"""
    (OUT/'询价消息.txt').write_text(msg,encoding='utf-8-sig')
    current=read(OUT/'Checks.json')
    current['bambu']=results
    (OUT/'Checks.json').write_text(json.dumps(current,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    print(results)


if __name__=='__main__':main()
