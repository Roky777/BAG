import {loadCharacter} from "./runtime.mjs";

const element = id => document.getElementById(id);
const project = new URLSearchParams(location.search).get("project") ?? "";
const query = new URLSearchParams(location.search);
const back = element("back");
const workSection = query.get("section") === "animation" ? "animation" : "rig";
back.href = `/?project=${encodeURIComponent(project)}#workbench/${workSection}`;
const clip = element("clip");
const bone = element("bone");
const timeline = element("time");
const play = element("play");
const easing = element("easing");
const overlay = element("bones");
const context = overlay.getContext("2d");
const inputs = ["x", "y", "rotation"].map(element);
const camera = {x:0, y:0, zoom:1};
let character, revision, token, dirty = false, playing = false, busy = false, drag = null;
let previousFrame = 0;
let original = [];
let easingChanged = false;

function status(text, error = false) {
  element("message").textContent = text;
  element("message").classList.toggle("error", error);
}

async function request(path, body) {
  const response = await fetch(path, body ? {
    method:"POST", headers:{"Content-Type":"application/json","X-Studio-Token":token},
    body:JSON.stringify(body)
  } : {});
  const data = await response.json();
  if (!response.ok) throw Error(data.error);
  return data;
}

function index() {
  return Number(bone.value);
}

function duration() {
  return character.skeleton.animations.find(item => item.name === clip.value)?.duration ?? 0;
}

function refreshControls() {
  clip.disabled = bone.disabled = dirty || busy;
  timeline.disabled = play.disabled = !clip.value || dirty || busy;
  element("fit").disabled = busy;
  element("discard").disabled = !dirty || busy;
  element("save").disabled = !dirty || busy;
  inputs.forEach(input => input.disabled = busy);
  easing.disabled = busy;
  element("easing-field").hidden = !clip.value;
  element("save").textContent = clip.value ? "Save keyframe" : "Save rest pose";
  element("coordinate-note").textContent = clip.value
    ? "Offsets from the rest pose at the selected time."
    : "Placement and rotation relative to the parent bone.";
  play.textContent = playing ? "Pause" : "Play";
}

function stop() {
  playing = false;
  play.textContent = "Play";
}

function worldPoint(matrix) {
  return [(matrix.tx - camera.x) * camera.zoom + overlay.width / 2,
          overlay.height / 2 - (matrix.ty - camera.y) * camera.zoom];
}

function drawBones() {
  context.clearRect(0, 0, overlay.width, overlay.height);
  const {skeleton, pose} = character;
  const points = pose.world.map(worldPoint);
  skeleton.bones.forEach(({parent}, i) => {
    const active = i === index();
    const [x,y] = points[i];
    if (parent !== null && parent >= 0) {
      context.strokeStyle = active ? "#ffcb77" : "#bfaff8aa";
      context.lineWidth = active ? 3 : 1.5;
      context.beginPath();
      context.moveTo(...points[parent]);
      context.lineTo(x,y);
      context.stroke();
    }
    context.fillStyle = active ? "#ffcb77" : "#dad4fc";
    context.strokeStyle = "#181522";
    context.lineWidth = 1.5;
    context.beginPath();
    context.arc(x,y,active ? 6 : 4,0,Math.PI * 2);
    context.fill();
    context.stroke();
  });
}

function render() {
  const {pose, skeleton} = character;
  const setup = skeleton.bones[index()].setup;
  character.sample(clip.value, Number(timeline.value));
  const local = pose.local[index()];
  const base = clip.value ? setup : {x:0, y:0, rotation:0};
  if (dirty && inputs.every(input => Number.isFinite(input.valueAsNumber))) {
    [local.x,local.y,local.rotation] = inputs.map((input, i) =>
      input.valueAsNumber + base[["x","y","rotation"][i]]);
    pose.updateWorld(skeleton);
  } else if (!dirty) {
    original = [local.x - base.x,local.y - base.y,local.rotation - base.rotation].map(value => Number(value.toFixed(5)));
    original.forEach((value, i) => {
      inputs[i].value = value;
    });
  }
  character.draw(camera);
  drawBones();
  element("time-value").value = Number(timeline.value).toFixed(2) + " s";
}

function fit() {
  const points = character.pose.quads(character.skeleton).flatMap(quad => quad.positions);
  if (points.length) {
    const xs = points.map(([x]) => x), ys = points.map(([,y]) => y);
    const left = Math.min(...xs), right = Math.max(...xs);
    const bottom = Math.min(...ys), top = Math.max(...ys);
    camera.x = (left + right) / 2;
    camera.y = (bottom + top) / 2;
    camera.zoom = Math.min(overlay.width * .82 / Math.max(1, right - left),
                           overlay.height * .81 / Math.max(1, top - bottom));
  }
  render();
}

function changeClip(time = 0) {
  stop();
  easing.value = "linear";
  easingChanged = false;
  timeline.max = duration();
  timeline.value = Math.min(duration(), time);
  render();
  refreshControls();
}

function setDraft() {
  stop();
  dirty = true;
  refreshControls();
  status("Unsaved pose");
  render();
}

