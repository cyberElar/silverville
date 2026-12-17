import { unpack } from '../webmotion.js';
import { icon } from '../icons.js';
import { catalog, inventory, locationOf, saveFile, sizeOf, spot } from './catalog.js';
import { projection, makeScene } from './scene.js';
import { markers } from './markers.js';
import { gestures, home } from './gestures.js';
import { workshopLayout } from './craft.js';
import { assemble, sampleIcons } from './replica.js';
import {mountTour} from './tour.js';
import { bindLanguage, isEnglish, t, countOf, englishSection, categoryName, partName, categoryHint, methodOf } from './boardlang.js';

const $ = id => document.getElementById(id);
const listen = (id, fn) => $(id).addEventListener('click', fn);
const press = (id, value) => $(id).setAttribute('aria-pressed', String(value));
for (const node of document.querySelectorAll('[data-icon]')) {
  node.insertAdjacentHTML('afterbegin', icon(node.dataset.icon, 18));
}
bindLanguage(refreshLanguage);
const data = workshopLayout(JSON.parse($('data').textContent),JSON.parse($('workshop').textContent));
const directory = catalog(data);
const { categories, byId, search, approaches } = directory;
const view = { ...home, labels:true, bus:false, grid:false, finish:false };
const images = [$('drawing'), $('landscape')];
const canvas = $('map'), input = $('search'), legend = $('legend');
const overlay = markers(canvas, data, directory);
const showList = inventory(data, categories, locate);
let active = '', focus = '', auto = false, ready = false, scene, craft;
let nextFrame = 0, hoverPoint;
const messages = new Map();
function status(id, zh, en) {
  messages.set(id, [zh, en]);
  $(id).textContent = t(zh, en);
}
function refreshLanguage() {
  const top = legend.scrollTop, detailTop = $('detail').scrollTop;
  showLegend(search(input.value).choices);
  announce();
  legend.scrollTop = top;
  $('detail').scrollTop = detailTop;
  for (const [id, words] of messages) $(id).textContent = t(...words);
  render();
}
const navigation = gestures(canvas, view, render, pick, hover);

function draw() {
  nextFrame = 0;
  if (!ready || !canvas.clientWidth || !canvas.clientHeight) return;
  const p = projection(view, canvas.clientWidth, canvas.clientHeight);
  scene?.draw(view,p,active);
  overlay.draw(view,p,active,focus,!scene ? craft : null);
  $('zoom').textContent = Math.round(view.zoom * 100) + '%';
  const span = [200,100,50,20,10,5,2,1].find(v => v*p.k < (p.width < 480 ? 75 : 120)) || 1;
  $('scale').firstElementChild.style.width = span * p.k + 'px';
  $('scale').lastElementChild.textContent = span + ' mm · ' + span*1.2 + ' m';
  $('compass').querySelector('i').style.transform = 'rotate(' + Math.atan2(p.s,p.c*p.v) + 'rad)';
  press('tilt',view.tilt === 0);
  $('tilt').lastChild.textContent = view.tilt === 0 ? t('立体', '3D view') : t('俯视', 'Top view');
  $('in').disabled = view.zoom >= 28;
  $('out').disabled = view.zoom <= .7;
  canvas.dataset.view = view.finish ? 'finish' : 'build';
  if (hoverPoint) hover(...hoverPoint);
}
function render() {
  if (!nextFrame) nextFrame = requestAnimationFrame(draw);
}

function showLegend(choices) {
  const sections = new Map();
  for (const c of choices) {
    if (!sections.has(c.section)) sections.set(c.section, []);
    sections.get(c.section).push(c);
  }
  let html = '';
  for (const [section, entries] of sections) {
    html += '<h3>' + t(section, englishSection(section)) + '</h3>';
    for (const c of entries) {
      html += '<button class="row" data-key="' + c.key + '" aria-pressed="false">' +
        spot(c) + '<span class="cn">' + categoryName(c) + '</span>' +
        (isEnglish() ? '' : '<span class="en">' + c.en + '</span>') +
        '<span class="count">' + c.members.length + '</span></button>';
    }
  }
  legend.innerHTML = html || '<p class="empty">' + t('没有匹配项。试试「学校」或 A01。', 'No matches. Try “school” or A01.') + '</p>';
  legend.scrollTop = 0;
}

