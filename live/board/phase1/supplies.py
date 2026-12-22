"""Quantities are for both boards, including the indicated stock allowance."""
from plan import *
import rampsheet

def part_name(b,language='cn'):
    # RIVER_HOMES identifies dedicated paths, not every river-facing block.
    if b['key']=='A':
        return '临河公寓' if language=='cn' else 'Waterfront apartments'
    return b[language]

def board_counts(panel):
    """Physical pieces by type, with household counts kept separate."""
    parts=[b for b in PARTS.values() if side(b)==panel]
    counts=Counter(b['key'] for b in parts)
    return dict(parts=len(parts),houses=counts['D'],strips=counts['R'],
                townhomes=sum(b['units'] for b in parts if b['key']=='R'),
                apartments=counts['A'],offices=counts['B2'],
                homes=sum(b.get('units',0) for b in parts))

def board_summary(panel):
    name={'左':'西板','右':'东板'}[panel]
    return (name+' {parts} 件，独栋 {houses} 栋、联排 {strips} 段（{townhomes} 户）、'
            '公寓 {apartments} 栋、办公 {offices} 栋。住宅共 {homes} 户。').format(**board_counts(panel))

ITEMS=[
 ('白色模型板','5 mm 厚，A4 或更大','张',3,1,'','', '余料切桥垫 8 块、引道底垫 4 块'),
 ('白色模型板','2.5 mm 厚，A4 或更大','张',1,1,'','', '可用 2 mm EVA 加 0.5 mm 卡纸'),
 ('白卡垫层','1 mm 厚，A4','张',1,1,'','', '20 片找高，余料垫光伏北边'),
 ('陆地衬板','1 mm 灰板或白卡，40 × 60 cm','张',2,1,'','立体岸','裁成 38 × 57 cm，按岸线开槽'),
 ('透明 PET','0.1 至 0.2 mm，A4 平整无色','张',2,1,'','', '共裁 6 条 60 × 190 mm，可用包装片'),
 ('桥面与引道背卡','含贴纸约 0.8 mm，A4 或旧纸盒','张',1,1,'','', '5 组共 7 片桥面，另 4 条引道及垫片'),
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
 ('桥面与引道纸样','A4 彩色单面，普通纸','页',2,1,'','', 'Water 第 5 页 + Ramps 1 页'),
 ('短绒草皮纸','沙盘植绒草皮，浅绿，A4','张',1,0,'','', '绒高约 0.5 mm，用 V1 至 V13 套裁'),
 ('海绵树粉','模型树丛海绵，小袋约 10 g','袋',1,0,'','', '捏 44 团约 3 至 5 mm，或用碎海绵'),
 ('备用白板','5 mm 厚，A4','张',1,0,'','', '试切、破损或错切时补片'),
 ('制作指南','A4 彩色或黑白，按页计','页',8,0,'','', 'Workshop 可直接用手机看'),
 ('T6 声屏障纸样','A4 普通纸，单面原大 100%','页',1,0,'','', 'NoiseScreen 选印，留紫线免印')
]

def bridge_pads(b):
    """Centres relative to the lower deck. The 5 mm sheet stands between decks."""
    if b['id'] not in ('T2','T5'):
        assert b.get('levels',1)==1 and not b.get('lanes')
        return []
    assert (b['w'],b['d'],b['levels'],b['lanes'],b['lanesPerDeck'],b['totalLanes'])==(78,15,2,4,4,8)
    assert (b['laneWidth'],b['walkWidth'],b['separator'])==(2.75,1.5,.5)
    assert b['laneWidth']*b['lanesPerDeck']==b['d']-2*(b['walkWidth']+b['separator'])==11
    assert (b['deckThickness'],b['clearHeight'],b['deckRise'],b['h'])==(.8,5,5.8,6.6)
    assert math.isclose(b['deckThickness']+b['clearHeight'],b['deckRise'])
    assert math.isclose(b['deckRise']+b['deckThickness'],b['h'])
    assert b['lanesPerDirection']*2==b['approachLanes']==4
    assert [r['lanes'] for r in ROADS if r.get('link')==b['id']]==[4,4,4]
    length,width,height=b['padSize']
    assert (length,width,height)==(4,b['walkWidth'],b['clearHeight'])
    assert len(b['pads'])==4
    assert set(map(tuple,b['pads']))=={
        (sx*(b['w']/2-.5-length/2),sy*(b['d']-width)/2)
        for sx in (-1,1) for sy in (-1,1)}
    return b['pads']

