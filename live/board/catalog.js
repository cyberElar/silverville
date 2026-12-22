import { t, countOf, englishCategory, englishPart, englishSection, partName } from './boardlang.js';

// Distances along the plan, in mm. The tour pins the street end, where z = 0.
function approachZone(ramp) {
  const {id,bridge,points} = ramp;
  const north = bridge === 'T2', west = id.endsWith('W');
  const cn = (north ? '北桥' : '南桥') + (west ? '西' : '东') + '引道';
  const en = (north ? 'North' : 'South') + ' Bridge · ' + (west ? 'west' : 'east') + ' approach';
  const [x,y] = points.at(-1);
  const distances = [0];
  for (let i=1; i<points.length; i++) {
    const [u,v] = points[i-1], [a,b] = points[i];
    distances.push(distances.at(-1) + Math.hypot(a-u,b-v));
  }
  return {id,key:'bridge',x,y,cn,en,ramp,distances};
}

export function catalog(data) {
  // T3 is one printed zone with two independent footbridges. T6 also names
  // the whole rail line. Keep bridge dimensions out of the building inventory.
  const zones = new Map(data.zones.map(z => [z.id,z]));
  const farms = new Map((data.farms || []).map(f => [f.id,f]));
  const approaches = (data.approaches || []).map(approachZone);
  const mapZones = data.zones.filter(z => z.key !== 'bridge' && !approaches.some(a=>a.id===z.id)).map(z =>
    z.key === 'farm' ? {...z,areaM2:farms.get(z.id).areaM2} : z);
  for (const deck of data.bridges) {
    const {id,x,y} = deck;
    const {cn,en} = ({
      T3W:{cn:'西侧上岛步行桥',en:'West island footbridge'},
      T3E:{cn:'东侧上岛步行桥',en:'East island footbridge'},
      T6:{cn:'东西城铁桥',en:'Rail bridge'}
    })[id] || zones.get(id);
    mapZones.push({id,key:'bridge',x,y,cn,en,deck,approaches:approaches.filter(b=>b.ramp.bridge===id)});
  }
  const parts = [...data.blocks, ...mapZones];
  const byId = new Map([...data.zones, ...parts, ...data.strips, ...approaches].map(item => [item.id, item]));
  const categories = new Map();
  for (const type of data.categories) {
    const members = parts.filter(b => b.key === type.key);
    const blocks = members.filter(b => b.h);
    const west = blocks.filter(b => b.x < 380).length;
    const units = blocks.reduce((sum, b) => sum + (b.units || 0), 0);
    const term = [type.cn, type.en, type.aliases, type.section, englishCategory(type), englishSection(type.section),
      ...members.flatMap(b => b.approaches || []).map(b => [b.id,b.cn,b.en].join(' ')),
      ...members.map(b => [b.cn,b.en,englishPart(b),b.row].join(' '))].join(' ').toLowerCase();
    categories.set(type.key, {...type, members, west, east:blocks.length-west, units, term});
  }
  function search(text) {
    const value = text.normalize('NFKC').trim().toLowerCase();
    const id = value.toUpperCase();
    const exact = byId.get(id);
    if (exact) return { choices:[categories.get(exact.key)], focus:exact.id };
    if (categories.has(id)) return { choices:[categories.get(id)] };
    // An exact legend entry takes priority over a partial match in another section.
    const named = [...categories.values()].find(c =>
      [c.cn, c.en, englishCategory(c)].some(name => name.toLowerCase() === value));
    if (named) return { choices:[named] };
    const words = value.split(/[\s-]+/);
    const choices = [...categories.values()].filter(c => words.every(word => c.term.includes(word))
      || c.members.some(b => b.id.startsWith(id)));
    return { choices };
  }
  // Ramps are selectable parts of T2/T5, never additional bridge groups or buildings.
  return { categories, byId, search, approaches, mapZones:mapZones.concat(approaches) };
}

export const sizeOf = b => [b.w,b.d,b.h].map(x=>+x.toFixed(2)).join(' × ');
const csvSide = b => b.x < 380 ? '左板' : '右板';
export const sideOf = b => t(csvSide(b), b.x < 380 ? 'West' : 'East');
export const locationOf = b => sideOf(b) + '　X ' + b.x.toFixed(1) + '　Y ' + b.y.toFixed(1) + ' mm';
export const spot = c => c.sample
  ? '<img class="sample" alt="" src="'+c.sample+'">'
  : '<i class="swatch' + (c.members[0].width ? ' route' : '') +
    '" style="--swatch:' + c.color + '" aria-hidden="true"></i>';