function approachInfo(part) {
  const {ramp,distances} = part;
  const {flat,run,sheetLength,padSize,supports} = ramp;
  const length = distances.at(-1), [start,,height] = ramp.points[0];
  const slope = (sheetLength-flat).toFixed(1);
  const grade = Math.round(100*ramp.grade) + '%';
  const [depth,width,padHeight] = padSize;
  const pad = [width,depth,padHeight].join(' × ') + ' mm';
  const offset = Math.abs(supports[0].x-start);
  const profile = ramp.points.map(([, , z],i) =>
    (2+196*distances[i]/length).toFixed(2) + ',' + (34-30*z/height).toFixed(2)).join(' ');
  return '<p class="spec">' + part.id + ' · ' + partName(part) + '</p>' +
    '<p>' + ramp.lanes + t(' 车道 · 平面 ', ' lanes · footprint ') + length + ' × ' + ramp.width + ' mm</p>' +
    '<figure class="profile"><figcaption><span>' + ramp.bridge + t(' 上层 ', ' upper ') + height +
    ' mm</span><span>' + t('市政路 ', 'Street ') + '0 mm</span></figcaption>' +
    '<svg viewBox="0 0 200 38" aria-hidden="true"><polyline points="' + profile + '"/></svg>' +
    '<small>' + t(`平挑 ${flat} mm ｜ 斜坡水平长 ${run} mm · ${grade}`,
      `Level ${flat} mm · Run ${run} mm · ${grade} grade`) + '</small></figure>' +
    '<p>' + t('落地点 ', 'Landing · ') + locationOf(part) + '</p>' +
    '<details><summary>' + t('四条同样裁 · 展开 ', 'Four identical strips · ') +
      sheetLength.toFixed(1) + ' × ' + ramp.width + ' mm</summary><p>' +
      t(`从桥端量 ${flat} mm，只折一次。斜面实长约 ${slope} mm。上端搭在上层桥端，坡脚贴底图。每条加一块横向底垫（${pad}），中心距桥端 ${offset} mm，在平挑末端贴好，留出下方滨河路。可用 5 mm 泡沫加 0.8 mm 卡片。`,
        `Fold once ${flat} mm from the bridge end. The slope uses ${slope} mm of paper. Rest the top on the upper deck and glue the foot to the map. Center a ${pad} pad across the strip ${offset} mm from the bridge end, clear of the river road. Use 5 mm foam and 0.8 mm card.`) +
      '</p></details>';
}

