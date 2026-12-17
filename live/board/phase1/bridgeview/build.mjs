import { build } from 'esbuild';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';

const root = dirname(fileURLToPath(import.meta.url));
const { values: { parts, out } } = parseArgs({
  options: { parts: { type: 'string' }, out: { type: 'string' } },
});
if (!parts || !out || !/\.html?$/i.test(out)) {
  throw new Error('用法：node live/board/phase1/bridgeview/build.mjs --parts <目录> --out <新文件.html>');
}

const names = ['grayLower', 'grayUpper', 'whiteLower', 'whiteUpper', 'yellowLower', 'yellowUpper', 'ramp'];
const data = JSON.parse(await readFile(join(parts, 'preview.json'), 'utf8'));
const meshes = {};
const triplets = (rows, check) => Array.isArray(rows) && rows.length > 0 &&
  rows.every(row => Array.isArray(row) && row.length === 3 && row.every(check));
function checkedMesh(parts, name) {
  const found = parts.filter(part => part.name === name);
  if (found.length !== 1) throw new Error(`preview.json 需要且仅需要一个 ${name}`);
  const { vertices, faces } = found[0];
  if (!triplets(vertices, Number.isFinite) ||
      !triplets(faces, i => Number.isInteger(i) && i >= 0 && i < vertices.length)) {
    throw new Error(`${name} 顶点或三角面索引无效`);
  }
  return { vertices, faces };
}
for (const name of names) meshes[name] = checkedMesh(data.parts, name);
if (data.arches?.length !== 2) throw Error('需要北桥两片拱');
for (const name of ['North', 'South']) {
  const { vertices } = checkedMesh(data.arches, name);
  const z = vertices.map(v => v[2]);
  if (Math.min(...z) !== 6.6 || Math.abs(Math.max(...z) - (name === 'North' ? 36.6 : 28.6)) > .002)
    throw Error('北桥拱脚或拱高不符 ' + name);
}

// The single-colour deck has physically recessed dashes and arrows. Use
// the exported STL triangles directly so the preview also shows those grooves.
const mono = {};
for (const level of ['Lower', 'Upper']) {
  const raw = await readFile(join(parts, 'Flat_STL', level + '.stl'));
  const count = raw.readUInt32LE(80), vertices = [], faces = [];
  if (raw.length !== 84 + count * 50 || count < 1) throw Error('Invalid '+level+' surface');
  for (let j = 0; j < count; j++) {
    const base = 96 + j * 50;
    for (let i=0;i<3;i++) vertices.push([0,4,8].map(k=>raw.readFloatLE(base+12*i+k)));
    faces.push([j*3,j*3+1,j*3+2]);
  }
  if(!triplets(vertices, Number.isFinite))throw Error('Invalid vertex in '+level);
  mono[level] = {vertices,faces};
}

const template = await readFile(join(root, 'index.html'), 'utf8');
const assets = {};
for (const name of new Set(Array.from(template.matchAll(/data-file="([^"]+)"/g), match => match[1]))) {
  try {
    assets[name] = await readFile(join(parts, name), 'base64');
  } catch (error) {
    if (error.code !== 'ENOENT') throw error;
  }
}
const [css, license, compiled] = await Promise.all([
  readFile(join(root, 'style.css'), 'utf8'),
  readFile(new URL('../LICENSE', import.meta.resolve('three')), 'utf8'),
  build({ entryPoints: [join(root, 'viewer.js')], bundle: true, write: false,
    minify: true, target: 'es2020', format: 'iife', legalComments: 'inline' }),
]);
const html = template
  .replace('/* CSS */', () => css)
  .replace('<!-- DATA -->', () => JSON.stringify({ meshes, mono, arches: data.arches, assets }))
  .replace('/* JS */', () => `/*! ${license} */\n${compiled.outputFiles[0].text}`);
await mkdir(dirname(out), { recursive: true });
await writeFile(out, html, { flag: 'wx' });
console.log(`${out} · 7 个三色与引道网格 + 2 个单色网格 + 2 片北桥拱 · ${Object.keys(assets).length} 个下载文件 · ${Buffer.byteLength(html)} B`);
