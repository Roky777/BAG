// Canvas skinning in the authoring coordinate system (positive Y down).
const interpolate = (a,b,t) => Array.isArray(a) ? a.map((v,i)=>v+(b[i]-v)*t) : a+(b-a)*t;
function sample(keys,t,fallback) {
  if (!keys?.length) return fallback;
  if (t<=keys[0][0]) return keys[0][1];
  for(let i=1;i<keys.length;i++) {
    if(t<=keys[i][0]) return interpolate(keys[i-1][1],keys[i][1],(t-keys[i-1][0])/(keys[i][0]-keys[i-1][0]));
  }
  return keys.at(-1)[1];
}
function transform(b,p) { const c=Math.cos(b.r),s=Math.sin(b.r); return [b.x+c*p[0]-s*p[1],b.y+s*p[0]+c*p[1]]; }
function inverse(b,p) { const c=Math.cos(b.r),s=Math.sin(b.r),x=p[0]-b.x,y=p[1]-b.y; return [c*x+s*y,-s*x+c*y]; }
export class Rig {
  constructor(spec,images) {
    this.spec=spec; this.images=images; this.bind=this.pose();
    this.parts=spec.attachments.map(part=>({...part,vertices:part.vertices.map(v=>({...v,local:Object.entries(v.weights).map(([bone,weight])=>({bone,weight,point:inverse(this.bind[bone],v.position)}))}))}));
  }
  pose(name,time=0) {
    const clip=this.spec.clips[name]; const t=clip?Math.max(0,Math.min(time,clip.duration)):0;
    const result={};
    for(const bone of this.spec.bones) {
      const track=clip?.tracks?.[bone.name];
      const p=sample(track?.position,t,bone.position),r=sample(track?.rotation,t,bone.rotation||0);
      const parent=result[bone.parent];
      const [x,y]=parent?transform(parent,p):p;
      result[bone.name]={x,y,r:r+(parent?.r||0)};
    }
    return result;
  }
  mesh(part,pose) {
    return part.vertices.map(v=>v.local.reduce((sum,{bone,weight,point})=>{
      const p=transform(pose[bone],point); return [sum[0]+p[0]*weight,sum[1]+p[1]*weight];
    },[0,0]));
  }
  events(name,from,to) { return (this.spec.clips[name]?.events||[]).filter(e=>e.time>from&&e.time<=to); }
  draw(ctx,pose) {
    for(const part of this.parts) {
      const image=this.images[part.name], points=this.mesh(part,pose);
      for(const tri of part.triangles) {
        const [a,b,c]=tri.map(i=>points[i]);
        const [u,v,w]=tri.map(i=>part.vertices[i].uv.map((n,j)=>n*(j?image.height:image.width)));
        const dx=v[0]-u[0],dy=v[1]-u[1],ex=w[0]-u[0],ey=w[1]-u[1],det=dx*ey-dy*ex;
        const A=((b[0]-a[0])*ey-(c[0]-a[0])*dy)/det;
        const B=((b[1]-a[1])*ey-(c[1]-a[1])*dy)/det;
        const C=((c[0]-a[0])*dx-(b[0]-a[0])*ex)/det;
        const D=((c[1]-a[1])*dx-(b[1]-a[1])*ex)/det;
        ctx.save(); ctx.beginPath(); ctx.moveTo(...a);ctx.lineTo(...b);ctx.lineTo(...c);ctx.closePath();ctx.clip();
        ctx.transform(A,B,C,D,a[0]-A*u[0]-C*u[1],a[1]-B*u[0]-D*u[1]);ctx.drawImage(image,0,0);ctx.restore();
      }
    }
  }
}
export async function loadRig(url="./rig.json") {
  const base=new URL(url,location.href),spec=await (await fetch(base)).json();
  const images=Object.fromEntries(await Promise.all(spec.attachments.map(async part=>{
    const img=new Image();img.src=new URL(part.image,base);await img.decode();return [part.name,img];
  })));
  return new Rig(spec,images);
}