function bridgeInfo(part) {
  const b = part.deck;
  const name = b.id + ' · ' + partName(part);
  if (b.levels !== 2) {
    const use = b.access === 'walk'
      ? t('步行专用，净宽 ' + b.clear + ' mm。固定在本侧底板。', 'Pedestrians only. Clear width ' + b.clear + ' mm. Keep on its own board.')
      : t('仅供城铁通行。跨缝只固定一侧。', 'Rail only. Attach to one board at the seam.');
    return '<p class="spec">' + name + '</p><p>' + b.w + ' × ' + b.d + ' mm · ' + use + '</p>';
  }
  const bus = b.id === 'T2' ? 'U1' : 'U3';
  const laneSpan = b.lanesPerDeck * b.laneWidth;
  const slab = [b.w,b.d,b.deckThickness].join(' × ') + ' mm';
  const pad = b.padSize.join(' × ') + ' mm';
  const row = (label, use) => '<div><strong>' + label + '</strong><span>' +
    b.lanesPerDeck + t(' 车道', ' lanes') + '</span><span>' + use + '</span></div>';
  return '<p class="spec">' + name + t(' · 共 ' + b.totalLanes + ' 车道', ' · ' + b.totalLanes + ' lanes') + '</p>' +
    '<div class="decks">' +
    row(t('上层','Upper'), t('直行 + ','Through + ') + bus) +
    row(t('下层','Lower'), t('左右转接滨河路','River road turns')) + '</div>' +
    '<p>' + t('每层双向各 ' + b.lanesPerDirection + ' 条。上层平挑跨过滨河路，两端沿 6% 直坡接外侧市政路。下层两端是丁字路口。路口限流，通行能力不能直接翻倍。',
      'Each deck has ' + b.lanesPerDirection + ' lanes each way. Upper decks cross above the river roads and descend at 6% to city streets. Both lower ends are T-junctions. Junction limits keep capacity from simply doubling.') + '</p>' +
    '<details><summary>' + t('制作尺寸 · 总高 ', 'Build · overall height ') + b.h + ' mm</summary><p>' +
    t(`每桥切 ${b.levels} 片桥面（${slab}），加 ${b.pads.length} 个垫块（${pad}），放在两端步道下，中央留 ${laneSpan} mm。跨缝整桥单侧固定，可拆卸。打印版每桥一件。`,
      `Cut ${b.levels} decks (${slab}) and ${b.pads.length} spacers (${pad}) per bridge. Place spacers under the sidewalks at both ends. Leave ${laneSpan} mm clear in the middle. Fix to one board only for removal. Print as one piece per bridge.`) +
    '</p></details>';
}

const formatArea = area => area.toLocaleString('en-US') + ' m²';