def bridge_rows():
    assert len(BRIDGES)==5 and {b['id'] for b in BRIDGES}=={'T2','T5','T3W','T3E','T6'}
    ramps=list(rampsheet.routes())
    decks=pads=0
    for b in BRIDGES:
        n=b.get('levels',1)
        points=bridge_pads(b)
        links=[r for r in ramps if r['bridge']==b['id']]
        assert len(links)==(2 if points else 0)
        decks+=n
        pads+=len(points)
        if points:
            dx,dy=map(abs,points[0])
            bus=rampsheet.upper_bus(b)
            arm=links[0]
            pad_depth,pad_span,pad_height=arm['padSize']
            note=f'下层在桥头转入滨河路，上层直行和 {bus} 经引道接外侧道路。引道留本板，整桥单侧可拆'
        elif b['id']=='T6':
            note='铁路，跨缝单侧可拆'
        else:
            note='仅步行，本板内，两侧各 0.8 mm 实栏'
        yield [b['id'],b['x'],b['y'],b['w'],b['d'],b.get('deckThickness',b['h']),b['h'],note,
               n,b.get('lanesPerDeck',0),b.get('totalLanes',0),n,len(points),n+len(points),
               ' × '.join(map(fmt,b['padSize'])) if points else '', f'X ±{fmt(dx)} / Y ±{fmt(dy)}' if points else '',
               b.get('clearHeight',''),b.get('deckRise',''),1,b.get('approachLanes',0),
               ' / '.join(r['id'] for r in links),len(links),len(links),
               f"{rampsheet.cut_length(arm)} × {fmt(arm['width'])}" if links else '',
               ' × '.join(map(fmt,(pad_span,pad_depth,pad_height))) if links else '',
               ' / '.join(r['id']+' '+' → '.join(fmt(p[0]) for p in r['points']) for r in links)]
    assert (decks,pads)==(7,8)

def export():
    assert len(ITEMS)==25
    assert ITEMS[-1][3:5]==(1,0) and 'NoiseScreen' in ITEMS[-1][-1]
    assert Counter(s['length'] for s in DATA['noiseScreens'])=={25:3,105:1,45:1}
    assert all((s['h'],s['foot'])==(3,2) for s in DATA['noiseScreens'])
    assert ITEMS[19][3]==2 and 'Ramps 1 页' in ITEMS[19][-1]
    totals=Counter()
    for panel in ('左','右'):
        totals.update(board_counts(panel))
        print(board_summary(panel))
    assert totals==dict(parts=267,houses=200,strips=24,townhomes=100,apartments=6,offices=9,homes=600)
    assert [board_counts(panel)['parts'] for panel in ('左','右')]==[133,134]
    assert all(b['units']==50 for b in PARTS.values() if b['key']=='A')
    assert RIVER_HOMES=={'A02','A03','A05','A06'}
    assert all(PARTS[i]['key']=='A' for i in RIVER_HOMES)
    assert Counter(side(PARTS[i]) for i in RIVER_HOMES)=={'左':2,'右':2}
    assert len(BLOCKS)==343 and len(GROUPS)+len(BRIDGES)==43
    assert tuple(PARTS['E3'][k] for k in ('x','y','w','d'))==(430.5,535,25,35.8333)
    assert MICRO.contains(FOOT['E3']) and MICRO.bounds==(415,513.5,446,557.5)
    farms=DATA['farms']
    assert {f['id']:Polygon(f['points']).bounds for f in farms}=={
        'F1':(211,9,294,49),'F2':(440,12,535,52)}
    for f in farms:
        plot=Polygon(f['points'])
        assert plot.disjoint(ROAD) and math.isclose(plot.area*(N/1000)**2,f['areaM2'])
    assert math.isclose(sum(f['areaM2'] for f in farms),10252.8)
    assert sorted(z['id'] for z in DATA['zones'] if z['key']=='farm')==['F1','F2']
    bridges=list(bridge_rows())
    (TEMP/'items.json').write_text(dump(ITEMS),encoding='utf8')
    savecsv(OUT/'Silverville-Parts.csv',['主体号','名称','板','领料组','整图中心Xmm','整图中心Ymm','半幅中心Xmm','逆时针角度','宽mm','深mm','高mm','户数','从圆点端起的分户顺序','制作','可选STL'],
        ([i,part_name(b),side(b),b['owner'],b['x'],b['y'],fmt(b['x']%SEAM),fmt(math.degrees(b['a'])),b['w'],b['d'],b['h'],b.get('units',0),' '.join(b.get('members',[])),b['method'],b['model']+'.stl'] for i,b in sorted(PARTS.items())))
    savecsv(OUT/'Silverville-Addresses.csv',['图上编号','对应主体号','名称','English','板','户数','中心Xmm','中心Ymm','逆时针角度','宽mm','深mm','高mm'],
        ([b['id'],b.get('row',b['id']),part_name(b),part_name(b,'en'),side(b),b.get('units',0),b['x'],b['y'],fmt(math.degrees(b['a'])),b['w'],b['d'],b['h']] for b in sorted(BLOCKS,key=lambda x:x['id'])))
    savecsv(OUT/'Silverville-Cutlist.csv',['模板','数量','宽mm','深mm','高mm','单件5mm片','单件2.5mm片','单件1mm片','编号','做法'],
        ([model,len(ids),b['w'],b['d'],b['h'],*[layers(b).count(t) for t in (5,2.5,1)],' '.join(ids),b['method']] for model,ids in sorted(GROUPS.items()) for b in [PARTS[ids[0]]]))
    savecsv(OUT/'Silverville-Bridges.csv',
        ['桥组','中心Xmm','中心Ymm','长mm','宽mm','桥板厚mm','含栏总高mm','安装',
         '层数','每层机动车道','全桥机动车道','手工桥面片数','手工垫块数','手工桥体切件合计',
         '单垫长宽高mm','垫块中心相对桥心mm','层间净高mm','桥面高差mm','可选整桥打印件数','接路机动车道',
         '上层引道另计','引道纸片数','引道底垫数','引道展开长宽mm','底垫长宽高mm','桥端折线坡底Xmm'],bridges)
if __name__=='__main__':export()
