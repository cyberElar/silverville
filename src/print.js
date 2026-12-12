// The same world coordinates are used for the overview, the cutting list and
// all nine sheets. One SVG unit on the tiled sheets occupies exactly 1 mm.
const W = 600, H = 450, TW = W / 3, TH = H / 3;
const num = n => String(+n.toFixed(3));
const pad = n => String(n).padStart(2, '0');
const tileID = (i, j) => 'ABC'[j] + (i + 1);
const safe = s => String(s).replace(/[&<>"']/g, c => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
})[c]);

const instructions = {
  houses: '独栋分成 5 排，每排 10 户。单栋墙体底面 5.2 × 5.4，另加坡屋顶。',
  town: '做 5 排联排住宅，每排两组，每组长 36、深 6，等分为 5 户。',
  flats: '做 3 栋公寓，留出一个庭院。每栋 10 层，每层 5 户，窗格可用纸贴。',
  utility: '后排竖 3 座风机，前排铺深蓝光伏板，预留叶片旋转空间。',
  industry: '分开放置生物质消化罐和燃气机组，在厂房门口留出装卸空间。',
  city: '中间做市政厅，两侧放法院和监狱。把建筑名称标在入口。',
  office: '用高低不同的纸盒做办公楼，立面贴窗带，保留入口广场。',
  hospital: '先做住院楼与门诊入口，在屋顶加停机坪和醒目标识。',
  market: '沿步行街排两列摊位，用折纸做遮阳篷，中央留出通道。',
  campus: '分别标出小学、初中，在两校之间留出活动场地。',
  sports: '先画跑道与草坪，再沿场地边缘摆放高中教学楼。'
};

function bankPath(edges) {
  const p = (x,z) => num(x) + ' ' + num(z);
  return 'M' + edges.map(([x,z]) => p(x,z)).join('L') +
    'L' + edges.slice().reverse().map(([,z,x]) => p(x,z)).join('L') + 'Z';
}

// Transfer the bank contour through each bridge so the water can be cut as
// a continuous piece before fitting the separate bridge decks.
function hiddenEdges(edges, x, z, length, depth) {
  const lines = [];
  for (const col of [0,2]) {
    for (let i=1;i<edges.length;i++) {
      const a=edges[i-1], b=edges[i];
      const from=Math.max(z,a[1]), to=Math.min(z+depth,b[1]);
      if (from>=to) continue;
      const at = h => a[col]+(h-a[1])*(b[col]-a[col])/(b[1]-a[1]);
      if (at(from)<x || at(from)>x+length || at(to)<x || at(to)>x+length) continue;
      lines.push(`M${num(at(from))} ${num(from)}L${num(at(to))} ${num(to)}`);
    }
  }
  return lines.join('');
}

function diagram(rows, banks, island, small) {
  const bridges=[[-86,-79.5,172,10],[-86,80.75,55,5.5],[-5,80.75,91,5.5]];
  const underpass=[banks,island].flatMap(edges=>bridges.map(args=>hiddenEdges(edges,...args))).join('');
  const roads = [-282, -186, -90, 90, 186, 282].map(x => `M${x} -153.5V162.5`).join('') +
    [-153.5, -74.5, 4.5, 83.5, 162.5].map(z => `M-282 ${z}H-90M90 ${z}H282`).join('') +
    'M282 -153.5H300';
  const outlines = rows.map(({x,z,no,id,title}) => {
    const tint = /^houses|^town|^flats/.test(id) ? '#f8eadd'
      : ['utility','industry'].includes(id) ? '#dfebf0' : '#f6f2d4';
    const size = Math.min(small ? 9 : 5, 76 / [...title].length);
    return `<g transform="translate(${x} ${z})">
      <rect x="-43" y="-34.5" width="86" height="69" stroke="#354d54" stroke-width="${small ? .86 : .25}" fill="${small ? tint : '#fff'}"/>
      <text y="-2" font-size="${small ? 14 : 8}" font-weight="700">${no}</text>
      <text y="${small ? 13 : 7}" font-size="${size}">${safe(title)}</text>
    </g>`;
  }).join('');
  return `<g stroke-linejoin="round" text-anchor="middle" fill="#173a42">
    <path d="${bankPath(banks)}" fill="#cce9f2" stroke="#196b8a" stroke-width="${small ? 1 : .32}"/>
    <path d="${bankPath(island)}" fill="#e3eed5" stroke="#426444" stroke-width="${small ? 1 : .32}"/>
    <path d="${roads}" fill="none" stroke="#dae1df" stroke-linecap="square" stroke-width="10"/>
    <path d="${roads}" fill="none" stroke="#9aa9aa" stroke-width="7"/>
    <path d="${roads}" fill="none" stroke="#fff" stroke-dasharray="4 3" stroke-width=".4"/>
    ${outlines}
    <g fill="#f0d09f" stroke="#6b4c2d" stroke-width="${small ? .9 : .28}">
      ${bridges.map(([x,y,w,h])=>`<rect x="${x}" y="${y}" width="${w}" height="${h}"/>`).join('')}
    </g>
    <path d="${underpass}" stroke="#196b8a" stroke-width=".35" fill="none"/>
    <path d="M-31 83.5H-5" stroke="#775a30" stroke-width="1" stroke-dasharray="2 1"/>
    <path d="M-36 -78.5v8M62 -78.5v8" stroke="#614732" stroke-width="1.3"/>
    ${small ? '' : '<text x="12" y="-72.8" font-size="4.5">公交桥</text>'}
  </g>`;
}

