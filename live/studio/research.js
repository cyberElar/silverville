const $ = id=>document.getElementById(id);
const palette=['#ffa448','#8abfff','#ceb0ff','#68ffd1'];
const names=['现状','A 大学街','B 果园路','C 组合'];
const back=([x,y])=>[(x-420)*1.8,(323-y)*1.8];

export function research(data,model,setSun,changed){
  const {traffic}=data;
  let scenario=1;
  $('transit').innerHTML=`
    <div class="seg" id="simulation"><button aria-pressed="true">公交出行</button><button aria-pressed="false">供电压力</button></div>
    <div id="service">
    <h2>公交可达性</h2><small>Walking access · 600 户</small>
    <div class="readout"><strong id="served"></strong><span id="percent"></span></div>
    <p>步行至最近站点 ≤ 400 米</p>
    <div id="variants">${names.map((title,i)=>`<button data-case="${i}"><span>${title}</span><i><i style="background:${palette[i]}"></i></i><b></b></button>`).join('')}</div>
    <label class="check"><input id="detour" type="checkbox">每户额外绕行 20 m</label>
    <div id="summary"></div>
    <div class="mapKey"><b>● 400 m 内</b><b>▲ 超出</b><b>◎ 原站</b><b>◆ 新站</b></div>
    <p>点住宅查看沿精细城区路网到最近站的步行估算，未经实测。每栋公寓计 50 户。增站不改变车流动画。</p></div>
    <div id="supply" hidden>
      <h2>傍晚供电缺口</h2>
      <small>1 h · 假设情景</small>
      <div class="readout"><strong id="deficit"></strong><span id="supplyRatio"></span></div>
      <div class="powerBar"><i></i><i></i><i></i></div>
      <div class="metric"><b>负荷</b>2,000 kWh</div>
      <div class="metric"><b>本地光伏</b>0 kWh</div>
      <div class="metric"><b>区域风电</b><span id="windPower"></span></div>
      <div class="metric"><b>区域核电</b><span id="nuclearPower"></span></div>
      <label for="gasPower" class="metric"><b>区域燃气</b><span id="gasRead"></span></label>
      <input id="gasPower" type="range" min="0" max="950" step="10" value="950">
      <label class="check"><input id="outage" type="checkbox">模拟 G1 断电</label>
      <p id="powerNote"></p>
      <button id="restorePower">恢复初始值</button>
      <p>四种电源为风、光、微核和天然气。此处试算区域购电经 G1 接入的一个傍晚小时，未计储能、备用和第二馈线。</p>
    </div>`;
  const sources=()=> $('outage').checked?[0,0,0]:[100,800,Number($('gasPower').value)];
  function balance(){
    const [wind,nuclear,gas]=sources();
    const total=wind+nuclear+gas;
    $('deficit').textContent=(2000-total).toLocaleString('en-US')+' kWh';
    $('supplyRatio').textContent=((2000-total)/20).toFixed(1)+'%';
    for(const [i,id]of ['windPower','nuclearPower','gasRead'].entries()){
      const amount=[wind,nuclear,gas][i];
      $(id).textContent=amount+' kWh';
      document.querySelectorAll('.powerBar i')[i].style.width=amount/20+'%';
    }
    $('gasPower').disabled=$('outage').checked;
    $('powerNote').textContent=$('outage').checked?'三种区域电源同时断开。医院备用时长未知。':'调节燃气实供量。即使足额供应，仍缺 150 kWh。';
    changed();
  }
  $('gasPower').oninput=$('outage').onchange=balance;
  $('restorePower').onclick=()=>{$('gasPower').value=950;$('outage').checked=false;balance()};
  balance();
  for(const [i,b]of [...$('simulation').children].entries()){
    b.onclick=()=>{
      $('supply').hidden=i!==1;
      $('service').hidden=i===1;
      for(const btn of $('simulation').children)btn.setAttribute('aria-pressed',btn===b);
      changed();
    };
  }
  const distance=(i,c=scenario)=>traffic.homes[i][3+c]+($('detour').checked?20:0);
  function compare(){
    const totals=names.map((name,i)=>traffic.homes.reduce((n,h,j)=>n+(distance(j,i)<=400?h[2]:0),0));
    const total=totals[scenario];
    $('served').textContent=total+' 户';
    $('percent').textContent=(total/6).toFixed(1)+'%';
    for(const [i,btn] of [...$('variants').children].entries()){
      btn.setAttribute('aria-pressed',scenario===i);
      btn.querySelector('b').textContent=totals[i];
      btn.querySelector('i i').style.width=totals[i]/6+'%';
    }
    const close=traffic.homes.reduce((n,h,j)=>n+(distance(j)<=300?h[2]:0),0);
    $('summary').innerHTML=`<b>${names[scenario]} · ${600-total} 户超出</b><p>≤ 300 m · ${close} 户</p><p>${[
      '既有两条线共 10 对站。试试每户多走 20 m。',
      '大学街增 3 对站。户均到站距离最短，医院也比 C 更近。',
      '果园路增 3 对站。仅 8 户到站距离缩短。',
      '大学街增 2 对，北桥线东段增 1 对。最远距离与 A 持平，高中更近。'
    ][scenario]}</p>`;
    changed();
  }
  for(const btn of $('variants').children)btn.onclick=()=>{scenario=Number(btn.dataset.case);compare()};
  $('detour').onchange=compare;
  compare();
  $('heat').innerHTML=`
    <h2>热岛与遮阴</h2><small>Urban heat · 春分　23° N</small>
    <div class="bar"><output id="solarClock"></output><div id="hours">${[10,12,15].map(h=>`<button data-hour="${h}">${h} 时</button>`).join('')}</div></div>
    <input type="range" id="sunSlider" aria-label="真太阳时" min="480" max="1020" step="5" value="900">
    <div class="bar"><small>08:00</small><small>当地真太阳时</small><small>17:00</small></div>
    <label class="check"><input type="checkbox" checked id="shadeLayer">高亮建筑投影 · 体块估算</label>
    <h3>站棚西移 1 米，谁受益？</h3>
    <div class="shelters">${['居中','西移 1 m'].map(title=>`<div><b>${title}</b><div class="roof"><i></i><em></em><span></span></div><strong></strong></div>`).join('')}</div>
    <p>虚线为棚顶，青色为阴影，圆点是固定观察位置。红点日晒，白点遮阴。3 × 3 m 棚顶高 3.5 m，观察点高 1.5 m。</p>
    <div class="metric"><b>14–16 时</b><strong>+58 分钟</strong></div>
    <div class="metric"><b>08–17 时</b><strong>−28 分钟</strong></div>
    <p>上面是西移后的遮阴时长变化。站棚试算单独计算，不含邻楼遮挡。</p>
    <h3>空气热岛 · 香港观测</h3>
    <div class="metric"><b>06:00</b>22.2 − 20.0<strong>+2.2 °C</strong></div>
    <div class="metric"><b>14:00</b>24.9 − 25.9<strong>−1.0 °C</strong></div>
    <p>香港天文台总部减打鼓岭，1989–2007 年平均日变化，取自 Lam 图 15 的约数。银溪气温待测，图层仅显示几何遮阴。</p>`;
  function sun(){
    const minutes=Number($('sunSlider').value);
    $('solarClock').textContent=[Math.floor(minutes/60),minutes%60].map(i=>String(i).padStart(2,'0')).join(':');
    const a=23*Math.PI/180;
    const east=2*Math.tan((minutes-720)*Math.PI/720)/Math.cos(a);
    const north=2*Math.tan(a);
    for(const btn of $('hours').children)btn.setAttribute('aria-pressed',60*btn.dataset.hour===minutes);
    for(const [i,roof]of [...document.querySelectorAll('.roof')].entries()){
      const dx=east-i,inside=Math.abs(dx)<=1.5&&north<=1.5;
      roof.querySelector('i').style.marginLeft=(-i*15)+'px';
      roof.querySelector('em').style.transform='translate('+dx*15+'px,'+(-north*15)+'px)';
      roof.dataset.shaded=inside;
      roof.nextElementSibling.textContent=inside?'遮阴 · Shade':'日晒 · Sun';
    }
    setSun(minutes);
    changed();
  }
  $('sunSlider').oninput=sun;
  $('shadeLayer').onchange=changed;
  for(const btn of $('hours').children)btn.onclick=()=>{$('sunSlider').value=btn.dataset.hour*60;sun()};

  function draw(tab,g,project,category,world,zoom,highlighted=true){
    function path(pts,closed=false){
      g.beginPath();
      for(const [u,v] of pts)g.lineTo(u,v);
      if(closed)g.closePath();
    }
    function dot(x,y,r,color,shape='circle'){
      if(shape==='circle'){g.beginPath();g.arc(x,y,r,0,Math.PI*2)}
      if(shape==='triangle')path([[x,y-r],[x+r,y+r],[x-r,y+r]],true);
      if(shape==='diamond')path([[x,y-r],[x+r,y],[x,y+r],[x-r,y]],true);
      g.lineWidth=1.4;g.strokeStyle='#0b2532';g.stroke();g.fillStyle=color;g.fill();
    }
    function trace(line,color,width){
      path(line.map(q=>project(...back(q),3)));
      g.strokeStyle='#0d202bc9';g.lineWidth=width+2;g.stroke();
      g.strokeStyle=color;g.lineWidth=width;g.stroke();
    }
    g.lineJoin='round';
    if(tab==='transit'&&!$('supply').hidden){
      const color=$('outage').checked?'#ff7866':'#ffd169';
      for(const line of model.study.grid.lines){
        if(line.kind!=='trunk')continue;
        path(line.pts.map(pt=>project(...pt,3)));
        g.strokeStyle='#0e283c';g.lineWidth=6;g.stroke();
        if($('outage').checked)g.setLineDash([6,5]);
        g.lineWidth=3;g.strokeStyle=color;g.stroke();g.setLineDash([]);
      }
      for(const node of model.study.grid.nodes){
        if(node.id==='G2')continue;
        const [x,y]=project(node.x,node.y,3);
        dot(x,y,node.id==='G1'?11:5,color);
      }
    }else if(tab==='transit'){
      for(const key of ['U1','U2'])trace(traffic.land[key],'#e8fcff',2);
      model.study.homes.forEach((home,i)=>{
        const lot=model.lots[home.index], [x,y]=project(lot.x,lot.y,lot.h);
        const near=distance(i)<=400;
        dot(x,y,(home.units>1?6:2.9)*Math.min(1.6,zoom),'#'+(near?'69ffcf':'ff884e'),near?'circle':'triangle');
      });
      for(const pt of traffic.existing){
        const [x,y]=project(...back(pt),4);
        dot(x,y,6,'white');dot(x,y,3,'#152d38');
      }
      for(const pt of traffic.stops[scenario]){
        const [x,y]=project(...back(pt),6);
        dot(x,y,11,'#ffc4ff','diamond');dot(x,y,5,'#7131b9','diamond');
      }
    }else if(tab==='heat'&&$('shadeLayer').checked){
      // Project four sides onto the ground. The union is shaded once even where shadows overlap.
      const a=23*Math.PI/180;
      const east=Math.tan((Number($('sunSlider').value)-720)*Math.PI/720)/Math.cos(a);
      const north=Math.tan(a);
      const cast=new Path2D();
      for(const b of model.lots){
        if(Math.abs(b.x)>825||Math.abs(b.y)>720)continue;
        const c=Math.cos(b.a),s=Math.sin(b.a),h=b.waterfrontId?b.h:b.h*(b.scale||1);
        const base=[[-1,-1],[1,-1],[1,1],[-1,1]].map(([u,v])=>[
          b.x+(c*u*b.w-s*v*b.d)/2,b.y+(s*u*b.w+c*v*b.d)/2]);
        const shade=base.map(([x,y])=>[x+h*east,y+h*north]);
        for(let i=0;i<4;i++){
          const j=(i+1)%4;
          const [x,y]=base[i], [u,v]=base[j];
          if((u-x)*north-(v-y)*east>0)continue;
          const quad=[base[i],base[j],shade[j],shade[i]].map(q=>project(...q));
          cast.moveTo(quad[0][0],quad[0][1]);
          for(const [px,py]of quad.slice(1))cast.lineTo(px,py);
          cast.closePath();
        }
      }
      g.fillStyle='#ff993822';g.fillRect(0,0,innerWidth,innerHeight);
      g.fillStyle='#00d9df80';g.fill(cast);
    }else if(tab==='plan'&&category){
      for(const b of category.members){
        if(b.lines){
          for(const line of b.lines)trace(line,'#beff51',4);
        }else{
          const point=world(b);
          const [x,y]=project(point.x,point.y,point.h||b.h*1.8);
          // A halo marks small or distant sites without covering their materials.
          const r=Math.max(6,Math.min(22,b.w*.58*zoom+2));
          if(zoom<1.85 || b.w*zoom<15){
            g.beginPath();g.arc(x,y,r,0,Math.PI*2);
            g.lineWidth=3.8;g.strokeStyle='#09232cd9';g.stroke();
            g.lineWidth=1.9;g.strokeStyle=highlighted||!b.h?category.color:'#c2e6df';g.stroke();
          }
        }
      }
    }
  }
  return {draw,distance,sun,get power(){return !$('supply').hidden}};
}
