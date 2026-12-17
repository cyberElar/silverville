"""Quantities are for both boards, including the indicated stock allowance."""
from plan import *
ITEMS=[
 ('白色模型板','5 mm 厚，A4 或更大','张',3,1,'','', '纸样 2、3 各一张，住宅母板一张'),
 ('白色模型板','2.5 mm 厚，A4 或更大','张',1,1,'','', '可用 2 mm EVA 加 0.5 mm 卡纸'),
 ('白卡垫层','1 mm 厚，A4','张',1,1,'','', '20 片找高，余料垫光伏北边'),
 ('陆地衬板','1 mm 灰板或白卡，40 × 60 cm','张',2,1,'','立体岸','裁成 38 × 57 cm，按岸线开槽'),
 ('透明 PET','0.1 至 0.2 mm，A4 平整无色','张',2,1,'','', '共裁 6 条 60 × 190 mm，可用包装片'),
 ('桥面背卡','约 0.8 mm，A4 或旧纸盒','张',1,1,'','', '5 段桥和标牌脚，可用废料'),
 ('白乳胶','水性无溶剂，80 至 100 g','瓶',1,1,'','', '薄涂压平，先在边角试粘'),
 ('薄双面胶','5 mm 宽，约 10 m','卷',1,1,'','', '水面压边，纸张对位，避开明水区'),
 ('可移胶带','低黏纸胶带 10 mm 宽，约 5 m','卷',1,1,'','', '临时拼板、固定纸尺和可拆桥'),
 ('细头笔','灰色 0.3 mm，或削尖铅笔','支',1,0,'','', '联排每 4.5 mm 分户，可用现有铅笔'),
 ('替换刀片','与现有美工刀相配','片',2,0,'','', '切口毛糙时由老师协助更换'),
 ('切割垫','A3，自愈垫或厚废纸板','张',1,0,'','', '先向老师借，勿直接在底板上切'),
 ('定位图 A2','彩色单面，实际大小 100%','页',2,1,'','整张','A2 文件，沿裁线取两张半幅'),
 ('定位图 A4','彩色单面，实际大小 100%','页',12,1,'','拼贴','Tiles 文件，各裁成 19 cm 见方'),
 ('下料纸尺','A4 单面原大，普通纸','页',5,1,'','', 'Patterns 第 1 至 5 页，可黑白'),
 ('光伏与风机','A4 彩色，约 180 至 220 g 白卡','页',2,1,'','', 'Patterns 第 6、7 页，含屋顶标记'),
 ('草地纸样','A4 彩色单面','页',1,1,'','', 'Patterns 第 8 页，也可直接剪贴'),
 ('图例与标牌','A4 彩色单面，约 160 g 白卡','页',2,1,'','', 'Key 全本，图例展示，标牌剪下'),
 ('水面衬纸','A4 彩色单面，普通纸','页',3,1,'','立体岸','Water 第 1 至 3 页，第 4 页备用'),
 ('桥面图案','A4 彩色单面，普通纸','页',1,1,'','', 'Water 第 5 页，粘在桥面背卡上'),
 ('短绒草皮纸','沙盘植绒草皮，浅绿，A4','张',1,0,'','', '绒高约 0.5 mm，用 V1 至 V13 套裁'),
 ('海绵树粉','模型树丛海绵，小袋约 10 g','袋',1,0,'','', '捏 44 团约 3 至 5 mm，或用碎海绵'),
 ('备用白板','5 mm 厚，A4','张',1,0,'','', '试切、破损或错切时补片'),
 ('制作指南','A4 彩色或黑白，按页计','页',8,0,'','', 'Workshop 可直接用手机看')
]
def export():
    assert len(ITEMS)==24
    (TEMP/'items.json').write_text(dump(ITEMS),encoding='utf8')
    savecsv(OUT/'Silverville-Parts.csv',['主体号','名称','板','领料组','整图中心Xmm','整图中心Ymm','半幅中心Xmm','逆时针角度','宽mm','深mm','高mm','户数','从圆点端起的分户顺序','制作','可选STL'],
        ([i,b['cn'],side(b),b['owner'],b['x'],b['y'],fmt(b['x']%380),fmt(math.degrees(b['a'])),b['w'],b['d'],b['h'],b.get('units',0),' '.join(b.get('members',[])),b['method'],b['model']+'.stl'] for i,b in sorted(PARTS.items())))
    savecsv(OUT/'Silverville-Addresses.csv',['图上编号','对应主体号','名称','English','板','户数','中心Xmm','中心Ymm','逆时针角度','宽mm','深mm','高mm'],
        ([b['id'],b.get('row',b['id']),b['cn'],b['en'],side(b),b.get('units',0),b['x'],b['y'],fmt(math.degrees(b['a'])),b['w'],b['d'],b['h']] for b in sorted(BLOCKS,key=lambda x:x['id'])))
    savecsv(OUT/'Silverville-Cutlist.csv',['模板','数量','宽mm','深mm','高mm','单件5mm片','单件2.5mm片','单件1mm片','编号','做法'],
        ([model,len(ids),b['w'],b['d'],b['h'],*[layers(b).count(t) for t in (5,2.5,1)],' '.join(ids),b['method']] for model,ids in sorted(GROUPS.items()) for b in [PARTS[ids[0]]]))
    savecsv(OUT/'Silverville-Bridges.csv',['桥面','中心Xmm','中心Ymm','长mm','宽mm','桥板厚mm','含栏总高mm','安装'],
        ([b['id'],b['x'],b['y'],b['w'],b['d'],b.get('deckThickness',b['h']),b['h'],'仅步行，本板内；两侧各 0.8 mm 实栏' if b['id'].startswith('T3') else '跨缝可拆'] for b in BRIDGES))
if __name__=='__main__':export()
