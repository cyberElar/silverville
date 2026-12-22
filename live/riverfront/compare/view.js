'use strict';
const $ = s => document.querySelector(s);
const figures = Array.from(document.querySelectorAll('figure'));
const data = JSON.parse($('#plans').textContent);
const limit = data.limit;
const names = {
  D:'独栋 Detached', R:'联排 Row', A:'公寓 Apartments',
  office:'写字楼 Office', spire:'尖顶楼 Spire', tower:'塔楼 Tower', B2:'办公楼 Offices · B2',
  homes:'住宅合计 All homes', offices:'办公合计 All offices', numbered:'其中有编号 Numbered',
  civic:'公共设施 Civic',O:'办公高楼 Towers',skyline:'O01–O16 办公高楼 · Office towers'
};
const sides = ['上版 Before','滨河版 After'];
const percent = s => (100*s.hit/s.count).toFixed(1)+'%';
const points = coords => 'M'+coords.join('L');
const patch = ring => points(ring)+'Z';
const ink = (path,css) => `<path class="${css}" d="${path}"/>`;
const lines = (list,css,extra=0) => list.map(([line,w]) =>
  `<path class="${css}" stroke-width="${w+extra}" d="${points(line)}"/>`).join('');
const swatch = k => `<i class="${k}"></i>`;
const label = k => names[k].replace(' ', ' <span>')+'</span>';
let mode, model, zoom, cx, cy, selected, filter, drag;
let charts = [], lookup = [];

function pitch(ring) {
  const [[x,y],,[u,v]] = ring;
  const a = Math.min(x,u)+3, b = Math.min(y,v)+3;
  const w = Math.abs(x-u)-6, h = Math.abs(y-v)-6;
  return `<g class="pitch" transform="translate(${a} ${b})">
    <rect width="${w}" height="${h}"/>
    <path d="M${w/2},0v${h}M0,${h/4}h10v${h/2}h-10M${w},${h/4}h-10v${h/2}h10"/>
    <circle cx="${w/2}" cy="${h/2}" r="${h/6}"/></g>`;
}

function base(map) {
  const [l,r] = map.banks, water = patch(l.concat(r.slice().reverse()));
  const banks = points(l)+points(r);
  const radius = limit / model.scale;
  const edge = model.view[2]/600;
  const belt = `<g class="belt">
    <path d="${banks}" stroke="#78a994" stroke-width="${2*radius+edge*3}"/>
    <path d="${banks}" stroke="#d7eadf" stroke-width="${2*radius}"/>
  </g>`;
  // Live reserves 15 m beside the river in live/plan.py. The model supplies green polygons.
  const green = mode === 'live' ? `<path d="${banks}" stroke="#99cd9d" stroke-width="30"/>` : '';
  return belt + green + ink(map.parks.map(patch).join(''),'park') +
    ink(map.grass.map(patch).join(''),'grass') +
    ink(map.farms.map(patch).join(''),'farm-plot') +
    ink(map.fields.map(patch).join(''),'field') + map.fields.map(pitch).join('') +
    map.trees.map(([x,y,r]) => `<circle class="tree" cx="${x}" cy="${y}" r="${r}"/>`).join('') +
    ink(water,'water') + ink(patch(map.island),'island') +
    lines([[l,edge*4],[r,edge*4]],'shallows') +
    lines(map.trails,'trail') + lines(map.bridges,'deck',1.6) + lines(map.bridges,'walk') +
    lines(map.roads,'kerb',2.4) + lines(map.roads,'road') +
    lines(map.upper,'upper-route') + lines(map.upper,'upper-line') +
    lines(map.tracks,'railbed') + lines(map.tracks,'rail') + lines(map.tracks,'ties') + lines(map.screens,'soundwall');
}

const icons = {
  hospital:'M-2.5-7h5v4.5H7v5H2.5V7h-5V2.5H-7v-5h4.5Z',
  campus:'M-9-2L0-7 9-2 0 2ZM-6 1L0 4 6 1V5L0 8-6 5Z',
  station:'M-6-7H6V4H4L7 8H4L2 5H-2L-4 8H-7L-4 4H-6ZM-4-5V-1H4V-5ZM-4 1V3H-2V1ZM2 1V3H4V1Z',
  city:'M-8-3L0-8 8-3ZM-6-1h3v6h-3ZM-1.5-1h3v6h-3ZM3-1h3v6H3ZM-8 6H8v2H-8Z',
  utility:'M1-8L-6 1H-1L-3 8 6-2H1L4-8Z',
  sports:'M-8-6H8V6H-8ZM-6-4V4H-1V-4ZM1-4V4H6V-4Z'
};