const styles = `
  @page{size:A4 landscape;margin:10mm}
  *{box-sizing:border-box}
  body{margin:0;color:#173a42;background:#e5ecef;font:10pt/1.5 "Microsoft YaHei UI","PingFang SC",sans-serif}
  nav{position:sticky;top:0;z-index:1;background:#163f48;color:#fff;padding:12px 20px;display:flex;align-items:center;gap:18px}
  button{font:inherit;border:none;background:#fff;color:#183c42;padding:7px 18px;border-radius:5px;cursor:pointer}
  article{width:275mm;height:188mm;margin:8mm auto;background:white;break-after:page;break-inside:avoid;display:flex;flex-direction:column;justify-content:space-between}
  article:last-child{break-after:auto}
  header,footer{display:flex;align-items:center;justify-content:space-between;gap:5mm}
  header{height:14mm;border-bottom:.5mm solid #174653}
  header b{font:700 15pt Georgia,serif;letter-spacing:-.3pt}
  header h1{flex:1;margin:0;font-size:14pt}
  footer{height:9mm;font-size:9pt;color:#45646a;border-top:.2mm solid #92acad}
  section{display:flex;align-items:center;justify-content:space-between;gap:5mm;height:160mm}
  aside{width:58mm}
  h2{font-size:12pt;margin:3mm 0 1mm}p{margin:0 0 2mm}
  svg{display:block;flex:none}
  table{width:100%;border-collapse:collapse;table-layout:fixed;font-variant-numeric:tabular-nums;font-size:9.5pt}
  tr{height:9mm;border-bottom:.2mm solid #d4dfdf}th,td{padding:0 2mm;text-align:left}th{color:#26727a;background:#edf4f4}
  .index{display:grid;grid-template-columns:repeat(3,1fr);gap:1mm;margin-bottom:4mm}
  .index span{border:.25mm solid #9daeb3;text-align:center;line-height:10mm}
  .index strong{display:block;outline:.6mm solid #184752;background:#d2e6e8}
  .key{display:flex;align-items:center;gap:2mm;margin-bottom:1mm}
  .key i{width:7mm;height:3mm;border:.25mm solid currentColor}
  @media screen{article{padding:9mm;width:293mm;height:206mm;box-shadow:0 3px 22px #153c4918}}
  @media print{body{background:white;-webkit-print-color-adjust:exact;print-color-adjust:exact}nav{display:none}article{margin:0 auto}}
`;

function page(title, detail, content, note, n) {
  return `<article><header><b>Silverville</b><h1>${title}</h1><span>${detail}</span></header>
    ${content}<footer><span>${note}</span><span>第 ${n} 页，共 11 页</span></footer></article>`;
}

function overview(rows, banks, island) {
  const grid = [0,1,2].flatMap(j => [0,1,2].map(i =>
    `<text x="${i*TW-200}" y="${j*TH-174}" text-anchor="middle" stroke="white" stroke-width="4" paint-order="stroke" font-size="11" font-weight="bold" fill="#274f5b">${tileID(i,j)}</text>`
  )).join('');
  return page('河谷沙盘总图','底板 600 × 450 mm　｜　水流 ↓　风向 ↑',`
    <section><svg width="210mm" height="160mm" viewBox="-315 -240 630 480">
      ${diagram(rows,banks,island,true)}
      <rect x="-300" y="-225" width="600" height="450" fill="none" stroke="#183d43"/>
      <path d="M-100 -225V225M100 -225V225M-300 -75H300M-300 75H300" fill="none" stroke="#476276" stroke-dasharray="6 4" stroke-width="1"/>
      ${grid}</svg>
      <aside>
        <h2>裁切清单　单位 mm</h2>
        <p>底板 600 × 450，1 块<br>街区 86 × 69，16 块<br>公交桥 172 × 10，1 条<br>左步行桥 55 × 5.5，1 条<br>右步行桥 91 × 5.5，1 条</p>
        <h2>道路与河道</h2>
        <p>路宽 10，车道 7，两侧人行道各 1.5。桥面按平面投影下料，拱起时另留余量。</p>
        <p>沿蓝色轮廓转印水岸，保留岛体。先铺好桥下的水面，再单独粘贴桥面。</p>
        <h2>拼图顺序</h2>
        <p>先看第 2 页核对位置。第 3 至 11 页为原尺寸纸样，从左上角 A1 开始，按行向右拼。</p>
        <div class="key"><i style="background:#cce9f2"></i>水域　<i style="background:#e3eed5"></i>岛屿</div>
        <div class="key"><i style="background:#9aa9aa"></i>车道　<i style="background:#f0d09f"></i>桥面</div>
      </aside></section>`,'总图按模型的三分之一绘制。项目书和课件的尺寸说明有出入，裁底板前请向老师确认。',1);
}

