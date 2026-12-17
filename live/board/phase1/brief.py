"""Build the editable review draft. Run after build.py, without the teacher's private files."""
from pathlib import Path
import json,re,sys,math
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH as Align
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT as Valign
from docx.opc.constants import RELATIONSHIP_TYPE as Rel
from shapely import Polygon
from plan import OUT, ROOT, TEMP, FOOT, WATER, DATA, PARTS, BLOCKS, ECO, GROUPS

DRAFT=ROOT/'docs/planning/scratch'
dst=Path(sys.argv[1]) if len(sys.argv)>1 else OUT/'Silverville-Scratch.docx'
snap=json.loads((TEMP/'snapshot.json').read_text(encoding='utf8'))
routes=json.loads((TEMP/'routes.json').read_text(encoding='utf8'))
srcs=json.loads((Path(__file__).parent/'sources.json').read_text(encoding='utf8'))
base=snap['snapshots']['base'];grow=snap['snapshots']['growth']
assert base['land']['pop']==1650 and abs(base['electric']['total']['missing']-298.1)<.01
trips={(j['a'],j['b']):j for j in snap['examples']}
school=trips['D112','S1']
hall=trips['A03','C1']
paths=routes['paths']['open']
closure=routes['paths']['T2']
for (a,b),j in trips.items():
    assert all(j[k]==paths[k][a][b] for k in ('ped','car')), (a,b)
    assert j['carWalk']==(j['car'][4] if len(j['car'])>4 else 0)
assert hall['ped'][1]=='T3' and hall['car'][1] in ('T2','T5') and hall['car'][3] in ('upper','lower')
assert hall['pedPath']==[routes['xy'][i] for i in hall['ped'][2]]
walk_length=sum(math.dist(a,b) for a,b in zip(hall['pedPath'],hall['pedPath'][1:]))
assert abs(hall['ped'][0]-walk_length*DATA['scale']/1000)<.5
drop=routes['bay']['S1']
assert drop in {b['id'] for b in DATA['bays']} and school['last']==routes['last']['S1']
for i,stop in DATA['stations'].items():
    assert routes['stations'][i]==list(stop),i
for b in DATA['bays']:
    assert routes['facilities'][b['id']][:2]==[b['x'],b['y']],b['id']
onward=paths['car'][drop]['B3']
hospital=paths['car']['A02']['C4']
detour=closure['car']['A02']['C4']
roads=base['roads']
rush=snap['snapshots']['rush']['roads']
bay=rush['bays'][drop]
office_ids=[b['id'] for b in BLOCKS if b['key']=='B2']
office_share=sum(routes['work'][i] for i in office_ids)
assert len(office_ids)==9 and all(routes['work'][i]>0 for i in office_ids)
assert math.isclose(office_share,.21) and math.isclose(sum(routes['work'].values()),1)
assert 'B2' in office_ids and sum(i.startswith('O') for i in office_ids)==8
station_dx=PARTS['B2']['x']-PARTS['T1']['x']
station_note='B2 在车站西侧' if station_dx<0 else 'B2 在车站东侧' if station_dx>0 else 'B2 与车站南北相对'
weights={i:PARTS[i]['w']*PARTS[i]['d']*PARTS[i]['h'] for i in office_ids}
for i,v in weights.items():
    assert math.isclose(routes['work'][i],.21*v/sum(weights.values())),i
assert len(BLOCKS)==343 and sum(b.get('units',0) for b in BLOCKS)==600
west_count=sum(b['x']<DATA['seam'] for b in PARTS.values())
east_count=sum(b['x']>=DATA['seam'] for b in PARTS.values())
assert west_count+east_count==len(PARTS)==267
assert set(DATA['waterfront'])=={'A02','A03','A05','A06'}
assert {b['key'] for b in BLOCKS if b['id'].startswith('E')}=={'E1','E2','E3','E4'}

bridges={b['id']:b for b in DATA['bridges']}
assert len(DATA['bridges'])==5 and set(bridges)=={'T2','T5','T3W','T3E','T6'}
assert len(GROUPS)+len(bridges)==43 and sum(b.get('levels',1) for b in bridges.values())==7
assert all(bridges[i]['access']=='walk' and not bridges[i]['lanes'] for i in ('T3W','T3E'))
for i in ('T2','T5'):
    b=bridges[i]
    assert (b['w'],b['d'],b['levels'],b['totalLanes'])==(78,15,2,8)
    assert b['lanes']==b['lanesPerDeck']==4 and b['laneWidth']==2.75
    links=[s for s in DATA['streets'] if s.get('link')==i]
    assert len(links)>=3 and all(s['lanes']==4 for s in links)
ramps={r['id']:r for r in DATA['approaches']}
assert len(DATA['approaches'])==4 and set(ramps)=={'T2W','T2E','T5W','T5E'}
for i,r in ramps.items():
    b=bridges[r['bridge']]
    assert r['bridge']==i[:2] and r['lanes']==4 and r['laneWidth']==b['laneWidth']
    sign=-1 if i.endswith('W') else 1
    points=r['points']
    edge=b['x']+sign*b['w']/2
    assert r['width']==15 and b['h']==6.6
    for p,(run,height) in zip(points,[(0,6.6),(15,6.6),(125,0)],strict=True):
        assert math.dist(p,(edge+sign*run,b['y'],height))<.001,i
    assert all(0<x<DATA['width'] and 0<y<DATA['height'] and z>=0 for x,y,z in points),i
    assert math.isclose(math.dist(points[1],points[2]),math.hypot(110,6.6),abs_tol=.001)
assert sorted(b['id'] for b in routes['roadBridges'])==['T2','T5']
assert sorted((l['line'],l['bridge'],l['layer'],l['start'],l['end']) for l in routes['legs'] if l['bridge'])==[
    ('U1','T2','upper','T1','A5'),('U3','T5','upper','S1','S3')]
for b in routes['roadBridges']:
    west,east=[ramps[b['id']+s]['points'] for s in 'WE']
    assert b['upperConnected'] and b['upperEnds']==[list(west[-1][:2]),list(east[-1][:2])]
    for points,(x,y) in zip((west,east),b['lowerEnds'],strict=True):
        start,fold,_=points
        assert abs(y-start[1])<.001 and min(start[0],fold[0])<x<max(start[0],fold[0])
    xyz=west[::-1]+east
    length=sum(math.dist(a,c) for a,c in zip(xyz,xyz[1:]))*DATA['scale']/1000
    assert math.isclose(b['upperLengthM'],length,abs_tol=.001),b['id']
