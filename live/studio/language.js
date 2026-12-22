// One dictionary covers the live controls, embedded A2 tool and map annotations.
const messages = {
  '银溪自北向南。上游分布 F1、F2 两块农田，南端下游为 E3。两岸保留公共步道、草甸和湿地。':'Silver Creek flows south past farms F1 and F2 to the proposed E3 site downstream. Both banks retain public paths, meadows and wetlands.',
  '两桥上下各 4 车道，四端接地。两条公交线各有 5 对站点。按地块中心沿模型路网到最近公交站计算，600 户在 400 m 内，500 m 内为 600 户。':'Both bridges have four lanes per deck and connect to streets at both ends. All 600 homes have a modelled walking route of up to 400 m to a stop on the two bus lines.',
  '规划对照':'Compare plans','布局对照 (V)':'Compare plans (V)','规划对照与实景机位':'Compare plans and live views',
  '返回三维城市':'Back to the city','实景机位':'Live views','住宅与办公调整前后':'Homes and offices before and after',
  '两岸住宅':'Riverfront homes','A03 望河':'View from A03','滨河办公':'Waterfront offices','上游农田':'Upstream farms',
  '图解':'Explain','桥梁与隔音图解':'Bridge and rail diagrams',
  '北桥立交':'North ramps','南桥立交':'South ramps','铁路隔音':'Rail barriers',
  '北双层桥':'North bridge','南双层桥':'South bridge','下游核电':'Nuclear site',
  '精修巡览':'Detail tour','建筑特写':'Detail views','精修':'Detail','原景':'Base',
  '切换精修层 (U)':'Toggle details (U)','建筑与场景精修':'Architecture & scenery',
  '下一处特写 (K)':'Next view (K)','上一处特写 (Shift + K)':'Previous view (Shift + K)',
  '上一处特写':'Previous detail view','下一处特写':'Next detail view','选择特写':'Choose a view',
  '分类高亮':'Highlight by use','建筑分类高亮':'Highlight by use','建筑分类高亮 (C)':'Highlight by use (C)',
  '公交出行':'Transit','供电压力':'Energy','傍晚供电缺口':'Evening shortfall',
  '1 h · 假设情景':'1 h · Illustrative scenario','负荷':'Demand','本地光伏':'Local PV',
  '区域风电':'Wind imports','区域核电':'Nuclear imports','区域燃气':'Gas imports',
  '模拟 G1 断电':'Simulate G1 outage','恢复初始值':'Reset scenario',
  '三种区域电源同时断开。医院备用时长未知。':'All three external sources are offline. Hospital backup time is unknown.',
  '调节燃气实供量。即使足额供应，仍缺 150 kWh。':'Adjust gas delivery. Even full output leaves a 150 kWh deficit.',
  '四种电源为风、光、微核和天然气。此处试算区域购电经 G1 接入的一个傍晚小时，未计储能、备用和第二馈线。':'The city shows wind, solar, micro nuclear and gas. This one-hour scenario models evening imports via G1, without storage, reserves or a second feeder.',
  '雨后街景':'After rain','摄影集':'Photos','上一张':'Previous','下一张':'Next',
  '进入这个机位':'Explore this view','北桥拱廊':'The arcade','北岸书店':'The bookshop',
  '下载原图':'Download original','查看原尺寸':'Actual size','适应窗口':'Fit to window',
  '全部机位':'All views',
  '蓝调时刻':'Blue hour','雨棚下':'Under the awning','街对面':'Across the road','河岸散步':'River walk',
  '联排小街':'The terraces','北桥入口':'North crossing',
  '晚班城铁':'Last train','银溪暮色':'Silver Creek','版画橱窗':'The print room',
  '沿街长椅':'The street bench','街角单车':'Two wheels','露台早餐':'Breakfast on the terrace',
  '橱窗里的藏书':'Under glass','河漫滩湿地':'Floodplain wetland','平原上的城市':'Across the plain',
  '橱窗前':'Window shopping','咖啡时间':'Coffee break','分类回收':'Sort and recycle',
  '河畔小憩':'By the bandstand','等候 6A 路':'Waiting for the 6A','窗边暖光':'Window light',
  '搭建版':'Build','成品版':'Finished','打印底图':'Print','建筑图例':'Legend','显示全部':'Show all',
  '搜索类别或编号，如 A01':'Search by category or ID','搭建清单':'Cut list','双 A2 底板':'Two A2 boards',
  '标注':'Labels','电网':'Grid','全图':'Fit','拖动平移　右键旋转':'Drag to pan · Right-drag to orbit',
  '打印底图与图例':'Print plan and key','左板':'West','右板':'East',
  '两张 A2 竖放并排，整板宽 84 cm，深 59.4 cm。按':'Place two portrait A2 sheets side by side (84 × 59.4 cm). Print at',
  '100% 实际大小':'100% scale','单面打印，量准图上的 50 mm 标尺。':'on one side. Check the 50 mm scale bar.',
  '只裁打印纸，左页右边和右页左边各裁 6 mm。沿中缝拼合，两侧各留 6 mm，再贴到底板上。':'Trim 6 mm off each inner paper edge. Align at the seam with a 6 mm outer margin on either side.',
  'A2 定位底图':'A2 plan','A4 图例、下料表与标牌':'A4 key, cuts and signs','2 页 PDF':'2-page PDF',
  '查看与搭建':'Using the model','平移与缩放':'Pan and zoom','转动沙盘':'Orbit','恢复全图':'Fit board',
  '切换版本':'View','搜索':'Search','拖动和滚轮，触屏双指缩放':'Drag and scroll, or pinch',
  '右键拖动，或按住 Shift 拖动':'Right-drag or Shift-drag','Home 键，或点「全图」':'Home or Fit',
  '1 搭建版，2 成品版':'1 Build, 2 Finished','按 / 键，输入 Apartments 或 A01':'Press / and enter Apartments or A01',
  '点图例或地图上的一栋楼，就能圈出同类。搜索支持中英文和编号。再次点选图例、点空地或按 Esc 可取消。':'Select a category or building to highlight its group. Search in either language or by ID. Click empty space or press Esc to clear.',
  '切换搭建版和成品版会保留当前镜头与选区。点清单中的编号可放大查看位置。双击地图也能放大。':'Switch views without losing the camera or selection. Select an ID or double-click to zoom.',
  '两张板沿长边拼合。坐标从整板左上角量起，向右为 X，向下为 Y。底图比例 1∶1800，楼体宽深和高度按手工材料简化。':'Join the long edges. Measure X right and Y down from the upper left. The 1:1800 plan uses simplified block dimensions.',
  '住宅合计 600 户。两岸绿带、河心岛和两座公园可用五片绿色材料，球场直接画在底板上。水向南流，风向北吹。':'600 households. Use five green pieces for the riverbanks, island and parks. Draw the fields. Water flows south and wind blows north.',
  '全部建筑与设施':'All facilities','两张板':'Both panels','导出 CSV':'Export CSV','联排按整段下料':'Group townhome strips',
  '类别':'Type','底板':'Panel','宽 × 深 × 高':'W × D × H','中心 X / Y':'Center X / Y','排号':'Row',
  '户数':'Homes','分户顺序':'Unit order','单位 mm。中心坐标从整板左上角量起。点击编号定位，联排同一排号可合切一条。':'Millimeters from the top left of the entire board. Select an ID to locate a block. Cut each row as one strip.',
  '没有匹配项。试试「学校」或 A01。':'Try Schools or A01.','这张板上没有此类建筑，试试另一张板。':'Try the other panel.',
  '按编号查看':'View IDs','查看分段尺寸':'View strips','公共服务':'Services','商业与产业':'Business','能源与电网':'Energy & grid','绿地与河流':'Parks & river','交通线路':'Transport',
  '起始视角':'Start','加载建筑立面…':'Loading facades…','加载双 A2 沙盘…':'Loading board…',
  '银溪平原':'Silver Creek Plain','城市漫游':'City Walk','三维沙盘':'City Atlas',
  '规划模拟':'Planning','热岛与遮阴':'Heat & Shade','城市图层':'City layers','全部':'All',
  '户':' homes','编号':' IDs','能源':'Sources','到这里':'Walk here','关闭地点':'Clear place',
  '没有匹配的地点':'No matching places','类别或编号 · Apartments / A01':'Category or ID · Apartments / A01',
  '查找模型':'Find a location','全城':'Fit','俯视':'Top','立体':'3D','切换俯视或立体':'Toggle perspective',
  '查看城市路网':'Street map','模型视图':'Model views','操作说明':'Help','按类别选择':'Filter by category',
  '搜索中文、英文类别或编号':'Search by category or ID','清除搜索':'Clear search','沙盘工作区':'Model workspace',
  '取消高亮':'Clear highlights','定位':'Locate','选择底板':'Choose a board','清单类别':'Filter parts',
  '显示整块底板':'Fit board','显示整块底板 (Home)':'Fit board (Home)','恢复北向':'Reset orientation',
  '两张竖向 A2 沿长边拼接':'Join two portrait A2 boards','Silverville · 银溪河谷搭建图':'Silverville · Model',
  '银溪平原三维城市。单击画面进入鼠标视角，按 Esc 释放。WASD 移动，双击空格切换飞行和步行。':'Click to look around. Escape releases the mouse. Move with WASD and double-tap Space to switch modes.',
  '放大':'Zoom in','缩小':'Zoom out','选择模式':'Choose a mode','城市分析图层':'Analysis overlay',
  'A2 搭建版与打印':'A2 model and printing','← 返回三维城市':'← Back to the city','双 A2 搭建版':'A2 model',
  '公交可达性':'Transit access','Walking access · 600 户':'Walking access · 600 homes',
  '步行至最近站点 ≤ 400 米':'Within a 400 m walk of a stop',
  '现状':'Baseline','A 大学街':'A University','B 果园路':'B Orchard','C 组合':'C Hybrid',
  '每户额外绕行 20 m':'Add a 20 m detour for each home',
  '既有两条线共 10 对站。试试每户多走 20 m。':'The two existing lines have ten stop pairs. Try a 20 m detour.',
  '大学街增 3 对站。户均到站距离最短，医院也比 C 更近。':'Three pairs on University give the shortest mean walk and a shorter hospital walk than C.',
  '果园路增 3 对站。仅 8 户到站距离缩短。':'Three pairs on Orchard shorten the walk for only eight households.',
  '大学街增 2 对，北桥线东段增 1 对。最远距离与 A 持平，高中更近。':'Two pairs on University and one east of the north bridge match A on the longest walk and bring a stop closer to the high school.',
  '● 400 m 内':'● Within 400 m','▲ 超出':'▲ Beyond','◎ 原站':'◎ Existing','◆ 新站':'◆ Proposed',
  '点住宅查看沿精细城区路网到最近站的步行估算，未经实测。每栋公寓计 50 户。增站不改变车流动画。':'Select a home for a modeled walk to the nearest stop. Routes have yet to be field-checked. Each apartment block counts as 50 homes. Traffic animation stays unchanged.',
  'Urban heat · 春分　23° N':'Urban heat · Equinox, 23° N','真太阳时':'Solar time','当地真太阳时':'Local solar time',
  '高亮建筑投影 · 体块估算':'Show estimated building shadows','站棚西移 1 米，谁受益？':'Move the shelter 1 m west?',
  '居中':'Centered','西移 1 m':'West 1 m','遮阴 · Shade':'Shaded','日晒 · Sun':'In sunlight',
  '虚线为棚顶，青色为阴影，圆点是固定观察位置。红点日晒，白点遮阴。3 × 3 m 棚顶高 3.5 m，观察点高 1.5 m。':'Dashed roof, teal shade. The fixed point turns white in shade and red in sun. The 3 × 3 m roof stands 3.5 m high. Eye height is 1.5 m.',
  '14–16 时':'14:00–16:00','08–17 时':'08:00–17:00','+58 分钟':'+58 min','−28 分钟':'−28 min',
  '上面是西移后的遮阴时长变化。站棚试算单独计算，不含邻楼遮挡。':'Change in shade duration after shifting west. This test isolates the canopy from nearby buildings.',
  '空气热岛 · 香港观测':'Air heat island · Hong Kong',
  '香港天文台总部减打鼓岭，1989–2007 年平均日变化，取自 Lam 图 15 的约数。银溪气温待测，图层仅显示几何遮阴。':'Hong Kong Observatory minus Ta Kwu Ling, 1989–2007 hourly means, approximated from Lam, Fig. 15. The city overlay shows geometry. Silverville air temperatures remain unmeasured.',
  '全景':'Panorama','河心岛':'Island','公交':'Bus','城铁':'Rail','游船':'Boat','总图':'Map','光照':'Lighting',
  '日间':'Day','日落':'Sunset','夜间':'Night','步行':'Walk','飞行':'Fly','进入飞行模式':'Fly','进入步行模式':'Walk',
  '步行漫游':'On foot','自由飞行':'Free flight','自由漫游':'Free camera','6A 路公交':'Route 6A','银溪线列车':'Silver Line',
  '西汊小艇':'River boat','城市总图':'City map','河心公园':'Island Park','河心岛步行桥':'Island footbridge',
  '北':'N','市政广场':'Civic plaza','河湾市集':'Riverside market','高街商务区':'Business district','产业园':'Industry',
  '中小学':'School campus','高中运动场':'School field','风光电站':'Wind & solar','双拱桥':'Twin arches','中小学校':'Schools','市集':'Market','林地公园':'Woodland park','能源区':'Energy park',
  '单击画面锁定鼠标　 ·　WASD 移动　 ·　双击空格切换步行':'Click to look around  ·  WASD to move  ·  Double-tap Space to walk',
  '拖动转向　双指缩放　点下方切换机位':'Drag to turn · Pinch to zoom · Tap a camera below',
  '·　Esc 释放鼠标':'· Esc to release','从河心岛步行 (7)':'Walk on the island (7)','切换飞行 (F)':'Fly (F)',
  '已进入窗口内环视，移到边缘持续转向，Esc 退出':'Move to an edge to keep turning. Esc to release.',
  '已切换轻量画质，可在右上角手动调整':'Switched to Eco. Change quality in Settings.',
  '漫游远景雾':'City Walk haze','清晰':'Clear','薄雾':'Misty','无雾':'Off',
  '画质':'Quality','设置':'Settings','画质设置':'Settings','轻量':'Eco','均衡':'Balanced','精细':'High',
  '水面与湿路倒影':'Water & wet road reflections','动态阴影':'Shadows','显示帧率':'Show FPS','鼠标灵敏度':'Sensitivity',
  '显示设置':'Display controls','环境音':'Sound','环境音 SFX':'Sound','按键说明':'Controls','隐藏界面':'Hide controls',
  '显示界面':'Show controls','全屏':'Fullscreen','已暂停':'Paused','暂停':'Pause','继续':'Resume','播放速度':'Speed',
  '暂停 (P)':'Pause (P)','继续 (P)':'Resume (P)','选择观察点':'Cameras',
  '当前窗口不支持全屏':'Fullscreen unavailable','浏览器未能启动环境音':'Audio unavailable','图形设备正在恢复':'Restoring graphics',
  '漫游银溪':'Explore Silverville','沿着晚高峰的公交线过桥，看列车进站。点下方的机位可以随时回到河湾和商业街。':'Follow a bus across the river or watch a train arrive. Use the camera buttons below to return to the riverfront.',
  '环顾四周':'Look around','单击后移动鼠标':'Click and move the mouse','释放鼠标':'Release pointer','前后左右':'Move',
  '切换步行与飞行':'Walk or fly','双击空格 / F':'Double-tap Space / F','飞行升降':'Ascend / descend','空格 / Shift':'Space / Shift','步行时空格 / Shift':'Space / Shift on foot',
  '跳跃 / 蹲下':'Jump / crouch','加速':'Sprint','双击 W 或按住 R':'Double-tap W or hold R',
  '切换机位 / 岛上步行':'Cameras / island walk','暂停 / 光照 / 隐藏界面':'Pause / light / hide','回到全景':'Panorama',
  '滚轮变焦，右上角画质设置中可调灵敏度。若浏览器不允许锁定指针，可在窗口内移动鼠标环视，移到边缘持续转向。触屏拖动转向，双指缩放。':'Scroll to zoom. Adjust sensitivity in Settings. If pointer lock is blocked, move to an edge to keep turning. On touchscreens, drag and pinch.',
  '步行沿街区和河岸移动，请从桥面过河。建筑按地块边界阻挡，街景小物、行人和车辆没有碰撞。飞行可直接穿越建筑。':'Cross on bridges. Lots block walkers, while smaller props and traffic allow passage. Flight can pass through buildings.',
  '这是一份城市设计演示，交通按编排的时刻表运行。需要实体制作尺寸时，请使用原版课堂沙盘。':'Traffic follows a demonstration timetable. Open A2 for physical model dimensions.',
  '关闭':'Close','项目图例':'Project key','项目图例 (G)':'Project key (G)','课堂模型图例':'Classroom map','关闭图例':'Close map',
  '住宅':'Housing','社区':'Services','生态':'Nature','交通':'Transit','600 户住宅':'600 homes',
  '基本服务和学校':'Public services and schools','四种能源与配电':'Four sources and distribution','公交和步行':'Bus and walking',
  '河岸与公园':'Parks and banks','水流 ↓　风向 ↑':'River ↓   Wind ↑',
  '200 栋独栋':'200 houses','100 户联排':'100 townhomes','6 栋公寓':'6 apartment blocks',
  '独栋每户可住 2–8 人，联排每户 1–4 人。每栋公寓 10 层，每层 5 套。白灰色楼块表示周围街区。':'Detached homes house 2–8 people and townhomes 1–4. Apartments have ten floors of five units. Gray blocks give context.',
  '法院和市政厅面向广场。短期羁押所在医院以东，由支路 33 接入。小学和初中分设两栋校舍，高中与运动场相邻。':'The courthouse and city hall face the plaza. Lane 33 serves the jail east of the hospital. Elementary and middle schools are separate. The high school adjoins the field.',
  '1∶2000 定位参考':'1:2000 locations',
  '到原址看市政广场':'Visit the former site',
  '打印底图 · 1∶2000':'Ground prints · 1:2000','主体尺寸 · 1∶2000':'Building sizes · 1:2000',
  '打印版与参考模型使用相同位置。纸样已换算为 760 × 570 mm，请用 100% 实际大小单面彩印，先量 50 mm 标尺。':'Sites match the reference model. Print the 760 × 570 mm artwork in colour at actual size, single-sided. Measure the 50 mm bar first.',
  '两岸分别制作时选三张 A2。第一张西岸，第二张东岸，第三张河面与岛。整板图供大幅面打印，两种方案任选一套。':'Choose three A2 sheets for separate banks. The first is west, the second east and the third water and island. Alternatively use the full-size plotter sheet.',
  '沿岸裁切':'Riverbank cutouts','整板底图':'Full sheet','3 页 A2':'3 A2 sheets',
  '主体尺寸按打印件换算。坐标从 760 × 570 mm 图幅左上角量起。装配件另见 Parts.csv。':'Sizes match the print files. Measure from the upper left of the 760 × 570 mm artwork. See Parts.csv for other components.',
  '风电、光伏、微型核电和天然气接入 G1 变电站。南端下游的 E3 沿东岸接线，西岸线路经北拱桥过河。E3 仅为概念选址，需与供水部门和下游社区协调。供电量尚未测算。':'Four sources connect to G1. E3 is a proposed downstream nuclear site on the east bank. Its location requires consultation with water providers and downstream communities. Output has not been established.',
  '银溪向南流经开阔平原。两岸保留草甸、湿地和林带，河心岛设步道，东岸有足球场和篮球半场。':'Silver Creek flows south across an open plain. Meadows, wetlands and trees line both banks. Walk on the island or visit the east bank sports park.',
  '点选图号可在三维城市中定位。A1–C3 对应制作手册第 7–15 页。':'Select an ID to visit. A1–C3 refer to the original Field Kit, pages 7–15.',
  '恢复住宅分类':'By dwelling type','按 400 m 分组显示':'Group by 400 m access',
  '绿色为 400 m 以内，砖红为超过 400 m。仅统计 600 户，阈值为比较假设。':'Green marks homes within 400 m and red the remainder. This threshold is illustrative.',
  '加载建筑和水系…':'Loading buildings and river…','沿河岸铺设街道…':'Preparing streets…',
  '放置车辆、列车和行人…':'Adding transit and residents…','调整镜头和日落光线…':'Setting the light…',
  '正在加载平原和街道…':'Loading the plain and streets…','Silverville · 银溪平原城市实验室':'Silverville · City Studio'
};

