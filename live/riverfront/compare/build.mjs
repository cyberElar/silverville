import { parseArgs } from 'node:util';
import { readFileSync, writeFileSync } from 'node:fs';
import {readJSON} from './plans.mjs';
import {compose} from './compose.mjs';

const paths = ['live-before','live-after','board-before','board-after','addresses','out'];
const usage = 'node live/riverfront/compare/build.mjs ' +
  paths.map(name => '--' + name + ' <path>').join(' ') + ' [--limit 200]';

function build() {
  const {values: args} = parseArgs({options: {
    ...Object.fromEntries(paths.map(k => [k,{type:'string'}])),
    limit:{type:'string',default:'200'},help:{type:'boolean',short:'h'}
  }});
  if (args.help) return console.log(usage);
  if (paths.some(k => !args[k])) throw new Error(usage);
  const limit = Number(args.limit);
  if (!Number.isFinite(limit) || limit<=0) throw new Error('--limit 须为正数，单位为米');
  if (!/\.html?$/i.test(args.out)) throw new Error('--out 须指定 .html 或 .htm 文件');
  const pair=label=>Object.fromEntries(['live','board'].map(mode=>
    [mode,readJSON(readFileSync(args[mode+'-'+label]))]));
  const html=compose(pair('before'),pair('after'),readFileSync(args.addresses),limit);
  writeFileSync(args.out, html, {flag:'wx'});
  console.log(args.out);
}
try { build(); }
catch (e) {
  console.error(e.code === 'EEXIST' ? '目标文件已存在，请用 --out 指定新文件。' : e.message);
  process.exitCode = 1;
}