function announce() {
  const c = categories.get(active);
  const part = byId.get(focus);
  for (const row of legend.querySelectorAll('.row')) {
    row.setAttribute('aria-pressed', String(row.dataset.key === active));
  }
  const total = c?.members[0].h ? c.members.length : data.blocks.length;
  $('listCount').textContent = t(total + ' 项', countOf(total, 'item'));
  $('clear').disabled = !c && !input.value;
  $('clear').textContent = $('clear').disabled ? t(data.blocks.length + ' 个编号', countOf(data.blocks.length, 'ID')) : t('显示全部', 'Show all');
  $('erase').hidden = !input.value;
  document.querySelector('.search kbd').hidden = !!input.value;
  $('detail').hidden = !c;
  if (!c) {
    $('detail').replaceChildren();
    return;
  }
  const n = c.members.length;
  let count = t(n + ' 处', countOf(n, 'site'));
  if (c.key === 'bridge') {
    const decks = c.members.reduce((sum,b) => sum + (b.deck.levels || 1),0);
    count = t(n + ' 组 · ' + decks + ' 片桥面 + ' + approaches.length + ' 条引道',
      n + ' bridges · ' + decks + ' decks + ' + approaches.length + ' ramps');
  }
  if (c.key === 'farm') count = t(n + ' 块 · ', countOf(n,'plot') + ' · ') + formatArea(data.farmAreaM2);
  if (c.key === 'A') count = t(n + ' 栋 · ' + c.units + ' 套', countOf(n, 'building') + ' · ' + countOf(c.units, 'unit'));
  if (c.key === 'D') count = t(c.units + ' 栋', countOf(c.units, 'house'));
  if (c.key === 'R') {
    const rows = new Set(c.members.map(b => b.row)).size;
    count = t(c.units + ' 户 · ' + rows + ' 段', countOf(c.units, 'home') + ' · ' + countOf(rows, 'row'));
  }
  let html = '<div class="line"><b>' + spot(c) + '<span>' + categoryName(c) + '<small>' + count + '</small></span></b>' +
    '<button aria-label="' + t('取消高亮', 'Clear highlight') + '" data-clear>' + icon('x',17) + '</button></div>';
  const strip = part?.row ? byId.get(part.row) : part?.members ? part : null;
  if (c.members[0].h) {
    const sizes = new Set(c.members.map(sizeOf));
    const block = part || (sizes.size === 1 && c.members[0]);
    html += '<div class="spec">' + t('左板 ', 'West ') + c.west + t('　右板 ', ' · East ') + c.east + '</div>';
    if (block) {
      const prefix = c.key === 'R' ? (part?.members ? t('整段 ', 'Strip ') : t('每户 ', 'Per home ')) : '';
      html += '<p class="number">' + prefix + sizeOf(block) + ' mm</p>';
    }
    if (strip) {
      html += '<p>' + strip.id + t('　长 ', ' · ') + strip.w + ' mm' + t('　' + strip.units + ' 户', ' · ' + countOf(strip.units, 'home')) + '</p>';
      html += '<p>' + strip.members.join(' · ') + '</p>';
    }
  }
  if (part?.ramp) {
    html += approachInfo(part);
  } else if (part?.deck && c.key === 'bridge') {
    html += bridgeInfo(part);
  } else if (c.key === 'farm') {
    for (const farm of c.members) {
      if (!part || farm === part) html += '<p class="spec">' + farm.id + ' ' + partName(farm) + ' · ' + formatArea(farm.areaM2) + '</p>';
    }
    html += '<p>' + categoryHint(c) + '</p>';
  } else if (part?.h) {
    html += '<p>' + part.id + ' ' + partName(part) + '　' + locationOf(part) + '</p>';
    html += '<p class="method">' + methodOf(strip || part) + '</p>';
    if (part.key.startsWith('E') || ['G1','A','B2','T1'].includes(part.key)) html+='<p>'+categoryHint(c)+'</p>';
  } else html += '<p>' + categoryHint(c) + '</p>';
  if (c.key === 'bridge' && approaches.length && (!part || part.ramp || part.approaches?.length)) {
    const ramps = part?.approaches?.length ? part.approaches : approaches;
    html += '<div class="chips ramps"><span>' + t('上层引道','Ramps') + '</span>' +
      ramps.map(a => '<button data-id="' + a.id + '" aria-label="' + a.id + ' ' + partName(a) +
        '" aria-pressed="' + (focus === a.id) + '">' + a.id + '</button>').join('') + '</div>';
    if (!part) {
      const pads = data.bridges.reduce((sum,b)=>sum+(b.pads?.length || 0),0);
      const feet = approaches.reduce((sum,a)=>sum+a.ramp.supports.length,0);
      html += '<p>' + t(`桥主体用 ${pads} 个垫块，引道另用 ${feet} 个底垫。点引道编号看折法。`,
        `Use ${pads} bridge spacers and ${feet} ramp pads. Select a ramp for folding instructions.`) + '</p>';
    }
  }
  if (c.key === 'T1' || c.key === 'bus') {
    const [,x,y] = data.stations.T1;
    html += '<p class="spec">' + t('银溪站公交站位','Station bus stop') + ' · X ' + x.toFixed(1) + '　Y ' + y.toFixed(1) + ' mm</p>';
  }
  if (c.members.length <= 8) {
    html += '<div class="chips' + (c.members.length === 6 ? ' six' : c.key === 'bridge' ? ' bridges' : '') + '">' + c.members.map(b =>
      '<button data-id="' + b.id + '" aria-label="' + t('定位 ', 'Locate ') + b.id + '" aria-pressed="' + (b.id === focus) + '">' +
      (c.key === 'S' ? partName(b) : b.id) + '</button>').join('') + '</div>';
  }
  if (part || view.zoom > 1.5) {
    html += '<button class="jump" data-all>' + icon('fit',15) + t('查看全部' + c.cn, 'Show all on map') + '</button>';
  } else if (c.members.length > 8) {
    const title = c.key === 'R' ? t('查看分段尺寸', 'See strip sizes') : t('按编号查看', 'Browse by ID');
    html += '<button class="jump" data-list>' + icon('list',15) + title + '</button>';
  }
  $('detail').innerHTML = html;
  $('detail').scrollTop = 0;
}