function building(b,i,side) {
  const {x,y,w,d,key,angle} = b;
  const n = Math.min(w,d)*.23;
  let sign = '';
  if (key === 'spire') sign = `<path d="M0 ${-n}L${n} ${n*.8}H${-n}Z"/>`;
  if (key === 'tower') sign = `<circle r="${n*.84}"/>`;
  if (key === 'A') sign = `<path d="M${-n} ${-n/3}h${2*n}v${2*n/3}h${-2*n}z"/>`;
  if (icons[b.icon]) sign = `<path d="${icons[b.icon]}" fill-rule="evenodd" transform="rotate(${-angle}) scale(${Math.min(w,d)*.046})"/>`;
  const fill = b.icon==='solar' ? `fill="url(#solar${side})"` : '';
  const group = key==='other' ? '' : `data-index="${i}"`;
  const tower = /^O\d{2}$/.test(b.id);
  return `<g ${group} class="site ${key} ${b.family ?? ''}${tower?' skyline':''}" transform="translate(${x} ${y}) rotate(${angle})">
    <rect ${fill} x="${-w/2}" y="${-d/2}" width="${w}" height="${d}"/>${sign}</g>`;
}

function contextPins(map,side) {
  if(side!==1||!map.farms.length)return '';
  const scale=model.view[2]/620;
  const pin=(x,y,id,fill)=>`<g transform="translate(${x} ${y}) scale(${scale})">
    <rect x="-11" y="-7.5" width="22" height="15" rx="3" fill="${fill}" stroke="#fff" stroke-width="1"/>
    <text y="3.3" text-anchor="middle" font-size="10" font-weight="650" fill="#fff">${id}</text></g>`;
  const fields=map.farms.map((ring,i)=>{
    const xs=ring.map(p=>p[0]),ys=ring.map(p=>p[1]);
    return pin((Math.min(...xs)+Math.max(...xs))/2,(Math.min(...ys)+Math.max(...ys))/2,'F'+(i+1),'#76611c');
  });
  const e=map.buildings.find(b=>b.id==='E3');
  if(e)fields.push(pin(e.x,e.y,'E3','#315965'));
  for(let i=0;i<map.upper.length;i+=2){
    const pair=map.upper.slice(i,i+2);
    if(pair.length!==2)continue;
    const [a,b]=pair.map(row=>row[0][0]);
    fields.push(pin((a[0]+b[0])/2,(a[1]+b[1])/2,i===0?'T2':'T5','#355d73'));
  }
  return '<g class="contextPins" pointer-events="none">'+fields.join('')+'</g>';
}

function chart(map,side) {
  const [x,y,w,h] = model.view;
  const sites = map.buildings.map((b,i) => building(b,i,side));
  const layers = ['other','civic','offices','homes'].map(k =>
    sites.filter((_,i) => (map.buildings[i].family || map.buildings[i].key) === k).join(''));
  return `<svg viewBox="${model.view.join(' ')}" role="img" aria-label="${sides[side]}">
    <defs>
      <pattern id="solar${side}" width="10" height="7" patternUnits="userSpaceOnUse">
        <rect width="10" height="7" fill="#d8e6e5"/><rect width="9" height="6" fill="#9eb4bb"/>
      </pattern>
      <clipPath id="frame${side}"><rect x="${x}" y="${y}" width="${w}" height="${h}"/></clipPath>
    </defs>
    <g clip-path="url(#frame${side})">
      <rect x="${x}" y="${y}" width="${w}" height="${h}" fill="#edeeeb"/>
      <g class="ground">${base(map)}</g>${layers.join('')}${contextPins(map,side)}<g class="measure"></g>
    </g></svg>`;
}

