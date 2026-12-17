import {build} from 'esbuild';
import {readFile,writeFile} from 'node:fs/promises';
import {gzipSync} from 'node:zlib';
const file=(path)=>readFile(path,'utf8');
const tmp='tmp/live/';
const read=async name=>JSON.parse(await file(tmp+name+'.json'));
const plan=await read('plan');
const payload=Buffer.from(JSON.stringify({...plan,study:await read('study'),trees:await read('plants'),motion:await read('movement')}));
const result=await build({entryPoints:['live/main.js'],bundle:true,format:'iife',target:'es2020',minify:true,legalComments:'none',write:false});
const mesh=await readFile(tmp+'geometry.gz');
const css=await file('live/view.css');
const lic=await file('node_modules/three/LICENSE');
const html=(await file('live/view.html')).replace('/* STYLE */',()=>css)
.replace('@@MESH@@',()=>mesh.toString('base64'))
.replace('@@ROUTES@@',()=>gzipSync(payload,{level:7}).toString('base64'))
.replace('/* APPLICATION */',()=>result.outputFiles[0].text.replace(/<\/script/gi,'<\\/script'))
.replace('</html>',()=>'<\!-- Three.js license\n'+lic+' -->\n</html>');
await writeFile('output/live/Silverville-Live.html',html);
console.log('Ready',html.length,'bytes');

// A second, lightweight deliverable for classroom computers without WebGL.
const lightApp=await build({entryPoints:['live/atlas.js'],bundle:true,format:'iife',target:'es2020',minify:true,legalComments:'none',write:false});
const diagram=(await file('live/view.html')).split('<dialog id="atlas">')[1].split('</dialog>')[0]
  .replace('课堂模型图例','Silverville　银溪河谷')
  .replace('<button data-icon="x" id="guideClose" aria-label="关闭图例"></button>','<nav id="links"><a href="Silverville-Live.mp4">短片</a><a href="Silverville-Live.html">三维漫游</a><a href="Silverville-Field-Kit.pdf">制作手册</a></nav>')
  .replace('<div id="guideTags">','<canvas id="movingMap" aria-hidden="true"></canvas><div id="guideTags">')
  .replace('点选图号可在三维城市中定位。','点选图号可查看底图坐标。')
  .replace('<div id="guideList"></div>','<div id="result" hidden></div><div id="guideList"></div>')
  .replace('<div class="caption">点选','<div class="caption">点选');
const displays=JSON.parse(payload);
const active=displays.motion.actors.filter(a=>['water','bus','rail','road'].includes(a.kind));
const routeIds=[...new Set(active.map(a=>a.route))];
displays.motion.paths=routeIds.map(id=>displays.motion.paths[id]);
displays.motion.actors=active.map(a=>({...a,route:routeIds.indexOf(a.route)}));
delete displays.trees;
const more=await file('live/atlas.css');
const page='<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Silverville · 城市图例</title><style>'+css+more+'</style></head><body><dialog open id="atlas">'+diagram+'<div id="transit"><button id="playMap">暂停</button><button id="pace">1×</button><button id="restart">从头播放</button><span>紫色公交　绿色列车　蓝色船只　深灰汽车</span></div></dialog><script type="application/json" id="network">'+JSON.stringify(displays).replaceAll('<','\\u003c')+'</script><script>'+lightApp.outputFiles[0].text+'</script></body></html>';
await writeFile('output/live/Silverville-Atlas.html',page);
console.log('Offline atlas ready',page.length,'bytes');
