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
from plan import OUT, ROOT, TEMP, FOOT, WATER, TRAILS, DATA, LineString

DRAFT=ROOT/'docs/planning/scratch'
dst=Path(sys.argv[1]) if len(sys.argv)>1 else OUT/'Silverville-Scratch.docx'
snap=json.loads((TEMP/'snapshot.json').read_text(encoding='utf8'))
routes=json.loads((TEMP/'routes.json').read_text(encoding='utf8'))
srcs=json.loads((Path(__file__).parent/'sources.json').read_text(encoding='utf8'))
base=snap['snapshots']['base'];grow=snap['snapshots']['growth']
assert base['land']['pop']==1650 and abs(base['electric']['total']['missing']-298.1)<.01
assert abs(routes['paths']['open']['ped']['A03']['C1'][0]-325.6)<.01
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
para('We want a family on either bank to reach school, work and a quiet place by the river. We would keep the island car-free and the banks public. Before adding more buildings, we need a credible plan for evening power and clean water.')
figure('Silverville-Desk.jpg',5.82,'Figure 1. Digital preview of the two boards at 1:1,200. The A4 sheet and ruler show their size. A physical fit check is still needed.')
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
para('A gentle slope can reduce the amount of cutting and filling needed to join streets. It can also slow drainage. We follow the bank where the river bends and use a diagonal street to reach the station. We keep critical access to the hospital under review.','Planning response.')
heading('Investigations before choosing a foundation')
grid([1.43,2.43,2.64],[
  ('Check','Evidence to collect','What would change the plan?'),
  ('Flood exposure','Survey levels on both banks and approach roads. Obtain modeled flood levels and a local flood map.','Move sensitive uses or change their access if roads or entrances flood. Set floor elevations with local requirements.'),
  ('Wet or soft soils','Compare boreholes or cone tests, seasonal groundwater and lab tests for strength and settlement.','Loose sand or compressible silt could warrant relocation, ground treatment or a different foundation.'),
  ('Bank retreat','Measure erosion at bends and bridge approaches. Compare bank sections after storms.','Retreat or change the bank treatment if scour reaches paths or foundations.')])
heading('How far from water? How deep underground?')
para('The nearest edges of A02, A03, A05 and A06 lie 35.1, 38.2, 46.0 and 41.9 m from the mapped river. Hospital C4 is 90.8 m away. These horizontal distances cannot tell us the flood level or the depth of a footing.')
para('Setbacks depend on mapped hazards and local rules. Foundation depth depends on loads, soil layers, groundwater, settlement and scour. We have no basis for choosing a depth in metres. See Ryder (1996), FHWA (2002) and FEMA (2020).')
para('Compare two transparent trays with equal slopes and water volumes, one sandy and one with finer soil. Measure drainage time and retained water. This can illustrate infiltration. Only site-specific fieldwork could establish foundation conditions.','Small classroom check.')
zh('在图上只量了楼边至水线。高水位、法定退距、基础埋深均未确定。若地层软弱或医院通道被淹，优先换址再比较工程方案。')

page('How a school trip changes the road plan','Transportation & Infrastructure Planner   /   从住户到校门，再看家长上班，按单向最忙时段查瓶颈。')
para('The mayor’s question is whether the city is efficient and easy to navigate. Our first test is a parent who drops a child off on the way to work. All journeys here are modeled examples.')
grid([1.56,2.36,2.58],[
 ('Trip','Route on the board','What we learn'),
 ('D112 to S1','Drive 801.3 m west via T5 to K1. Walk 62.8 m from the bay to school.','About 7 minutes to the school gate in the model. Walking all the way takes about 11 minutes.'),
 ('K1 to work','The same driver continues 650.4 m via T2 to B3. The two car legs total 1,451.7 m.','Count this chain once. The parent does not start again from D112. A direct work trip would be 395.6 m.'),
 ('A03 to C1','Walk 325.6 m via the island. The driving route uses T5 and covers 335.8 m.','About 4.3 minutes on foot versus 6.8 minutes by car with a parking allowance.'),
 ('A02 to C4','With T2 open, the drive is 369.6 m. With T2 closed, it is 685.9 m via T5.','The extra 316.3 m shows why the south crossing matters for hospital access.')])
heading('Which part fills up first?')
para('T2 and T5 each have two lanes per direction. Our 18 m cross section allocates 13.2 m to four lanes, 1.2 m to buffers and 3.6 m to two footways. T3 is for walking only.')
para('For one approach, 2 × 1,900 × 0.85 × 0.42 gives about 1,357 car equivalents per hour. The signal limits flow before the bridge deck does. The green share and adjustment are assumptions using an FHWA capacity method.')
para('In a heavier traffic test, the busiest direction reaches about 78% of its limit. K1 gets 51 cars in 15 minutes but can serve only about 41. Stagger school arrivals and count the queue before adding lanes.')
para('For A03 to City Hall, walking takes 4.3 minutes. The bus option takes 11.1 minutes including walking and waiting. A short distance to a stop alone cannot prove the bus is convenient.','Check the timetable.')
zh('程序把道路在路口、站点和入口处分段，计算最短路。步速按 4.5 km/h，公交候车按半个班距。没有实测起点终点、红灯等待或排队回堵。')