function caption(stats,side) {
  function metric(k,cn,en,op) {
    const s = stats[k];
    return `<button class="metric ${k}" data-filter="${k}" aria-pressed="false" title="高亮同类建筑 · Highlight ${k}">
      <b>${cn} ${op}${limit} m<small>${en}</small></b>
      <strong>${percent(s)}</strong>
      <span>${s.hit} / ${s.count}</span></button>`;
  }
  if(model.waterfront){
    const s=stats.skyline;
    return `<h2>${sides[side].replace(' ','<small>')}</small></h2>`+
      metric('homes','滨河住宅','Homes · units','&lt;')+
      `<button class="metric skyline" data-filter="skyline" aria-pressed="false" title="高亮 O01–O16 · Highlight office towers">
        <b>高楼距岸中位数<small>O01–O16 · median</small></b>
        <strong>${s.median.toFixed(1)} m</strong>
        <span>${s.hit} / 16 &lt; ${limit} m</span></button>`;
  }
  return `<h2>${side?'改造后':'改造前'}<small>${side?'After':'Before'}</small></h2>` +
    metric('homes','滨水住宅','Homes · units','&lt;') +
    metric('offices','外围办公','Offices · buildings','≥');
}

function setMode(key) {
  mode = key;
  model = data[mode];
  for (const k of ['live','board','print']) $('#'+k).setAttribute('aria-pressed',k===mode);
  $('#tower').hidden=!model.waterfront;
  $('#tower').value='';
  lookup = model.maps.map(m => new Map(m.buildings.map(b => [b.id,b])));
  charts = figures.map((f,i) => {
    f.querySelector('figcaption').innerHTML = caption(model.stats[i],i);
    f.querySelector('.plate').innerHTML = chart(model.maps[i],i);
    return f.querySelector('svg');
  });
  const groups = ['D','R','A',...(mode==='live' ? ['office','spire','tower'] : mode==='print'?['O','B2']:['B2']),'civic'];
  $('#legend').innerHTML = groups.map(k =>
    `<button data-filter="${k}" aria-pressed="false">${swatch(k)}${label(k)}</button>`).join('');
  filter = null;
  $('#band').innerHTML = `<i></i>${limit} m 范围 <span>Band</span>`;
  reset();
  report();
}

function inspect(id) {
  const items = lookup.map(m => m.get(id));
  charts.forEach((svg,i) => {
    const g = svg.querySelector('.measure'), b = items[i];
    g.replaceChildren();
    if (!b) return;
    const r = Math.max(Math.hypot(b.w,b.d)*.53,model.view[2]/zoom/75);
    g.innerHTML = `<circle cx="${b.x}" cy="${b.y}" r="${r}"/>` +
      (b.foot ? `<path d="M${b.x},${b.y}L${b.foot}"/><circle cx="${b.foot[0]}" cy="${b.foot[1]}" r="${model.view[2]/zoom/230}"/>` : '')+
      (b.housing?`<path d="${points(b.housing.line)}" style="stroke:#af4219;stroke-dasharray:none"/>`:'');
  });
  const b = items.find(Boolean);
  const info = $('#inspect');
  if (!b) {
    if(model.stats[0].medianGap){
      const gap=model.stats.map(s=>s.medianGap.toFixed(1)+' m').join(' → ');
      info.innerHTML=`高楼到最近住宅的净距中位数 <span class="offices">${gap}</span><span>Median gap to nearest home</span>`;
      return;
    }
    const delta = k => {
      const diff = model.stats[1][k].median - model.stats[0][k].median;
      return (diff>=.05 ? '+' : '') + (Math.abs(diff)<.05 ? 0 : diff).toFixed(1)+' m';
    };
    info.innerHTML = `距岸中位数变化 Median Δ
      <span class="homes">住宅 Homes ${delta('homes')}</span>
      <span class="offices">${model.waterfront?'O01–O16 '+delta('skyline'):'办公 Offices '+delta('offices')}</span>
      <span>点选建筑测距 · Select a site</span>`;
    return;
  }
  const name = b.name || names[b.key];
  const units = b.family === 'homes' ? ' · '+b.weight+' 户 / units' : '';
  const changes = b.foot ? '　'+items.map(t => t ? t.distance.toFixed(1)+' m' : '—').join(' → ') : '';
  info.textContent = id+'　'+name+units+(b.foot?'　距岸':'')+changes;
  if(b.housing)info.textContent+='　住宅净距 '+items.map(t=>t.housing.distance.toFixed(1)+' m').join(' → ');
}