for scenario in (roads,rush):
    assert {(r['id'],r['way']) for r in scenario['bridges']}=={(i,d) for i in ('T2','T5') for d in ('E','W')}
    for r in scenario['bridges']:
        assert r['approachLanes']==r['lanesPerDeck']==4 and r['upperConnected']
        assert r['upper']['bus']>0 and r['lower']['bus']==0
        decks=(r['lower'],r['upper'])
        for d in decks:
            assert math.isclose(d['cap'],min(d['deck'],d['approach'],d['signal'],d['exit']))
        assert math.isclose(r['peak'],sum(d['peak'] for d in decks))
        limits=[r['regionalCap'],sum(d['cap'] for d in decks)]
        limits.extend(d['cap']/d['share'] for d in decks if d['share']>0)
        assert math.isclose(r['cap'],min(limits)) and math.isclose(r['ratio'],r['peak']/r['cap']),r
    assert scenario['worst']['ratio']==max(r['ratio'] for r in scenario['bridges'])
worst=roads['worst']
direction={'E':'eastbound','W':'westbound'}[worst['way']]
limit={'regional':'the shared downstream road','upper':'the upper route','lower':'the lower route'}[worst['bottleneck']]

farms={f['id']:f for f in DATA['farms']}
assert len(DATA['farms'])==2 and set(farms)=={'F1','F2'}
assert sorted(z['id'] for z in DATA['zones'] if z['key']=='farm')==['F1','F2']
for i,f in farms.items():
    plot=Polygon(f['points'])
    assert plot.is_valid and plot.bounds[3]<DATA['height']/2
    assert (plot.centroid.x<DATA['seam'])==(i=='F1')
    assert math.isclose(f['areaM2'],plot.area*(DATA['scale']/1000)**2)
farm_area=sum(f['areaM2'] for f in farms.values())
assert math.isclose(farm_area,DATA['farmAreaM2']) and math.isclose(farm_area,10252.8)
water_y={w['id']:w['y'] for w in ECO['water']}
assert water_y['W0']<PARTS['B3']['y']<water_y['W1']<PARTS['E3']['y']<water_y['W2']
assert (PARTS['E3']['x'],PARTS['E3']['y'])==(430.5,535)
assert Polygon(DATA['micro']).contains(FOOT['E3'])
def via(leg):
    return f" via {leg[1]} ({leg[3]} deck)" if leg[1] else ''
def car_trip(leg):
    walk=leg[4] if len(leg)>4 else 0
    assert 0<=walk<=leg[0]
    access=f", including {walk:.1f} m on foot" if walk else ""
    return f"{leg[0]:.1f} m{via(leg)}{access}"
def setback(i):
    return FOOT[i].distance(WATER)*DATA['scale']/1000
flats=[setback(i) for i,b in PARTS.items() if b['key']=='A']
assert len(flats)==6 and 35<=min(flats)<=max(flats)<47
doc=Document()
sec=doc.sections[0]
sec.page_width=Inches(8.5);sec.page_height=Inches(11)
sec.left_margin=sec.right_margin=sec.top_margin=sec.bottom_margin=Inches(1)
sec.footer_distance=Inches(.48)
doc.core_properties.title='Silverville: City planning review'
doc.core_properties.subject='AP Environmental Science. Powerville, 2026–27'
doc.core_properties.author='Silverville project team'
doc.core_properties.comments=''
def tag(n,**kw):
    o=OxmlElement('w:'+n)
    for k,v in kw.items():o.set(qn('w:'+k),str(v))
    return o

def font(target,size=12,bold=False):
    target.font.name='Times New Roman';target.font.size=Pt(size)
    target.font.color.rgb=RGBColor(0,0,0);target.font.bold=bold
    r=target.element.get_or_add_rPr()
    t=r.find(qn('w:rFonts'))
    for a in list(t.attrib):
        if 'theme' in a.lower():del t.attrib[a]
    t.set(qn('w:eastAsia'),'Microsoft YaHei')
for name,size in [('Normal',12),('Title',18),('Heading 1',15),('Heading 2',13),('Caption',10.5),('Footer',10)]:
    st=doc.styles[name];font(st,size,name in ['Title','Heading 1','Heading 2'])
    st.font.italic=False
    for a in st.element.xpath('./w:pPr/w:pBdr/w:bottom'):a.set(qn('w:val'),'nil')
    p=st.paragraph_format
    p.line_spacing=1.10;p.space_after=Pt(6);p.space_before=Pt(10 if 'Heading' in name else 0)
    if 'Heading' in name or name=='Title':p.keep_with_next=True
footer=sec.footer.paragraphs[0];footer.alignment=Align.CENTER
field=tag('fldSimple',instr='PAGE');footer._p.append(field)

def para(body,lead=None,style=None):
    p=doc.add_paragraph(style=style)
    previous=p._p.getprevious()
    if previous is not None and previous.tag==qn('w:tbl'):p.paragraph_format.space_before=Pt(6)
    if lead:p.add_run(lead+'  ').bold=True
    p.add_run(body)
    return p
def zh(body):
    p=para(body,style='Caption')
    for r in p.runs:r.font.color.rgb=RGBColor.from_string('334A51')
    return p
def heading(text):return doc.add_heading(text,level=2)
def page(title,sub='',first=False):
    p=doc.add_paragraph(title,style='Title' if first else 'Heading 1')
    p.paragraph_format.space_before=Pt(0)
    if not first:p.paragraph_format.page_break_before=True
    if sub:
        q=zh(sub);q.paragraph_format.keep_with_next=True
def figure(file,w,caption):
    p=doc.add_paragraph();p.alignment=Align.CENTER;p.paragraph_format.keep_with_next=True
    p.paragraph_format.line_spacing=1.;p.paragraph_format.space_after=Pt(3)
    image=p.add_run().add_picture(str(OUT/'images'/file),width=Inches(w))
    image._inline.docPr.set('descr',caption)
    para(caption,style='Caption')

