export const clamp = (value, low, high) => Math.max(low, Math.min(high, value));
export const mix = (a,b,t) => a + (b-a)*t;
export const ease = (a,b,t) => { const x=clamp((t-a)/(b-a),0,1); return x*x*(3-2*x); };
const curve = (ctx, color, width, points) => {
  ctx.strokeStyle=color; ctx.lineCap="round"; ctx.lineJoin="round"; ctx.lineWidth=width;
  ctx.beginPath(); for (const [i,[x,y]] of points.entries()) i ? ctx.lineTo(x,y) : ctx.moveTo(x,y); ctx.stroke();
};
const oval = (ctx,x,y,rx,ry,color) => {
  ctx.fillStyle=color; ctx.beginPath(); ctx.ellipse(x,y,rx,ry,0,0,Math.PI*2); ctx.fill();
};
const part = (ctx,image,x,y,width,height,angle=0) => {
  ctx.save(); ctx.translate(x,y); ctx.rotate(angle);
  ctx.drawImage(image,-width/2,-height/2,width,height); ctx.restore();
};
const point = (origin,angle,length) => [origin[0]+Math.cos(angle)*length,origin[1]+Math.sin(angle)*length];

function triangle(ctx, image, source, target) {
  const [[sx,sy],[tx,ty],[ux,uy]]=source;
  const [[x,y],[a,b],[c,d]]=target;
  const det=(tx-sx)*(uy-sy)-(ux-sx)*(ty-sy);
  if(Math.abs(det)<0.01)return;
  const xx=((a-x)*(uy-sy)-(c-x)*(ty-sy))/det, xy=((c-x)*(tx-sx)-(a-x)*(ux-sx))/det;
  const yx=((b-y)*(uy-sy)-(d-y)*(ty-sy))/det, yy=((d-y)*(tx-sx)-(b-y)*(ux-sx))/det;
  ctx.save(); ctx.beginPath(); ctx.moveTo(x,y);ctx.lineTo(a,b);ctx.lineTo(c,d);ctx.closePath();ctx.clip();
  ctx.transform(xx,yx,xy,yy,x-xx*sx-xy*sy,y-yx*sx-yy*sy); ctx.drawImage(image,0,0);ctx.restore();
}

