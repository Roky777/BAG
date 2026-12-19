// Runtime adapter around Rigby2D's actual open-source skeletal animation engine.
import {AnimationState, Pose, parseAtlas, readSkeletonJson} from "./vendor/core/index.js";
import {WebGLRenderer} from "./vendor/webgl/renderer.js";

export async function loadCharacter(canvas, base="./") {
  const url=new URL(base,location.href);
  const [json,atlasText]=await Promise.all([
    fetch(new URL("character.json",url)).then(r=>r.json()),
    fetch(new URL("character.atlas",url)).then(r=>r.text())
  ]);
  const {skeleton}=readSkeletonJson(json,"character"), atlas=parseAtlas(atlasText);
  const images=new Map(await Promise.all(atlas.pages.map(async page=>{
    const image=new Image();image.src=new URL(page.name,url);await image.decode();return [page.name,image];
  })));
  const gl=canvas.getContext("webgl",{alpha:true,premultipliedAlpha:true,preserveDrawingBuffer:true});
  if(!gl) throw Error("WebGL is required for character animation.");
  const renderer=new WebGLRenderer(gl), textures=renderer.atlasTextures(atlas,images);
  const pose=new Pose(skeleton), state=new AnimationState();
  pose.reset(skeleton);
  return {
    skeleton,pose,state,canvas,
    play(name,loop=true,mix=.15){return state.play(skeleton,name,loop,mix);},
    queue(name,loop=false,mix=.15,delay=null){return state.addAnimation(skeleton,0,name,loop,mix,delay);},
    update(dt){state.update(skeleton,dt);state.apply(skeleton,pose);},
    sample(name,time){pose.reset(skeleton);const clip=skeleton.animations.find(a=>a.name===name);if(clip)pose.apply(skeleton,clip,time,1);pose.updateWorld(skeleton);},
    anchor(name){const index=skeleton.bones.findIndex(b=>b.name===name);return index<0?null:pose.world[index].apply([0,0]);},
    draw(camera,background=[.08,.12,.17,1]){
      gl.viewport(0,0,canvas.width,canvas.height);gl.clearColor(...background);gl.clear(gl.COLOR_BUFFER_BIT);
      renderer.begin(canvas.width,canvas.height,camera);
      renderer.drawSkeleton(skeleton,pose,textures);renderer.end();
      return renderer.drawCalls;
    }
  };
}
