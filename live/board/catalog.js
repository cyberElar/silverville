export function catalog(data) {
  const parts = [...data.blocks, ...data.zones];
  const byId = new Map([...parts, ...data.strips].map(item => [item.id, item]));
  const categories = new Map();
  for (const type of data.categories) {
    const members = parts.filter(b => b.key === type.key);
    const blocks = members.filter(b => b.h);
    const west = blocks.filter(b => b.x < 420).length;
    const units = blocks.reduce((sum, b) => sum + (b.units || 0), 0);
    const term = [type.cn, type.en, type.aliases, type.section,
      ...members.map(b => [b.cn,b.en,b.row].join(' '))].join(' ').toLowerCase();
    categories.set(type.key, {...type, members, west, east:blocks.length-west, units, term});
  }
  function search(text) {
    const value = text.normalize('NFKC').trim().toLowerCase();
    const id = value.toUpperCase();
    const exact = byId.get(id);
    if (exact) return { choices:[categories.get(exact.key)], focus:exact.id };
    if (categories.has(id)) return { choices:[categories.get(id)] };
    const words = value.split(/[\s-]+/);
    const choices = [...categories.values()].filter(c => words.every(word => c.term.includes(word))
      || c.members.some(b => b.id.startsWith(id)));
    return { choices };
  }
  return { categories, byId, search };
}

export const sizeOf = b => [b.w,b.d,b.h].join(' × ');
export const sideOf = b => b.x < 420 ? '左板' : '右板';
export const locationOf = b => sideOf(b) + '　X ' + b.x.toFixed(1) + '　Y ' + b.y.toFixed(1) + ' mm';
export const spot = c => '<i class="swatch' + (c.members[0].width ? ' route' : '') +
  '" style="--swatch:' + c.color + '" aria-hidden="true"></i>';

export function listOfParts(blocks, key, side) {
  return blocks.filter(b => (!key || b.key === key) && (!side || (b.x < 420) === (side === 'west')));
}

export function csvFor(parts, categories) {
  const header = ['编号','类别','Type','底板','宽 mm','深 mm','高 mm','整板中心 X mm','整板中心 Y mm',
    '单板中心 X mm','单板中心 Y mm','逆时针角度 °','联排排号','户数','按顺序分户'];
  const lines = parts.map(b => {
    const c = categories.get(b.key);
    return [b.id,b.cn || c.cn,b.en || c.en,sideOf(b),b.w,b.d,b.h,b.x.toFixed(2),b.y.toFixed(2),
      (b.x % 420).toFixed(2),b.y.toFixed(2),(b.a * 180 / Math.PI).toFixed(2),b.row || '',b.units || '',
      b.members?.join(' ') || ''];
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
  scope.add(new Option('全部建筑与设施', ''));
  for (const c of categories.values()) {
    if (c.members[0].h) scope.add(new Option(c.cn + '  ' + c.en, c.key));
  }
  const current = () => listOfParts(el('cutMode').checked ? cuts : data.blocks, scope.value, side.value);
  function render() {
    const rows = current();
    const addresses = listOfParts(data.blocks, scope.value, side.value);
    const hasRows = addresses.some(b => b.row);
    el('cutMode').parentElement.hidden = !hasRows;
    const batch = hasRows && el('cutMode').checked;
    el('rowTitle').textContent = batch ? '分户顺序' : '排号';
    const units = rows.reduce((sum, b) => sum + (b.units || 0),0);
    const strips = new Set(rows.map(b => b.row || b.id));
    el('totals').textContent = rows.length ? addresses.length + ' 个编号　' + strips.size +
      ' 件下料' + (units ? '　' + units + ' 户' : '') : '这张板上没有此类建筑，试试另一张板。';
    exportButton.disabled = !rows.length;
    el('items').innerHTML = rows.map(b => {
      const c = categories.get(b.key);
      return '<tr><td><button data-id="' + b.id + '">' + b.id + '</button></td><td>' +
        spot(c) + (b.cn || c.cn) + '</td><td>' + sideOf(b) + '</td><td>' + sizeOf(b) +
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
    const name = ['Silverville-A2',scope.value || 'all',side.value,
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