const hints={
  A:'Six apartment blocks, A01–A06. Each block has ten floors with five homes per floor.',
  D:'Each house is 3.6 × 4.5 × 4.5 mm. Face the entry toward the orange line.',
  R:'Place 25 row-house strips for 100 homes. An orange dot identifies the start of each strip.',
  S:'The west bank has the elementary and middle schools. The high school is on the east bank. The middle school has a dark blue solar roof.',
  C3:'The jail is east of the hospital, off Lane 33. Its old site extends the civic plaza.', C4:'A red cross and a helipad mark the roof. The jail is to the east.',
  C1:'Look for the clock tower. The new public plaza is just south of city hall.', C2:'Place north of city hall facing the plaza.',
  B2:'B2 is the office park. The 16 office buildings O01 to O16 stand behind the riverfront homes.',
  B1:'B1 is the community market. The M pieces are street-front shops.',
  H:'Follow the printed outlines near the station and main roads.',
  B3:'Mark the factory and fuel systems separately in the northeast.',
  E1:'Three turbines share a single base. Hold them by the base.',E2:'Nine tilted dark blue solar arrays share a light grey base.',
  farm:'F1 and F2 are demonstration plots on the upstream plain. Use the printed base.',E3:'Represent E3 as a separate block downstream. Water use and siting need review with neighbouring cities.',E4:'Label the combined heat and power unit separately.',
  G1:'The four feeders meet here and follow the street across the bridge.',
  T1:'The station runs east–west. Rest T6C and T6D on the open shelves at either end.',park:'One bandstand and two kiosks occupy the island. Keep both green banks open.',
  field:'The soccer pitch and basketball half court are on the ground artwork.',river:'The river flows south around the island.',
  bridge:'T2 and T5 each have four separate supports between two four-lane decks. Two T3 footbridges reach the island.',
  trail:'The riverside walk connects to the island footbridges.',bus:'Two lines have five pairs of shelters each. Place the blue solar roof on top and face the seat toward the road.',
  rail:'T6 has nine viaduct sections on 30 separate piers. Keep the span over piers 16 and 17 removable.',grid:'The orange line is a conceptual feeder. Capacity has not been calculated.'
};

