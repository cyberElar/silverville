"""Pair unedited Cycles renders with the exact U cameras and their live map."""
import argparse
from base64 import b64encode
import json
from pathlib import Path
from compile import config, ROOT

HERE=Path(__file__).resolve().parent
PHOTOS=ROOT/'output/images/ultra'
CAMERAS=ROOT/'assets/closeup/detail-views.json'
TARGET=ROOT/'output/Silverville-Details.html'

# What to look for on each side of the comparison.
NOTES=[
    ('沿分针尖端往外看，珐琅盘上有一分钟一格的刻度。外圈由铜环和紧固件收边。','Follow the minute hand out to the enamel dial. Minute marks, brass hour markers and fasteners frame the face.'),
    ('看吊秤下方的木果筐。小牌上的图案和筐里的梨、苹果、柑橘逐一对应。','Look below the hanging scale. The carved labels match the pears, apples and oranges in each crate.'),
    ('橱窗左侧的书翻开在木托上。放大看书页、书挡和铜夹如何托住书。','The open book rests on a timber stand. Zoom in to inspect the page edges, book stops and brass clips.'),
    ('从左到右找磨豆机、锅炉和压力表，再看咖啡机下面的接水盘。','Follow the grinder, boiler and pressure gauge across the counter. Look below the coffee machine for the drip tray.'),
    ('顺着站台看过去，柱脚和斜撑连接着雨棚。电梯旁增加了双语站牌和木座椅。','Look along the canopy supports and their base plates. A bilingual station sign and timber seats flank the lift.'),
    ('放大拱肋和横撑相交的位置，观察法兰盘。桥边还加了灯具和排水口。','Zoom into the joints between the arches and braces to see the flanges. The deck edge carries lamps and drainage outlets.'),
    ('弧形木肋随屋面起伏，灯具悬挂在肋下。前方舞台朝向岛上的步行空间。','Curved timber ribs follow the canopy. Lights hang below the ribs, facing the pedestrian space on the island.'),
    ('沿木扶手找金属接头和低位照明。行人和骑行者共用桥面，灯盒留在护栏内。','Follow the timber handrail to the metal joints and low lamps. The fittings sit within the railing, clear of the walking and cycling space.'),
    ('沿公寓阳台向外看，花盆落在实墙窗间。绿植与扶手之间留有空间。','A small planter sits against a solid wall section on the balcony, leaving space between the leaves and the handrail.'),
    ('看入户门旁的门牌、暖光壁灯，再沿立管向上找到雨棚的支撑件。','Find the house number and warm wall light, then trace the downpipe up to the canopy brackets.'),
    ('观察独栋住宅的分格窗和窗台。旁边的入户门补上了门套、把手和照明。','Examine the window divisions and sill. Beside them, the front door has a casing, handle and entry light.'),
    ('无障碍标识下方是分扇滑门。雨棚前沿的支撑与排水件沿落客区连续布置。','Sliding doors sit under the accessible entrance sign. Supports and drainage follow the edge of the drop-off canopy.'),
    ('沿台阶的金属扶手向上看。双扇门上方用扇形窗格收口，两侧是门廊壁灯。','Follow the metal rails up the steps. A fanlight crowns the double doors, with lanterns on either side.'),
    ('高层斜屋面上的光伏阵列避开检修通道。近看还可以找到通风设备和幕墙压盖。','Solar modules leave a maintenance path across the sloping roof. Look for the plant enclosure and curtain-wall caps.'),
    ('把视线移到太阳能板的近端，区分晶格、汇流线和金属边框。','Inspect the near edge of the array. Cell divisions, current collectors and the frame are separate details.'),
    ('红色警示灯和测风探头高于机舱顶盖。检修板分缝避开了侧面的通风百叶。','The beacon and wind sensor rise above the nacelle. Service panel joints leave space around the side vents.'),
    ('楼梯通往风机检修门，平台边缘有防护栏。近看可见底座法兰和锚栓。','Steps lead to the service hatch inside the guardrail. Look for the base flange and anchor bolts.'),
    ('橱窗前是一台小型印刷机。放大检查手轮、滚轴和旁边海报的支架。','Zoom into the small press in the shop window. Inspect the handwheel, rollers and the adjacent poster stand.'),
    ('A06 的门牌嵌在雨棚前沿。向下看对讲器，再看雨棚底部的金属斜撑。','The A06 number sits on the canopy edge. Find the intercom and the metal stays beneath the canopy.'),
    ('六组风口都有独立的叶片和防护网。放大看网罩固定脚与机柜百叶。','Each of the six roof fans has its own blades and grille. Zoom into the guard mounts and cabinet louvers.'),
    ('从光伏板背面看，背接盒和线槽走向立柱，检修箱装在支撑架上。','Under the solar array, junction boxes and cable trays lead to the column. A service cabinet mounts on the support.'),
    ('候车亭立柱上有轮椅标识。玻璃上的白色点带便于行人辨认透明隔断。','A wheelchair sign marks the shelter opening. A band of white dots makes the glass easier to see.'),
    ('沿水线寻找石缝里的草和浅水植物。这里表达了块石护岸与植被结合的设计意图。','Follow the waterline to the grasses and shallow-water plants. The design pairs rock protection with pockets of riparian vegetation.'),
    ('木平台边缘设有系缆柱和下水梯。台阶将滨水步道接到码头。','Mooring posts and a ladder line the timber deck. Steps connect the waterfront path with the landing.'),
]


def encode(photo):
    b=photo.read_bytes()
    if not (b.startswith(b'\xff\xd8') and b.endswith(b'\xff\xd9')):
        raise ValueError(photo)
    return b64encode(b).decode('ascii')


def build(path,n):
    model,_,_=config()
    views=json.loads(CAMERAS.read_bytes())
    if len(NOTES)!=len(views) or len(views)!=24:raise ValueError('Shot count')
    views=views[:n]
    labels=json.dumps(dict(
        views=[{**v,'notes':NOTES[i]} for i,v in enumerate(views)],
        lots=[[b[k]for k in ('x','y','a','w','d')]for b in model['lots']],
        roads=[[r['w'],r['points']]for r in model['roads']],
        river=model['river'], island=model['island']
    ),ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    head,tail=(HERE/'album.html').read_text(encoding='utf8').replace('@@VIEWS@@',labels).split('<!-- PAIRED IMAGES -->')
    tail=tail.replace('/* ALBUM */',(HERE/'album.js').read_text(encoding='utf8'))
    with path.open('x',encoding='utf8',newline='\n') as f:
        f.write(head)
        for v in views:
            for suffix in ('','-base'):
                key=v['id']+suffix
                f.write(f'<script type="application/octet-stream" id="{key}">')
                f.write(encode(PHOTOS/(key+'.jpg')))
                f.write('</script>\n')
        f.write(tail)
    print(path,n,'pairs',path.stat().st_size,'bytes')


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--out',type=Path,default=TARGET)
    cli.add_argument('--preview',type=int,choices=range(1,25),default=24)
    args=cli.parse_args()
    path=args.out.resolve()
    if path!=TARGET and not path.is_relative_to(ROOT/'tmp/scratch'):cli.error('Expected a scratch or release path')
    if path==TARGET and args.preview!=24:cli.error('Preview in tmp/scratch only')
    for i in range(1,args.preview+1):
        for suffix in ('','-base'):
            if not (PHOTOS/f'U{i:02d}{suffix}.jpg').is_file():cli.error(f'Incomplete shot U{i:02d}')
    build(path,args.preview)
