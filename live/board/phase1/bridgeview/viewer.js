import * as THREE from 'three';
import { createScene } from './scene.js';

const $ = selector => document.querySelector(selector);
const { meshes, mono, arches, assets } = JSON.parse($('#payload').textContent);
let showArches = true, english = false;
const deck = (y, legs = false) => `
  <path fill="#e6f0ff" d="M6 ${y}l65-8 13 6-65 8z"/>
  <path d="M6 ${y}v3l13 6 65-8v-3M19 ${y+6}v3"/>
  <path stroke-dasharray="5 4" d="M13 ${y+3}l64-8"/>
  ${legs ? `<path d="M9 ${y}v-9h4v9M18 ${y+4}v-9h4v9M75 ${y-3}v-9h4v9"/>` : ''}`;
const views = {
  assembled: {
    title: '上下层各 4 车道', guide: '上下对齐，四角落在立柱上',
    text: '每层双向各两车道。上层接两岸引道，下层从桥头转入滨河路。',
    stats: [['桥长', 78], ['桥宽', 15], ['总高', 6.6]],
    icon: deck(35, true) + deck(23),
    yaw: -30, pitch: 21, y: 0, z: 5.8, ramp: 0,
  },
  exploded: {
    title: '一座桥分成两件', guide: '带四根立柱的是下层',
    text: '上层平板压在柱顶，装好后层间净高 5 mm。图中拉大了间距，便于看清对位。',
    stats: [['板厚', 0.8], ['柱高', 5], ['装好后总高', 6.6]],
    icon: deck(44, true) + deck(12) + '<path stroke-dasharray="2 3" d="M11 19v14m9-11v11m57-17v12"/>',
    yaw: -19, pitch: 23, y: 0, z: 17, ramp: 0,
  },
  flat: {
    title: '一桥两件，平放打印', guide: '按图做两套，北桥和南桥各一套',
    text: '两片都平放，立柱朝上。01 和 02 各含两座桥，任选一盘。分开打时，单桥三色盘 05 打两次。',
    stats: [['图示', 2, '件'], ['制作', 2, '套'], ['两桥共计', 4, '件']],
    icon: deck(42, true) + deck(16),
    yaw: 0, pitch: 72, y: 21, z: 0, ramp: 0,
  },
  ramps: {
    title: '东西引道连接上层', guide: '高端接桥，低端贴地',
    text: '两桥共四条直坡。桥端平挑 15 mm，纸坡各折一次。白箭头预告坡脚外路口转向。打印坡脚厚 0.36 mm。',
    stats: [['单侧水平长', 125], ['高差', 6.6], ['含引道全长', 328]],
    icon: '<path fill="#e6f0ff" d="M2 39 28 19h34l26 20h-7L61 23H29L9 39Z"/><path d="M29 23v16h32V23M29 35h32M2 43h86"/>',
    yaw: -31, pitch: 24, y: 0, z: 5.8, ramp: 1,
  },
};

