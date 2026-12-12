export const slots=[-114,-35,44,123].flatMap(z=>[-234,-138,138,234].map(x=>({x,z})));
export const initial=[
  'houses1','flats1','utility','industry',
  'town1','office','city','flats2',
  'houses2','market','hospital','town2',
  'houses3','campus','sports','houses4'
];
export const plots={};
function entry(id,category,title,desc,tip,anchor){
  plots[id]={title,desc,tip,category,anchor};
}
for(let i=0;i<4;i++){
  entry('houses'+(i+1),'住宅','独栋住宅 '+('ABCD'[i]),'50 栋，5 排，每排 10 户。中间的小路通往两侧街道。','每栋用约 5 × 5 mm 的小木条切段，上面贴两片折成坡面的彩纸。',[0,9,0])
}
for(let i=0;i<2;i++){
  entry('town'+(i+1),'住宅','联排住宅 '+('AB'[i]),'50 户，10 组五连排。相邻住宅共墙，屋脊和入口用颜色区分。','把 36 mm 长的条块每 7.2 mm 画一条户界，每个地块做 10 条。',[0,11,0]);
  entry('flats'+(i+1),'住宅','公寓庭院 '+('AB'[i]),'150 套，3 栋公寓各有 10 层，每层 5 户。三栋楼围合出一个公共庭院。','用折叠卡纸做三个空心长方体，高约 52–61 mm。打印窗格后包覆楼身。',[0,59,-12]);
}
entry('city','公共与商业','市政广场','钟楼下是市政厅，面向广场的两翼分别是法院和监狱。','先做市政厅和两翼，将钟楼单独叠高，用一小段牙签做旗杆。',[0,39,-12]);
entry('market','公共与商业','河湾市集','社区商铺和有遮篷的摊位围着喷泉布置，方便步行购物。','用折纸做条纹雨篷。浅蓝圆片配白色圆环表示喷泉。',[0,19,-18]);
entry('hospital','公共与商业','综合医院','急诊入口面向街道，楼顶十字和直升机停机坪方便从空中识别。','叠放白色泡沫板，窗带和停机坪用彩纸贴面。',[3,31,-11]);
entry('campus','公共与商业','小学与初中','两个校舍共用活动空间和小菜园，教学区靠近步行桥。','用两组浅色方块区分学段，操场和菜园可用彩笔画在底纸上。',[21,20,-16]);
entry('sports','公共与商业','高中与运动场','高中配有球场和环形跑道，可以在课后向社区开放。','把跑道和球场打印成一张贴纸，再加教学楼和球门。',[-6,18,-23]);
entry('office','公共与商业','河畔商务区','斜网格玻璃主塔与退台花园副塔共享一层商业裙房，入口广场连接公交街道。','用卷纸筒搭主塔，斜裁顶部并贴网格纸。副塔分段叠放中空纸盒。',[-17,109,-10]);
entry('utility','能源与工业','风光电站','三台风机和光伏阵列共用一座变电设施。课件给出了风向，风速和发电量仍需另行论证。','用细纸管做塔架，三叶纸片做叶轮，深蓝色硬卡纸做光伏板。',[0,51,-10]);
entry('industry','能源与工业','工业与热电区','厌氧消化罐代表生物质能，天然气热电联产设施为工业区供热和发电。该区宜放在住宅下风侧，远离取水点。','用瓶盖做消化罐，纸盒做厂房，细纸管做烟囱。',[0,31,0]);
entry('bridge','交通','银溪拱桥','公交跨河通道。橙色公交沿两侧主街运行，共经过 8 对站点。','桥面长 172 mm，宽 10 mm。将两条卡纸弯成拱形，用棉线代替吊杆。',[12,27,-74.5]);
entry('walk','交通','河心步行桥','两段步行桥分别连接河心公园和两岸。学生可步行往返学校和运动场。','用 55 mm 和 91 mm 长的纸条做两段桥面，宽约 5.5 mm。',[40,3,83.5]);
entry('island','自然','河心公园','保留自然岸线，在步行环线旁设观景亭和草地。河水沿图上方向从上游流向下游。','按图裁出岛形，叠贴在蓝色河床上，桥面与岛上步道对齐。',[-13,16,43]);
entry('hills','自然','山麓保育林','在沙盘上缘用等高线表现低山地形，山脚和河岸保留连续的树带。','沿层次裁切不同大小的薄纸板，靠后叠高，点缀深浅两色树木。',[-199,39,-195]);
entry('river','自然','银溪','河流由图上方流向下方，两岸设置绿道。课件风向与水流方向相反。','先画河床再贴岸线。蓝色玻璃纸下垫浅色纸，水面用白色细线点缀。',[-14,1,201]);

export function bounds(z) {
  const s=Math.sin((z-5)/60);
  const mid=-28*s+4*Math.sin(z/36);
  const swell=Math.exp(-(((z-58)/66)**2));
  const half=23+29*swell+3*Math.sin(z/18);
  return [Math.max(-79,mid-half),z,Math.min(79,mid+half+14*swell)];
}
export function isle(z) {
  const t=(z-56)/70, r=Math.sqrt(Math.max(0,1-t*t));
  const m=-13-13*t+4*Math.sin((z-20)/17);
  return [m-22*r,z,m+22*r];
}
export const banks=Array.from({length:151},(_,i)=>bounds(i*3-225));
export const island=Array.from({length:71},(_,i)=>isle(i*2-14));
export function valid(arr){return Array.isArray(arr)&&arr.length===initial.length&&initial.every(id=>arr.includes(id))}

