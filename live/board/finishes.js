import {surface} from './craft.js';

// Repeat the same paper, layer lines, and printed marks as the cutting sheets.
function paperArt(g,b,role,w,h,axis){
  const fill=(x,y,l,d,color)=>{g.fillStyle=color;g.fillRect(x,y,l,d)};
  fill(0,0,w,h,role==='foam'?'#eeece3':role==='hub'?'#30756d':'#fffef5');
  if(role==='foam'){
    let y=h;
    for(const thickness of [5,2.5,1]){
      if(thickness===2.5 && Number.isInteger(y))continue;
      while(y>=thickness){
        y-=thickness;
        if(y>0)fill(0,y,w,.11,'#afa68b');
      }
    }
    if(b.key==='A')for(let j=3;j<h;j+=3)fill(0,j,w,.22,'#90aaa8');
  }
  if(b.key==='R'&&(role==='roof'||axis==='x')){
    for(let x=4.5;x<w;x+=4.5)fill(x,0,.18,h,'#918e84');
  }
  if(role==='rotor')fill(0,0,w,.9,'#d97142');
  if(role!=='roof')return;
  if(b.key==='C4'){
    fill(w/2-2,h/2-6,4,12,'#ce5039');fill(w/2-6,h/2-2,12,4,'#ce5039');
  }
  if(b.key==='E2'||b.id==='S3'){
    const field=b.key==='E2', rows=field?Math.round((h-4)/6.85):1,cols=field?3:2;
    if(field)fill(0,0,w,h,'#aac693');
    const dx=(w-5)/cols, dy=(h-4)/rows;
    for(let r=0;r<rows;r++)for(let c=0;c<cols;c++){
      const x=3.3+dx*c,y=2+dy*(r+.18),width=dx-1.6;
      fill(x,y,width,dy*.64,'#2c5275');
      for(let u=1;u<8;u++)fill(x+width*u/8,y,.19,dy*.64,'#85b4ce');
      fill(x,y+dy*.32,width,.22,'#ccdfed');
    }
  }
  if(!['D','R','E2','A','C4','S','P8'].includes(b.key)) {
    g.fillStyle='#445354';g.textAlign='center';g.textBaseline='middle';
    g.font='bold '+Math.min(3,h*.26,w*.23)+'px Arial';
    g.fillText(b.id,w/2,h/2);
  }
}

export function paperAtlas(data){
  const g=surface(3072,3072);
  const cache=new Map();
  let x=3,y=3,bottom=0;
  function stamp(b,role,w,h,axis) {
    const code=role==='roof'&&!['D','R','E2','A'].includes(b.key)?b.id:b.model;
    const id=[code,role,w,h,axis,role==='roof'&&Math.cos(b.a)<0].join('/');
    if(cache.has(id))return cache.get(id);
    const k=Math.min(11,380/Math.max(w,h));
    const width=Math.max(5,Math.ceil(w*k)),height=Math.max(5,Math.ceil(h*k));
    if(x+width+3>g.canvas.width){x=3;y=bottom+6}
    if(y+height+3>g.canvas.height)throw Error('Paper atlas overflow at '+id);
    g.save();g.translate(x,y);g.scale(width/w,height/h);
    g.beginPath();g.rect(0,0,w,h);g.clip();
    paperArt(g,b,role,w,h,axis);
    g.restore();
    // Pad all four sides for mipmapping when viewing the entire 760 mm board.
    for(const i of [-1,1]){
      g.drawImage(g.canvas,x+(i>0?width-1:0),y,1,height,x+(i>0?width:-3),y,3,height);
      g.drawImage(g.canvas,x-3,y+(i>0?height-1:0),width+6,1,x-3,y+(i>0?height:-3),width+6,3);
    }
    const result={x,y,width,height};
    cache.set(id,result);x+=width+6;bottom=Math.max(bottom,y+height);
    return result;
  }
  return {stamp,canvas:g.canvas};
}
