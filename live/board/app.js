import { icon } from '../icons.js';
import { catalog, inventory, locationOf, saveFile, sizeOf, spot } from './catalog.js';
import { projection, makeScene } from './scene.js';
import { markers } from './markers.js';
import { gestures, home } from './gestures.js';

const $ = id => document.getElementById(id);
const listen = (id, fn) => $(id).addEventListener('click', fn);
const press = (id, value) => $(id).setAttribute('aria-pressed', String(value));
for (const node of document.querySelectorAll('[data-icon]')) {
  node.insertAdjacentHTML('afterbegin', icon(node.dataset.icon, 18));
}
const data = JSON.parse($('data').textContent);
const { categories, byId, search } = catalog(data);
const view = { ...home, labels:true, bus:false, grid:false, finish:false };
const images = [$('drawing'), $('landscape')];
const canvas = $('map'), input = $('search'), legend = $('legend');
const overlay = markers(canvas, data, images);
const showList = inventory(data, categories, locate);
let active = '', focus = '', auto = false, ready = false, scene;
let nextFrame = 0;
const navigation = gestures(canvas, view, render, pick, hover);

function draw() {
  nextFrame = 0;
  if (!ready || !canvas.clientWidth || !canvas.clientHeight) return;
  const p = projection(view, canvas.clientWidth, canvas.clientHeight);
  scene?.draw(view,p,active);
  overlay.draw(view,p,active,focus,!scene);
  $('zoom').textContent = Math.round(view.zoom * 100) + '%';
  const span = [200,100,50,20,10,5,2,1].find(v => v*p.k < (p.width < 480 ? 75 : 120)) || 1;
  $('scale').firstElementChild.style.width = span * p.k + 'px';
  $('scale').lastElementChild.textContent = span + ' mm';
  $('compass').querySelector('i').style.transform = 'rotate(' + Math.atan2(p.s,p.c*p.v) + 'rad)';
  press('tilt',view.tilt === 0);
  $('tilt').lastChild.textContent = view.tilt === 0 ? '立体' : '俯视';
  $('in').disabled = view.zoom >= 28;
  $('out').disabled = view.zoom <= .7;
  canvas.dataset.view = view.finish ? 'finish' : 'build';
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
    html += '<h3>' + section + '</h3>';
    for (const c of entries) {
      html += '<button class="row" data-key="' + c.key + '" aria-pressed="false">' +
        spot(c) + '<span class="cn">' + c.cn + '</span><span class="en">' + c.en +
        '</span><span class="count">' + c.members.length + '</span></button>';
    }
  }
  legend.innerHTML = html || '<p class="empty">没有匹配项。试试「学校」或 A01。</p>';
  legend.scrollTop = 0;
}