def grid(widths,rows,num=(),size=11):
    assert abs(sum(widths)-6.5)<1e-5
    t=doc.add_table(rows=0,cols=len(widths));t.autofit=False
    borders=tag('tblBorders')
    for a in ['top','bottom','left','right','insideH','insideV']:
        borders.append(tag(a,val='single',sz=5,color='D9D9D9'))
    t._tbl.tblPr.append(borders)
    margins=tag('tblCellMar')
    for k in ['top','bottom','left','right']:margins.append(tag(k,w=74 if k in ['top','bottom'] else 102,type='dxa'))
    t._tbl.tblPr.append(margins)
    for c,w in zip(t.columns,widths):c.width=Inches(w)
    for j,values in enumerate(rows):
        row=t.add_row();rp=row._tr.get_or_add_trPr();rp.append(tag('cantSplit'))
        if not j:rp.append(tag('tblHeader'))
        for k,(cell,word)in enumerate(zip(row.cells,values,strict=True)):
            cell.width=Inches(widths[k]);cell.vertical_alignment=Valign.TOP if j else Valign.CENTER
            if j==0 or j%2==0:cell._tc.get_or_add_tcPr().append(tag('shd',fill='DBE6EC' if not j else 'F5F7F8'))
            p=cell.paragraphs[0]
            p.paragraph_format.space_before=Pt(0);p.paragraph_format.space_after=Pt(0)
            p.paragraph_format.line_spacing=1.03;p.paragraph_format.keep_with_next=j==0
            p.alignment=Align.RIGHT if k in num else Align.LEFT
            r=p.add_run(str(word));r.font.size=Pt(size);r.bold=not j or not k
    return t

def cite(who,title,url,more=''):
    p=doc.add_paragraph()
    p.paragraph_format.left_indent=Inches(.25);p.paragraph_format.first_line_indent=Inches(-.25)
    p.paragraph_format.space_after=Pt(7);p.paragraph_format.line_spacing=1.06
    p.add_run(who+' ').font.size=Pt(11)
    l=OxmlElement('w:hyperlink')
    l.set(qn('r:id'),p.part.relate_to(url,Rel.HYPERLINK,is_external=True))
    r=tag('r');pr=tag('rPr');pr.append(tag('rFonts',ascii='Times New Roman',hAnsi='Times New Roman'))
    pr.append(tag('i'));pr.append(tag('color',val='13526F'));pr.append(tag('sz',val=22));pr.append(tag('u',val='single'))
    r.append(pr);txt=tag('t');txt.text=title;r.append(txt);l.append(r);p._p.append(l)
    p.add_run('.'+(' '+more if more else '')).font.size=Pt(11)
def md(name):return (DRAFT/(name+'.md')).read_text(encoding='utf8')
def from_md(name,marker):
    line=next(x for x in md(name).splitlines() if marker.lower() in x.lower() and 'https://' in x)
    return re.search(r'https://[^)>\s]+',line).group(0)

page('Silverville, a river city for 600 households','教师核对稿   /   2026–27 学年   /   先请老师看岛和两岸，再确认分工、尺寸与能源规则。',True)
para('We put homes near the river and most of our nine office buildings on the outskirts. Can families still reach work easily? We keep both banks public and the island car-free. Before expanding, we need a plan for evening power and clean water.')
figure('Silverville-Desk.jpg',5.82,f'Figure 1. Scale 1:1,200. The 343 addresses use 267 main pieces ({west_count} west, {east_count} east). Five bridge groups use seven decks and eight spacers. Add four separate ramp strips and four pads.')
heading('What we need to confirm today')
grid([1.28,5.22],[
    ('Question','Decision for the teacher'),
    ('Our team','We share the work. May we cover three professional roles between two speakers? How should we fill the three contract rows and answer Q12b?'),
    ('Energy mix','May we count wind, solar, nuclear and natural gas? The printed source list leaves the status of wind unclear. How much detail does each need in Q1–11?'),
    ('Board size','Should we measure the joined boards, about 80 × 60 cm, or the 76 × 57 cm map? The size ranges on pages 2 and 5 differ.'),
    ('Evidence','May we use stated assumptions for population and demand, with a separate list of site tests and questions for neighboring groups?')],size=10.8)
zh('短会用八站沙盘指图。正式汇报按项目书第 3–4 页的题序。两人各自保留真实研究、制作与核对记录。')

page('How the site shaped our choices','选了右上角的冲积平原。地形平缓、土壤肥沃、地基稳定是三件要分开验证的事。')
para('The class map places us in the northeast. Water moves south and the assumed wind blows north. The map gives directions but no surveyed elevations, flood depths or soil profiles. We use an alluvial plain as our working interpretation.','Map evidence.')
para('A gentle slope can reduce the amount of cutting and filling needed to join streets. It can also slow drainage. We follow the bank where the river bends. Check how each ramp meets the street network and whether people can still reach the station and hospital.','Planning response.')
heading('Investigations before choosing a foundation')
grid([1.43,2.43,2.64],[
  ('Check','Evidence to collect','What would change the plan?'),
  ('Flood exposure','Survey levels on both banks and approach roads. Obtain modeled flood levels and a local flood map.','Move sensitive uses or change their access if roads or entrances flood. Set floor elevations with local requirements.'),
  ('Wet or soft soils','Compare boreholes or cone tests, seasonal groundwater and lab tests for strength and settlement.','Loose sand or compressible silt could warrant relocation, ground treatment or a different foundation.'),
  ('Bank retreat','Measure erosion at bends and bridge approaches. Compare bank sections after storms.','Retreat or change the bank treatment if scour reaches paths or foundations.')])
heading('How far from water? How deep underground?')
para(f"All six apartment buildings face the river. Their nearest edges lie {min(flats):.1f} to {max(flats):.1f} m from the mapped water. Hospital C4 is {setback('C4'):.1f} m away. No other building blocks the six sightlines on the plan. Views from individual apartments remain unverified.")
para('Setbacks depend on mapped hazards and local rules. Foundation depth depends on loads, soil layers, groundwater, settlement and scour. We have no basis for choosing a depth in metres. See Ryder (1996), FHWA (2002) and FEMA (2020).')
para('Compare two transparent trays with equal slopes and water volumes, one sandy and one with finer soil. Measure drainage time and retained water. This can illustrate infiltration. Only site-specific fieldwork could establish foundation conditions.','Small classroom check.')
zh('在图上只量了楼边至水线。高水位、法定退距、基础埋深均未确定。若地层软弱或医院通道被淹，优先换址再比较工程方案。')