const withArches = {
  assembled: {
    title: '北桥 · 选装双拱', guide: '北侧高拱偏西，南侧低拱偏东',
    text: '上下层各 4 车道。四个拱脚粘在上片，正对下方立柱。关闭「北桥双拱」查看两桥共用的桥身。',
    stats: [['北拱', 30], ['南拱', 22], ['含拱总高', 36.6]],
    icon: deck(44, true) + deck(32) + '<path stroke="#157d85" d="M8 31Q27-16 69 23M20 36Q64-1 81 29"/>',
  },
  exploded: {
    title: '北桥 · 两片桥面和两片拱', guide: '看虚线对准四个拱脚',
    text: '先把上片粘在四根立柱上，再把两片拱竖直粘在上片。拱脚中心距桥端 2.5 mm，距长边 0.75 mm。',
    stats: [['桥面厚', .8], ['层间净高', 5], ['拱片厚', 1.2]],
    icon: deck(45, true) + deck(24) + '<path stroke="#157d85" d="M9 17Q33-8 70 10M20 20Q62-3 81 13"/>',
  },
  flat: {
    title: '北桥 · 桥面与双拱分盘打印', guide: '桥面立柱朝上，两片拱另用 06 盘',
    text: '图示一座北桥的零件方向。01 或 02 已含两座桥的桥面。双拱只打一次，使用 06 或两件 Arch_STL，任选一种。',
    stats: [['桥面', 2, '片'], ['选装拱', 2, '片'], ['拱片厚', 1.2]],
    icon: deck(48, true) + deck(35) + '<path stroke="#157d85" d="M10 16Q32-8 76 8ZM10 27Q57 2 76 19Z"/>',
  },
};
// [heading, assembly cue, directions, three measurement labels]
const en = {
  assembled: ['Four lanes per deck', 'Align the upper deck with all four posts',
    'The upper deck joins the straight ramps. The lower deck turns onto the bank roads. Each deck has two lanes each way.', ['Length','Width','Height']],
  exploded: ['Two decks per bridge', 'The posts belong to the lower deck',
    'Set the upper deck on the four posts. The gap is exaggerated here to show alignment.', ['Thickness','Clearance','Height']],
  flat: ['Print both decks flat', 'Print with the posts facing up',
    'Choose tray 01 or 02 once for both bridges, or print the single-bridge colour tray 05 twice.', ['Shown','Sets','Total']],
  ramps: ['Straight ramps', 'Connect the high ends to the upper deck',
    'Keep the first 15 mm level. Fold each paper ramp once. White arrows show turns beyond the ramp. Printed tips are 0.36 mm thick.', ['Each run','Rise','Overall']],
  assembledT2: ['Optional twin arches', 'The tall north arch peaks west, the low south arch east',
    'Each deck has four lanes. Glue the four feet above the posts. Switch off T2 arches to see the common deck assembly.', ['North','South','Overall']],
  explodedT2: ['Two decks and two arches', 'Follow the dashed lines to align the feet',
    'Glue the upper deck to the posts first. Centre each foot 2.5 mm from an end and 0.75 mm from a long edge.', ['Deck','Clearance','Arch thickness']],
  flatT2: ['Separate print trays', 'Posts up on the deck tray, arches flat on tray 06',
    'The view shows one north bridge. Tray 01 or 02 makes both deck sets. Choose tray 06 once or print both Arch_STL files.', ['Decks','Arches','Arch thickness']],
};

for (const button of document.querySelectorAll('[data-file]')) {
  const name = button.dataset.file;
  if (!assets[name]) continue;
  button.hidden = false;
  button.onclick = () => {
    const bytes = Uint8Array.from(atob(assets[name]), c => c.charCodeAt(0));
    const type = name.endsWith('.pdf') ? 'application/pdf' : 'model/3mf';
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([bytes], { type }));
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 30000);
  };
}
$('[data-open="downloads"]').hidden = !Object.keys(assets).length;
for (const button of document.querySelectorAll('[data-open]')) {
  const modal = document.getElementById(button.dataset.open);
  button.onclick = () => modal.showModal();
  modal.onclick = event => {
    if (event.target === modal && !modal.matches(':hover')) modal.close();
  };
}
function select(attr, value) {
  for (const button of document.querySelectorAll(`[data-${attr}]`)) {
    button.setAttribute('aria-pressed', button.dataset[attr] === value);
  }
}

