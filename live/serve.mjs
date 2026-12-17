import {createServer} from 'node:http';
import {readFile} from 'node:fs/promises';
const port=Number(process.env.PORT||5193);
const reviewed=new Set();
const server=createServer(async(req,res)=>{
  const requestPath=req.url.split('?')[0];
  if(!['/','/Silverville-Live.html','/Silverville-Atlas.html','/Silverville-A2.html'].includes(requestPath)){res.writeHead(404);res.end();return}
  try{
    const filename=requestPath==='/'?'Silverville-Live.html':requestPath.slice(1);
    const folder=filename==='Silverville-A2.html'?'../':'../output/live/';
    const html=await readFile(new URL(folder+filename,import.meta.url));
    res.writeHead(200,{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store'});res.end(html)
    reviewed.add(filename);
    if(process.argv.includes('--once')||(process.argv.includes('--review')&&reviewed.size===2))server.close();
  }catch{res.writeHead(404);res.end('Run node live/bundle.mjs first')}
}).listen(port,'127.0.0.1',()=>console.log('http://127.0.0.1:'+port));
// A bounded preview for a browser review. The standalone file remains usable offline.
setTimeout(()=>server.close(),45*60*1000).unref();
