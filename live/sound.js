// No autoplay. Range and elevation govern the city mix; the rail and buses
// move through stereo according to their real positions, not the film edit.
export function soundscape(){
  let ac,master,components={},time=0;
  const enable=()=>{
    if(ac)return;
    ac=new AudioContext();
    master=ac.createGain();master.gain.value=0;master.connect(ac.destination);
    let seed=17234;
    const n=ac.createBuffer(2,ac.sampleRate*7,ac.sampleRate);
    for(let ch=0;ch<2;ch++){
      let b=n.getChannelData(ch),v=0;
      for(let i=0;i<b.length;i++){
        seed=(Math.imul(seed,1664525)+1013904223)>>>0;
        v=v*.86+((seed/4294967296)-.5)*.44;
        b[i]=v*Math.min(1,i/220,(b.length-i)/220)
      }
    }
    const band=(id,f,q,wave,base=0)=>{
      const filt=ac.createBiquadFilter();filt.type='bandpass';filt.frequency.value=f;filt.Q.value=q;
      const p=ac.createStereoPanner(),g=ac.createGain();g.gain.value=base;
      let src;
      if(wave){src=ac.createOscillator();src.type=wave;src.frequency.value=f}
      else {src=ac.createBufferSource();src.buffer=n;src.loop=true;src.playbackRate.value=.82+Math.random()*.35}
      src.connect(filt).connect(g).connect(p).connect(master);src.start();
      components[id]={src,g,p}
    };
    band('wind',185,.42,null,.125);band('river',1680,.45);band('river2',510,.65);
    band('rail',655,.9);band('tires',1160,.45);band('bus',98,1.3);band('motor',128,1.52,'sine');
  };
  const level=(key,amp,pan=0)=>{
    const c=components[key];c.g.gain.setTargetAtTime(amp,ac.currentTime,.22);
    c.p.pan.setTargetAtTime(Math.max(-1,Math.min(1,pan)),ac.currentTime,.15)
  };
  function update(camera,actors,river,paused){
    if(!ac||ac.state!=='running'||ac.currentTime-time<.12)return;
    time=ac.currentTime;
    const [x,h,z]=camera.position.toArray(),north=-z;
    const [l,,r]=river[Math.max(0,Math.min(river.length-1,Math.round((north-river[0][1])/4)))];
    const k=Math.max(l-x,x-r,h,0);
    const theta=camera.matrixWorld.elements;
    let rail=0,car=0,bus=0,pan=0,bc=0,cp=0,vel=0;
    for(const a of actors){
      const dx=a.x-x,dz=-a.y-z,v=Math.hypot(dx,dz,a.z-h);
      const s=(theta[0]*dx+theta[2]*dz)/(v+1);
      if(a.kind==='rail'&&v<250){const q=Math.min(1,a.speed/16)/(1+(v/65)**2);rail+=q;pan+=q*s}
      if(a.kind==='bus'||a.kind==='water'){
        let d=1/(1+(v/18)**2);if(d>bus){bus=d;bc=s;vel=a.speed}
      }
      if(a.kind==='road'&&v<110){const t=1/(1+(v/14)**2);car+=t;cp+=t*s}
    }
    const motion=paused?0:1;
    level('wind',.118+.02*Math.sin(ac.currentTime*.34));
    level('river',.31/(1+k/12));level('river2',.13/(1+k*.10));
    level('rail',Math.min(.84,.29*rail)*motion,pan/(rail+.008));level('tires',Math.min(.52,car*.42)*motion,cp/(car+.008));
    level('bus',bus*.56*motion,bc);
    level('motor',.023*bus*motion,bc);components.motor.src.frequency.setTargetAtTime(93+vel*4,ac.currentTime,.3)
  }
  async function toggle(on){
    enable();await ac.resume();
    master.gain.setTargetAtTime(on?.81:0,ac.currentTime,.08);
    if(!on)setTimeout(()=>{if(master.gain.value<.005)ac.suspend()},560);
  }
  return {toggle,update};
}