page('How a school trip changes the road plan','Transportation & Infrastructure Planner   /   从住户到校门，再看家长上班，按单向最忙时段查瓶颈。')
para('Can a parent drop off a child and still get to work easily? These are modeled trips.')
grid([1.56,2.36,2.58],[
 ('Trip','Route on the board','What we learn'),
 ('D112 to S1',f"To {drop}, {car_trip(school['car'])}. Walk {school['last'][0]:.1f} m to school.",
  f"About {school['auto']:.1f} minutes including drop-off, or {school['foot']:.1f} minutes walking all the way."),
 (f'{drop} to work',f"To B3, {car_trip(onward)}. Both legs total {school['car'][0]+onward[0]:,.1f} m.",
  f"Count the chain once. Direct from D112 to B3, {car_trip(paths['car']['D112']['B3'])}."),
 ('A03 to C1',f"Walk {hall['ped'][0]:.1f} m across the island. The car trip is {car_trip(hall['car'])}.",
  f"About {hall['foot']:.1f} minutes on foot or {hall['auto']:.1f} minutes by car including parking."),
 ('A02 to C4',f"By car, {car_trip(hospital)}. With T2 closed, {car_trip(detour)}.",
  f"Compare hospital access with and without T2. The difference is {detour[0]-hospital[0]:.1f} m.")])
heading('Which part fills up first?')
para('T2 and T5 are double-decker bridges with four lanes per deck, two each way. Local traffic turns left or right at the lower T-junctions onto the riverside roads. Through traffic and buses U1 (T2) and U3 (T5) use the upper decks. Follow T2W, T2E, T5W and T5E over the riverside roads and down to the outer streets on the board. T3W and T3E carry pedestrians. T6 carries trains.')
para(f"In the baseline, {worst['id']} {direction} has the highest demand relative to capacity. We estimate {worst['peak']:,.0f} car equivalents per hour against a limit of {worst['cap']:,.0f} set by {limit}. Check the signals and exits on each deck, then the road they share. Two decks do not guarantee twice the flow.")
para(f"In a heavier traffic test, the busiest direction reaches {rush['worst']['ratio']:.0%} of its limit. {drop} gets about {bay['arrivals']:.0f} cars in 15 minutes and can serve about {bay['capacity']:.0f}. Stagger arrivals and count the queue before adding lanes.")
para(f"Households walk an average of {roads['avgStop']:.1f} m to the nearest bus stop. The longest walk is {roads['far']['m']:.1f} m. From A03 to City Hall, the bus takes {hall['bus']['time']:.1f} minutes including walking and waiting, compared with {hall['foot']:.1f} minutes on foot.",'Check the timetable.')
zh('下层到桥头转入滨河路，上层直行并通公交。按 Silverville-Ramps.pdf 直裁四条 125.2 × 15 mm 纸条，各在距桥端 15 mm 处折一次，加一个底垫。直坡坡度 6%，在板内落地。')

page('A public island and a living riverbank','Land Use & Environmental Planner   /   指出木桥、休憩座椅、护脚和雨水花园，解释谁会受益。')
figure('Silverville-Island.png',5.95,'Figure 2. The public walk bends between two seats. The two bridges have no vehicle lanes. The center joint divides the island for transport.')
para('A02, A03, A05 and A06 have 200 apartments and direct paths to the river walk. The other 100 apartments in A01 and A04 connect via nearby streets. Everyone can use both banks and the island for free. The island covers about 9,617 m². Its loop is about 317 m. Each footbridge has 3.84 m of clear width.','A break from traffic.')
para('Use small trees and low plants to shade rest areas and retain views. Leaves can intercept some pollutants. Shade and evapotranspiration can reduce heat. Test temperatures at matched sunny and shaded points, and check who can use the seats (EPA, 2026b).','Heat and air.')
para('Use short rock toes at selected bank reaches and at the upstream tip. Leave planted sections between them. A filter under rock can limit soil loss. Check for end scour and downstream erosion before extending the hard cover (Broads Authority, n.d.).','Erosion.')
para('Singapore’s Bishan–Ang Mo Kio Park gives its river room to spread during high flow. We borrow the idea of floodable open space. We would close low paths in unsafe water and need a flood study before claiming protection (PUB, n.d.).','A design precedent.')
zh('试验建议：两盘同坡、同土、同浇水量，一盘裸土，另一盘加植被和局部石脚。重复比较流失泥沙。记录实测结果后再作判断。')

page('Where will safe drinking water come from?','由北向南看 W0、农田 F1/F2、W1、微型核电候选地 E3 和 W2。先问邻城在哪里取水。')
para('The river flows south while the assumed wind blows north. Rain can carry nutrients and sediment from the northern fields into the river. Trace drainage after storms and ask the neighboring group whether we share a channel and where they draw water.')
heading('What changes when E3 moves downstream?')
para(f"The proposed microreactor site is in the southeast, downstream of the city center. The building edge is {setback('E3'):.1f} m from the mapped water. The outline only shows space on the model. Neither the distance nor the move establishes safety for downstream users.")
para('Westinghouse describes eVinci as needing no water for cooling or operation. That claim cannot settle local flood risk or prove reliable service (Westinghouse, n.d., DOE, 2026). Compare an inland site or change the energy mix if flood, access, licensing or source-water checks fail.')
grid([1.16,2.76,2.58],[
 ('Location','Proposed action','Decision before use'),
 ('W0, north','Investigate supply beyond the map. Check seasonal flow and land uses upstream.','Test raw and treated water. Confirm a backup source before choosing an intake.'),
 ('W1, below northern industry','Separate industrial runoff and contain spills. Sample below B3 and upstream of E3.','Notify the water operator and downstream users. Pause withdrawals when advised.'),
 ('W2, south edge','Propose joint water quality checks with neighbors downstream of E3, including after storms.','Agree on alerts, backup water and who confirms recovery.')])
heading('What the two rain gardens can do')
rain=base['goods']['rain']
assert math.isclose(rain['runoff'],DATA['addedPavement']*.03*(.90-.25))
assert math.isclose(rain['upperDeckArea'],sum(bridges[i]['w']*bridges[i]['d'] for i in ('T2','T5'))*(DATA['scale']/1000)**2)
assert math.isclose(rain['rampArea'],4*125*15*(DATA['scale']/1000)**2,abs_tol=.01)
assert math.isclose(rain['rampRunoff'],rain['rampArea']*.03*.9)
para(f"On {DATA['addedPavement']:,.0f} m² of new pavement, a 30 mm storm adds {rain['runoff']:.0f} m³ of runoff as the coefficient rises from 0.25 to 0.90. At 60 mm it adds {2*rain['runoff']:.0f} m³. Gross runoff at 30 mm is {rain['upperDeckRunoff']:.0f} m³ from upper decks and {rain['rampRunoff']:.0f} m³ from ramps. Keep these separate from the land increase. RG1 and RG2 could hold {rain['storageLimit']:.0f} m³ at 70% effective area and 0.15 m depth. Check drainage and infiltration. Keep industrial water out (EPA, 2026a, 2026c).")
para('Collect and treat sewage separately. No intake, treatment capacity or outfall permit has been verified.')
zh('W0 只指板外上游供水调查方向。W1 拟查北部工业区来水，W2 拟与邻城联测 E3 下游水质。南移仍有风险，雨水花园容积也不能证明防洪能力。')

