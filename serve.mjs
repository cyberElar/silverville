import {createServer} from 'node:http';
import {readFile} from 'node:fs/promises';
const port=Number(process.env.PORT||5177);
const pages = new Map([
  ['/','Silverville-3D.html'],
  ['/Silverville-3D.html','Silverville-3D.html'],
  ['/Silverville-Riverfront.html','output/Silverville-Riverfront.html'],
  ['/Silverville-Bridges.html','output/Silverville-Bridges.html'],
  ['/Silverville-Capacity.html','Silverville-Capacity.html'],
  ['/Silverville-Details.html','output/Silverville-Details.html'],
  ['/Silverville-A2.html','Silverville-A2.html'],
  ['/Silverville-Live.html','output/live/Silverville-Live.html'],
  ['/Silverville.html','output/legacy/Silverville.html']
]);
createServer(async(req,res)=>{
  const name=pages.get(req.url.split('?')[0]);
  if(!name){res.writeHead(404);res.end();return}
  try {const page=await readFile(new URL(name,import.meta.url));
    res.writeHead(200,{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store'});
    res.end(page);
  } catch{res.writeHead(500);res.end('Missing '+name)}
}).listen(port,'127.0.0.1',()=>console.log('http://127.0.0.1:'+port));
