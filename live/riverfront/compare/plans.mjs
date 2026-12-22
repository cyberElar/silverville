import { gunzipSync } from 'node:zlib';

const homeKeys = { detached: 'D', row: 'R', apartment: 'A' };
const offices = ['office', 'spire', 'tower'];
const facilities = {
  hospital: '医院 Hospital', city: '市政中心 Civic centre', campus: '校园 Campus',
  sports: '运动中心 Sports centre', utility: '公用设施 Utilities', station: '银溪站 Rail station'
};

function check(ok, message) {
  if (!ok) throw new Error(message);
}

export function readJSON(bytes) {
  return JSON.parse(bytes.toString('utf8').replace(/^\uFEFF/, ''));
}

export function addresses(bytes) {
  const raw = bytes[0] === 31 && bytes[1] === 139 ? gunzipSync(bytes) : bytes;
  const tag = raw.toString('utf8').match(/<script\b[^>]*\bid=["']data["'][^>]*>([^<]+)<\/script>/i);
  const data = readJSON(tag ? tag[1] : raw);
  const ids = new Set(), byIndex = new Map();
  for (const item of data.blocks ?? data.data?.blocks ?? data) {
    if (!['D', 'R', 'A', 'B2'].includes(item.key)) continue;
    // board/layout.py builds the office park from lot zero without saving source.
    const index = item.id === 'B2' ? 0 : item.source;
    check(Number.isInteger(index) && index >= 0 && item.id && !ids.has(item.id) && !byIndex.has(index),
      '地址映射缺少编号、索引或存在重复项 ' + item.id);
    ids.add(item.id);
    byIndex.set(index, item);
  }
  check(ids.has('B2'), '地址映射中缺少办公园区 B2');
  return byIndex;
}

// Coordinates are kept in the map's own units, Y down. Only distances become metres.
function strip(rows) {
  return [rows.map(([x,y]) => [x,-y]), rows.map(([,y,x]) => [x,-y])];
}

function shores(plan, live) {
  let sides;
  if (live) sides = strip(plan.river);
  else {
    const p3 = plan.zones.find(z => z.id === 'P3');
    check(p3, '实物总图缺少 P3 主河道');
    const ring = p3.lines[0].slice();
    if (ring[0].every((x,i) => x === ring.at(-1)[i])) ring.pop();
    sides = [ring.slice(0, ring.length/2), ring.slice(ring.length/2).reverse()];
  }
  const [left, right] = sides;
  check(left.length >= 2 && left.length === right.length && left.every(([x,y],i) =>
    [x,y,...right[i]].every(Number.isFinite) && y === right[i][1] && x < right[i][0]),
    '主河道左右岸采样点不匹配');
  return sides;
}

// Clamp the orthogonal projection to each finite segment. Never join the two banks.
export function nearest(x, y, banks, scale) {
  let best = Infinity, foot;
  for (const side of banks) {
    for (let i = 1; i < side.length; i++) {
      const [a,b] = side[i-1], dx = side[i][0]-a, dy = side[i][1]-b;
      const length2 = dx*dx + dy*dy;
      const t = length2 ? Math.max(0, Math.min(1, ((x-a)*dx + (y-b)*dy) / length2)) : 0;
      const u = a + t*dx, v = b + t*dy, d2 = (u-x)**2 + (v-y)**2;
      if (d2 < best) { best = d2; foot = [u,v]; }
    }
  }
  return { foot, distance: Math.sqrt(best)*scale };
}

function scenery(p, live) {
  if (live) {
    const flip = points => points.map(([x,y]) => [x,-y]);
    const [l,r] = strip(p.island);
    return {
      roads: p.roads.map(s => [flip(s.points),s.w]),
      screens: (p.railScreens??[]).map(s=>[flip(s.points),3.4]),
      tracks: [[flip(p.rail), 9]], parks: [], fields: [], grass: [], trees: [],
      farms: (p.riverfront?.farms ?? []).map(f=>flip(f.points)),
      upper: Object.values(p.riverfront?.approaches?.arms ?? {}).map(a=>[a.line.filter((r,i)=>i%3===0||i===a.line.length-1).map(([,x,y])=>[x,-y]),15]),
      island: l.concat(r.reverse()), bridges: [[flip(p.walkEnds), 6]],
      trails: [...p.riverside, p.walkway].map(line => [flip(line), 4])
    };
  }
  const streets = (...types) => p.streets.filter(s => types.includes(s.kind)).map(s => [s.points,s.width]);
  const areas = key => p.zones.filter(z => z.key === key && z.id !== 'P1').flatMap(z => z.lines);
  return {
    screens: (p.noiseScreens??[]).map(s=>[[[s.x1,s.y],[s.x2,s.y]],2.1]),
    roads: streets('road','lane'), tracks: streets('track'), parks: areas('park'),
    fields: areas('field'), farms: areas('farm'),
    upper: (p.approaches??[]).map(a=>[a.points.map(([x,y])=>[x,y]),a.width]), island: p.island ?? p.zones.find(z => z.id === 'P1').lines[0],
    grass: (p.grass ?? []).map(g => g.points), trees: p.trees ?? [],
    bridges: (p.bridges ?? []).map(b => [[[b.x-b.w/2,b.y],[b.x+b.w/2,b.y]],b.d]),
    trails: streets('path').concat(p.zones.filter(z => z.key === 'trail')
      .flatMap(z => z.lines.map(line => [line,z.width])))
  };
}

export function prepare(p, labels) {
  const live = !!labels, scale = live ? 1 : 1.2;
  check(live ? p.lots && p.river : p.blocks && p.scale === 1200, live ?
    '精细版需要完整的 Live plan.json' : '实物版需要 1∶1200 总图');
  const banks = shores(p,live), buildings = [], ids = new Set();
  if (live) {
    for (const [index,addr] of labels) {
      const type = p.lots[index]?.type;
      check(addr.key === 'B2' ? offices.includes(type) : homeKeys[type] === addr.key,
        '地址与精细版用途不符 ' + addr.id + ' / lots[' + index + ']');
    }
  }
  function add(b,index) {
    const addr = live ? labels.get(index) : b;
    const {x,w,d,a} = b, y = live ? -b.y : b.y;
    const home = live ? homeKeys[b.type] : ['D','A','R'].includes(b.key) && b.key;
    const office = live ? offices.includes(b.type) : b.key === 'B2';
    const civic = live ? facilities[b.type] : /^(C[1-4]|S|T1|P8|G1|E[1-4])$/.test(b.key);
    const key = home || (office ? (live ? b.type : 'B2') : civic ? 'civic' : 'other');
    const id = addr?.id ?? (live ? (b.type === 'station' ? 'T1' : 'lot ' + index) : null);
    check(id && !ids.has(id) && (!home || addr), '编号重复或住宅缺少映射 ' + id);
    ids.add(id);
    check([x,y,w,d,a].every(Number.isFinite) && w>0 && d>0, '建筑尺寸或坐标无效 ' + id);
    const item = {id,x,y,w,d,angle:-a*180/Math.PI,key};
    if (civic) {
      item.name = live ? civic : b.cn + ' ' + b.en;
      item.icon = live ? b.type : ({C4:'hospital',T1:'station',S:'campus',C1:'city',E2:'solar'})[b.key];
    }
    if (home || office) {
      item.family = home ? 'homes' : 'offices';
      item.numbered = office && addr?.key === 'B2';
      item.weight = home ? b.units ?? addr.units ?? (home === 'A' ? 50 : 1) : 1;
      check(Number.isSafeInteger(item.weight) && item.weight>0, '户数无效 ' + id);
      Object.assign(item,nearest(x,y,banks,scale));
    }
    buildings.push(item);
  }
  (live ? p.lots : p.blocks).forEach(add);
  if(live&&p.riverfront?.nuclear) {
    const b=p.riverfront.nuclear;
    buildings.push({id:'E3',x:b.x,y:-b.y,w:b.w,d:b.d,angle:-b.a*180/Math.PI,key:'civic',name:'下游微型核电 Nuclear site',icon:'utility'});
  }
  // The rail station is a reserved footprint in live/plan.py, outside lots[].
  if (live) add({type:'station',x:-175.5,y:247,w:133,d:48,a:0},'T1');
  const scene = scenery(p,live);
  // Only numeric geometry is interpolated into the SVG paths.
  for (const [kind,list] of Object.entries(scene)) {
    check(list.flat(Infinity).every(Number.isFinite),'图形坐标无效 ' + kind);
  }
  return { banks, buildings, ...scene };
}

export function frame(pair, plans, live) {
  if (!live) {
    const [a,b] = plans;
    check([a.width,a.height].every(Number.isFinite) &&
      a.width === b.width && a.height === b.height && a.width>0 && a.height>0,
      '两张实物总图的图幅不一致');
    return [0,0,a.width,a.height];
  }
  // Start from the original board/layout.py frame. Expand once for BOTH plans
  // so an office relocated outside the original paper crop is still visible.
  let x0 = -730.8, x1 = 730.8, y0 = -559.8, y1 = 466.2;
  for (const {buildings} of pair) for (const b of buildings) {
    if (!b.family && !b.name) continue;
    const r = Math.hypot(b.w,b.d)/2 + 18;
    x0 = Math.min(x0,b.x-r); x1 = Math.max(x1,b.x+r);
    y0 = Math.min(y0,b.y-r); y1 = Math.max(y1,b.y+r);
  }
  return [x0,y0,x1-x0,y1-y0];
}

export function summary(map, limit,{waterfront=false}={}) {
  const result = {};
  for (const b of map.buildings) {
    if (!b.family) continue;
    const groups=[b.family,b.key];
    if(b.numbered&&(waterfront||b.key!=='B2'))groups.push('numbered');
    if(waterfront&&/^O\d{2}$/.test(b.id))groups.push('skyline');
    for (const k of groups) {
      const s = result[k] ??= {count:0,hit:0,values:[],sum:0};
      s.count += b.weight;
      if ((b.distance < limit) === (waterfront||b.family === 'homes')) s.hit += b.weight;
      s.sum += b.weight*b.distance;
      for (let i=0; i<b.weight; i++) s.values.push(b.distance);
    }
  }
  check(result.homes && result.offices, '缺少住宅或办公建筑');
  for (const s of Object.values(result)) {
    const v = s.values.sort((a,b) => a-b), n = v.length;
    s.median = (v[Math.floor((n-1)/2)]+v[Math.floor(n/2)])/2;
    s.mean = s.sum/n;
    delete s.values;
    delete s.sum;
  }
  return result;
}