page('Why would people choose to stay?','Economic & Community Development Planner   /   把住房、通勤、就业和免费休闲放在同一天里检验。')
para(f"From A01, the modeled walk to office B2 is {paths['ped']['A01']['B2'][0]:.1f} m. Reaching O01 on the western edge takes {paths['ped']['A01']['O01'][0]:.1f} m. The T1 station building is {paths['ped']['A01']['T1'][0]:.1f} m away, while the T1 bus stop is {paths['stops']['A01']['T1'][0]:.1f} m away. Check actual walking routes and travel costs with residents (EPA, 2026).")
heading('Give people choices throughout the day')
grid([1.32,2.71,2.47],[
 ('Time','Place and choice','What to measure'),
 ('Morning',f"The model assigns {office_share:.0%} of work trips to nine office buildings in proportion to footprint area times height.",'Check actual staffing and ask whether shift workers can catch the first service.'),
 ('After school','S1 and S2 share the west campus area. S3 and the east field serve the other bank.','Check school places, safe crossings and public hours at the fields.'),
 ('Evening','M01–M04 face passing walkers. The island offers quiet seats. Two hotels are proposed in phase one.','Compare evening footfall, vacancies and noise. Keep through traffic and loading outside the island.')])
heading('Can people afford to live near work?')
para('A mix of housing sizes makes choice possible. It does not prove affordability. Ask for local rent, utilities, income and travel costs. A household spending more than 30% of income on housing merits a closer look under a common U.S. measure (U.S. Census Bureau, 2024).')
para('For a teaching example, $900 a month including utilities on $3,000 income is 30%. At $1,200 it is 40%. Neither figure is a local rent quote. Check how much money remains for food and travel, and watch for displacement if waterfront prices rise.')
para('Keep both banks public, try a market by the shops and limit evening noise near homes. Check repeat visits and sales. More visitors alone cannot show that workers stayed. Five purple lines mark proposed T6 noise barriers beside homes. Keep the station and crossings clear. Measure train noise at A01 and east-bank homes before and after installation.','Our proposal.')
para('Track whether hospital and school posts stay filled, what workers pay for rent and travel, and how long vacant shops stay empty. Compare those measures before and after changes.','What could show that people stay?')
zh(f"A01 到 T1 站楼步行 {paths['ped']['A01']['T1'][0]:.1f} 米，到 T1 公交站牌 {paths['stops']['A01']['T1'][0]:.1f} 米。A04 到高中约 {paths['ped']['A04']['S3'][0]:.0f} 米。{station_note}，岗位分配为课堂假设。T6 住宅侧拟设五段声屏障，降噪效果待测。可选印 Silverville-NoiseScreen.pdf。")

page('How much growth can the city support?','住宅数量是给定条件。人口由户均人数决定。每一项服务的上限都取决于假设和服务目标。')
para('We keep 300 low-rise homes and 300 apartments. The baseline uses 4 people per detached house, 2.5 per townhouse and 2 per apartment. The higher case uses 5, 3 and 2.5. We round service needs up when sizing whole places.')
grid([2.8,1.14,1.14,1.42],[
 ('Indicator','Baseline','Higher case','Test limit'),
 ('Residents','1,650','2,050','Variable'),
 ('Indoor area per resident','29.4 m²','23.6 m²','25 m² goal'),
 ('Primary places required','141','175','150'),
 ('Water supply per day','297 m³','369 m³','330 m³'),
 ('Wastewater per day','237.6 m³','295.2 m³','255 m³'),
 ('19:00 electricity demand','2,000 kW','2,160 kW','1,850 kW'),
 ('Unserved energy per day','298.1 kWh','743.9 kWh','0 target')],num=(1,2,3))
heading('Averages hide overcrowding')
para('Assume two floors and 82% usable area in low-rise homes. A detached house has about 106.3 m² of usable space. That gives 26.6 m² each for four people but only 13.3 for eight. A townhouse has about 79.7 m². Apartments have about 64 m² each at 76% usable area, ten floors and five homes per floor.')
heading('Which limit matters first?')
para('With 17% school-age residents and half in primary school, 150 places imply about 1,764 residents. Under the same water assumptions, sewage capacity allows about 1,770 and drinking-water supply about 1,833. These are individual tests, not a certified population ceiling.')
para('Power already falls short at 1,650. Test a remedy first, then try 1,700 residents while keeping P6 open. At our space target this means 4, 3 and 2 people per home by type. Recheck the school gate, the dry season and a grid outage before approving more homes.')
para('If every hour must balance without storage or trade, the first binding hour is 18:00. Under this exact weather and load profile it supports only 1,268 residents. This is a test of the assumed power mix. It does not set the legal or physical size of the city.')
zh('计算例子：生活用水按每人每天 150 L，公共设施加 20%，污水按供水的 80% 回流。学位、处理能力和面积目标均为可调整的课堂设定。')

page('Could the floodplain grow our food?','北部上游农田 F1、F2 印在底图上，P6 仍是公共草地。先查农业面源污染，供货按零计。')
para(f"F1 in the northwest covers {farms['F1']['areaM2']:,.1f} m² and F2 in the northeast covers {farms['F2']['areaM2']:,.1f} m². The {farm_area:,.1f} m² upstream ({farm_area/10000:.5f} ha) includes working space. We credit no harvest toward food supplies. P6 remains a separate {DATA['reserveArea']:,.0f} m² public meadow.")
para('An alluvial plain can contain very different deposits. Fine material can retain water and nutrients. Sandy deposits can drain quickly. Low sites may waterlog. A landscape drawing cannot establish fertility or contamination (Driessen et al., 2001).')
heading('What would we test before planting?')
para('Check flood paths, past uses, soil contaminants and irrigation water. Fertilizer washed off many small areas can cause nonpoint source pollution downstream. Use soil tests to limit fertilizer, keep grass strips and check where runoff bypasses them after rain.')
para('If a field passes these checks, we could test a 24 × 24 m plot (20 × 20 mm on the board). Planting 30% leaves 172.8 m² of beds. A Laramie garden study reported 2.49 kg/m² per season (Conk & Porter, 2016). That rate would give about 430 kg before losses, or 215 kg at half the rate. Neither figure predicts a local harvest. We would weigh the crop and record water use.')
heading('Plan the supply route as well as the garden')
grid([1.33,2.55,2.62],[
 ('Supply','Baseline assumption','If deliveries stop for three days'),
 ('Dry food','660 kg/day. Stock of 5,000 kg.','3,020 kg remain before setting aside a reserve.'),
 ('Fresh food','1,485 kg/day. Usable cold stock of 3,200 kg.','A deficit of 1,255 kg even if refrigeration works.'),
 ('Emergency water','60 m³ held. At 15 L/person/day, 24.75 m³ per day (WHO, n.d.).','A deficit of 14.25 m³. Clinical and firefighting needs require separate allowances.')])
