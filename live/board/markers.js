import { partName, t } from './boardlang.js';
import { corners } from './scene.js';
import { flatCraft } from './replica.js';

function pathOf(points, closed = true) {
  const path = new Path2D();
  for (const [x, y] of points) path.lineTo(x, y);
  if (closed) path.closePath();
  return path;
}

// Both banks use the same straight east-west paper strip. Offset the two
// edges before projection so the whole ramp is clickable at any tilt.
export function approachEdges({points,width}) {
  return [-1,1].map(sign=>points.map(([x,y,z])=>[x,y+sign*width/2,z]));
}

// The bus plan is in XY. Insert the two folds and both landings even when
// the route is drawn with just one long straight segment across the river.
export function busOnDeck(line, approaches) {
  const profile = approaches.flatMap(a=>a.points).sort((a,b)=>a[0]-b[0]);
  if (!profile.length) return line;
  const onAxis = y=>Math.abs(y-profile[0][1])<.01;
  const raised=[];
  for (const [i,[x,y]] of line.entries()) {
    const prev=line[i-1];
    if (prev && onAxis(prev[1]) && onAxis(y)) {
      const cuts=profile.filter(([u])=>(u-prev[0])*(u-x)<0);
      raised.push(...(x>prev[0]?cuts:cuts.reverse()));
    }
    const j=onAxis(y) ? profile.findIndex(([u])=>u>=x) : -1;
    let z=0;
    if (j>0) {
      const [a,,h]=profile[j-1], [b,,k]=profile[j];
      z=h+(k-h)*(x-a)/(b-a);
    }
    raised.push([x,y,z]);
  }
  return raised;
}

// Silhouette of an extruded rectangle under parallel projection.
function hull(points) {
  const order = points.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  function half(list) {
    const edge = [];
    for (const p of list) {
      while (edge.length > 1) {
        const a = edge.at(-2), b = edge.at(-1);
        if ((b[0]-a[0])*(p[1]-a[1]) > (b[1]-a[1])*(p[0]-a[0])) break;
        edge.pop();
      }
      edge.push(p);
    }
    edge.pop();
    return edge;
  }
  return [...half(order), ...half(order.reverse())];
}

const anchors = [
  ['P1','河心公园','Island Park'], ['T1','银溪站','Silver Creek Station'],
  ['E1B','西南风光场','Wind & solar'], ['E2D','东南光伏','Southeast solar'],
  ['E3','下游微堆候选地','Proposed microreactor'], ['F1','西北农田','Northwest farm'],
  ['F2','东北农田','Northeast farm'], ['P6','发展预留地','Future development'],
  ['C1','市政广场','Civic plaza'], ['S2','中小学校','West campus'],
  ['A06','河景公寓','Waterfront apartments'], ['E4','天然气','Gas power plant'],
  ['C4','医院','Hospital'], ['S3','高中','High school'], ['B3','工业区','Industrial area']
];