export class Courier {
  constructor(art){this.art=art;this.state="";this.changed=0;this.look=0;this.headTilt=0;this.wind=0;}
  pose(state,time,momentum,target,effort=0){
    if(state!==this.state){this.state=state;this.changed=time;}
    const t=Math.max(0,time-this.changed), moving=state==="jump", held=state==="hold", fall=state==="fall";
    const lean=clamp(momentum/280,-1,1), load=state==="brace"?7*ease(0,.075,t):0;
    const spring=held?Math.sin(t*24)*Math.exp(-t*10):0, breath=Math.sin(time*4.6)*.65;
    this.look=mix(this.look,clamp(target[0]/17,-2.9,3.2),.35);
    this.headTilt=mix(this.headTilt,clamp(target[0]/480,-.12,.12)+lean*.10+(fall?-.18:0),.18);
    this.wind=mix(this.wind,11+Math.abs(lean)*18+effort*8,.11);
    const tuck=moving?ease(.01,.22,t):0;
    const hips=[lean*5,-26+load+spring*3];
    const feet=[[-12-lean*5-(held?4:0),-8-(held?3:tuck*10)],
      [12-lean*2+(held?6:0),-8-(held?6:tuck*15)]];
    const shoulder=[12+lean*4,-39+load+spring*2];
    let reach=[25+lean*5,-16+load];
    if(moving){
      const aim=tuck*(1-ease(17,120,Math.abs(target[1]+67)));
      reach=[mix(19,clamp(target[0]+8,-20,33),aim),mix(-25,Math.max(-80,target[1]),aim)];
    }
    if(fall)reach=[26+Math.sin(t*16)*4,-35];
    if(held)reach=target;
    const dx=reach[0]-shoulder[0],dy=reach[1]-shoulder[1], a=21,b=20;
    const bend=held||moving?-1:1;
    const size=clamp(Math.hypot(dx,dy),5,40.6), flex=bend*Math.acos(clamp((size*size-a*a-b*b)/(2*a*b),-1,1));
    const angle=Math.atan2(dy,dx)-Math.atan2(b*Math.sin(flex),a+b*Math.cos(flex));
    const hand=point(point(shoulder,angle,a),angle+flex,b);
    const blink=Math.abs((time+.62)%3.6-.075);
    const eyes=fall?1.17:mix(.08,held?.88+.29*Math.exp(-t*8):.94,ease(0,.075,blink));
    return {state,lean,hips,feet,shoulder,angle,flex,hand,reach,effort,eyes,look:this.look,
      head:[lean*7+spring*3,-65+load+breath+spring*4], headTilt:this.headTilt,time,wind:this.wind,
      free:[-17-Math.abs(lean)*7,-25+load-6*tuck-(fall?11:0)]};
  }
  draw(ctx,x,y,zoom,p){
    ctx.save();ctx.translate(x,y);ctx.scale(zoom,zoom);
    const scarf=[];
    for(let i=0;i<=16;i++){
      const t=i/16;
      scarf.push([-10-t*(33+p.wind*.62),p.head[1]+17+t*(5-p.wind*.32)+Math.sin(p.time*7.2-t*8)*t*8]);
    }
    const silk=scarf.map(([x,y],i)=>[x,y-(4-i*.20)]).concat(scarf.map(([x,y],i)=>[x,y+(4-i*.20)]).reverse());
    ctx.fillStyle="#ac5139";ctx.beginPath();for(const [i,[sx,sy]] of silk.entries())i?ctx.lineTo(sx,sy):ctx.moveTo(sx,sy);ctx.closePath();ctx.fill();
    curve(ctx,"#db8a60",1.15,scarf);
    p.feet.forEach(([fx,fy],i)=>{
      const hip=[p.hips[0]+(i?8:-8),p.hips[1]];
      const bend=[mix(hip[0],fx,.5)+(i?4:-4),mix(hip[1],fy,.5)];
      curve(ctx,"#252a30",8,[hip,bend,[fx-1,fy-3]]);
      curve(ctx,"#536762",5,[hip,bend,[fx-1,fy-3]]);
      const toeTilt=p.state==="jump"?(i?.29:-.22):p.state==="hold"?(i?.20:-.14):0;
      part(ctx,this.art.boot,fx,fy,24,16,toeTilt);
    });
    part(ctx,this.art.glove,...p.free,15,17,p.lean*.45);
    part(ctx,this.art.coat,p.hips[0],p.hips[1]-5,52,41,p.lean*.16);
    part(ctx,this.art.helmet,...p.head,68,64,p.headTilt);
    ctx.save();ctx.translate(...p.head);ctx.rotate(p.headTilt);
    [4,17].forEach((px,i)=>{
      oval(ctx,px,3.1,4.6-i*.7,4.7*p.eyes,"#211c23");
      oval(ctx,px,3,4.05-i*.65,4.1*p.eyes,"#fff0c8");
      if(p.eyes>.23){
        oval(ctx,px+p.look*.62,3.0-(p.state==="hold"?1:0),2.45,2.55*p.eyes,"#261e22");
        oval(ctx,px+p.look*.62-.7,2.3,0.78,0.78,"#fff6dc");
      }
      const brow=p.state==="fall"?-5.8:-3.5+p.effort;
      curve(ctx,"#ebbd87",1.24,[[px-3.1,brow],[px+2.8,brow-1.1+p.effort*2]]);
    });
    if(p.state==="fall") oval(ctx,10,14,2.6,2.25,"#21181b");
    else {ctx.strokeStyle="#f4c490";ctx.lineWidth=1.1;ctx.beginPath();ctx.moveTo(7,13);
      ctx.quadraticCurveTo(11,p.state==="relief"?17:13.7,14,12.7);ctx.stroke();}
    ctx.restore();

    const rest=[]; const warped=[]; const width=[5.8,6.1,5.5,4.9,4.0];
    const elbow=point(p.shoulder,p.angle,21);
    for(let i=0;i<5;i++){
      const x=i*10.25,w=width[i],blend=ease(10,31,x);
      const across=point(p.shoulder,p.angle,x),fore=point(elbow,p.angle+p.flex,x-21);
      const center=[mix(across[0],fore[0],blend),mix(across[1],fore[1],blend)];
      const angle=p.angle+blend*p.flex;
      warped.push([point(center,angle-Math.PI/2,w),point(center,angle+Math.PI/2,w)]);
      rest.push([[i*39.75,0],[i*39.75,47]]);
    }
    for(let i=0;i<4;i++){
      triangle(ctx,this.art.sleeve,[rest[i][0],rest[i+1][0],rest[i][1]],[warped[i][0],warped[i+1][0],warped[i][1]]);
      triangle(ctx,this.art.sleeve,[rest[i][1],rest[i+1][0],rest[i+1][1]],[warped[i][1],warped[i+1][0],warped[i+1][1]]);
    }
    part(ctx,p.state==="hold"?this.art.grip:this.art.glove,...p.hand,17,18,p.state==="hold"?-.18:(p.angle+p.flex)*.52);
    ctx.restore();
  }
}
