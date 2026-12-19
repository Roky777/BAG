import { spawn } from "node:child_process";
import { mkdir, mkdtemp, rm, writeFile, readFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";

const [chromePath, url, mode, output, secondsText] = process.argv.slice(2);
const seconds = Number(secondsText || 0);
const profile = await mkdtemp(join(tmpdir(), "game-toolkit-browser-"));
const chrome = spawn(chromePath, ["--headless=new", "--no-first-run", "--no-default-browser-check",
  "--disable-background-networking", "--disable-sync", "--hide-scrollbars", "--remote-debugging-port=0",
  "--user-data-dir=" + profile, "about:blank"], {stdio:["ignore","ignore","pipe"]});
const closed = new Promise(resolve => chrome.once("close", resolve));
let socket;
const errors = [];

try {
  const port = await new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(Error("Chrome's debugging port did not open")), 12000);
    chrome.once("error", reject);
    chrome.once("exit", code => { clearTimeout(timer); reject(Error("Chrome exited with code " + code)); });
    chrome.stderr.on("data", chunk => {
      const match = String(chunk).match(/DevTools listening on ws:\/\/127\.0\.0\.1:(\d+)/);
      if (match) { clearTimeout(timer); resolve(Number(match[1])); }
    });
  });
  const targets = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
  socket = new WebSocket(targets.find(target => target.type === "page").webSocketDebuggerUrl);
  await new Promise((resolve, reject) => {
    socket.addEventListener("open", resolve, {once:true});
    socket.addEventListener("error", reject, {once:true});
  });
  const pending = new Map();
  let sequence = 0;
  let recording = null;
  let recordingOverflow = false;
  const routeFrames = [];
  socket.addEventListener("message", event => {
    const message = JSON.parse(event.data);
    if (message.method === "Page.screencastFrame") {
      const {data, metadata, sessionId} = message.params;
      send("Page.screencastFrameAck", {sessionId}).catch(error => errors.push(error.message));
      if (recording !== null) {
        const time = performance.now() - recording;
        if (time > 20000 || routeFrames.length >= 1250) recordingOverflow = true;
        else routeFrames.push({data, time, timestamp:metadata.timestamp});
      }
    }
    if (message.method === "Runtime.exceptionThrown")
      errors.push(message.params.exceptionDetails.exception?.description || message.params.exceptionDetails.text);
    const action = pending.get(message.id);
    if (!action) return;
    pending.delete(message.id);
    clearTimeout(action.timer);
    if (message.error) action.reject(Error(message.error.message));
    else action.resolve(message.result);
  });
  function send(method, params = {}) {
    return new Promise((resolve, reject) => {
      const id = ++sequence;
      const timer = setTimeout(() => { pending.delete(id); reject(Error(method + " timed out")); }, 20000);
      pending.set(id, {resolve,reject,timer});
      socket.send(JSON.stringify({id,method,params}));
    });
  }
  async function evaluate(expression) {
    const response = await send("Runtime.evaluate", {expression, awaitPromise:true, returnByValue:true});
    if (response.exceptionDetails)
      throw Error(response.exceptionDetails.exception?.description || response.exceptionDetails.text);
    return response.result.value;
  }
  async function shot(path, format = "png") {
    const result = await send("Page.captureScreenshot", {format, ...(format === "jpeg" ? {quality:89} : {})});
    await writeFile(path, Buffer.from(result.data,"base64"));
  }
  async function waitFor(expression) {
    for (let attempt = 0; attempt < 110; attempt++) {
      if (await evaluate(expression)) return;
      if (errors.length) throw Error(errors[0]);
      await new Promise(resolve => setTimeout(resolve,100));
    }
    throw Error("The game did not signal that it was ready.");
  }
  await send("Page.enable");
  await send("Runtime.enable");
  const routeSpec = mode==="route" ? JSON.parse(await readFile(secondsText,"utf8")) : null;
  const viewport=routeSpec?.viewport||{width:960,height:540};
  if(![viewport.width,viewport.height].every(v=>Number.isInteger(v)&&v>=240&&v<=2560))throw Error("Invalid test viewport");
  await send("Emulation.setDeviceMetricsOverride", {width:viewport.width,height:viewport.height,deviceScaleFactor:1,mobile:viewport.mobile===true});
  await send("Page.navigate",{url});
  await waitFor(mode === "route" ? "document.readyState === 'complete' && location.pathname.endsWith('index.html')" : "document.readyState === 'complete' && !!window.gameToolkit?.ready");
  let report;
  if (mode === "route") {
    const {steps} = routeSpec;
    const checks=[];
    const motionSamples=[];
    const inputEvents=[];
    let sampleCount=0;
    if (routeSpec.record_motion === true) {
      recording = performance.now();
      await send("Page.startScreencast", {format:"jpeg", quality:86,maxWidth:1280,maxHeight:960,everyNthFrame:1});
      // Preserve a short opening beat so the first input is visible.
      await new Promise(resolve => setTimeout(resolve,165));
    }
    for (const [i,step] of steps.entries()) {
      if(recording!==null && ["key_down","key_up","click","pointer_down","pointer_up"].includes(step.action))
        inputEvents.push({step:i+1,action:step.action,key:step.key,elapsed_ms:Math.round(performance.now()-recording)});
      const selector=JSON.stringify(step.selector);
      const node=step.selector ? "document.querySelector("+selector+")" : "null";
      const visible = "(()=>{const e="+node+";return !!e&&e.getClientRects().length>0&&getComputedStyle(e).visibility!==\"hidden\"})()";
      if (step.action==="wait") {
        if(!Number.isFinite(step.ms)||step.ms<0||step.ms>10000)throw Error("Invalid wait");
        await new Promise(r=>setTimeout(r,step.ms));
      } else if (step.action==="key_down"||step.action==="key_up") {
        const key=step.key==="Space"?" ":step.key, code=step.code||step.key;
        if(typeof key!=="string"||typeof code!=="string") throw Error("Invalid key");
        const vk={Space:32,ArrowLeft:37,ArrowUp:38,ArrowRight:39,ArrowDown:40,Enter:13,Escape:27}[code]|| (key.length===1?key.toUpperCase().charCodeAt(0):0);
        await send("Input.dispatchKeyEvent",{type:step.action==="key_down"?"keyDown":"keyUp",key,code,windowsVirtualKeyCode:vk,nativeVirtualKeyCode:vk});
      } else if (["click","pointer_down","pointer_up"].includes(step.action)) {
        let p;
        if(step.selector){
          if(!await evaluate(visible))throw Error("Click target is absent or hidden");
          p=await evaluate("(()=>{const r="+node+".getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()");
        } else {
          if(!Number.isFinite(step.x)||!Number.isFinite(step.y)||step.x<0||step.y<0||step.x>=viewport.width||step.y>=viewport.height)throw Error("Invalid pointer coordinate");
          p={x:step.x,y:step.y};
        }
        if(step.action!=="pointer_up")await send("Input.dispatchMouseEvent",{type:"mousePressed",...p,button:"left",clickCount:1});
        if(step.action!=="pointer_down")await send("Input.dispatchMouseEvent",{type:"mouseReleased",...p,button:"left",clickCount:1});
      } else if(step.action==="reload") {
        await send("Page.reload");
        await waitFor("document.readyState === 'complete' && location.pathname.endsWith('index.html')");
      } else if(["assert_text","assert_visible","assert_storage"].includes(step.action)) {
        const expression=step.action==="assert_text"?"("+node+")?.textContent?.trim()??null":
          step.action==="assert_visible"?visible:"localStorage.getItem("+JSON.stringify(step.key)+")";
        const expected=step.action==="assert_text"?step.text:step.action==="assert_visible"?step.visible!==false:step.value;
        const timeout=step.timeout_ms??0;
        if(!Number.isFinite(timeout)||timeout<0||timeout>10000)throw Error("Invalid assertion timeout");
        if(step.action==="assert_storage" && (typeof step.key!=="string" || (typeof expected!=="string" && expected!==null)))throw Error("Invalid storage assertion");
        const until=Date.now()+timeout;
        let actual;
        do {
          actual=await evaluate(expression);
          if(actual===expected||Date.now()>=until)break;
          await new Promise(r=>setTimeout(r,50));
        }while(true);
        checks.push({id:"step_"+(i+1),passed:actual===expected,actual,expected,action:step.action});
      } else if(step.action==="assert_contacts") {
        const {channel, min_samples: minimum, max_error: limit} = step;
        if(typeof channel!=="string" || !/^[A-Za-z][A-Za-z0-9_-]{0,63}$/.test(channel) ||
           !Number.isInteger(minimum) || minimum<2 || minimum>600 ||
           !Number.isFinite(limit) || limit<=0) throw Error("Invalid contact assertion");
        const trace = await evaluate("window.gameToolkit?.contactTrace?.()");
        const point = value => Array.isArray(value) && value.length===2 && value.every(Number.isFinite);
        if(!Array.isArray(trace) || trace.length>600 ||
           trace.some(frame=>!Array.isArray(frame?.contacts) || frame.contacts.length>24 ||
                      frame.contacts.some(contact=>!point(contact?.actual)||!point(contact?.target))))
          throw Error("Provide a bounded gameToolkit.contactTrace() with actual and target world coordinates");
        const observations=trace.flatMap(({contacts})=>contacts.filter(contact=>contact.channel===channel));
        const errors=observations.map(({actual,target})=>Math.hypot(actual[0]-target[0],actual[1]-target[1]));
        const worst=errors.length ? Math.max(...errors) : null;
        checks.push({id:"step_"+(i+1),action:step.action,channel,
          passed:errors.length>=minimum && worst<=limit,
          actual:{samples:errors.length,max_error:worst,mean_error:errors.length?errors.reduce((a,b)=>a+b,0)/errors.length:null,
                  worst_contact:worst===null?null:observations[errors.indexOf(worst)]},
          expected:{min_samples:minimum,max_error:limit}});
      } else if(step.action==="motion_samples") {
        const {case: name, count = 8, interval_ms: interval = 100} = step;
        if(typeof name!=="string" || !/^[A-Za-z][A-Za-z0-9_-]{0,63}$/.test(name) ||
           !Number.isInteger(count) || count<3 || count>24 ||
           !Number.isInteger(interval) || interval<50 || interval>500 || sampleCount+count>120)
          throw Error("Invalid motion sample sequence");
        sampleCount+=count;
        const start=performance.now();
        const frames=[];
        for(let frame=0;frame<count;frame++){
          const delay=start+frame*interval-performance.now();
          if(delay>0) await new Promise(resolve=>setTimeout(resolve,delay));
          const file="route-"+String(i+1).padStart(3,"0")+"-"+name+"-"+String(frame+1).padStart(2,"0")+".png";
          const elapsed=Math.round(performance.now()-start);
          await shot(join(output,file));
          frames.push({file,elapsed_ms:elapsed});
        }
        motionSamples.push({case:name,step:i+1,requested_interval_ms:interval,frames});
      } else if(step.action==="screenshot") {
        await shot(join(output,"route-"+String(i+1).padStart(3,"0")+".png"));
      } else throw Error("Unknown action: "+step.action);
    }
    if(!checks.length) throw Error("A route needs at least one assertion.");
    await shot(join(output,"route-final.png"));
    report={checks,evidence:"External CDP input and observed browser assertions",steps:steps.length,viewport,motion_samples:motionSamples};
    if (recording !== null) {
      await new Promise(resolve => setTimeout(resolve,220));
      await send("Page.stopScreencast");
      const stoppedAt = performance.now() - recording;
      recording = null;
      const folder = join(output,"live-frames");
      await mkdir(folder,{recursive:true});
      const first = routeFrames[0];
      const frames = [];
      for (const [index, frame] of routeFrames.entries()) {
        const relative = Number.isFinite(frame.timestamp) && Number.isFinite(first.timestamp)
          ? (frame.timestamp-first.timestamp)*1000 : frame.time-first.time;
        const elapsed = Math.max(0,Math.round(relative));
        if(frames.length && elapsed<=frames.at(-1).elapsed_ms) continue;
        const file=String(index).padStart(4,"0")+".jpg";
        await writeFile(join(folder,file),Buffer.from(frame.data,"base64"));
        frames.push({file,elapsed_ms:elapsed});
      }
      const lastFrame = frames.at(-1);
      const durationMs = lastFrame ? Math.max(lastFrame.elapsed_ms, Math.round(Math.min(stoppedAt, 20000)-first.time)) : 0;
      const truncated = recordingOverflow || stoppedAt > 20000;
      report.recording={frames,input_events:inputEvents.map(input=>({...input,
        elapsed_ms:Math.max(0,input.elapsed_ms-Math.round(first?.time??0))})),duration_ms:durationMs,truncated};
      checks.push({id:"live_recording",passed:!truncated&&frames.length>=6&&durationMs>=400
          &&inputEvents.some(input=>["key_down","click","pointer_down"].includes(input.action)),
        actual:{frames:frames.length,duration_ms:durationMs,truncated},
        expected:{min_frames:6,min_duration_ms:400,requires_input:true}});
    }
  } else if (mode === "preview") {
    report = await evaluate("({...gameToolkit.observe(), title:document.title, ready:performance.now(), entry:location.pathname})");
    await shot(join(output, "opening.png"));
    await send("Emulation.setDeviceMetricsOverride",{width:390,height:844,deviceScaleFactor:1,mobile:true});
    await evaluate("new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))");
    report.mobileFits = await evaluate("document.documentElement.scrollWidth <= innerWidth && document.documentElement.scrollHeight <= innerHeight");
    await shot(join(output, "mobile.png"));
  } else if (mode === "poses" || mode === "playtest") {
    report = await evaluate(`gameToolkit.check(${JSON.stringify(mode)})`);
    await shot(join(output, mode + ".png"));
  } else {
    if (!Number.isInteger(seconds) || seconds < 3 || seconds > 25) throw Error("Capture length must be 3–25 seconds.");
    const frames = join(output, mode + "-frames");
    await mkdir(frames, {recursive:true});
    for (let index = 0; index < seconds * 30; index++) {
      await evaluate(`gameToolkit.frame(${JSON.stringify(mode)},${index / 30})`);
      await shot(join(frames, String(index).padStart(4,"0") + ".jpg"), "jpeg");
    }
    report = {frames:seconds*30, fps:30, duration:seconds, route:mode};
  }
  if (errors.length) throw Error(errors.join("\n"));
  console.log("WEB_REPORT " + JSON.stringify(report));
} finally {
  socket?.close();
  chrome.kill();
  await closed;
  await rm(profile,{recursive:true,force:true,maxRetries:4,retryDelay:100});
}
