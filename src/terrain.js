import * as T from 'three';
import {banks, island, bounds, isle} from './data.js';

export function buildTerrain(a){
  const {box,beam,tree,rand,cyl,ball}=a;
  function solid(points,base,height,color){
    const path=new T.Shape(points.map(([x,z])=>new T.Vector2(x,-z)));
    const geo=new T.ExtrudeGeometry(path,{depth:height,bevelEnabled:false,curveSegments:1});
    geo.rotateX(-Math.PI/2);
    const mesh=new T.Mesh(geo,new T.MeshLambertMaterial({color}));
    mesh.position.y=base;mesh.castShadow=mesh.receiveShadow=true;
    a.object(mesh);
  }
  const shore=(side,d)=>banks.map(([l,z,r])=>[(side<0?l:r)+side*d,z]);
  const outline=(side,d)=>[[side*300,-225],...shore(side,d),[side*300,225]];
  function ribbon(pts,wide,color,y=.05){
    for(let i=1;i<pts.length;i++){
      const [x,z]=pts[i-1],[u,v]=pts[i];
      box((x+u)/2,y,(z+v)/2,wide,.12,Math.hypot(u-x,v-z)+.27,color,Math.atan2(u-x,v-z));
    }
  }
  a.plot('base',()=>{
    box(0,-13.4,0,598,2.8,448,'#ad8463');
    box(0,-9.7,0,600,5.2,450,'#eccb99');
    box(0,-7.3,0,600.1,.53,450.1,'#b89367');
    box(0,-6,0,600,2.2,450,'#ffedc6');
    for(let s of [-1,1]){
      solid(outline(s,-3),-5,2.8,'#e4cb93');
      solid(outline(s,0),-2.25,2.25,'#a6cb73');
    }
  });
  a.plot('river',()=>{
    box(0,-4.1,0,166,1.8,450,'#3ebbd3');
    for(let i=0;i<570;i++){
      let z=rand()*447-223.5,[l,,r]=bounds(z),x=l+rand()*(r-l);
      if(x<l+5||x>r-5)continue;
      const w=rand()*4+1;
      box(x,-3.16,z,w,.065,.28+rand()*.43,['#65c7d7','#86dee2','#2fb2cd','#b5eff1'][i%4],.1*rand());
    }
    for(const [x,z,c] of [[-10,163,'#fff1c5'],[-2,173,'#eb7539'],[24,-123,'#f3844b'],[32,-116,'#fefefe'],[-57,51,'#fff0aa']]){
      ball(x,-3.02,z,1.4,.92,4.7,c);ball(x,-2.6,z,1,.43,2.5,'#804827');
      ball(x,-1.94,z,.6,.74,.68,'#ebc477');beam([x-2,-2.24,z-1],[x+2,-1.83,z+1],.15,'#fcf5e8')
    }
  });
  a.plot('island',()=>{
    const contour=[...island.map(([l,z])=>[l,z]),...island.slice(1,-1).reverse().map(([,z,r])=>[r,z])];
    solid(contour,-4,4,'#97c665');
    const walk=island.slice(8,-7);
    const trail=[...walk.map(([l,z])=>[l+5,z]),...walk.slice().reverse().map(([,z,r])=>[r-5,z])];
    ribbon([...trail,trail[0]],2.7,'#f8dda2');
    box(-18,.075,83.5,28,.15,5.5,'#f8da99');
    cyl(-12,.14,42,12,12,.28,'#f5dcab',32);
    cyl(-12,.59,42,7.8,7.8,.94,'#e1b57a',8);
    // Laminated timber and a light ring over an open riverside pavilion.
    for(let j=0;j<16;j++){
      const a=j*Math.PI/8;
      const node=(r,y,t)=>[-12+r*Math.sin(t),y,42+r*Math.cos(t)];
      if(j%2===0){
        for(const s of [-1,1])beam(node(5.6,1,a),node(8,7.3,a+.21*s),.19,'#8d6144');
      }
      beam(node(9,6.8,a),node(9,6.8,a+Math.PI/8),.094,'#ffce83');
      beam(node(9.88,7.75,a),node(3.5,8.81,a+.57),.148,'#c99159');
    }
    cyl(-12,7.4,42,10.45,10.45,.61,'#384854',48);
    cyl(-12,7.04,42,10.3,10.3,.14,'#ffce83',48);
    cyl(-12,8.1,42,3.6,3.6,1.5,'#548695',32);
    cyl(-12,8.92,42,3.96,3.96,.35,'#c99159',32);
    for(let i=0;i<92;i++){
      const z=-4+rand()*123,[l,,r]=isle(z),x=l+rand()*(r-l);
      if(Math.min(x-l,r-x)<7||Math.hypot(x+12,z-42)<13||Math.abs(z-83.5)<5||Math.abs(z-2)<3||Math.abs(z-112)<3)continue;
      tree(x,z,6+rand()*10,0,i%4===0?1:0)
    }
    for(let k=0;k<3;k++){
      for(const dx of [-1.4,1.4])box(-18-k*2+dx,.39,66,.21,.78,1.3,'#364449');
      for(const zz of [-.5,0,.5])box(-18-k*2,.86,66+zz,4,.18,.4,'#c99159');
    }
    for(let k=0;k<20;k++){
      const z=7+k*5.6,[l,,r]=isle(z),x=k%2?r-3:l+3;
      if(Math.abs(z-83.5)<4)continue;
      cyl(x,1.68,z,.08,.13,3.36,'#393f44',8);
      cyl(x,3.5,z,.21,.21,.56,'#ffce83',8);cyl(x,3.85,z,.18,.33,.19,'#393f44',8);
    }
  });
  a.plot('hills',()=>{
    // The relief is stacked like contour-cut foam board. Keep the rear valley open.
    for(const s of [-1,1]){
      const edge=(x)=>-181+11*Math.sin(x/52)+3.5*Math.sin(x/18);
      for(let i=0;i<7;i++){
        const points=[],x0=52+17*i,x1=300-i*6;
        for(let x=x0;x<x1;x+=4){
          const z=edge(x)+(-6.5*i)-15*Math.pow(Math.abs((x-180)/133),5);
          points.push([s*x,Math.max(-224,z)])
        }
        solid([[s*x0,-225],...points,[points.at(-1)[0],-225]],4*i,4.05,['#78a752','#91b65d','#749e57','#88ae56','#88ac62','#709756','#96b86f'][i]);
      }
      for(let i=0;i<325;i++){
        const x=53+rand()*238,z=-215+rand()*50;
        let h=0;
        for(let k=0;k<7;k++){
          if(x>=52+17*k&&x<300-k*6-3&&z<edge(x)-6.5*k-15*Math.pow(Math.abs((x-180)/133),5))h=4*(k+1)
        }
        tree(s*x,z,8+rand()*18,h,rand()<.7?1:0);
      }
    }
  });
  a.plot('green',()=>{
    for(const side of [-1,1]){
      // Meet the footpaths at the bridge entrances, clear of the raised decks.
      const trail=shore(side,9).map(([x,z])=>{
        const distance=Math.min(Math.abs(z+74.5),Math.abs(z-83.5));
        const foot=Math.min(81,Math.abs(x)),turn=T.MathUtils.smoothstep(distance,8,31);
        return [side*T.MathUtils.lerp(85,foot,turn),z]
      });
      ribbon(trail,3.5,'#f8e1b3');
      ribbon([[side*90,180],[side*158,185],[side*222,190],[side*288,180]],3.4,'#f6e6c1');
      ribbon([[side*186,164],[side*186,187]],3.4,'#f6e6c1');
      ribbon([[side*90,164],[side*90,180],[trail[135][0],180]],3.4,'#f6e6c1');
      for(let i=0;i<350;i++){
        const z=rand()*444-222,edge=bounds(z)[side<0?0:2]*side;
        const t=edge+rand()*(85-edge);
        const pathX=Math.abs(trail[Math.round((z+225)/3)][0]);
        if(Math.min(Math.abs(t-pathX),Math.abs(t-edge))<4.1||Math.abs(z+74.5)<8||Math.abs(z-83.5)<6||Math.abs(z-180)<4||t>81)continue;
        tree(t*side,z,5+rand()*13,0,rand()<.35?1:0)
      }
      for(let i=0;i<196;i++){
        let x=81+rand()*213,z=172+rand()*48;
        if(z>174&&z<195)continue;
        tree(x*side,z,5+rand()*12,0,rand()<.4?1:0);
      }
      for(let i=0;i<52;i++)tree(293*side,-143+rand()*303,6+rand()*10,0,i%2);
      // Irregular rock revetments break up the vertical edge of the laser-cut bank.
      for(const inner of [false,true]){
        const colors=['#827e70','#aaa48e','#b4ad99','#807e6f','#9f937d','#bfb29b','#868b77'];
        for(let z=inner?-13:-223;z<(inner?125:223);z+=.7+rand()*1.1){
          const edge=(inner?isle(z):bounds(z))[side<0?0:2],normal=side*(inner?1:-1);
          const x=edge+normal*(rand()*.83+.22);
          const stone=()=>colors[Math.floor(rand()*colors.length)];
          ball(x,-1.87,z,1.65+rand(),1.3+rand()*.83,1.36+rand(),stone(),rand()*6,rand()*.46);
          if(rand()<.72)ball(x+normal*(inner?1.58:2.97),-2.98,z,.76+rand(),.48+rand()*.78,.9+rand(),stone(),rand()*6);
          if(rand()<.23&&Math.abs(z-83.5)>5&&Math.abs(z+74.5)>8){
            for(let k=0;k<4;k++)cyl(x-normal*(1.2+rand()),.31,z+rand()*2,.05,.25+rand()*.26,1.2+rand()*2.9,k%2?'#647d35':'#808a39',5,rand()-.5);
          }
        }
      }
    }
  });
}