function select(key, id = '') {
  active = key;
  focus = id;
  announce();
  hover();
  render();
}
function resetSearch() {
  auto = false;
  if (input.value || !legend.children.length) {
    input.value = '';
    showLegend([...categories.values()]);
  }
}
function clear() {
  resetSearch();
  select('');
}
function centrePart(b) {
  if (b.ramp || b.approaches?.length) {
    const points = b.ramp ? b.ramp.points : b.approaches.flatMap(a=>a.ramp.points);
    // Fit the actual projected road, preserving the user's yaw and tilt.
    const p = projection({...view,zoom:1},canvas.clientWidth,canvas.clientHeight);
    const xy = points.map(pt=>p.project(...pt));
    const xs = xy.map(pt=>pt[0]), ys = xy.map(pt=>pt[1]);
    const left = Math.min(...xs), right = Math.max(...xs), top = Math.min(...ys), bottom = Math.max(...ys);
    const [dx,dy] = p.delta((left+right-p.width)/2,(top+bottom-p.height)/2);
    navigation.centre({x:view.x+dx,y:view.y+dy});
    view.zoom = Math.max(.7,Math.min(14,(p.width-60)/(right-left+36*p.k),(p.height-80)/(bottom-top+36*p.k)));
    return;
  }
  navigation.centre(b.deck || b);
}
function locate(id) {
  const b = byId.get(id);
  if (!b) return;
  if (b.key !== active || (input.value && search(input.value).focus)) resetSearch();
  centrePart(b);
  select(b.key,id);
}
function filter() {
  const {choices,focus:id} = search(input.value);
  showLegend(choices);
  auto = choices.length === 1;
  if (auto) {
    if (id) {
      centrePart(byId.get(id));
      select(choices[0].key,id);
    } else {
      navigation.fit();
      select(choices[0].key);
    }
  } else {
    if (focus) navigation.fit();
    select('');
  }
}

input.oninput = e => { if (!e.isComposing) filter(); };
input.addEventListener('compositionend', filter);
input.onkeydown = e => {
  if (e.isComposing) return;
  if (e.key === 'Escape') {
    e.stopPropagation();
    input.blur();
    clear();
    return;
  }
  if (e.key !== 'Enter') return;
  const first = legend.querySelector('.row');
  if (first && !focus) {
    navigation.fit();
    select(first.dataset.key);
  }
  input.blur();
};
legend.onclick = e => {
  const btn = e.target.closest('.row');
  if (!btn) return;
  const key = btn.dataset.key;
  if (active === key && !auto) { navigation.fit(); clear(); }
  else {
    auto = false;
    navigation.fit();
    select(key);
  }
};
$('detail').onclick = e => {
  const btn = e.target.closest('button');
  if (!btn) return;
  if (btn.dataset.id) locate(btn.dataset.id);
  if (btn.hasAttribute('data-clear')) { navigation.fit(); clear(); }
  if (btn.hasAttribute('data-list')) showList(active);
  if (btn.hasAttribute('data-all')) {
    navigation.fit();
    select(active);
  }
};
function hover(x,y) {
  hoverPoint = x === undefined ? null : [x,y];
  const tip = $('tooltip');
  const b = x === undefined ? null : overlay.hit(x,y);
  canvas.toggleAttribute('data-hover',!!b);
  tip.hidden = !b;
  if (!b) return;
  const c = categories.get(b.key);
  const info = b.ramp ? t('上层 → 板内市政路', 'Upper deck → city street')
    : b.deck?.levels === 2 ? t('上下各 ' + b.deck.lanesPerDeck + ' 车道', b.deck.lanesPerDeck + ' lanes on each deck')
    : b.key === 'farm' ? formatArea(b.areaM2) : t(b.en, categoryName(c));
  tip.innerHTML = '<strong>' + b.id + '　' + partName(b) + '</strong>' +
    (b.h ? '　' + sizeOf(b) + ' mm<small>' + locationOf(b) + '</small>' : '<small>' + info + '</small>');
  tip.style.left = Math.max(6,Math.min(canvas.clientWidth-tip.offsetWidth-6,x+15)) + 'px';
  tip.style.top = (y-tip.offsetHeight-14 < 0 ? y+15 : y-tip.offsetHeight-14) + 'px';
}
function pick(x,y) {
  const b = overlay.hit(x,y);
  if (!b) return clear();
  resetSearch();
  select(b.key,b.id);
}