export function language(data,redraw,spots=[]) {
  const dict=new Map(Object.entries(messages));
  for(const b of [...data.categories,...data.blocks,...data.zones]){
    if(b.cn&&b.en)dict.set(b.cn,b.en);
    if(b.hint)dict.set(b.hint,hints[b.key]);
  }
  for(const shot of spots)dict.set(shot.title,shot.en);
  let english=false;
  try { english=localStorage.getItem('silverville.language')==='en' } catch {}
  function translate(source){
    if(data.civic)source=source.replace('法院、市政厅和监狱共用市政广场。','法院和市政厅面向广场。短期羁押所在医院以东，由支路 33 接入。');
    if(!english)return source;
    const label=source.trim();
    if(dict.has(label))return source.replace(label,dict.get(label));
    return source
      .replace(/两条公交线路各设 5 对站点。按地块中心沿模型路网到最近公交站计算，(\d+) 户在 400 m 内，500 m 内为 (\d+) 户。/,
        'Each bus line has five stop pairs. From lot centers, the modeled walk to the nearest stop is within 400 m for $1 homes and within 500 m for $2 homes.')
      .replace(/(\d+) 个编号/g,'$1 IDs').replace(/(\d+) 件下料/g,'$1 cuts')
      .replace(/(\d+) 项/,'$1 items').replace(/(\d+) 栋/,'$1 blocks')
      .replace(/(\d+) 套/,'$1 units').replace(/(\d+) 段/,'$1 strips')
      .replace('查看全部','Show all ').replace('左板','West').replace('右板','East')
      .replace('每户 ','Unit ').replace('整段 ','Strip ').replace('长 ','Length ')
      .replace(/(\d+) 户超出/,(_,n)=>n==='1'?'1 home outside':n+' homes outside')
      .replace(/(\d+) 户/,'$1 homes').replace(/(\d+) 处/,(_,n)=>n+' '+(n==='1'?'site':'sites'))
      .replace(/(\d+) 时/,'$1:00').replace('到站约','Stop ≈').replace('分钟','min')
      .split(/(　| · )/).map(s=>dict.get(s)||s).join('')
      .replace(/[一-龥]+/g,s=>dict.get(s)||s);
  }
  const options=document.getElementById('options');
  options.insertAdjacentHTML('afterbegin','<div id="languages" class="seg"><button lang="zh" value="zh">中文</button><button lang="en" value="en">English</button></div>');
  const controls=document.getElementById('languages');
  const originals=new WeakMap();
  function localize(node,key){
    const isText=key==='text';
    const value=isText?node.data:node.getAttribute(key);
    if(!value)return;
    const saved=originals.get(node)||{};
    const entry=saved[key];
    const source=entry?.result===value?entry.source:value;
    const result=translate(source);
    saved[key]={source,result};
    originals.set(node,saved);
    if(value!==result){
      if(isText)node.data=result;
      else node.setAttribute(key,result);
    }
  }
  const attrs=['aria-label','title','placeholder'];
  function visit(node){
    if(node.nodeType===3){localize(node,'text');return}
    if(node.nodeType!==1||node.matches('style,script,svg,#languages'))return;
    for(const key of attrs)localize(node,key);
    for(const child of node.childNodes)visit(child);
  }
  const observer=new MutationObserver(records=>{
    for(const record of records){
      if(record.type==='childList')record.addedNodes.forEach(visit);
      else if(record.type==='attributes')localize(record.target,record.attributeName);
      else visit(record.target);
    }
  });
  function apply(){
    document.documentElement.lang=english?'en':'zh-CN';
    for(const b of controls.children)b.setAttribute('aria-pressed',b.value===(english?'en':'zh'));
    visit(document.documentElement);
    const doc=document.querySelector('#paperPanel iframe')?.contentDocument;
    if(doc?.getElementById('map')){
      doc.documentElement.lang=document.documentElement.lang;
      visit(doc.documentElement);
      doc.defaultView.dispatchEvent(new doc.defaultView.Event('resize'));
    }
    redraw();
  }
  controls.onclick=e=>{
    if(!e.target.value)return;
    english=e.target.value==='en';
    try{localStorage.setItem('silverville.language',e.target.value)}catch{}
    apply();
  };
  apply();
  observer.observe(document.body,{subtree:true,childList:true,characterData:true,attributes:true,attributeFilter:attrs});
  const frame=document.querySelector('#paperPanel iframe');
  frame.addEventListener('load',()=>{
    const doc=frame.contentDocument;
    if(!doc)return;
    const style=doc.createElement('style');
    style.textContent='html:lang(en) .row .en,html:lang(en) .brand span{display:none}html:lang(en) .row .cn{font-size:13px}';
    doc.head.append(style);
    observer.observe(doc.body,{subtree:true,childList:true,characterData:true,attributes:true,attributeFilter:attrs});
    apply();
  });
  window.silvervilleLabel=translate;
  return translate;
}