function pointer(event) {
  const rect = overlay.getBoundingClientRect();
  return [(event.clientX - rect.left) * overlay.width / rect.width,
          (event.clientY - rect.top) * overlay.height / rect.height];
}

overlay.addEventListener("pointerdown", event => {
  if (busy) return;
  const [x,y] = pointer(event);
  const points = character.pose.world.map(worldPoint);
  let closest = -1, distance = 16 * overlay.width / overlay.getBoundingClientRect().width;
  points.forEach(([bx,by], i) => {
    const range = Math.hypot(x-bx,y-by);
    if (range < distance) { closest = i; distance = range; }
  });
  if (closest < 0 || (dirty && closest !== index())) return;
  bone.value = String(closest);
  stop();
  render();
  const [bx,by] = points[closest];
  drag = {pointer:event.pointerId, dx:bx-x, dy:by-y};
  overlay.setPointerCapture(event.pointerId);
});

overlay.addEventListener("pointermove", event => {
  if (drag?.pointer !== event.pointerId || busy) return;
  const [x,y] = pointer(event);
  const world = [(x+drag.dx-overlay.width/2)/camera.zoom+camera.x,
                 (overlay.height/2-y-drag.dy)/camera.zoom+camera.y];
  const joint = character.skeleton.bones[index()];
  const parent = joint.parent === null || joint.parent < 0
    ? null : character.pose.world[joint.parent].inverse();
  const [lx,ly] = parent ? parent.apply(world) : world;
  inputs[0].value = Number((lx - (clip.value ? joint.setup.x : 0)).toFixed(5));
  inputs[1].value = Number((ly - (clip.value ? joint.setup.y : 0)).toFixed(5));
  setDraft();
});

for (const event of ["pointerup","pointercancel","lostpointercapture"]) {
  overlay.addEventListener(event, () => drag = null);
}

element("pose").addEventListener("submit", async event => {
  event.preventDefault();
  if (!dirty || busy) return;
  const [x,y,rotation] = inputs.map(input => input.valueAsNumber);
  const channels = [];
  if (x !== original[0] || y !== original[1]) channels.push("translate");
  if (rotation !== original[2]) channels.push("rotate");
  if (!channels.length && !easingChanged) {
    status("Change a placement value or the key easing before saving.");
    return;
  }
  busy = true;
  refreshControls();
  status("Saving through Rigby2D…");
  try {
    await request("/api/rig", {
      project, revision, bone:character.skeleton.bones[index()].name,
      animation:clip.value || null, time:Number(timeline.value),
      x,y,rotation,curve:easing.value,channels:channels.length ? channels : ["translate","rotate"]
    });
    query.set("clip",clip.value);
    query.set("bone",character.skeleton.bones[index()].name);
    query.set("time",timeline.value);
    sessionStorage.setItem("bag-rig-saved:" + project,"yes");
    location.replace("?" + query);
  } catch (error) {
    busy = false;
    refreshControls();
    status(error.message,true);
  }
});

element("discard").addEventListener("click", () => {
  dirty = false;
  easingChanged = false;
  easing.value = "linear";
  refreshControls();
  render();
  status("Draft discarded.");
});
clip.addEventListener("change", () => changeClip());
bone.addEventListener("change", render);
timeline.addEventListener("input", () => {stop();render();});
element("fit").addEventListener("click", fit);
inputs.forEach(input => input.addEventListener("input", setDraft));
easing.addEventListener("change", () => {easingChanged = true;setDraft();});
play.addEventListener("click", () => {playing = !playing;refreshControls();});

function tick(now) {
  if (playing && duration() > 0) {
    timeline.value = (Number(timeline.value) + Math.min(.05,(now-previousFrame)/1000)) % duration();
    render();
  }
  previousFrame = now;
  requestAnimationFrame(tick);
}

async function start() {
  if (!project) throw Error("Open a project in the control center first.");
  const [hello, meta] = await Promise.all([
    request("/api/hello"),request("/api/rig?project="+encodeURIComponent(project))
  ]);
  token = hello.token;
  revision = meta.revision;
  character = await loadCharacter(element("character"), `/rig-assets/${encodeURIComponent(project)}/`);
  character.skeleton.animations.forEach(item => clip.add(new Option(item.name,item.name)));
  character.skeleton.bones.forEach((item,i) => bone.add(new Option(item.name,String(i))));
  const initial = query.get("clip") ?? (workSection === "animation" ? character.skeleton.animations[0]?.name : "");
  clip.value = [...clip.options].some(option => option.value === initial) ? initial : "";
  bone.value = String(Math.max(0,character.skeleton.bones.findIndex(item => item.name === query.get("bone"))));
  element("workspace").hidden = false;
  changeClip(Number(query.get("time")) || 0);
  fit();
  const saved = sessionStorage.getItem("bag-rig-saved:" + project);
  sessionStorage.removeItem("bag-rig-saved:" + project);
  status(saved ? "Rig saved. Return to Play & edit to try the game and rerun checks." : "");
  requestAnimationFrame(tick);
}

start().catch(error => status(error.message,true));