function schedule(rows) {
  const records = rows.map(({no,id,title,x,z}) =>
    `<tr><td>${no}</td><td>${safe(title)}</td><td>${num(x+W/2-43)}</td><td>${num(z+H/2-34.5)}</td><td>${safe(instructions[id.replace(/\d+$/,'')] || '按总图定位，先试摆再固定。')}</td></tr>`
  ).join('');
  return page('街区定位与制作清单','16 块　｜　每块 86 × 69 mm',`
    <table><colgroup><col style="width:14mm"><col style="width:47mm"><col style="width:21mm"><col style="width:21mm"><col></colgroup>
      <thead><tr><th>编号</th><th>街区</th><th>距左边</th><th>距上边</th><th>制作要点（mm）</th></tr></thead>
      <tbody>${records}</tbody></table>`,
    '所有距离均从底板左上角量至各街区左上角，单位为毫米。住宅共 200 户独栋、100 户联排、300 套公寓。',2);
}

function panel(i,j,full) {
  const tx=i*TW-W/2, tz=j*TH-H/2;
  const index=[0,1,2].flatMap(r=>[0,1,2].map(c=>{
    const id=tileID(c,r);
    return `<span>${r===j && c===i ? '<strong>'+id+'</strong>' : id}</span>`;
  })).join('');
  const marks=[0,TW].flatMap(x=>[0,TH].map(y=>{
    const a=x?1:-1, b=y?1:-1;
    return `M${x+a} ${y}h${3*a}M${x} ${y+b}v${3*b}`;
  })).join('');
  return page('底板纸样　'+tileID(i,j),'原尺寸 1∶1　｜　水流 ↓　风向 ↑',`
    <section><svg width="210mm" height="160mm" viewBox="-5 -5 210 160">
      <svg x="0" y="0" width="200" height="150" overflow="hidden" viewBox="${tx} ${tz} ${TW} ${TH}">${full}</svg>
      <path d="${marks}" stroke="#142f32" stroke-width=".2"/>
      <rect x="0" y="0" width="200" height="150" fill="none" stroke="#1b393e" stroke-width=".18"/>
    </svg><aside>
      <div class="index">${index}</div>
      <h2>对齐底板</h2>
      <p>纸样左上角距底板左边 ${i*TW} mm，距上边 ${j*TH} mm。</p>
      <p>沿四角标记裁成 200 × 150 mm。相邻纸样边对边拼接，从背面贴合。</p>
      <h2>先校准再裁切</h2>
      <p>选 A4 横向、实际大小或 100%，关闭页眉页脚。量下方两端刻线间距。</p>
      <svg width="56mm" height="14mm" viewBox="0 0 56 14">
        <path d="M3 3H53M3 0V6M13 1V5M23 1V5M33 1V5M43 1V5M53 0V6" fill="none" stroke="#183c42" stroke-width=".28"/>
        <text x="28" y="11" text-anchor="middle" font-size="3.8">50 mm</text>
      </svg>
    </aside></section>`,'只裁外框。街区、桥梁与河道的轮廓供转印定位，用前请先核对比例。',3+j*3+i);
}

// Keep opening synchronous with the click so local/offline files work too.
export function printPlan({slots, plots, banks, island, ids}) {
  const win=window.open('', '_blank');
  if (!win) return false;
  const rows=slots.map(({x,z},i)=>({x,z,no:pad(i+1),id:ids[i],title:plots[ids[i]].title}));
  const full=diagram(rows,banks,island,false);
  const panels=Array.from({length:9},(_,k)=>panel(k%3,Math.floor(k/3),full)).join('');
  const doc=win.document;
  doc.open();
  doc.write(`<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Silverville 手工沙盘纸样</title><style>${styles}</style></head>
    <body><nav><button type="button">打印或保存 PDF</button><span>建议先试印第 3 页，确认 50 mm 标尺准确后，再打印其余纸样。</span></nav>
    ${overview(rows,banks,island)}${schedule(rows)}${panels}</body></html>`);
  doc.close();
  doc.querySelector('button').addEventListener('click',()=>win.print());
  return true;
}
