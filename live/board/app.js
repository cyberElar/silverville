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
const { categories, byId, search } = catalog(data);
const view = { ...home, labels:true, bus:false, grid:false, finish:false };
const images = [$('drawing'), $('landscape')];
const canvas = $('map'), input = $('search'), legend = $('legend');
const overlay = markers(canvas, data, images);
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
  if (part?.h) {
    html += '<p>' + part.id + ' ' + partName(part) + '　' + locationOf(part) + '</p>';
    html += '<p class="method">' + methodOf(strip || part) + '</p>';
    if (part.key.startsWith('E') || part.key==='G1') html+='<p>'+categoryHint(c)+'</p>';
  } else html += '<p>' + categoryHint(c) + '</p>';
  if (c.members.length <= 8) {
    html += '<div class="chips' + (c.members.length === 6 ? ' six' : '') + '">' + c.members.map(b =>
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
function locate(id) {
  const b = byId.get(id);
  if (!b) return;
  if (b.key !== active) resetSearch();
  navigation.centre(b);
  select(b.key,id);
}
function filter() {
  const {choices,focus:id} = search(input.value);
  showLegend(choices);
  auto = choices.length === 1;
  if (auto) {
    if (id) {
      navigation.centre(byId.get(id));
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
  tip.innerHTML = '<strong>' + b.id + '　' + partName(b) + '</strong>' +
    (b.h ? '　' + sizeOf(b) + ' mm<small>' + locationOf(b) + '</small>' : '<small>' + t(b.en, categoryName(c)) + '</small>');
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
  ['homes',468,331,-.36,.91,145],['island',380,268,-.24,.81,220],['powerSite',163,509,.08,.94,362]
]) {
  listen(key, () => {
    clear();
    Object.assign(view,{x,y,yaw,tilt,zoom:1});
    const p=projection(view,canvas.clientWidth,canvas.clientHeight);
    view.zoom=Math.min(25,Math.min(p.width,p.height*1.6)/(span*p.k));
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
listen('downloadKit', () => saveFile('Silverville-Workshop.zip',
  Uint8Array.from(atob($('archive').textContent), ch => ch.charCodeAt(0)), 'application/zip'));
for (const btn of document.querySelectorAll('[data-close]')) btn.onclick = () => btn.closest('dialog').close();
for (const [button,id,file] of [['downloadMap','sheetA2','A2'],['downloadTiles','sheetTiles','Tiles'],['downloadKey','sheetA4','Key']]) {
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
  mountTour({data,view,canvas,navigation,render,select,clear,locate,switchView,openCapacity,isEnglish});
  if (requestedFinish) await switchView(true);
  render();
}
start().catch(err => {
  status('loading', '底图加载失败，请用新版 Chrome 或 Edge 重新打开。', 'The map could not load. Reopen it in a recent version of Chrome or Edge.');
  console.error(err);
});
