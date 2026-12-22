import {build} from 'esbuild';
import {readFile,writeFile} from 'node:fs/promises';
const get=path=>readFile(path,'utf8');
const result=await build({entryPoints:['src/app.js'],bundle:true,minify:true,write:false,format:'iife',target:'es2020',legalComments:'none'});
const styles=await get('src/styles.css');
const metro=(await readFile('assets/metro.bin.gz')).toString('base64');
const html=(await get('src/index.html')).replace('/*STYLES*/',()=>styles)
  .replace('<script>/*APP*/',()=>'<script type="application/octet-stream" id="metro">'+metro+'</script>\n<script>/*APP*/')
  .replace('/*APP*/',()=>result.outputFiles[0].text.replace(/<\/script/gi,'<\\/script'))
  .replace('</html>','<!-- Three.js license\n'+(await get('node_modules/three/LICENSE'))+'-->\n</html>');
await writeFile('output/legacy/Silverville.html',html);
console.log('output/legacy/Silverville.html',html.length,'characters');
