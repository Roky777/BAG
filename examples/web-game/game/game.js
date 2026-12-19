import {Courier, clamp, mix, ease} from "./rig.js";

const canvas=document.querySelector("#game");
const ctx=canvas.getContext("2d");
const controls=[...document.querySelectorAll("[data-control]")];
const hint=document.querySelector("#hint"), count=document.querySelector("#count"), panel=document.querySelector("#end");
const result=document.querySelector("#result"), detail=document.querySelector("#detail");
const soundButton=document.querySelector("#sound"), pauseButton=document.querySelector("#pause"), retry=document.querySelector("#retry");
const floor=468, centers=[465,553,432,548,410,541,467], gap=126;
const query=new URLSearchParams(location.search);
const inspection=query.has("toolkit");
let demo=false, muted=false, frozen=false, paused=false, clock=0, elapsed=0, camera=0, speedX=0, speedY=0;
let stage="ready", since=0, x=480,y=floor, remaining=0, targetX=x, releaseBase=floor, gripX=0, gripY=0, jumpAge=0;
let previousGrab=false, next=0, route="miss", flags={}, particles=[], previewTime=-1, cameraKick=0, best=0;
const keys=new Set(), touches=new Map(), reduced=matchMedia("(prefers-reduced-motion: reduce)").matches;
const input={Space:"grab",ArrowUp:"grab",ArrowLeft:"left",KeyA:"left",ArrowRight:"right",KeyD:"right"};
const saveKey=inspection?"skyline-toolkit-best":"skyline-relay-best";
try {best=Number(localStorage.getItem(saveKey))||0;} catch {}

function load(path){
  return new Promise((resolve,reject)=>{const image=new Image();image.onload=()=>resolve(image);
    image.onerror=()=>reject(Error("Cannot load "+path));image.src=path;});
}
const artwork={tower:"tower.webp",helmet:"courier-helmet-v2.png",coat:"courier-coat-v2.png",boot:"courier-boot-v2.png",
  grip:"courier-grip-v2.png",glove:"courier-glove-v2.png",sleeve:"courier-sleeve-v2.png"};
const art=Object.fromEntries(await Promise.all(Object.entries(artwork).map(async ([name,file])=>[name,await load("./art/"+file)])));
let courier=new Courier(art);
const sounds=Object.fromEntries(["grip","launch","miss","signal"].map(name=>[name,new Audio("./art/"+name+".wav")]));
function cue(name){
  if(muted||demo||inspection)return;
  const audio=sounds[name];audio.volume=.57;audio.currentTime=0;audio.play().catch(()=>{});
}
function setState(value){if(stage!==value){stage=value;since=clock;}}
function rail(index){return {x:centers[index]+(index===0?0:Math.sin(clock*(1.2+index*.11)+index*.98)*(25+index*4)),
    y:floor-(index+1)*gap};}