let requestedFinish = false;
async function switchView(finish) {
  requestedFinish = finish;
  if (finish && scene) {
    status('loading', '加载打印件预览…', 'Loading 3D prints…');
    $('loading').hidden = false;
    try { await scene.load(); }
    catch (err) {
      console.error(err);
      scene = null;
      $('solid').hidden = true;
      status('hint', '轻量视图仅显示手工白模', 'Basic view only shows the handmade model.');
    }
    if (!requestedFinish) return;
  }
  if (ready) $('loading').hidden = true;
  view.finish = finish;
  press('build', !finish);
  press('finish', finish);
  hover();
  render();
}

listen('build', () => switchView(false));
listen('finish', () => switchView(true));
for (const [key,x,y,yaw,tilt,span] of [
  ['homes',380,258,-.16,.79,390],['island',380,268,-.24,.81,220],['powerSite',163,509,.08,.94,362]
]) {
  listen(key, () => {
    clear();
    Object.assign(view,{x,y,yaw,tilt,zoom:1});
    const p=projection(view,canvas.clientWidth,canvas.clientHeight);
    view.zoom=Math.min(25,Math.min(p.width,p.height*1.6)/(span*p.k));
    if (key === 'homes') select('A');
    render();
  });
}
listen('clear', () => { navigation.fit(); clear(); });
listen('erase', () => { navigation.fit(); clear(); input.focus(); });
listen('list', () => showList(active));
listen('fit', () => { navigation.fit(); select(active); });
listen('zoom', () => navigation.zoom(1/view.zoom));
listen('in', () => navigation.zoom(1.4));
listen('out', () => navigation.zoom(1/1.4));
listen('compass', () => { view.yaw = 0; render(); });
listen('tilt', () => { view.tilt = view.tilt ? 0 : home.tilt; render(); });
for (const key of ['labels','bus','grid']) {
  listen(key, () => { view[key] = !view[key]; press(key,view[key]); render(); });
}
listen('fullscreen', async () => {
  try {
    if (document.fullscreenElement) await document.exitFullscreen();
    else await document.documentElement.requestFullscreen();
  } catch {
    status('hint', '浏览器限制了全屏显示', 'Full screen is unavailable in this browser.');
  }
});
$('fullscreen').hidden = !document.fullscreenEnabled;
document.onfullscreenchange = () => press('fullscreen',!!document.fullscreenElement);
let capacityUrl, capacityLoaded = false, pendingNavigation;
const frame = $('capacityFrame');
frame.addEventListener('load', () => {
  if (!frame.hasAttribute('src')) return;
  capacityLoaded = true;
  if (pendingNavigation) frame.contentWindow.postMessage(pendingNavigation, '*');
  pendingNavigation = null;
});

async function openCapacity(page = 'overview', home, dest) {
  try {
    if (!capacityUrl) {
      capacityUrl = unpack('capData').then(bytes =>
        URL.createObjectURL(new Blob([bytes], {type:'text/html;charset=utf-8'})));
    }
    const url = await capacityUrl;
    const lang = t('zh', 'en');
    const message = {type:'silverville:navigate', lang, page, home, dest};
    if (!frame.hasAttribute('src')) {
      const params = new URLSearchParams({lang, page});
      if (home) params.set('home', home);
      if (dest) params.set('dest', dest);
      frame.src = url + '#' + params;
    } else if (capacityLoaded) {
      frame.contentWindow.postMessage(message, '*');
    } else {
      pendingNavigation = message;
    }
    if (!$('capWindow').open) $('capWindow').showModal();
  } catch (err) {
    capacityUrl = null;
    console.warn(err);
    status('hint', '请直接打开 Silverville-Capacity.html 查看试算', 'Open Silverville-Capacity.html directly to run the study.');
  }
}
listen('capacity', () => {
  const chosen = byId.get(focus);
  const address = chosen?.members?.[0] || (chosen?.units ? focus : undefined);
  openCapacity(address ? 'transport' : 'overview', address);
});
function restoreBoardFocus() {
  if (document.activeElement === frame || document.activeElement === document.body) {
    canvas.focus({preventScroll:true});
  }
}
window.addEventListener('message', e => {
  if (e.source !== frame.contentWindow || !$('capWindow').open) return;
  if (e.data?.type === 'silverville:locale' && ['en','zh'].includes(e.data.lang)) {
    if ((e.data.lang==='en')!==isEnglish()) $('lang').click();
    return;
  }
  if (e.data !== 'silverville:closeCapacity') return;
  $('capWindow').close();
  restoreBoardFocus();
});
$('capWindow').addEventListener('close', restoreBoardFocus);
listen('help', () => $('instructions').showModal());
listen('print', () => $('paper').showModal());
listen('downloadBridgeKit', () => saveFile('Silverville-Bridges-3D.zip',
  Uint8Array.from(atob($('bridgePackData').textContent), ch => ch.charCodeAt(0)), 'application/zip'));