backup=paths['freight']['backup']
alternate=closure['freight']['backup']
para(f"Bring regular orders through the north entry to B1 and the east entry to M03. If the north entry is unavailable, the east entry to B1 is about {backup[0]:,.0f} m{via(backup)}, or {alternate[0]:,.0f} m{via(alternate)} if T2 also closes. Avoid school arrival times. Distances end at the board boundary.")
zh('只关闭北桥不等于全城断粮。断桥、外部配送中断和停电是可以分别改变的条件。')

page('Why the energy mix needs a backup','先看发电场址，再点开逐时供电。对照 12 时和 19 时，区分功率、能量与供电可靠性。')
grid([1.28,2.64,2.58],[
 ('Power source','Why here?','What could change it?'),
 ('E1 wind','Three turbines face the assumed southerly wind. Spacing along the east–west row is about 125 m.','Verify wind speeds, noise, wildlife use, wake and setbacks. A wind arrow does not predict output.'),
 ('E2 solar','Two southwest arrays share access with wind. Three southeast arrays add a separate field.','Test shadow and service clearances. Keeping fields separate also reserves access and reduces concentration.'),
 ('E3 nuclear','The east bank service road reaches the proposed site in the southeast. We test a steady supply share.','Check flood exposure, licensing and risks to downstream water users. Keep an inland alternative.'),
 ('E4 gas','Near G1 and the railway, dispatchable generation helps cover evening demand.','Check fuel delivery, noise, emissions and costs. Proximity to rail does not provide a fuel line.')])
para('Ground arrays cover 54,000 m² including spacing. At 28% module coverage and 0.20 kWp/m², the estimate is 3,024 kWp. The S3 roof adds about 31.8 kWp at 35% coverage. Sharing access can reduce duplication, but turbine shadows and safety clearances still matter (Barker et al., 2021, Tripp et al., 2022).')
heading('What happens when solar output falls?')
para('600 × 0.85 kW per home + 1,650 × 0.40 kW per resident + 830 kW for other users = 2,000 kW. Wind supplies 100 kW, solar zero, nuclear 800 kW allocated to the district and gas up to 950 kW. The gap is 150 kW. G1 can carry 2,500 kW in this test.')
para('At 18:00 the gap is 148.1 kW. Over the two hour-long intervals, 298.1 kWh is unserved despite about 8.24 MWh of unused clean potential that day. Our output and demand profiles are classroom assumptions.')
grid([2.00,1.48,1.49,1.53],[
    ('Modeled hour','Demand kW','Supply used kW','Shortfall kW'),
    *[(f"{h:02d}:00",f"{r['need']:,.1f}",f"{r['serving']:,.1f}",f"{r['missing']:,.1f}")for h in [12,18,19]for r in [base['electric']['rows'][h]]]],num=(1,2,3))
zh('先试把部分制冷提前到正午，再试电池和有条件互助。真实供需还要核对机组、线路、负荷与储能可用率。')

page('What can we offer our neighbors?','先保护本城必要服务，再协商分时交换。所有伙伴名称、接入能力与成交数量都须双方确认。')
para('Our strongest offer is a time window. On our sample day, after local demand, the proposed tie could support an offer of up to 350 kW from 09:00 to 16:00. Seven hours would deliver at most 2.45 MWh. No currency value or agreement is assumed.')
grid([1.25,2.54,2.71],[
 ('Issue','Our offer','What we need to ask'),
 ('Power','Report hourly surplus and available line capacity. Reduce the offer when sunlight falls.','Could you deliver 148.1 kW from 18:00 to 19:00 and 150 kW the following hour? What if both cities are short?'),
 ('Food','Combine orders and coordinate deliveries through B1 and the east-side shops.','Could a supplier reroute 0.8 tonnes a day during disruption? Confirm cold storage and road access.'),
 ('Travel','Schedule freight away from schools and offer timed transfers at T1.',f"Can the train take {math.ceil(roads['journeys']['railWave'])} additional riders in the busiest 15 minutes, after through passengers?"),
 ('Water','Share storm warnings, control industrial runoff and report incidents.','Are we on the same channel? Identify intakes and the point of contact before an emergency.')])
heading('What four real places teach us')
para('Austin Energy makes ice or chilled water at night to reduce daytime cooling demand. We would test midday pre-cooling instead. Shifting 100 kWh out of each of the two short hours reduces our daily gap to 98.1 kWh (Austin Energy, n.d.).')
para('Kapolei is rated at 185 MW and 565 MWh, a nominal ratio of 3.05 hours (Hawaiian Electric, n.d.). Fremont equipped three fire stations with emergency microgrids (Gore, 2019). Our own 800 kWh, 300 kW test reserves 35% of both for C4. At 60 kW and about 95% discharge efficiency, a full reserve lasts about 4.4 hours.')
para('Burlington’s 2026 purchase agreements distinguish energy, capacity and credits. Ask our partners for hourly terms. Count reserved hospital energy only once (Burlington Electric Department, 2026).')
zh('实际结算受本地需求、G1、联络线和对方可用量共同约束。模型在未签约情景下将互供记为零。')