function view() {
  const [x,y,w,h] = model.view;
  const a=w/zoom, b=h/zoom;
  cx = Math.max(x+a/2,Math.min(cx,x+w-a/2));
  cy = Math.max(y+b/2,Math.min(cy,y+h-b/2));
  charts.forEach(svg => svg.setAttribute('viewBox',[cx-a/2,cy-b/2,a,b].join(' ')));
  $('#reset').textContent = Math.round(zoom*100)+'%';
  $('#minus').disabled = zoom<=1;
  $('#plus').disabled = zoom>=5;
  const px = charts[0].getScreenCTM().a/model.scale;
  const m = [200,100,50,25,10,5,1].find(n => n*px<=86) ?? 1;
  $('#scale i').style.width = (m*px)+'px';
  $('#scale span').textContent = m+' m';
  inspect(selected);
}

function reset() {
  const [x,y,w,h] = model.view;
  zoom=1; cx=x+w/2; cy=y+h/2; selected=null;$('#tower').value='';
  view();
}

function resize(factor, point) {
  const next = Math.max(1,Math.min(zoom*factor,5));
  if (point) {
    cx += (point.x-cx)*(1-zoom/next);
    cy += (point.y-cy)*(1-zoom/next);
  }
  zoom=next;
  view();
}

function filterBy(k) {
  filter = k===filter ? null : k;
  for (const b of document.querySelectorAll('[data-filter]')) b.setAttribute('aria-pressed',b.dataset.filter===filter);
  for (const site of document.querySelectorAll('[data-index]')) {
    site.classList.toggle('muted',!!filter && !site.classList.contains(filter));
  }
  for(const p of document.querySelectorAll('.contextPins'))p.style.opacity=filter?'.26':'1';
  selected = null;
  $('#tower').value='';
  inspect();
}

function report() {
  const live = mode==='live';
  const [a,b] = model.stats;
  const signed = v => (v>0 ? '+' : '') + v.toFixed(1);
  const share = t => t.hit+'/'+t.count+' · '+percent(t);
  const compare = (k,fn) => [a,b].map(s => s[k] ? fn(s[k]) : '—').join(' <em>→</em> ');
  const row = k => {
    const total = ['homes','offices'].includes(k);
    const delta = a[k] && b[k] ? signed(100*(b[k].hit/b[k].count-a[k].hit/a[k].count)) : '—';
    return `<tr class="${total ? 'total '+k : ''}"><th scope="row">${total || k==='numbered' ? '' : swatch(k)}${label(k)}</th>
      <td>${compare(k,t=>t.median.toFixed(1))}</td><td>${compare(k,t=>t.mean.toFixed(1))}</td>
      <td>${compare(k,share)}</td><td>${delta}</td></tr>`;
  };
  $('#detail-title').textContent = (live?'精细城区 Live':mode==='print'?'打印版 1∶2000':'首期存档 1∶1200')+'　改造前 → 改造后 / Before → After';
  $('#rule').innerHTML = model.waterfront?`住宅按户、办公按栋统计距岸 &lt; ${limit} m 的占比。16 栋办公高楼不含 B2 园区。<br>
    Shares within ${limit} m count homes by unit and offices by building. O01–O16 exclude the B2 office park.`:`住宅按户统计距岸 &lt; ${limit} m 的占比，办公按栋统计距岸 ≥ ${limit} m 的占比。<br>
    Shares count homes within ${limit} m by unit and offices at least ${limit} m away by building.`;
  const keys = ['homes','D','R','A','offices',...(live ? ['office','spire','tower','numbered'] : ['B2'])];
  if(model.waterfront)keys.push('skyline');
  $('table').innerHTML = `<thead><tr><th>用途 Use</th><th>中位数 Median · m</th><th>均值 Mean · m</th>
    <th>占比 Share</th><th>变化 Δ pp</th></tr></thead><tbody>${keys.map(row).join('')}</tbody>`;
  const weights = [...new Set(model.maps.flatMap(m => m.buildings.filter(t=>t.key==='A').map(t=>t.weight)))].join(' / ');
  $('#notes').innerHTML = `公寓每栋 ${weights} 户。取建筑中心到两侧外岸的最短直线距离，排除岛岸和河道端线。变化单位为百分点。<br>
    ${weights} units per apartment building. Straight-line distance to the nearest mainland bank excludes island shores and end caps. Δ in percentage points.<br>` +
    (mode==='print'?'17 处办公含 B2 园区和 16 栋高楼。600 户原位保留。 The 17 office sites include B2 and 16 towers. All 600 homes stay in place.':
     live ? '精细城区的办公合计还包括 12 栋背景楼。17 处编号办公包含 16 栋 O 系高楼。 Live includes 12 background offices and 17 named sites.'
      : '首期 1∶1200 存档包括站西 B2 和八栋外围写字楼。 Archive only. B2 and eight outer offices. 1 mm = 1.2 m.');
}