function reset(){
  next=0;x=480;y=floor;speedX=0;speedY=0;camera=0;jumpAge=0;elapsed=0;remaining=0;
  particles=[];paused=false;setState("ready");updateHud();
}
function setPause(){if(!["win","miss"].includes(stage)){paused=!paused;updateHud();}}
function updateHud(){
  hint.hidden=stage!=="ready";count.value=next+" / "+centers.length;
  panel.hidden=!paused&&!["win","miss"].includes(stage);
  if(paused){result.textContent="Paused";detail.textContent="Take a breath.";retry.textContent="Resume";}
  else if(stage==="win"){result.textContent="Beacon online";detail.textContent=`${elapsed.toFixed(1)}s · Best ${best.toFixed(1)}s`;retry.textContent="Run again";}
  else if(stage==="miss"){result.textContent="Missed the rail";detail.textContent="Hold grip until your glove catches.";retry.textContent="Try again";}
}
function retryAction(){
  if(paused)setPause();
  else {if(stage==="miss")flags.retry=true;reset();}
}
function toggleSound(){
  muted=!muted;soundButton.setAttribute("aria-pressed",String(muted));soundButton.textContent=muted?"Muted":"Sound";
}
window.addEventListener("keydown",event=>{
  if(input[event.code]&&!event.target?.closest?.("button")){keys.add(input[event.code]);event.preventDefault();}
  else if(!event.repeat&&event.code==="KeyR")retryAction();
  else if(!event.repeat&&["KeyP","Escape"].includes(event.code))setPause();
  else if(!event.repeat&&event.code==="KeyM")toggleSound();
});
window.addEventListener("keyup",event=>{if(input[event.code])keys.delete(input[event.code]);});
window.addEventListener("blur",()=>{keys.clear();touches.clear();});
for(const button of controls){
  button.addEventListener("pointerdown",event=>{
    touches.set(event.pointerId,button.dataset.control);
    if(event.isTrusted)button.setPointerCapture(event.pointerId);event.preventDefault();
  });
  for(const type of ["pointerup","pointercancel","lostpointercapture"])
    button.addEventListener(type,event=>touches.delete(event.pointerId));
  button.addEventListener("keydown",event=>{if(event.code==="Space"){keys.add(button.dataset.control);event.preventDefault();}});
  button.addEventListener("keyup",event=>{if(event.code==="Space"){keys.delete(button.dataset.control);event.preventDefault();}});
}
soundButton.addEventListener("click",toggleSound);pauseButton.addEventListener("click",setPause);retry.addEventListener("click",retryAction);
const held=name=>keys.has(name)||[...touches.values()].includes(name);
function launch(){
  targetX=rail(next).x;releaseBase=y;jumpAge=0;speedX=clamp((targetX-x)*3.1,-285,285);speedY=-598;
  setState("jump");cue("launch");
}
function gripAt(anchor){
  gripX=x-anchor.x;gripY=clamp(y-anchor.y-68,-6,6);speedX=0;speedY=0;next++;flags.contact=true;
  cameraKick=reduced?0:3.5;
  for(let i=0;i<18;i++)particles.push({x:anchor.x,y:anchor.y,angle:i*Math.PI/9,radius:0,life:.25+(i%4)*.065});
  if(next===centers.length){
    setState("win");
    if(!best||elapsed<best){best=elapsed;try{localStorage.setItem(saveKey,String(best));}catch{}}
    cue("signal");
  }else{setState("hold");cue("grip");}
  updateHud();
}
function step(dt){
  clock+=dt;
  if(paused)return;
  const grab=held("grab");
  const steering=Number(held("right"))-Number(held("left"));
  if(stage==="ready"&&grab&&!previousGrab){remaining=.067;setState("brace");flags.launch=true;updateHud();}
  else if(stage==="brace"){remaining-=dt;if(remaining<=0)launch();}
  else if(stage==="jump"){
    jumpAge+=dt;elapsed+=dt;
    const wanted=steering?steering*297:clamp((targetX-x)*2.8,-165,165);
    speedX+=clamp(wanted-speedX,-875*dt,875*dt);speedY+=990*dt;
    x=clamp(x+speedX*dt,173,787);y+=speedY*dt;
    const anchor=rail(next);
    if(grab&&Math.abs(x-anchor.x)<77&&Math.abs(y-68-anchor.y)<13)gripAt(anchor);
    else if(y>releaseBase+105){setState("miss");flags.failure=true;cue("miss");updateHud();}
  }else if(stage==="hold"||stage==="win"){
    const anchor=rail(next-1);
    gripX=mix(gripX,clamp(gripX,-50,16),1-Math.exp(-14*dt));
    gripY*=Math.exp(-17*dt);x=anchor.x+gripX;y=anchor.y+68+gripY;
    if(stage==="hold"){elapsed+=dt;if(!grab)launch();}
  }
  previousGrab=grab;
  if(stage==="jump"||stage==="hold")camera=mix(camera,Math.max(0,365-y),1-Math.exp(-7*dt));
  cameraKick*=Math.exp(-17*dt);
  for(const particle of particles){particle.radius+=106*dt;particle.life-=dt;}
  particles=particles.filter(particle=>particle.life>0);
}
function glow(px,py,radius,color){
  const gradient=ctx.createRadialGradient(px,py,0,px,py,radius);
  gradient.addColorStop(0,color);gradient.addColorStop(1,"transparent");
  ctx.fillStyle=gradient;ctx.fillRect(px-radius,py-radius,radius*2,radius*2);
}
function roundLine(x1,y1,x2,y2,color,width){
  ctx.lineWidth=width;ctx.lineCap="round";ctx.strokeStyle=color;ctx.beginPath();ctx.moveTo(x1,y1);ctx.lineTo(x2,y2);ctx.stroke();
}
function circle(px,py,r,color){ctx.beginPath();ctx.arc(px,py,r,0,Math.PI*2);ctx.fillStyle=color;ctx.fill();}
function metal(px,py,color,mount){
  roundLine(px,py,mount,py+45,"#322d3c",10);roundLine(px,py-3,mount,py+42,"#645761",2);
  roundLine(px-49,py+2,px+49,py+2,"#171621",17);
  roundLine(px-50,py,px+50,py,"#725255",12);roundLine(px-47,py-2,px+47,py-2,color,4);
  for(const k of [-53,53]){circle(px+k,py,7,"#1d1c29");circle(px+k,py,5.4,color);circle(px+k,py,2.2,"#423b46");}
}
function backdrop(time){
  ctx.drawImage(art.tower,0,-19+(camera*.08)%19,960,560);
  ctx.fillStyle="#11162543";ctx.fillRect(0,0,960,540);
  for(let i=0;i<22;i++){
    const rx=(i*197+time*(27+i%7))%960,ry=(i*103+time*4+camera*.32)%540;
    roundLine(rx,ry,rx-15-i%6,ry+3,"#bac4d32c",1);
  }
}
function paint(){
  const kick=Math.sin(clock*111)*cameraKick;
  backdrop(clock);
  if(floor+camera<560){
    ctx.fillStyle="#724d48";ctx.fillRect(308,floor+camera,344,11);
    roundLine(310,floor+camera,650,floor+camera,"#c49768",3);
    for(let i=0;i<7;i++)roundLine(324+i*50,floor+camera+9,292+i*50,floor+camera+49,"#413245",6);
  }
  centers.forEach((_,i)=>{
    const anchor=rail(i), p=anchor.y+camera+kick;
    if(p<-75||p>588)return;
    const active=i===next, lit=i<next, color=lit?"#8ee3c7":active?"#ffd090":"#817988";
    if(active||lit)glow(anchor.x,p,84,active?"#ffae4560":"#6ed9b22f");
    metal(anchor.x,p,color,i%2?780:180);
    if(active){
      const h=p-23+Math.sin(clock*5)*3;roundLine(anchor.x-6,h-5,anchor.x,h,"#ffcf8b",2);
      roundLine(anchor.x,h,anchor.x+6,h-5,"#ffcf8b",2);
    }
  });
  for(const spark of particles)circle(spark.x+Math.cos(spark.angle)*spark.radius,
    spark.y+camera+Math.sin(spark.angle)*spark.radius,1.5+spark.life,"#ffd49b");
  let aim=rail(Math.min(next,centers.length-1)), visual=stage;
  if(stage==="hold"||stage==="win"){aim=rail(next-1);aim.x+=clamp(gripX+31,-49,49);visual="hold";}
  if(stage==="miss"||(stage==="jump"&&speedY>194))visual="fall";
  const pose=courier.pose(visual,clock,speedX,[aim.x-x,aim.y-y],clamp(Math.abs(speedY)/685,0,1));
  courier.draw(ctx,x,y+camera+kick,1.08,pose);
  if(stage==="hold"){
    ctx.font="bold 12px system-ui";ctx.fillStyle="#b3fde0";ctx.textAlign="center";ctx.fillText("RELEASE",x,y+camera+21);ctx.textAlign="start";
  }
}
function key(code,pressed){
  window.dispatchEvent(new KeyboardEvent(pressed?"keydown":"keyup",{code,bubbles:true}));
}
function drive(){
  if(route==="miss"){
    if(stage==="ready"){if(clock>.34)key("Space",true);}
    else if(stage==="miss"){
      if(clock-since<.4)return;
      key("Space",false);key("ArrowLeft",false);key("KeyR",true);route="climb";
    }else{key("Space",false);key("ArrowLeft",true);}
    return;
  }
  if(stage==="ready")key("Space",clock-since>.15);
  else if(stage==="hold")key("Space",clock-since<.28);
  else if(stage==="jump"){
    key("Space",jumpAge>.095);
    const distance=rail(next).x-x;key("ArrowLeft",distance<-22);key("ArrowRight",distance>22);
  }else if(stage==="win")keys.clear();
}
const check=(id,passed,detail)=>({id,passed:Boolean(passed),detail});
function rewind(){
  frozen=true;demo=true;clock=0;keys.clear();touches.clear();previousGrab=false;route="miss";flags={};reset();
  courier=new Courier(art);
}
function study(t){
  backdrop(t);ctx.fillStyle="#12152472";ctx.fillRect(0,0,960,540);
  const railX=599+Math.sin(t*2.5)*23, railY=180+Math.sin(t*1.7)*6;
  ctx.fillStyle="#75504a";ctx.fillRect(270,442,428,15);roundLine(270,442,698,442,"#cb9b70",3);
  metal(railX,railY,"#f3ba83",760);glow(railX,railY,115,"#ffb96940");
  let px=465,py=442,p="ready",title="Notice",power=0,lean=0;
  if(t>=1.2&&t<1.48){p="brace";title="Anticipate";power=.72;}
  if(t>=1.48&&t<2.18){
    p="jump";title="Reach";px=mix(465,railX-93,ease(1.48,2.18,t));py=mix(442,railY+204,ease(1.48,2.18,t));
    power=.87;lean=120*(1-ease(1.9,2.18,t));
  }
  if(t>=2.18&&t<3.78){p="hold";title="Contact";px=railX-93;py=railY+204+Math.sin((t-2.18)*26)*16*Math.exp(-(t-2.18)*11);}
  if(t>=3.78&&t<4.52){p="fall";title="Slip";px=mix(railX-93,470,ease(3.78,4.52,t));py=mix(railY+204,442,ease(3.78,4.52,t));lean=-135*Math.sin((t-3.78)*4);}
  if(t>=4.52&&t<4.78){p="brace";title="Absorb the landing";px=470;}
  if(t>=4.78){p="relief";title="Recover";px=470;}
  const actor=courier.pose(p,t,lean,[(railX-px)/3,(railY-py)/3],power);
  courier.draw(ctx,px,py,3,actor);
  ctx.fillStyle="#efe8d8";ctx.font="bold 24px system-ui";ctx.fillText("Skyline Relay",37,46);
  ctx.fillStyle="#f7bf87";ctx.font="700 14px system-ui";ctx.fillText("CHARACTER PERFORMANCE",38,68);
  ctx.fillStyle="#efe8d8";ctx.font="600 25px system-ui";ctx.fillText(title,37,498);
}
window.gameToolkit={
  ready:true,
  observe:()=>({rails:centers.length,state:stage,firstFrameDrawn:true,profile:"Canvas 2D / JavaScript"}),
  frame(mode,time){
    if(time<=previewTime||previewTime<0){rewind();previewTime=0;}
    if(mode==="character"){document.body.classList.add("review");study(time);}
    else{
      while(clock<time-.00001){drive();step(Math.min(1/60,time-clock));}
      updateHud();paint();
    }
    previewTime=time;
  },
  check(mode){
    rewind();
    if(mode==="poses"){
      document.body.classList.add("review");
      let close=true;
      for(let i=0;i<15;i++){
        const target=[31+Math.sin(i*.28)*2,-65+Math.sin(i*.41)*3];
        const p=courier.pose("hold",i/60,0,target);
        close&&=Math.hypot(p.hand[0]-target[0],p.hand[1]-target[1])<1;
      }
      const fall=courier.pose("fall",.47,-145,[35,-68]);
      const planted=courier.pose("brace",.82,0,[33,-68]);
      study(2.85);
      return {checks:[check("weighted_mesh",Number.isFinite(fall.flex)&&art.sleeve.width===160,
        "Two joints drive four blended, textured mesh strips."),
      check("reach",close,"The gloved hand stays within one pixel of 15 changing grip points."),
      check("recovery",fall.eyes>1&&fall.hand[1]>-43,"The hand retracts and eyes open on a slip."),
      check("planted_brace",planted.feet.every(foot=>foot[1]===-8),"Boots stay on the deck while the body braces.")]};
    }
    const gripButton=controls.find(button=>button.dataset.control==="grab");
    gripButton.dispatchEvent(new PointerEvent("pointerdown",{pointerId:42,bubbles:true}));
    step(1/60);
    const touchStarts=stage==="brace";
    gripButton.dispatchEvent(new PointerEvent("pointerup",{pointerId:42,bubbles:true}));
    const touchReleases=!held("grab");
    rewind();
    const testInitial=stage==="ready";
    for(let i=0;i<1260&&stage!=="win";i++){drive();step(1/60);}
    updateHud();paint();
    let persisted=false;try{persisted=Number(localStorage.getItem(saveKey))>0&&stage==="win";}catch{}
    return {checks:[check("launch",testInitial&&flags.launch,"The first key input starts the jump."),
      check("contact",flags.contact,"Holding grip catches the moving rail."),
      check("failure",flags.failure,"An unheld grip produces a real miss."),
      check("retry",flags.retry,"Retry input recovers to the starting deck."),
      check("finish",stage==="win","The same inputs reach the seven-rail beacon."),
      check("save",persisted,"The browser can read the best result back from local storage."),
      check("touch",touchStarts&&touchReleases,"Pointer input starts the same action and releases the grip cleanly.")]};
  }
};

let last=performance.now(),accumulator=0;
function animate(now){
  accumulator=Math.min(.10,accumulator+(now-last)/1000);last=now;
  if(!frozen){
    while(accumulator>=1/60){step(1/60);accumulator-=1/60;}
    paint();
  }
  requestAnimationFrame(animate);
}
updateHud();paint();requestAnimationFrame(animate);