page('A public island and a living riverbank','Land Use & Environmental Planner   /   指出木桥、休憩座椅、护脚和雨水花园，解释谁会受益。')
figure('Silverville-Island.png',5.95,'Figure 2. The public walk bends between two seats. The two bridges have no vehicle lanes. The center joint divides the island for transport.')
para('A household without a river view can still walk along either bank, cross for free and sit under trees. The island covers about 9,617 m². Its loop is about 317 m. Two footbridges have about 3.84 m of clear width each.','A break from traffic.')
para('Use small trees and low plants to shade rest areas and retain views. Leaves can intercept some pollutants. Shade and evapotranspiration can reduce heat. Test temperatures at matched sunny and shaded points, and check who can use the seats (EPA, 2026b).','Heat and air.')
para('Use short rock toes at selected bank reaches and at the upstream tip. Leave planted sections between them. A filter under rock can limit soil loss. Check for end scour and downstream erosion before extending the hard cover (Broads Authority, n.d.).','Erosion.')
para('Singapore’s Bishan–Ang Mo Kio Park gives its river room to spread during high flow. We borrow the idea of floodable open space. We would close low paths in unsafe water and need a flood study before claiming protection (PUB, n.d.).','A design precedent.')
zh('试验建议：两盘同坡、同土、同浇水量，一盘裸土，另一盘加植被和局部石脚。重复比较流失泥沙。记录实测结果后再作判断。')

page('Where will safe drinking water come from?','先区分水流方向、取水点、工业雨水、生活污水和净水。沿 W0、E3、W1、W2 指图。')
para('The river flows south. Wind blows north. A spill carried by runoff could move downstream even on a day when air pollutants travel north. We need to ask the southeast group whether our waterways connect and where they draw water.')
heading('Two alternatives for E3')
para('Our model puts a proposed microreactor in the northern industrial area, with about 86 m from the building edge to the mapped water. This distance describes the drawing. It cannot establish a safe setback. Westinghouse says its eVinci design requires no water for cooling or operation. An experiment does not demonstrate reliable commercial service (Westinghouse, n.d., DOE, 2026).')
para('Keeping E3 near existing industrial access separates it from the central park. An inland site could reduce contact with floodwater but may require new access and transmission. We would move it or revise the energy mix if flood, licensing, access or source-water checks fail.')
grid([1.16,2.76,2.58],[
 ('Location','Proposed action','Decision before use'),
 ('W0, beyond the north edge','Investigate an upstream source. Map the catchment, seasonal flow and upstream land uses.','Confirm water quality, treatment, testing and a backup source. Upstream water can still be polluted.'),
 ('W1, below industry','Keep industrial drainage separate. Contain spills and arrange monitoring before residential reaches.','Pause affected withdrawals when advised. Alert the water operator and downstream groups.'),
 ('W2, south edge','Share water-level and quality reports before and after storms.','Agree contacts, alternative water, notification triggers and who verifies recovery.')])
heading('What the two rain gardens can do')
para('With 4,366 m² of extra hard surface, 30 mm of rain and a runoff coefficient change from 0.25 to 0.90, extra runoff is about 85 m³. RG1 and RG2 together could hold up to 93 m³ at 70% effective area and 0.15 m depth. A 60 mm storm could add 170 m³. Check actual drainage and infiltration. Keep industrial water out (EPA, 2026a, 2026c).')
para('An upstream intake would still need source assessment, treatment, monitoring and a safe fallback. Keep sanitary sewage on a separate collection and treatment route. No intake, treatment capacity or outfall permit has been verified.')
zh('W0 是板外调查方向，W1 和 W2 为建议核查点。取水前须调查，净化后须检测。两个雨水花园的几何容积不代表防洪能力。')

page('Why would people choose to stay?','Economic & Community Development Planner   /   把住房、通勤、就业和免费休闲放在同一天里检验。')
para('Imagine a nurse leaving A05. The modeled walk to C4 is 210 m, about 2.8 minutes before crossings and stairs. After a shift the nurse could meet a friend at a shop or sit by the river without buying anything. We would test this access with actual staff before assuming the route works (EPA, 2026).')
heading('Give people choices throughout the day')
grid([1.32,2.71,2.47],[
 ('Time','Place and choice','What to measure'),
 ('Morning','T1 connects to the station district. B2 and eight other office buildings support nearby jobs.','Count arrivals and ask whether shift workers can catch the first service.'),
 ('After school','S1 and S2 share the west campus area. S3 and the east field serve the other bank.','Check school places, safe crossings and public hours at the fields.'),
 ('Evening','M01–M04 face passing walkers. The island offers quiet seats. Two hotels are proposed in phase one.','Compare evening footfall, vacancies and noise. Keep through traffic and loading outside the island.')])