const stage = $('#stage');
const canvas = $('#model');
const scene = createScene(canvas, $('#shade'), $('#labels'), meshes, mono, arches);
const reduced = matchMedia('(prefers-reduced-motion: reduce)');
let mode, motion, frame, showLabels = true;
let state = { yaw: -30, pitch: 21, y: 0, z: 5.8, ramp: 0, zoom: 1 };
function redraw() {
  if (!frame) frame = requestAnimationFrame(draw);
}
function draw(now) {
  frame = null;
  if (motion) {
    const t = THREE.MathUtils.clamp((now - motion.start) / motion.duration, 0, 1);
    const smooth = t * t * (3 - 2 * t);
    const { from, to } = motion;
    for (const key in state) state[key] = THREE.MathUtils.lerp(from[key], to[key], smooth);
    // Lift clear of the columns before sliding, and lower only once clear.
    if (from.y !== to.y && state.y < 16) state.z = Math.max(state.z, 5.8);
    if (from.y !== to.y && state.y >= 16) state.z = Math.max(state.z, (21 - state.y) * 5.8 / 5);
    if (t === 1) motion = null;
    else redraw();
  }
  scene.render(state, mode, showLabels && (!motion || motion.zoomOnly), showArches, english);
}
function animate(to, zoomOnly = false) {
  const from = { ...state };
  const end = { ...state, ...to };
  end.yaw = from.yaw + THREE.MathUtils.euclideanModulo(end.yaw - from.yaw + 180, 360) - 180;
  if (reduced.matches) {
    state = end;
    motion = null;
  } else motion = { from, to: end, start: performance.now(), duration: zoomOnly ? 140 : 620, zoomOnly };
  redraw();
}
function home() {
  const { yaw, pitch, y, z, ramp } = views[mode];
  animate({ yaw, pitch, y, z, ramp, zoom: 1 });
}
function describe() {
  const optional = showArches && withArches[mode];
  const info = optional || views[mode];
  const [title, guide, text, labels] = en[mode + (optional ? 'T2' : '')];
  $('#location').textContent = showArches
    ? (english ? 'T2 North Bridge' : '北桥 T2')
    : (english ? 'T2 North · T5 South' : '北桥 T2　南桥 T5');
  $('h1').textContent = english ? title : info.title;
  $('footer h2').textContent = english ? guide : info.guide;
  $('footer p').textContent = english ? text : info.text;
  $('#diagram').innerHTML = info.icon;
  $('dl').innerHTML = info.stats.map(([label, n, unit = 'mm'], i) =>
    `<div><dt>${english ? labels[i] : label}</dt><dd>${n}<span>${english && unit !== 'mm' ? '' : unit}</span></dd></div>`).join('');
}
$('#arches').onclick = () => {
  showArches = !showArches;
  $('#arches').setAttribute('aria-pressed', showArches);
  describe();
  redraw();
};
const translations = Array.from(document.querySelectorAll('[data-en]'), element => {
  const node = Array.from(element.childNodes).find(n => n.nodeType === 3 && n.textContent.trim());
  return { node, zh: node.textContent, en: element.dataset.en };
});
$('#language').onclick = () => {
  english = !english;
  document.documentElement.lang = english ? 'en' : 'zh-CN';
  document.title = english ? 'Bridge assembly · Silverville' : '双层车桥装配 · Silverville 银溪平原';
  for (const item of translations) item.node.textContent = english ? item.en : item.zh;
  describe();
  redraw();
};
function changeView(name) {
  mode = name;
  select('mode', mode);
  describe();
  home();
}
for (const button of document.querySelectorAll('[data-mode]')) {
  button.onclick = () => changeView(button.dataset.mode);
}
for (const button of document.querySelectorAll('[data-color]')) {
  button.onclick = () => {
    select('color', button.dataset.color);
    scene.setColor(button.dataset.color === 'color');
    redraw();
  };
}
$('#annotate').onclick = () => {
  showLabels = !showLabels;
  $('#annotate').setAttribute('aria-pressed', showLabels);
  redraw();
};
function zoom(factor) {
  const target = motion?.to ?? state;
  const zoom = THREE.MathUtils.clamp(target.zoom * factor, 0.5, 6);
  if (motion && !motion.zoomOnly) motion.to.zoom = zoom;
  else animate({ zoom }, true);
}
function rotate(dx, dy) {
  const pitch = THREE.MathUtils.clamp(state.pitch + dy, 1, 89.95);
  const yaw = state.yaw + dx;
  if (motion && !motion.zoomOnly) {
    Object.assign(motion.from, { yaw, pitch });
    Object.assign(motion.to, { yaw, pitch });
  } else motion = null;
  Object.assign(state, { yaw, pitch });
  redraw();
}
$('#home').onclick = canvas.ondblclick = home;
$('#in').onclick = () => zoom(1.22);
$('#out').onclick = () => zoom(1 / 1.22);
canvas.addEventListener('wheel', event => {
  event.preventDefault();
  const delta = event.deltaY * (event.deltaMode ? 16 : 1);
  zoom(Math.exp(-THREE.MathUtils.clamp(delta, -180, 180) * 0.0017));
}, { passive: false });
const pointers = new Map();
function distance() {
  const [a, b] = pointers.values();
  return Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY);
}
canvas.onpointerdown = event => {
  if (event.button !== 0) return;
  canvas.setPointerCapture(event.pointerId);
  pointers.set(event.pointerId, event);
};
canvas.onlostpointercapture = event => pointers.delete(event.pointerId);
canvas.onpointermove = event => {
  const last = pointers.get(event.pointerId);
  if (!last) return;
  const before = pointers.size === 2 && distance();
  pointers.set(event.pointerId, event);
  if (before) zoom(distance() / before);
  else if (pointers.size === 1) rotate((last.clientX - event.clientX) * .35, (event.clientY - last.clientY) * .32);
};
window.addEventListener('keydown', event => {
  if ($('dialog[open]') || event.altKey || event.ctrlKey || event.metaKey) return;
  const action = {
    ArrowLeft: () => rotate(-8, 0), ArrowRight: () => rotate(8, 0),
    ArrowUp: () => rotate(0, 6), ArrowDown: () => rotate(0, -6),
    '+': () => zoom(1.22), '=': () => zoom(1.22), '-': () => zoom(1 / 1.22), r: home, R: home,
  }[event.key];
  if (action) { event.preventDefault(); action(); }
});
new ResizeObserver(redraw).observe(stage);
changeView('assembled');
motion = null;