listen('downloadKit', () => saveFile('Silverville-Workshop.zip',
  Uint8Array.from(atob($('archive').textContent), ch => ch.charCodeAt(0)), 'application/zip'));
for (const btn of document.querySelectorAll('[data-close]')) btn.onclick = () => btn.closest('dialog').close();
for (const [button,id,file] of [
  ['downloadBridges','bridgeSheets','Bridges'],['downloadNoiseScreen','noiseSheet','NoiseScreen'],
  ['downloadMap','sheetA2','A2'],['downloadTiles','sheetTiles','Tiles'],['downloadKey','sheetA4','Key']
]) {
  listen(button, () => saveFile('Silverville-' + file + '.pdf',
    Uint8Array.from(atob($(id).textContent), ch => ch.charCodeAt(0)), 'application/pdf'));
}
window.addEventListener('keydown', e => {
  if (e.defaultPrevented || e.isComposing || e.metaKey || e.altKey || e.ctrlKey || document.querySelector('dialog[open]')) return;
  if (e.target.isContentEditable || e.target.matches?.('input, textarea')) return;
  switch (e.key) {
    case 'Escape': clear(); break;
    case 'l': case 'L': if (!e.repeat) $('lang').click(); break;
    case '/': e.preventDefault();input.focus();input.select();break;
    case '1': switchView(false);break;
    case '2': switchView(true);break;
    case 'Home': e.preventDefault();$('fit').click();break;
    case '=': case '+': $('in').click();break;
    case '-': $('out').click();break;
  }
});
showLegend([...categories.values()]);
announce();
const observer = new ResizeObserver(render);
observer.observe($('stage'));
window.addEventListener('resize', render);
$('solid').addEventListener('webglcontextlost', e => {
  e.preventDefault();
  scene = null;
  $('solid').hidden = true;
  render();
});
$('solid').addEventListener('webglcontextrestored', () => location.reload());
async function start() {
  await Promise.all(images.map(image=>image.decode()));
  craft=assemble(data,images[0]);
  for(const [key,sample] of sampleIcons(craft))categories.get(key).sample=sample;
  showLegend(search(input.value).choices);
  announce();
  try {
    scene = makeScene($('solid'),data,images,render,craft);
  } catch(err) {
    console.warn('无法启动 WebGL，已切换到手工纸面预览。',err);
    $('solid').hidden=true;
  }
  if (!scene) status('hint', '当前使用轻量视图', 'Basic view');
  ready = true;
  $('loading').hidden = true;
  const tourData = {...data,zones:[...data.zones,...approaches]};
  mountTour({data:tourData,view,canvas,navigation,render,select,clear,locate,switchView,openCapacity,isEnglish});
  if (requestedFinish) await switchView(true);
  render();
}
start().catch(err => {
  status('loading', '底图加载失败，请用新版 Chrome 或 Edge 重新打开。', 'The map could not load. Reopen it in a recent version of Chrome or Edge.');
  console.error(err);
});