heading('Can people afford to live near work?')
para('A mix of housing sizes makes choice possible. It does not prove affordability. Ask for local rent, utilities, income and travel costs. A household spending more than 30% of income on housing merits a closer look under a common U.S. measure (U.S. Census Bureau, 2024).')
para('For a teaching example, $900 a month including utilities on $3,000 income is 30%. At $1,200 it is 40%. Neither figure is a local rent quote. Check how much money remains for food and travel, and watch for displacement if waterfront prices rise.')
para('Keep public access on both banks. Try a small market on the commercial side, limit evening noise beside homes, and check whether returning visitors support existing shops. A higher visitor count alone cannot show that new workers stayed.','Our proposal.')
para('Track whether hospital and school posts stay filled, what workers pay for rent and travel, and how long vacant shops stay empty. Compare those measures before and after changes.','What could show that people stay?')
zh('首期保留九栋办公和两家酒店。观察上座率、岗位、房租和通勤后再讨论扩建，不默认将暂缓楼栋全部补回。')

page('How much growth can the city support?','住宅数量是给定条件。人口由户均人数决定。每一项服务的上限都取决于假设和服务目标。')
para('The model keeps all 600 homes. The baseline uses 4 people in each detached house, 2.5 per townhouse on average and 2 per apartment. The higher case uses 5, 3 and 2.5. We round service needs up when sizing whole places.')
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

page('Could the floodplain grow our food?','洪泛区可能有农业价值，但不能把低地、肥沃土壤和安全可食用混为一谈。')
para('An alluvial plain can contain very different deposits. Fine material can retain water and nutrients. Sandy deposits can drain quickly. Low sites may waterlog. A landscape drawing cannot establish fertility or contamination (Driessen et al., 2001).')
heading('Two choices for P6')
para('Keep the full 9,331 m² as public meadow in phase one. Before changing its use, survey flood paths, historic uses, soil texture, contaminants, drainage and irrigation water. Keep food plots out of polluted runoff routes. Relocate the trial if safe growing conditions cannot be demonstrated.')
para('For a reversible trial, mark a 24 × 24 m area, 20 × 20 mm on the board. With paths and teaching space, assume 30% is planted. That leaves 172.8 m² of beds. A garden study in Laramie reported about 0.51 lb/ft², or 2.49 kg/m² per season (Conk & Porter, 2016).')
para('At that borrowed yield, a season gives about 430 kg before losses. At half the yield it gives 215 kg. Against 1,485 kg of fresh food a day, the larger estimate covers only about 0.08% of a year. Its strongest case is education and community use.')
heading('Plan the supply route as well as the garden')
grid([1.33,2.55,2.62],[
 ('Supply','Baseline assumption','If deliveries stop for three days'),
 ('Dry food','660 kg/day. Stock of 5,000 kg.','3,020 kg remain before setting aside a reserve.'),
 ('Fresh food','1,485 kg/day. Usable cold stock of 3,200 kg.','A deficit of 1,255 kg even if refrigeration works.'),
 ('Emergency water','60 m³ held. At 15 L/person/day, 24.75 m³ per day (WHO, n.d.).','A deficit of 14.25 m³. Clinical and firefighting needs require separate allowances.')])
para('Bring regular orders through the north entry to B1 and the east entry to M03. If the north entry is unavailable, the east entry to B1 is about 783 m via T2, or 1,042 m via T5 if T2 also closes. Avoid school arrival times. Distances end at the board boundary.')
zh('只关闭北桥不等于全城断粮。断桥、外部配送中断和停电是可以分别改变的条件。')

page('Why the energy mix needs a backup','先看发电场址，再点开逐时供电。对照 12 时和 19 时，区分功率、能量与供电可靠性。')
grid([1.28,2.64,2.58],[
 ('Power source','Why here?','What could change it?'),
 ('E1 wind','Three turbines face the assumed southerly wind. Spacing along the east–west row is about 125 m.','Verify wind speeds, noise, wildlife use, wake and setbacks. A wind arrow does not predict output.'),
 ('E2 solar','Two southwest arrays share access with wind. Three southeast arrays add a separate field.','Test shadow and service clearances. Keeping fields separate also reserves access and reduces concentration.'),
 ('E3 nuclear','A northern, low-profile concept tests a steady supply share. It is near industry and away from the main park.','Review flood, safety and licensing constraints. Do not assume the river is a cooling supply.'),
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
 ('Travel','Schedule freight away from schools and offer timed transfers at T1.','Can the train take about 62 additional riders in the busiest 15 minutes, after through passengers?'),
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
para('Point to E1 in the open south, E2 on low-shade land, E3 in the proposed northern industrial area and E4 by G1. Wind needs a suitable measured resource. Solar needs unshaded area. Gas needs a fuel connection. Nuclear needs a qualified site and review.')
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