page('Energy evidence for Q1–5','正式展示依题序准备。这里是待核对的提纲。引用资料需说明地区、年份、单位，并由每位同学亲自复核。')
heading('Q1. Who contributed, and when?')
para('James Blyth generated electricity from wind in Scotland in the 1880s. Bell Labs researchers Chapin, Fuller and Pearson demonstrated a practical silicon solar cell in 1954. Fermi’s team demonstrated a controlled chain reaction in 1942. William Hart drilled an early gas well in New York in 1821 (University of Strathclyde, n.d., DOE, n.d. and 2023, EIA, n.d.).')
heading('Q2. What work does each source do?')
para('Wind drives a rotor and generator. Photovoltaic cells produce direct current that an inverter converts to alternating current. Nuclear fission and burning gas produce heat. Electricity runs motors, trains and heat pumps. Gas can also heat buildings directly.')
heading('Q3. How did their functions change?')
para('Windmills once drove pumps directly. Solar cells now serve rooftops and large arrays. Nuclear power advanced from demonstration to grid supply. Gas evolved from lighting and heating to power plants that can recover exhaust heat.')
heading('Q4. What do customers and generators pay?')
para('At the U.S. residential average of 17.23 cents/kWh in 2025, 800 kWh costs $137.84. That is about $0.0000479 per kJ or $0.0000505 per Btu. The plant examples below use 2023 dollars (EIA, 2024, Table 1-2 and 2026a, Table 2.4).')
grid([2.43,1.12,1.58,1.37],[
 ('Utility-scale example','Build $/kW','Fixed $/kW/year','Variable $/MWh'),
 ('Onshore wind','1,489','33.06','0.00'),('Tracking solar PV','1,502','20.23','0.00'),('Large nuclear plant','7,861','156.20','2.52'),('Gas combined cycle','921','15.51','3.33')],num=(1,2,3),size=10.5)
heading('Q5. Which is more efficient at the same task?')
para('For 1 kWh, comparing heat rates of 6,226 Btu for combined-cycle gas and 8,638 for coal gives efficiencies of 54.8% and 39.5%. The difference is 15.3 percentage points. Annual capacity factor answers a different question (EIA, 2024, 2026b, 2026c).')
zh('示例电站成本不含项目融资与全部燃料费用。大型核电造价不能当微型核电报价。')

page('Energy evidence for Q6–11','口头讲解要指向实体模型。举例后返回银溪，讲清哪项证据会改变选择。')
heading('Q6. Where would each technology fit?')
para('Point to E1 in the open south, E2 on low-shade land, E3 at the proposed downstream site in the southeast and E4 by G1. Wind needs a suitable measured resource. Solar needs unshaded area. Gas needs a fuel connection. Nuclear needs a qualified site and review.')
heading('Q7. Which environmental benefits are supported?')
para('Historical life-cycle medians in g CO₂e/kWh were about 11 for onshore wind, 48 for utility solar, 12 for nuclear and 490 for combined-cycle gas, compared with 820 for pulverized coal. The actual benefit depends on what generation is displaced (Schlömer et al., 2014, Table A.III.2).')
heading('Q8. What are the costs to people and nature?')
para('Check turbine noise and wildlife risk, panel land use and runoff, nuclear waste and long-term oversight, and gas combustion and upstream methane. Monitor habitats, protect water and plan equipment recovery. Estimate the cost and residual impact of each measure.')
heading('Q9. What might change next?')
para('Investigate recyclable turbine blades, tandem solar modules, prototype microreactor testing and gas plants with carbon capture. Separate demonstrated results from future claims. The model assigns no extra output for these research ideas (NREL, 2024, 2025, DOE, 2026, EIA, 2024).')
heading('Q10. Why keep using these sources?')
para('Wind and sunlight can displace fuel purchases. Firm generation can cover hours when they are scarce. Gas may supply flexibility but adds emissions. Compare alternatives on reliability, affordability and life-cycle impact before extending any contract.')
heading('Q11. Why this portfolio in Silverville?')
para('It lets us test a real conflict between land use, clean supply and time of demand. A shared battery can cover the modeled ordinary-day deficit if charged. With weak sun, no wind and E3 unavailable at the evening peak, the split-storage and pre-cooling test still leaves about 3.64 MWh unserved. We need a fallback.')
zh('参考项目资料夹中的 energy.md 和 sources.md 逐题核对。四种能源各讲多深，请在短会上获得老师意见。')

page('Q12 and the two-person review','三种职业视角贯穿同一张图。两个人共同研究、试排、核对和讲解，个人部分只填真实经历。')
para('Both students work across the whole model. We propose switching speakers between questions so that each can explain a choice and check the other’s evidence. Confirm how the teacher wants the three role lines on the contract completed.')
heading('Q12a. Each student has one minute')
grid([1.6,2.45,2.45],[
 ('Personal notes','Student A','Student B'),
 ('AI assistance','What suggestion did I examine?','Which part of the model or explanation did I question?'),
 ('Verification','Source, table or measurement I checked privately:','Calculation or comparison I repeated myself:'),
 ('Judgment','One idea I changed or rejected and why:','One useful AI suggestion and one limitation I found:')],size=11)
para('Keep a dated record of one research choice, one physical contribution and one revision per person. Use your own words. The final reflection should describe what you actually did.')
heading('Q12b. Three ways to question the same plan')
grid([1.5,2.39,2.61],[
 ('Viewpoint','Prompt for the discussion','Evidence to point to'),
 ('Transportation and infrastructure','Would a family find this trip efficient, sustainable and easy to follow?','Trace A03 to C1, then close T2. Check the hospital detour, bus service and school bays.'),
 ('Land use and environment','Where can people cool down, breathe cleaner air and relax?','Point to the public walk, the planted banks and the island. Explain one flood or pollution risk.'),
 ('Economy and community','How could a worker afford to stay while businesses have enough customers?','Compare one household budget, walking access, school places and the trigger for building on P6.')])
heading('Before leaving the meeting')
para('Record what the teacher approves, one unresolved question and the evidence each student will check next. Preserve Q1–11 in order for the 15–20 minute presentation, followed by individual reflections and role questions.')
zh('项目书第 3–4 页为题序，第 4–7 页为评分，第 8–10 页为职业任务与 AI 规则。三项职业不是三名成员。')

