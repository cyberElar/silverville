export function mapLayer(canvas,data){
  const g=canvas.getContext('2d'),chart=document.createElement('canvas');
  const c=chart.getContext('2d');chart.width=chart.height=1360;
  c.translate(680,680);c.scale(.61,-.61);
  c.fillStyle='#173333';c.fillRect(-1200,-1200,2400,2400);
  c.lineCap='round';c.lineJoin='round';
  const draw=(points,color,w,poly=false)=>{
    c.beginPath();for(const p of points)c.lineTo(p[0],p[1]);
    if(poly){c.fillStyle=color;c.fill()}else{c.strokeStyle=color;c.lineWidth=w;c.stroke()}
  };
  const outline=r=>[...r.map(a=>[a[0],a[1]]),...r.slice().reverse().map(a=>[a[2],a[1]])];
  draw(outline(data.river),'#1b80a0',0,true);
  draw(outline(data.island),'#60976c',0,true);
  for(const [i,r]of data.roads.entries())draw(r.points,i<6?'#c9cebd':'#6a8583',i<6?9:5);
  draw(data.walkEnds,'#cfccbc',4.3);
  draw(data.rail,'#f6b574',6.4);
  c.fillStyle='#356868';
  for(const l of data.lots){
    c.save();c.translate(l.x,l.y);c.rotate(l.a);
    c.fillRect(-l.w/2,-l.d/2,l.w,l.d);c.restore()
  }
  return function update(cam,sim,angle,overview){
    const side=canvas.width,raw=cam.position;
    const x=overview?0:Math.min(764,Math.max(-764,raw.x)),y=overview?0:Math.min(763,Math.max(-763,-raw.z));
    const k=side/(overview?1280:Math.min(1200,530+2.2*raw.y));
    g.fillStyle='#1d3536';g.fillRect(0,0,side,side);
    g.save();g.translate(side/2-x*k,side/2+y*k);g.scale(k,k);
    g.drawImage(chart,-680/.61,-680/.61,1360/.61,1360/.61);
    for(const p of sim.inMotion){
      if(p.kind==='road'||p.kind==='foot'||p.kind==='bike')continue;
      g.fillStyle=p.kind==='rail'?'#ffbc75':p.kind==='bus'?'#95ffe2':'#fff';
      g.beginPath();g.arc(p.x,-p.y,Math.max(4,4/k),0,2*Math.PI);g.fill()
    }
    g.restore();if(overview)return;
    g.save();g.translate(side/2,side/2);g.rotate(-angle);
    const grad=g.createLinearGradient(0,-102,0,0);
    grad.addColorStop(0,'#f1fffb00');grad.addColorStop(1,'#eefffb97');
    g.fillStyle=grad;g.beginPath();g.moveTo(0,0);g.lineTo(-68,-106);g.lineTo(68,-106);g.fill();
    g.fillStyle='#a0ffcb';g.strokeStyle='#092431';g.lineWidth=3;
    g.beginPath();g.moveTo(0,-18);g.lineTo(-13,13);g.lineTo(0,6);g.lineTo(13,13);g.closePath();g.fill();g.stroke();
    g.restore()
  }
}