function announce() {
  const c = categories.get(active);
  const part = byId.get(focus);
  for (const row of legend.querySelectorAll('.row')) {
    row.setAttribute('aria-pressed', String(row.dataset.key === active));
  }
  $('listCount').textContent = (c?.members[0].h ? c.members.length : data.blocks.length) + ' 项';
  $('clear').disabled = !c && !input.value;
  $('clear').textContent = $('clear').disabled ? data.blocks.length + ' 个编号' : '显示全部';
  $('erase').hidden = !input.value;
  document.querySelector('kbd').hidden = !!input.value;
  $('detail').hidden = !c;
  if (!c) {
    $('detail').replaceChildren();
    return;
  }
  let count = c.members.length + ' 处';
  if (c.key === 'A') count = c.members.length + ' 栋 · ' + c.units + ' 套';
  if (c.key === 'D') count = c.units + ' 栋';
  if (c.key === 'R') count = c.units + ' 户 · ' + new Set(c.members.map(b => b.row)).size + ' 段';
  let html = '<div class="line"><b>' + spot(c) + c.cn + '　' + count + '</b>' +
    '<button aria-label="取消高亮" data-clear>' + icon('x',17) + '</button></div>';
  if (c.members[0].h) {
    const sizes = new Set(c.members.map(sizeOf));
    const block = part || (sizes.size === 1 && c.members[0]);
    html += '<div class="spec">左板 ' + c.west + '　右板 ' + c.east + '</div>';
    if (block) {
      const prefix = c.key === 'R' ? (part?.members ? '整段 ' : '每户 ') : '';
      html += '<p class="number">' + prefix + sizeOf(block) + ' mm</p>';
    }
    if (part?.row || part?.members) {
      const strip = byId.get(part.row || part.id);
      html += '<p>' + strip.id + '　长 ' + strip.w + ' mm　' + strip.units + ' 户</p>';
      html += '<p>' + strip.members.join(' · ') + '</p>';
    }
  }
  if (part?.h) {
    html += '<p>' + part.id + (part.cn ? ' ' + part.cn : '') + '　' + locationOf(part) + '</p>';
  } else html += '<p>' + c.hint + '</p>';
  if (c.members.length <= 8) {
    html += '<div class="chips' + (c.members.length === 6 ? ' six' : '') + '">' + c.members.map(b =>
      '<button data-id="' + b.id + '" aria-label="定位 ' + b.id + '" aria-pressed="' + (b.id === focus) + '">' +
      (c.key === 'S' ? b.cn : b.id) + '</button>').join('') + '</div>';
  }
  if (part || view.zoom > 1.5) {
    html += '<button class="jump" data-all>' + icon('fit',15) + '查看全部' + c.cn + '</button>';
  } else if (c.members.length > 8) {
    const title = c.key === 'R' ? '查看分段尺寸' : '按编号查看';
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
  if (e.isComposing || e.key !== 'Enter') return;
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
  const tip = $('tooltip');
  const b = x === undefined ? null : overlay.hit(x,y);
  canvas.toggleAttribute('data-hover',!!b);
  tip.hidden = !b;
  if (!b) return;
  const c = categories.get(b.key);
  tip.innerHTML = '<strong>' + b.id + '　' + (b.cn || c.cn) + '</strong>' +
    (b.h ? '　' + sizeOf(b) + ' mm<small>' + locationOf(b) + '</small>' : '<small>' + b.en + '</small>');
  tip.style.left = Math.max(6,Math.min(canvas.clientWidth-tip.offsetWidth-6,x+15)) + 'px';
  tip.style.top = (y-tip.offsetHeight-14 < 0 ? y+15 : y-tip.offsetHeight-14) + 'px';
}
function pick(x,y) {
  const b = overlay.hit(x,y);
  if (!b) return clear();
  resetSearch();
  if (active !== b.key && view.zoom > 1.5) navigation.fit();
  select(b.key,b.id);
}

let requestedFinish = false;
async function switchView(finish) {
  requestedFinish = finish;
  if (finish && scene) {
    $('loading').textContent = '加载建筑立面…';
    $('loading').hidden = false;
    try { await scene.load(); }
    catch (err) {
      console.error(err);
      scene = null;
      $('solid').hidden = true;
      $('hint').textContent = '当前使用轻量视图';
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
    $('hint').textContent = '浏览器限制了全屏显示';
  }
});
$('fullscreen').hidden = !document.fullscreenEnabled;
document.onfullscreenchange = () => press('fullscreen',!!document.fullscreenElement);
listen('help', () => $('instructions').showModal());
listen('print', () => $('paper').showModal());
for (const btn of document.querySelectorAll('[data-close]')) btn.onclick = () => btn.closest('dialog').close();
for (const [button,id,file] of [['downloadMap','sheetA2','A2'],['downloadKey','sheetA4','Key']]) {
  listen(button, () => saveFile('Silverville-' + file + '.pdf',
    Uint8Array.from(atob($(id).textContent), ch => ch.charCodeAt(0)), 'application/pdf'));
}
window.addEventListener('keydown', e => {
  if (e.isComposing || e.metaKey || e.altKey || e.ctrlKey || document.querySelector('dialog[open]')) return;
  if (e.key === 'Escape') { input.blur(); clear(); return; }
  if (e.target === input) return;
  switch (e.key) {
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
  scene = await makeScene($('solid'),data,images,render);
  if (!scene) $('hint').textContent = '当前使用轻量视图';
  ready = true;
  $('loading').hidden = true;
  if (requestedFinish) await switchView(true);
  render();
}
start().catch(err => {
  $('loading').textContent = '底图加载失败，请用新版 Chrome 或 Edge 重新打开。';
  console.error(err);
});