$('#print').hidden=!data.print;
$('#print').onclick = () => setMode('print');
$('#tower').innerHTML='<option value="">选高楼 · Find</option>'+Array.from({length:16},(_,i)=>{
  const id='O'+String(i+1).padStart(2,'0');
  return '<option>'+id+'</option>';
}).join('');
$('#tower').onchange=()=>{
  const key=$('#tower').value;
  if(!key){reset();return}
  if(filter)filterBy(filter);
  const [a,b]=lookup.map(dict=>dict.get(key));
  const [,,w,h]=model.view;
  selected=key;$('#tower').value=key;
  cx=(a.x+b.x)/2;cy=(a.y+b.y)/2;
  zoom=Math.min(3.1,w/(Math.abs(a.x-b.x)+220),h/(Math.abs(a.y-b.y)+200));
  view();
};
$('#live').onclick = () => setMode('live');
$('#board').onclick = () => setMode('board');
$('#band').onclick = e => {
  const show = e.currentTarget.getAttribute('aria-pressed')!=='true';
  e.currentTarget.setAttribute('aria-pressed',show);
  $('#atlas').classList.toggle('hideBand',!show);
};
$('main').addEventListener('click',e => {
  const button = e.target.closest('[data-filter]');
  if (button) filterBy(button.dataset.filter);
});
$('#report').onclick = () => $('dialog').showModal();
$('#close').onclick = () => $('dialog').close();
$('#minus').onclick = () => resize(1/1.5);
$('#plus').onclick = () => resize(1.5);
$('#reset').onclick = reset;
window.addEventListener('resize',view);
window.addEventListener('keydown',e => {
  if (e.key==='Escape' && !$('dialog').open) { filterBy(null); reset(); }
});
figures.forEach((f,i)=>{
  const plate = f.querySelector('.plate');
  const hit = e => model.maps[i].buildings[e.target.closest('[data-index]')?.dataset.index]?.id;
  plate.onpointerdown = e => {
    if (e.button!==0) return;
    drag = {x:e.clientX,y:e.clientY,cx,cy,id:hit(e),moved:false};
    plate.setPointerCapture(e.pointerId);
  };
  plate.onpointermove = e => {
    if (!drag) {
      if (!selected && e.pointerType==='mouse') inspect(hit(e));
      return;
    }
    const dx=e.clientX-drag.x, dy=e.clientY-drag.y;
    if (Math.hypot(dx,dy)>4) drag.moved=true;
    if (!drag.moved || zoom===1) return;
    const px = charts[i].getScreenCTM().a;
    cx=drag.cx-dx/px; cy=drag.cy-dy/px;
    view();
  };
  plate.onpointerup = () => {
    if (drag && !drag.moved) {
      selected = drag.id===selected ? null : drag.id;
      $('#tower').value=/^O\d{2}$/.test(selected)?selected:'';
      inspect(selected);
    }
    drag=null;
  };
  plate.onpointercancel = () => {drag=null;};
  plate.onpointerleave = () => {if (!selected && !drag) inspect();};
  plate.addEventListener('wheel',e => {
    if (e.ctrlKey || e.metaKey) return;
    e.preventDefault();
    const p=new DOMPoint(e.clientX,e.clientY).matrixTransform(charts[i].getScreenCTM().inverse());
    resize(e.deltaY<0 ? 1.2 : 1/1.2,p);
  },{passive:false});
});
setMode(data.print?'print':'live');