export function markers(canvas, data, {mapZones,byId:items,approaches}) {
  const g = canvas.getContext('2d');
  const edges = new Map(approaches.map(b=>[b.id,approachEdges(b.ramp)]));
  const busLines = new Map();
  for (const [id,bridge] of [['U1','T2'],['U3','T5']]) {
    const ramps = items.get(bridge).approaches.map(a=>a.ramp);
    busLines.set(id,items.get(id).lines.map(line=>busOnDeck(line,ramps)));
  }
  const palette = Object.fromEntries(data.categories.map(c => [c.key, c.color]));
  const mapBox = [[0, 0], [760, 0], [760, 570], [0, 570]];
  let hits = [], labels = [];
  const clamp = (n, min, max) => Math.max(min, Math.min(n, max));

  function paint(path, color) {
    g.fillStyle = color;
    g.fill(path);
  }
  function trace(path, color, width) {
    g.strokeStyle = color;
    g.lineWidth = width;
    g.stroke(path);
  }
  function line(points, color, width) {
    trace(pathOf(points, false), color, width);
  }
  function dot(x, y, radius, color) {
    g.beginPath();
    g.arc(x, y, radius, 0, Math.PI * 2);
    g.fillStyle = color;
    g.fill();
  }

  function hit(x, y) {
    for (const l of labels) {
      if (Math.abs(x - l.x) < l.w / 2 && Math.abs(y - l.y) < l.h / 2) return l.b;
    }
    g.save();
    g.resetTransform();
    const found = hits.find(item => {
      if (!item.width && g.isPointInPath(item.path, x, y)) return true;
      g.lineWidth = item.width || 4;
      return g.isPointInStroke(item.path, x, y);
    });
    g.restore();
    return found?.b;
  }

  function feature(b, p, active, view, focus) {
    const selected = active === b.key;
    const routes = b.key === 'grid' || b.key === 'bus';
    const width = clamp(p.k * (b.width || 0), 2, 28);
    if (routes && !selected && !view[b.key]) return;
    if (b.ramp) {
      const [left,right]=edges.get(b.id).map(side=>side.map(pt=>p.project(...pt)));
      const path=pathOf(left.concat(right.reverse()));
      hits.push({b,path});
      if (selected && (!focus || focus===b.id || focus===b.ramp.bridge)) {
        trace(path,'#173f37dd',5);
        trace(path,'#d3ff4c',2.5);
        const [x,y]=p.project(b.x,b.y);
        dot(x,y,5,'#153f35');
        dot(x,y,3,'#d3ff4c');
      }
      return;
    }
    if (b.deck) {
      // The two decks separate in oblique views. Keep both faces clickable
      // even with the bus overlay on, and leave the lane markings visible.
      const deck = b.deck;
      const heights = deck.levels === 2 ? [deck.deckThickness,deck.h] : [deck.deckThickness || deck.h];
      for (const z of heights) {
        const path = pathOf(corners(deck).map(([x,y]) => p.project(x,y,z)));
        hits.push({b,path});
        if (selected && (!items.get(focus)?.ramp || items.get(focus).ramp.bridge === b.id)) {
          trace(path,'#173f37bb',5);
          trace(path,'#d3ff4c',2.5);
        }
      }
      return;
    }
    for (const points of busLines.get(b.id) || b.lines) {
      const path = pathOf(points.map(point => p.project(...point)), !b.width);
      hits.push({ b, path, width: b.width ? width + 5 : 0 });
      if (selected) {
        if (!b.width) paint(path, palette[b.key] + '45');
        trace(path, '#173f37bb', width + 6);
        trace(path, '#d3ff4c', width + 3.2);
      }
      if (routes || selected) {
        if (routes && !selected) trace(path, '#fffdf6', width + 2);
        if (b.key === 'grid') g.setLineDash([2.3 * width, 1.8 * width]);
        trace(path, palette[b.key], width);
        g.setLineDash([]);
      }
    }
  }

  function label(b, value, p, focused, selected) {
    if (window.parent !== window) value = window.silvervilleLabel?.(value) ?? value;
    const [x,y] = p.project(b.x, b.y, b.deck?.h || b.h || 0);
    if (x < -5 || x > p.width + 5 || y < -5 || y > p.height + 5) return;
    const size = p.width < 500 ? 11 : 12;
    g.font = '600 ' + size + 'px "Segoe UI Variable","Microsoft YaHei UI",sans-serif';
    const w = Math.ceil(g.measureText(value).width) + 18, h = size + 10;
    const gap = clamp(p.k * Math.min(b.w || 9, b.d || 9) * .65, 6, 55);
    const dy = Math.max(24, h + gap), dx = w / 2 + gap + 8;
    const choices = [[0,-dy],[dx,-dy*.75],[-dx,-dy*.75],[dx,0],[-dx,0],[0,dy],[dx,dy],[-dx,dy]];
    let spot;
    for (const [mx,my] of choices) {
      const u = x + mx, v = y + my;
      if (u < w/2 + 2 || u > p.width - w/2 - 2 || v < h/2 + 2 || v > p.height - h/2 - 2) continue;
      // Keep the north control clear even after rotating or zooming the board.
      if (u + w/2 > p.width - 65 && v - h/2 < 76) continue;
      if (labels.some(l => Math.abs(u-l.x) < (w+l.w)/2 + 4 && Math.abs(v-l.y) < (h+l.h)/2 + 4)) continue;
      spot = { x:u, y:v, w, h, b };
      break;
    }
    if (!spot) return;
    labels.push(spot);
    const dark = focused || selected;
    const fill = focused ? '#083e35' : selected ? '#174535' : '#fffffff0';
    const outline = dark ? '#d6ff52' : '#fdfefa';
    const path = new Path2D();
    path.roundRect(spot.x - w/2, spot.y - h/2, w, h, 5);
    const link = [[x,y],[spot.x,spot.y]];
    line(link, '#fffdf4e0', 2.8);
    line(link, '#163b39', 1.15);
    dot(x, y, 3, outline);
    dot(x, y, 1.7, '#173b36');
    g.save();
    g.shadowBlur = 6;g.shadowOffsetY = 2;g.shadowColor = '#1a42353b';
    paint(path, fill);
    g.restore();
    trace(path, dark ? outline : '#315f4d38', dark ? 1.5 : .8);
    g.fillStyle = dark ? '#ffffff' : '#24483f';
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    g.fillText(value, spot.x, spot.y + .5);
  }

  function draw(view, p, active, focus, fallback) {
    const ratio = Math.min(2, window.devicePixelRatio || 1);
    const width = Math.round(p.width * ratio), height = Math.round(p.height * ratio);
    if (canvas.width !== width || canvas.height !== height) {
      canvas.width = width;canvas.height = height;
    }
    g.setTransform(ratio, 0, 0, ratio, 0, 0);
    g.clearRect(0, 0, p.width, p.height);
    g.lineJoin = 'round';g.lineCap = 'round';
    hits = [];
    labels = [];
    const shapes = [];
    for (const b of data.blocks) {
      const [cx,cy] = p.project(b.x,b.y);
      const r = p.k * (b.h + Math.max(b.w,b.d)) + 12;
      if (cx < -r || cy < -r || cx > p.width + r || cy > p.height + r) continue;
      const pts = corners(b);
      const foot = pts.map(([x,y]) => p.project(x,y));
      const roof = pts.map(([x,y]) => p.project(x,y,b.h));
      shapes.push({b, path:pathOf(hull(foot.concat(roof))), roof:pathOf(roof), depth:cy});
    }
    shapes.sort((l,r) => l.depth-r.depth);
    if (fallback) flatCraft(g,fallback,p,data,active);
    const boundary = pathOf(mapBox.map(([x,y]) => p.project(x,y)));
    if (active) {
      // Remove only the veil over the chosen shapes, preserving shaded facades.
      paint(boundary, '#f9faf36b');
      g.save();
      g.globalCompositeOperation = 'destination-out';
      if (!fallback) {
        for (const {b,path} of shapes) if (b.key === active) paint(path,'white');
      }
      g.restore();
    }
    const seam = [p.project(380,0),p.project(380,570)];
    if (!view.finish && view.labels) {
      for (const [x,y] of seam) dot(x,y,2.2,'#32574e');
    }
    for (const b of mapZones) feature(b, p, active, view, focus);
    for (const [key, stops] of [['bus',data.stops],['grid',data.nodes]]) {
      if (view[key] || active === key) for (const point of stops) {
        const [x,y] = p.project(...point);
        const radius = clamp(1.65*p.k, 2.4, 8);
        dot(x,y,radius+1,palette[key]);dot(x,y,radius*.64,'#ffffff');
      }
    }
    const selected = [];
    function highlight(b,path,focused) {
      const wide = b.w >= 7 || p.k > 3;
      const thick = wide ? (p.width > 500 ? 8 : 5) : 2.5;
      g.save();
      // Draw the stroke outside only, leaving the small roofs and their edges visible.
      const outside = new Path2D();
      outside.rect(0,0,p.width,p.height);
      outside.addPath(path);
      g.clip(outside,'evenodd');
      trace(path,'#16493ac7',thick + 3);
      trace(path,'#d4ff38',thick + 1);
      if (focused) trace(path,'#164639',2.2);
      g.restore();
    }
    if (active === 'R') {
      for (const strip of data.strips) {
        const outline = corners(strip).flatMap(([x,y]) => [p.project(x,y),p.project(x,y,strip.h)]);
        highlight(strip,pathOf(hull(outline)),strip.id === focus || strip.members.includes(focus));
      }
    }
    for (const [index,item] of shapes.entries()) {
      const { b, path, roof } = item;
      hits.push(item);
      if (active === b.key) {
        selected.push(b);
        if (b.key !== 'R') highlight(b,path,b.id === focus);
        else if (!view.finish && p.k >= 1.5) trace(roof,b.id === focus ? '#0c473e' : '#fdffed',b.id === focus ? 2 : .9);
      }
      const roofIds = !view.finish && ['D','R'].includes(b.key) &&
        (!active || active === 'D' || active === 'R') &&
        !anchors.some(([id]) => id === b.id) && b.id !== focus;
      const room = p.k * Math.min(b.d,b.w) * p.v;
      if (view.labels && roofIds && (!active || b.key === active) && room >= (b.key === 'R' ? 16 : 24)) {
        const [x,y] = p.project(b.x,b.y,b.h-.24);
        // Don't print a house number across a taller building in front of it.
        const hidden = shapes.some((other,j) => j>index && other.b.h>b.h &&
          g.isPointInPath(other.path,x*ratio,y*ratio));
        if (hidden) continue;
        g.save();
        g.clip(roof);
        g.fillStyle = ['D','A','R','E1','C4'].includes(b.key) ? '#263731' : 'white';
        g.font = '700 ' + Math.min(12, Math.round(room * .55)) + 'px Segoe UI, sans-serif';
        g.textAlign = 'center';g.textBaseline = 'middle';
        const heading = view.yaw - b.a + (b.w < b.d ? Math.PI/2 : 0);
        const angle = Math.atan2(Math.sin(heading)*p.v,Math.cos(heading));
        g.translate(x,y);
        g.rotate(angle);
        if (Math.cos(angle) < 0) g.rotate(Math.PI);
        g.fillText(b.id,0,0,Math.min(80,Math.max(b.w,b.d)*p.k*p.v*.86));
        g.restore();
      }
    }
    hits.reverse();
    if (focus) {
      const b = items.get(focus);
      const value = b.members ? b.id + '  ' + b.w + ' mm' : b.cn ? b.id+'  '+partName(b) : b.id;
      label(b,value,p,true,true);
    }
    if (active && view.labels) {
      if (active === 'R' && p.k >= 2.2) {
        for (const strip of data.strips) {
          if (strip.id !== focus && !strip.members.includes(focus)) label(strip,strip.id + '  ' + strip.w + ' mm',p,false,true);
        }
      }
      for (const b of [...selected, ...mapZones.filter(z => z.key === active)]) {
        if (b.id === focus) continue;
        if (b.key === 'D' || b.key === 'R') continue;
        if (b.deck && items.get(focus)?.ramp && items.get(focus).ramp.bridge !== b.id) continue;
        if (b.ramp && focus && b.ramp.bridge !== focus) continue;
        const title = b.ramp ? b.id + t(' 落地',' Landing')
          : b.deck || b.key === 'farm' ? b.id + '  ' + partName(b)
          : b.key === 'A' ? b.id + t(' 临河', ' Waterfront') : b.key === 'S' || !b.h ? partName(b) : b.id;
        label(b,title,p,false,true);
      }
    } else if (view.labels) {
      const limit = p.width < 500 ? 4 : p.width < 820 ? 7 : 10;
      const close = p.k > 2.2;
      if(close){
        for(const id of ['E1','E2','E2C','E3','E4','G1']){
          const b=items.get(id);
          label(b,partName(b),p,false,false);
        }
      }
      for (const [id,zh,en] of anchors.slice(0, p.k < 2 ? limit : anchors.length)) {
        if(close && ['E3','E4','E1B','E2D'].includes(id))continue;
        if (items.has(id)) label(items.get(id),t(zh,en),p,false,false);
      }
    }
  }
  return { draw, hit };
}