export function listOfParts(blocks, key, side) {
  return blocks.filter(b => (!key || b.key === key) && (!side || (b.x < 380) === (side === 'west')));
}

export function csvFor(parts, categories) {
  const header = ['编号','类别','Type','底板','宽 mm','深 mm','高 mm','整板中心 X mm','整板中心 Y mm',
    '半幅中心 X mm','半幅中心 Y mm','逆时针角度 °','联排排号','户数','按顺序分户','制作方法','可选打印模板'];
  const lines = parts.map(b => {
    const c = categories.get(b.key);
    return [b.id,b.cn || c.cn,b.en || c.en,csvSide(b),b.w,b.d,b.h,b.x.toFixed(2),b.y.toFixed(2),
      (b.x % 380).toFixed(2),b.y.toFixed(2),(b.a * 180 / Math.PI).toFixed(2),b.row || '',b.units || '',
      b.members?.join(' ') || '',b.method,b.model+'.stl'];
  });
  return '\uFEFF' + [header, ...lines].map(row => row.map(value =>
    '"' + String(value).replaceAll('"','""') + '"').join(',')).join('\r\n') + '\r\n';
}

export function saveFile(name, bytes, type) {
  const file = URL.createObjectURL(new Blob([bytes], { type }));
  const link = document.createElement('a');
  link.href = file;
  link.download = name;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(file), 30000);
}

export function inventory(data, categories, locate) {
  const el = id => document.getElementById(id);
  const scope = el('scope'), side = el('side'), dialog = el('inventory');
  const exportButton = el('export');
  const cuts = data.blocks.filter(b => !b.row).concat(data.strips);
  function labelOptions() {
    const selected = scope.value;
    scope.replaceChildren(new Option(t('全部建筑与设施', 'All buildings and facilities'), ''));
    for (const c of categories.values()) {
      if (c.members[0].h) scope.add(new Option(t(c.cn + '  ' + c.en, englishCategory(c)), c.key));
    }
    scope.value = selected;
  }
  labelOptions();
  document.addEventListener('silverville:language', () => {
    labelOptions();
    if (dialog.open) {
      const table = dialog.querySelector('.table'), top = table.scrollTop;
      render();
      table.scrollTop = top;
    }
  });
  const current = () => listOfParts(el('cutMode').checked ? cuts : data.blocks, scope.value, side.value);
  function render() {
    const rows = current();
    const addresses = listOfParts(data.blocks, scope.value, side.value);
    const hasRows = addresses.some(b => b.row);
    el('cutMode').parentElement.hidden = !hasRows;
    const batch = hasRows && el('cutMode').checked;
    el('rowTitle').textContent = batch ? t('分户顺序', 'Homes in order') : t('排号', 'Row');
    const units = rows.reduce((sum, b) => sum + (b.units || 0),0);
    const strips = new Set(rows.map(b => b.row || b.id));
    el('totals').textContent = rows.length
      ? t(addresses.length + ' 个编号　' + strips.size + ' 件下料' + (units ? '　' + units + ' 户' : ''),
          [countOf(addresses.length, 'ID'), countOf(strips.size, 'piece'), units && countOf(units, 'home')].filter(Boolean).join(' · '))
      : t('这张板上没有此类建筑，试试另一张板。', 'No matches on this board. Try the other board.');
    exportButton.disabled = !rows.length;
    el('items').innerHTML = rows.map(b => {
      const c = categories.get(b.key);
      return '<tr><td><button data-id="' + b.id + '">' + b.id + '</button></td><td>' +
        spot(c) + partName(b) + '</td><td>' + sideOf(b) + '</td><td>' + sizeOf(b) +
        '</td><td>' + b.x.toFixed(1) + ' / ' + b.y.toFixed(1) + '</td><td>' +
        (b.members?.join(' ') || b.row || '–') + '</td><td>' + (b.units || '–') + '</td></tr>';
    }).join('');
    dialog.querySelector('.table').scrollTop = 0;
  }
  scope.onchange = side.onchange = el('cutMode').onchange = render;
  el('items').onclick = event => {
    const target = event.target.closest('button[data-id]');
    if (!target) return;
    dialog.close();
    locate(target.dataset.id);
  };
  exportButton.onclick = () => {
    const name = ['Silverville-1200',scope.value || 'all',side.value,
      current().some(b => b.members) && 'strips'].filter(Boolean).join('-');
    saveFile(name + '.csv', csvFor(current(), categories), 'text/csv;charset=utf-8');
  };
  return key => {
    scope.value = key && categories.get(key).members[0].h ? key : '';
    side.value = '';
    el('cutMode').checked = key === 'R';
    render();
    dialog.showModal();
  };
}