page('References for site and community decisions','点击文献题名打开原文。场地数值取自银溪首期方案，引用案例只说明原理。')
cite('Broads Authority. (n.d.).','Stabilisation options','https://www.broads-authority.gov.uk/planning/planning-permission/broads-planning-guides/river-bank-stabilisation/stabilisation-options','See Bank toe protection.')
cite('Conk, S. J., & Porter, C. M. (2016).','Food gardeners’ productivity in Laramie, Wyoming: More than a hobby','https://doi.org/10.2105/AJPH.2016.303108','American Journal of Public Health, 106(5), 854–856.')
cite('Driessen, P., Deckers, J., Spaargaren, O., & Nachtergaele, F. (Eds.). (2001).','Lecture notes on the major soils of the world','https://www.fao.org/4/y1899e/y1899e07.htm','Food and Agriculture Organization of the United Nations.')
cite('Federal Emergency Management Agency. (2020, July 7).','Critical facility','https://www.fema.gov/about/glossary/critical-facility')
cite('Federal Highway Administration. (n.d.).','Appendix: Sample methodologies',srcs[5]['url'],'See the equation for signalized arterials.')
cite('Federal Highway Administration. (2002).','Shallow foundations','https://www.fhwa.dot.gov/engineering/geotech/pubs/010943.pdf','GEC 6, Chapters 3–4. Site investigation concepts only.')
cite('Northern Power Systems. (n.d.).','NPS 100C-21, Class II/A',srcs[7]['url'],'Product brochure, p. 2. Turbine geometry and rating reference.')
cite('PUB, Singapore’s National Water Agency. (n.d.).','Bishan–Ang Mo Kio Park','https://www.pub.gov.sg/-/media/Images/Feature/Content-Pages/Resources/Publications/Pdfs/BishanPark.pdf','See River Revitalisation.')
cite('Ryder, P. D. (1996).','Ground water atlas of the United States: Oklahoma, Texas','https://pubs.usgs.gov/ha/ha730/ch_e/E-text1.html','U.S. Geological Survey, HA 730-E. Alluvial aquifers along major streams.')
cite('U.S. Census Bureau. (2024, September 12).','Nearly half of renter households are cost-burdened, proportions differ by race','https://www.census.gov/newsroom/press-releases/2024/renter-households-cost-burdened-race.html','CB24-150.')
cite('U.S. Environmental Protection Agency. (2026, January 26).','About smart growth','https://www.epa.gov/smartgrowth/about-smart-growth')
cite('U.S. Environmental Protection Agency. (2026a, July 6).','Assess, plan, and protect source water','https://www.epa.gov/sourcewaterprotection/assess-plan-and-protect-source-water')
cite('U.S. Environmental Protection Agency. (2026b, May 15).','Benefits of trees and vegetation','https://www.epa.gov/heatislands/benefits-trees-and-vegetation')
cite('U.S. Environmental Protection Agency. (2026c, March 1).','Stormwater discharges from industrial activities','https://www.epa.gov/npdes/stormwater-discharges-industrial-activities')
cite('World Health Organization. (n.d.).','Humanitarian emergencies',srcs[4]['url'],'Water, sanitation and health.')
heading('Our classroom materials and calculations')
para('Unit 6 Powerville Project 2026–27, pp. 1–10. Class slides 12–13 give relative positions and flow directions. Silverville’s Phase 1 plan supplies the geometry. Open Capacity to edit inputs or export the hourly and route tables. District boundaries do not establish real flood levels or utility service.',style='Caption')

page('References for power and city cases','Q1–11 的逐题原文定位、单价换算与局限见 scratch 中的 energy 和 sources 两份笔记。')
cite('Austin Energy. (n.d.).','District energy and cooling',srcs[1]['url'])
cite('Barker, A., Bhaskar, P., Anderson, B., & Eberle, A. (2021).','Potential infrastructure cost savings at hybrid wind plus solar PV plants','https://www.osti.gov/biblio/1836656','National Renewable Energy Laboratory, sections 2.3 and 3.2.')
cite('Burlington Electric Department. (2026, June 1).','New hydroelectricity power purchase agreements',srcs[3]['url'])
cite('Gore, V. (2019).','Solar emergency microgrids for Fremont fire stations',srcs[2]['url'],'California Energy Commission, CEC-500-2019-054.')
cite('Hawaiian Electric. (n.d.).','Power facts',srcs[0]['url'],'Oahu, Kapolei Energy Storage.')
cite('National Renewable Energy Laboratory. (2024, August 22).','NREL advances method for recyclable wind turbine blades',from_md('sources','method for recyclable'))
cite('National Renewable Energy Laboratory. (2025, January 9).','Improving tandem efficiency can lower solar photovoltaic module cost per watt',from_md('sources','improving tandem'))
cite('Schlömer, S., Bruckner, T., Fulton, L., Hertwich, E., McKinnon, A., Perczyk, D., Roy, J., Schaeffer, R., Sims, R., Smith, P., & Wiser, R. (2014).','Annex III: Technology-specific cost and performance parameters',from_md('sources','ipcc_wg3'),'In Climate change 2014: Mitigation of climate change. IPCC, Table A.III.2.')
cite('Tripp, C., Guittet, D., King, J., & Barker, A. (2022).','A simplified, efficient approach to hybrid wind and solar plant site optimization','https://wes.copernicus.org/articles/7/697/2022/','Wind Energy Science, 7, 697–713.')
cite('University of Strathclyde. (n.d.).','Papers of James Blyth',from_md('sources','Papers of James Blyth'))
cite('U.S. Department of Energy. (n.d.).','The history of solar',from_md('sources','solar_timeline'))
cite('U.S. Department of Energy. (2023, December 20).','7 moments in December that changed nuclear energy history',from_md('sources','7-moments'))
cite('U.S. Department of Energy. (2026, September 16).','Westinghouse eVinci microreactor achieves criticality milestone',from_md('water-energy','criticality-milestone'))
cite('U.S. Energy Information Administration. (n.d.).','Natural gas timeline',from_md('sources','timelines/natural-gas'))
cite('U.S. Energy Information Administration. (2024).','Capital cost and performance characteristics for utility-scale electric power generating technologies',from_md('sources','capital_cost_AEO2025'),'Table 1-2.')
for i,(suffix,code,part) in enumerate([('a','02_04','2.4. Retail electricity prices'),('b','04_08_a','4.08.A. Fossil fuel capacity factors'),('c','04_08_b','4.08.B. Non-fossil capacity factors')]):
    cite('U.S. Energy Information Administration. (2026'+suffix+').','Electric power annual, Table '+part,from_md('sources','epa_'+code+'.html'))
cite('Westinghouse Electric Company. (n.d.).','eVinci microreactor',from_md('water-energy','/innovation/evinci-microreactor'),'See Environmental Benefits.')

doc.save(dst)
print(dst,len(doc.paragraphs),'paragraphs',len(doc.tables),'editable tables',len(doc.inline_shapes),'images')
