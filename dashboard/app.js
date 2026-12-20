const content = document.querySelector("#content");
const projectSelect = document.querySelector("#projects");
const dialog = document.querySelector("#dialog");
const notice = document.querySelector("#notice");
const labels = {overview: "Overview", workbench: "Play & edit", pipeline: "Pipeline", library: "Assets & Builds", review: "Reviews", tests: "Tests"};
const statuses = {needs_input: "Needs input", needs_review: "Ready for review", changes_requested: "Changes requested",
  pending: "Pending", blocked: "Waiting", ready: "Ready", running: "Running", approved: "Approved", validated: "Validated",
  failed: "Failed", passed: "Passed", paused: "Paused"};
const stageNames = ["Design", "Prototype", "Production", "Quality", "Release"];
let token, previewOrigin, projects = [], project, data, events, assetFilter = "media", selectedRun = null, logTimer;
let reconnectTimer;
let view = "overview";

function escape(value) {
  return String(value ?? "").replace(/[&<>"']/g, char => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"})[char]);
}
const e = escape;
const tag = status => `<span class="status ${e(status)}">${e(statuses[status] || status)}</span>`;
const button = (text, action, id = "", variant = "") =>
  `<button class="button ${variant}" type="button" data-action="${e(action)}" data-id="${e(id)}">${e(text)}</button>`;
const link = (text, href, variant = "", blank = false) =>
  `<a class="button ${variant}" href="${e(href)}"${blank ? ' target="_blank" rel="noopener"' : ""}>${e(text)}</a>`;

async function api(path, body) {
  const response = await fetch(path, body === undefined ? {} : {method: "POST",
    headers: {"Content-Type": "application/json", "X-Studio-Token": token}, body: JSON.stringify(body)});
  const payload = await response.json();
  if (!response.ok) throw Error(payload.error || "The local runner did not respond.");
  return payload;
}
function flash(text, error = false, review = false) {
  notice.hidden = false;
  const message = document.createElement("span");
  message.textContent = text;
  const actions = document.createElement("div");
  actions.className = "actions";
  if (review) {
    const checks = document.createElement("a");
    checks.className = "button sm";
    checks.href = "#workbench/quality";
    checks.textContent = "Review checks";
    actions.append(checks);
  }
  const dismiss = document.createElement("button");
  dismiss.type = "button";
  dismiss.className = "button quiet sm";
  dismiss.textContent = "Dismiss";
  dismiss.addEventListener("click", () => notice.hidden = true);
  actions.append(dismiss);
  notice.replaceChildren(message, actions);
  notice.classList.add("with-action");
  notice.classList.toggle("error", error);
}
function connected(ok) {
  document.querySelector("#connection-dot").classList.toggle("online", ok);
  document.querySelector("#connection-text").textContent = ok ? "Local runner connected" : "Reconnecting to runner";
}
function date(value) {
  if (!value) return "";
  return new Intl.DateTimeFormat(undefined, {month:"short", day:"numeric", hour:"numeric", minute:"2-digit"}).format(new Date(value));
}
function filesize(size) {
  return size >= 1048576 ? `${(size / 1048576).toFixed(1)} MB` : `${Math.max(1, Math.round(size / 1024))} KB`;
}
const isGood = state => ["validated", "approved"].includes(state);
const latest = role => data.artifacts.find(artifact => artifact.role === role);
const titleFor = id => data.tasks.find(task => task.id === id)?.title || "Project";
const isRunning = () => data.runs.some(run => run.status === "running");
const formatBuild = artifact => artifact ? `${previewOrigin}/${artifact.id}/index.html` : "";
function openBuildAction() {
  const web = data.artifacts.find(artifact => artifact.kind === "web_build");
  if (web) return link("▶  Play latest build", formatBuild(web), "primary", true);
  const build = data.builds[0];
  return build ? link("Download latest build", build.url + "?download=1", "primary") : "";
}
function heading(title, description = "", actions = "") {
  return `<div class="section-head"><div><h1>${e(title)}</h1>${description ? `<p>${e(description)}</p>` : ""}</div>${actions}</div>`;
}
function card(title, inner, action = "") {
  return `<section class="card"><div class="card-head"><h2>${e(title)}</h2>${action}</div>${inner}</section>`;
}
const empty = (message, action = "") => `<div class="empty">${e(message)}${action}</div>`;
function latestActivity(events) {
  if (!events.length) return '<p class="copy">New activity will appear here.</p>';
  return events.map(event => `<div class="activity-row"><i class="event-dot"></i><div><p>${e(event.message)}</p>
    <small>${e(event.task ? titleFor(event.task) + " · " : "")}${e(date(event.created))}</small></div></div>`).join("");
}
function taskRows(tasks) {
  return `<div class="list">${tasks.map(task => `<button class="list-row" type="button" data-action="task" data-id="${e(task.id)}">
    <span><strong>${e(task.title)}</strong><small>${e(task.stage)}</small></span>${tag(task.status)}</button>`).join("")}</div>`;
}
function overview() {
  const art = latest("concept");
  const capture = latest("capture");
  const performance = latest("character_capture");
  const approved = data.tasks.filter(task => isGood(task.status)).length;
  const reviews = data.tasks.filter(task => task.status === "needs_review");
  const active = data.tasks.find(task => task.status === "running");
  const next = active || reviews[0] || data.tasks.find(task => task.status === "failed") ||
    data.tasks.find(task => ["ready", "needs_input", "changes_requested"].includes(task.status));
  const phase = data.project.paused ? "Runner paused" : next ? next.title : "Workflow validated";
  const currentBuildRun = data.tasks.find(task => task.id === "release")?.current ||
    data.tasks.find(task => task.id === "prototype")?.current;
  const packageCount = data.artifacts.filter(a => a.run === currentBuildRun && ["build", "web_build"].includes(a.kind)).length;
  const media = art ? `<img src="${e(art.url)}" alt="">` : "";
  return `${heading("Production overview", "", button("View game brief", "gdd"))}
    <section class="hero">${media}<div class="eyebrow">${e(data.workflow)}</div><h1>${e(data.project.title)}</h1>
    <p>${e(phase)}</p><div class="actions">${openBuildAction() || (next ? button("Open next task", "task", next.id, "primary") : "")}
    ${capture ? button("Watch gameplay", "asset", capture.id, "quiet") : ""}
    ${performance ? button("Character close-up", "asset", performance.id, "quiet") : ""}</div></section>
    <div class="stats"><div class="stat"><strong>${approved}/${data.tasks.length}</strong><span>Stages accepted</span></div>
      <div class="stat"><strong>${reviews.length}</strong><span>Awaiting review</span></div>
      <div class="stat"><strong>${packageCount}</strong><span>Current build packages</span></div>
      <div class="stat"><strong>${data.runs.filter(r => r.status === "failed").length}</strong><span>Failed attempts</span></div></div>
    <div class="twocol">${card("Production pipeline", taskRows(data.tasks), link("Open pipeline", "#pipeline", "sm"))}
     ${card("Activity", '<div class="card-body">' + latestActivity(data.events.slice(0, 8)) + "</div>")}</div>`;
}

function pipeline() {
  return `${heading("Production pipeline", "Open a task to see what it needs, run it, or inspect its results.")}
    <div class="stage-grid">${stageNames.map(stage => `<section class="stage"><h2>${stage}</h2>
    ${data.tasks.filter(task => task.stage === stage).map(task =>
    `<button class="task-card" data-action="task" data-id="${e(task.id)}"><strong>${e(task.title)}</strong>
     ${tag(task.status)}${task.blocked_by.length ? `<small>After ${e(task.blocked_by.map(titleFor).join(", "))}</small>` : ""}</button>`).join("")}
    </section>`).join("")}</div>
    ${card("Run history", data.runs.length ? '<div class="list">' + data.runs.map(run =>
      `<button class="list-row" data-action="run" data-id="${e(run.id)}"><span><strong>${e(titleFor(run.task))}</strong>
       <small>${e(date(run.started))} · ${e(run.details.operation ? run.details.operation.replaceAll("_", " ") + " · " + run.details.message : run.details.message)}</small></span>${tag(run.status)}</button>`).join("") + "</div>" :
    '<div class="card-body copy">Attempts are recorded here when a task runs.</div>')}`;
}

function assetMarkup(asset) {
  if (asset.kind === "image" || (asset.kind === "input" && /\.(webp|png|jpg|jpeg)$/i.test(asset.name)))
    return `<img src="${e(asset.url)}" alt="${e(asset.name)}" loading="lazy">`;
  if (asset.kind === "video")
    return `<video controls playsinline preload="none" src="${e(asset.url)}" aria-label="${e(asset.name)}"></video>`;
  if (asset.kind === "audio")
    return `<audio controls preload="none" src="${e(asset.url)}" aria-label="${e(asset.name)}"></audio>`;
  const ext = asset.name.split(".").at(-1).toUpperCase();
  return `<div class="file-art" aria-hidden="true">${e(ext)}</div>`;
}
function assetControls(asset) {
  return `<div class="actions">${asset.kind === "web_build" ? link("Play", formatBuild(asset), "primary sm", true) : ""}
    ${link("Download", asset.url + "?download=1", "sm")}
    ${["document", "log", "report"].includes(asset.kind) ? link("Read", asset.url, "sm", true) : ""}${button("Details", "asset", asset.id, "sm")}
    </div>`;
}
function library() {
  const categories = {media: "Media", builds: "Builds", docs: "Documents", all: "All files"};
  const unique = new Set();
  const files = data.artifacts.filter(asset => {
    if (assetFilter === "all") return true;
    const key = asset.role + asset.digest;
    if (unique.has(key)) return false;
    unique.add(key);
    if (assetFilter === "media") return ["image", "video", "audio"].includes(asset.kind);
    if (assetFilter === "builds") return ["build", "web_build"].includes(asset.kind);
    return ["document", "report", "asset"].includes(asset.kind);
  });
  return `${heading("Assets & builds", "Source files, captures, and release packages attached to this project.", openBuildAction())}
    <div class="filters">${Object.entries(categories).map(([id, name]) => `<button class="button"
    data-action="filter" data-id="${id}" aria-pressed="${assetFilter === id}">${name}</button>`).join("")}</div>
    ${files.length ? `<div class="asset-grid">${files.map(asset => `<article class="card asset">${assetMarkup(asset)}
      <div class="card-body"><h3>${e(asset.name)}</h3><small>${e(titleFor(asset.task))} · ${filesize(asset.size)}</small>
      ${assetControls(asset)}</div></article>`).join("")}</div>` : empty("No files in this view yet.")}`;
}
function reviews() {
  const needs = data.tasks.filter(task => task.status === "needs_review");
  const changed = data.tasks.filter(task => task.status === "changes_requested");
  return `${heading("Reviews", "Decisions stay attached to the run they were made on.")}
    ${card("Needs your review", needs.length ? taskRows(needs) : '<div class="card-body copy">Nothing is waiting for a decision.</div>')}
    ${changed.length ? card("Changes requested", taskRows(changed)) : ""}
    ${card("Review history", data.reviews.length ? '<div class="list">' + data.reviews.map(review =>
      `<button class="list-row" data-action="run" data-id="${e(review.run)}"><span>
        <strong>${e(titleFor(review.task))}</strong><small>${e(review.reviewer)} · ${e(date(review.created))}
        ${review.seconds === null ? "" : " · " + e(review.seconds) + "s"}${review.note ? " · " + e(review.note) : ""}</small>
        </span>${tag(review.decision === "approve" ? "approved" : "changes_requested")}</button>`).join("") +
      "</div>" : '<div class="card-body copy">No decisions have been recorded.</div>')}`;
}
function tests() {
  const reports = data.runs.filter(run => Array.isArray(run.details.checks) ||
    (run.task === "release" && Array.isArray(run.details.targets)) ||
    (["rig","playtest","release"].includes(run.task) && run.status === "failed"));
  return `${heading("Test evidence", "Inspect character reviews, in-game motion checks, independent input routes and package validation.")}
    ${reports.length ? reports.map(run => card(titleFor(run.task), `<div class="card-body"><small>${e(date(run.finished || run.started))}
      · ${e(run.details.evidence || run.details.message)}</small>
      ${run.details.checks ? run.details.checks.map(check => `<div class="list-row"><span><strong>${e(check.id.replaceAll("_", " "))}</strong>
        <small>${e(check.detail || (Object.hasOwn(check,"actual") ? "Observed " + JSON.stringify(check.actual) + " · Expected " + JSON.stringify(check.expected ?? check.expected_max) : check.intent || ""))}</small></span>${tag(check.passed ? "passed" : "failed")}</div>`).join("") : tag(run.status)}
      ${run.details.targets ? `<p class="copy">Packages: ${e(run.details.targets.join(", ") || "None")}</p>` : ""}
      ${run.details.launched?.length ? `<p class="copy">Native launch: ${e(run.details.launched.join(", "))}</p>` : ""}</div>`,
      button("Run details", "run", run.id, "sm"))).join("") : empty("Run a pose or gameplay task to collect evidence.")}`;
}

const workSections = {
  brief: {title:"Brief", tasks:["brief"], note:"Read the original GDD and review or update the agreed brief."},
  art: {title:"Art", tasks:["character_design","art"], note:"Review the visual direction, replace game art, or submit editable source."},
  scene: {title:"Scene & controls", tasks:["prototype"], note:"Play the level, edit its controls and camera, or review the first action at gameplay size."},
  rig: {title:"Rig & placement", tasks:["rig"], note:"Adjust rest-pose joint placement or open the source rig in your authoring tool."},
  animation: {title:"Animation", tasks:["rig","capture"], note:"Scrub clips, update a keyframe, and review the result in motion."},
  audio: {title:"Audio", tasks:["audio"], note:"Replace working audio, review the cue sheet, and test timing in the game."},
  cinematics: {title:"Cinematics", tasks:["capture"], note:"Open scenes and hand back corrected source files for the next render."},
  quality: {title:"Testing", tasks:["rig","playtest","capture"], note:"Review evidence, edit test routes, and rerun eligible checks."},
  release: {title:"Release", tasks:["release"], note:"Build and inspect the package after gameplay and capture reviews pass."},
  tools: {title:"Tools & plan", tasks:[], note:"See which tools are available and edit the production plan."}
};
let workSection = "scene";
let workInfo = null;
let previewMode = "desktop";

function workbench() {
  return `${heading("Play & edit", data.project.title)}
    <div id="workbench" data-project="${e(project)}">
      <div id="work-sections" class="work-sections" role="navigation" aria-label="Production workbench">
        ${Object.entries(workSections).map(([id, section]) =>
          `<a class="button sm" href="#workbench/${id}">${e(section.title)}</a>`).join("")}
      </div>
      <div class="work-layout">
        <section class="card work-preview">
          <div class="card-head work-toolbar"><h2>Working preview</h2><div class="actions">
            <div class="work-view-modes" role="group" aria-label="Preview size" hidden>
              ${button("Desktop", "work-size", "desktop", "sm")}
              ${button("Phone", "work-size", "phone", "sm")}
            </div>
            ${button("Reload", "work-reload", "", "quiet sm")}
            <button class="button quiet sm" id="work-expand" type="button" data-action="work-expand" aria-expanded="false" hidden>Expand</button>
          </div></div>
          <div id="work-stage"><p class="copy">Finding the working game…</p></div>
          <div class="work-preview-footer"><div class="actions">
            <a class="button sm" id="work-open" target="_blank" rel="noopener" hidden>Open in tab</a>
            <button class="button quiet sm work-jump" type="button" data-action="work-jump">Section controls ↓</button>
          </div>${link("Build history", "#library", "quiet sm")}</div>
        </section>
        <section class="card work-controls" id="work-controls" tabindex="-1" aria-label="Current production section"></section>
      </div>
    </div>`;
}

const workspaceURL = id => "/api/workspace?project=" + encodeURIComponent(id);
const workingGame = id => `${previewOrigin}/work/${encodeURIComponent(id)}/index.html`;

function sizePreview(mode) {
  previewMode = mode;
  content.querySelector("#work-stage").dataset.screen = mode;
  for (const control of content.querySelectorAll('[data-action="work-size"]')) {
    control.setAttribute("aria-pressed", String(control.dataset.id === mode));
  }
}

function setPreviewExpanded(expanded) {
  const preview = content.querySelector(".work-preview");
  if (!preview) return;
  preview.classList.toggle("expanded", expanded);
  document.body.classList.toggle("preview-expanded", expanded);
  for (const other of document.querySelectorAll(".sidebar, #workspace > header, #notice, #content > .section-head, #work-sections, #work-controls")) {
    other.inert = expanded;
  }
  const toggle = preview.querySelector("#work-expand");
  toggle.setAttribute("aria-expanded", String(expanded));
  toggle.textContent = expanded ? "Close expanded view" : "Expand";
  if (expanded) {
    preview.setAttribute("role", "dialog");
    preview.setAttribute("aria-label", "Expanded game preview");
    preview.setAttribute("aria-modal", "true");
  } else {
    for (const attribute of ["role","aria-label","aria-modal"]) preview.removeAttribute(attribute);
  }
  toggle.focus({preventScroll:true});
}

async function loadWorkbench(reload = true) {
  const root = content.querySelector("#workbench");
  const id = project;
  if (!root) return;
  const result = await api(workspaceURL(id));
  if (!root.isConnected || id !== project) return;
  workInfo = result;
  const stage = root.querySelector("#work-stage");
  const open = root.querySelector("#work-open");
  open.hidden = !result.playable;
  root.querySelector(".work-view-modes").hidden = !result.playable;
  root.querySelector("#work-expand").hidden = !result.playable;
  if (!result.playable && document.body.classList.contains("preview-expanded")) setPreviewExpanded(false);
  sizePreview(previewMode);
  if (result.playable && (reload || !stage.querySelector("iframe"))) {
    const frame = document.createElement("iframe");
    frame.title = "Working game";
    frame.sandbox = "allow-scripts allow-same-origin allow-pointer-lock";
    frame.allowFullscreen = true;
    frame.allow = "microphone 'src'; on-device-speech-recognition 'src'";
    frame.src = open.href = workingGame(id);
    stage.replaceChildren(frame);
  } else if (!result.playable) {
    stage.innerHTML = empty("The preview will appear when the first browser build is ready.");
  }
  workbenchControls();
}

function sectionFiles(section) {
  return (workInfo?.files ?? []).filter(file => {
    if (file.scope === "production") {
      return file.section === section || (section === "scene" && ["scene_blocking", "blocking_review"].includes(file.section)) || (section === "animation" && ["rig", "animation_review"].includes(file.section));
    }
    const suffix = file.path.split(".").at(-1).toLowerCase();
    if (section === "scene") return file.mode === "text";
    if (section === "art") return ["png","webp","jpg","jpeg"].includes(suffix);
    if (section === "audio") return ["wav","ogg","mp3","flac","m4a"].includes(suffix);
    if (section === "cinematics") return ["mp4","webm"].includes(suffix);
    return false;
  });
}

function sectionTask(task) {
  const canRun = !task.blocked_by.length && !task.missing.length && !isRunning() && !data.project.paused;
  const runLabel = {release:"Package game", playtest:"Run browser tests", rig:"Run rig checks", capture:"Capture gameplay",
    prototype:"Test playable", audio:"Run audio checks", character_design:"Run design review", brief:"Submit for review", art:"Submit for review"};
  return `<div class="work-task">
    <div class="work-task-name"><strong>${e(task.title)}</strong>${tag(task.status)}</div>
    ${task.blocked_by.length ? `<small>Requires ${e(task.blocked_by.map(titleFor).join(", "))}</small>` : ""}
    <div class="actions">
      ${button(task.files ? "Inputs & details" : "Task details", "task", task.id, "sm")}
      ${task.current ? button(task.status === "needs_review" ? "Review version" : "Run evidence", "run", task.current, "sm") : ""}
      ${canRun && task.status !== "needs_review" ? button(runLabel[task.id] || "Run task", "execute", task.id, "sm primary") : ""}
    </div></div>`;
}

function workbenchControls() {
  const panel = content.querySelector("#work-controls");
  if (!panel) return;
  const section = workSections[workSection];
  const sameSection = panel.dataset.section === workSection;
  panel.dataset.section = workSection;
  const oldPicker = panel.querySelector("#work-file");
  const selected = sameSection ? oldPicker?.selectedOptions[0] : null;
  const oldSearch = sameSection ? panel.querySelector("#work-search") : null;
  const start = oldSearch === document.activeElement ? oldSearch.selectionStart : null;
  const end = start === null ? null : oldSearch.selectionEnd;
  const paths = sectionFiles(workSection);
  const matches = section.tasks.map(id => data.tasks.find(task => task.id === id)).filter(Boolean);
  const revisions = new Set(matches.map(task => task.current).filter(Boolean));
  const role = {
    art: a => a.kind === "image" || a.role === "art_source",
    rig: a => a.role === "rigby_source" || a.role === "rigby_pose" || a.kind === "report",
    animation: a => ["image","video"].includes(a.kind),
    audio: a => ["audio","document","report"].includes(a.kind),
    cinematics: a => a.kind === "video" || /cinematic/.test(a.role),
    quality: a => ["image","report"].includes(a.kind),
    release: a => ["build","web_build","report"].includes(a.kind)
  }[workSection];
  const evidence = role ? data.artifacts.filter(asset => revisions.has(asset.run) && role(asset)).slice(0, 6) : [];
  const rigLink = workInfo?.rigEditor && ["rig","animation"].includes(workSection)
    ? link(workSection === "rig" ? "Edit rest pose" : "Edit animation clips",
      `/rig-editor/?project=${encodeURIComponent(project)}&section=${workSection}`, "primary") : "";
  panel.innerHTML = `<div class="card-head"><h2>${e(section.title)}</h2></div>
    <div class="card-body work-controls-body">
      <p class="copy">${e(section.note)}</p>
      ${workSection === "brief" ? button("Read original GDD", "gdd") : ""}
      ${rigLink}
      ${["rig","animation"].includes(workSection) && workInfo && !workInfo.rigEditor
        ? '<p class="copy">The visual editor is available once a Rigby2D character is integrated.</p>' : ""}
      ${workSection === "tools" ? button("Available tools", "tools") : ""}
      ${paths.length ? `<div class="work-files">
        ${paths.length > 6 ? field("Find a file", '<input type="search" id="work-search" placeholder="Filter by name or path">') : ""}
        ${field("Working file", '<select id="work-file" aria-label="Editable file"></select>')}
        <small id="work-file-note" aria-live="polite"></small>
        <div class="actions">${button("Open file", "work-edit", "", "primary sm")}
          ${button("Run selected tool", "work-produce", "", "sm")}</div></div>` : ""}
      ${matches.length ? `<div class="work-tasks"><h3>Review &amp; checks</h3>${matches.map(sectionTask).join("")}</div>` : ""}
      ${evidence.length ? `<div class="work-evidence"><h3>Current evidence</h3>
        ${evidence.map(asset => `<div class="actions">${button(asset.name, "asset", asset.id, "sm")}
          ${asset.kind === "web_build" ? link("Play package", formatBuild(asset), "sm", true) : ""}
          ${["build","web_build"].includes(asset.kind) ? link("Download ZIP", asset.url + "?download=1", "sm") : ""}
        </div>`).join("")}</div>` : ""}
    </div>`;
  const search = panel.querySelector("#work-search");
  if (search && oldSearch) {
    search.value = oldSearch.value;
    if (start !== null) {
      search.focus({preventScroll:true});
      search.setSelectionRange(start,end);
    }
  }
  filterWorkbenchFiles(selected);
  for (const tab of content.querySelectorAll("#work-sections a")) {
    if (tab.hash === "#workbench/" + workSection) tab.setAttribute("aria-current", "location");
    else tab.removeAttribute("aria-current");
  }
  alignWorkTab();
}

function alignWorkTab() {
  const tab = content.querySelector("#work-sections a[aria-current]");
  if (!tab) return;
  const rail = tab.parentElement;
  const visible = rail.getBoundingClientRect();
  const active = tab.getBoundingClientRect();
  if (active.right > visible.right) rail.scrollLeft += active.right - visible.right + 6;
  if (active.left < visible.left) rail.scrollLeft += active.left - visible.left - 6;
}

function filterWorkbenchFiles(previous) {
  const picker = content.querySelector("#work-file");
  if (!picker) return;
  const selected = previous || picker.selectedOptions[0];
  const query = content.querySelector("#work-search")?.value.trim().toLowerCase() || "";
  const paths = sectionFiles(workSection).filter(file => file.path.toLowerCase().includes(query));
  picker.replaceChildren(...paths.map(file => {
    const option = new Option(file.path, file.path);
    Object.assign(option.dataset, {scope:file.scope, operation:file.operation || "", mode:file.mode});
    option.selected = file.path === selected?.value && file.scope === selected.dataset.scope;
    return option;
  }));
  picker.disabled = !paths.length;
  workbenchToolAction();
}

function workbenchToolAction() {
  const run = content.querySelector('[data-action="work-produce"]');
  if (!run) return;
  const file = content.querySelector("#work-file").selectedOptions[0]?.dataset;
  const operation = file?.operation;
  const edit = content.querySelector('[data-action="work-edit"]');
  edit.disabled = !file;
  edit.textContent = file?.mode === "text" ? "Edit file" : file ? "Replace file" : "Open file";
  content.querySelector("#work-file-note").textContent = !file ? "No matching files." : file.scope === "production"
    ? "Production source · the working preview stays open" : "Game file · saving reloads the preview";
  run.hidden = !operation;
  run.disabled = isRunning() || data.project.paused;
  const titles = {character_review:"Run design tool", browser_route:"Run this route", rigby_author:"Run Rigby2D",
    render_rig:"Render rig", blender_author:"Run Blender", blender_export:"Export Blender rig",
    spine_export:"Export Spine rig", opentoonz_render:"Render OpenToonz scene", synfig_render:"Render Synfig scene", speech_generate:"Generate speech"};
  run.textContent = titles[operation] || "Run selected tool";
}

async function openWorkingFile(path, scope) {
  const id = project;
  const url = workspaceURL(id) + "&file=" + encodeURIComponent(path) + "&scope=" + encodeURIComponent(scope);
  const file = await api(url);
  if (id !== project) return;
  const settings = simpleSettings(file);
  const body = settings ? settings.map(([key, value], index) => field(key,
    typeof value === "boolean"
      ? `<select name="setting-${index}" data-key="${e(key)}" data-type="boolean">
          <option value="true"${value ? " selected" : ""}>On</option>
          <option value="false"${value ? "" : " selected"}>Off</option></select>`
      : `<input name="setting-${index}" data-key="${e(key)}" data-type="${typeof value}"
          ${typeof value === "number" ? 'type="number" step="any" required' : 'type="text"'}
          value="${e(value)}">`)).join("")
    : file.mode === "text"
    ? field("Source", '<textarea name="text" class="source-editor" spellcheck="false"></textarea>')
    : field("Replacement file", `<input type="file" name="replacement" accept="${e("." + path.split(".").at(-1))}">`);
  openDialog(path, `<form data-form="work-edit" data-path="${e(path)}" data-scope="${e(scope)}" data-digest="${e(file.digest)}">
    ${body}<div class="actions"><button class="button primary" type="submit" value="save">${scope === "production" ? "Save source" : "Save &amp; reload"}</button>
    ${link("Download file", url + "&download=1")}
    ${file.can_undo ? '<button class="button" type="submit" value="undo">Undo last edit</button>' : ""}</div></form>`);
  if (file.mode === "text" && !settings) dialog.querySelector("textarea").value = file.text;
}

function simpleSettings(file) {
  if (!file.path.endsWith(".json")) return null;
  try {
    const object = JSON.parse(file.text);
    if (!object || Array.isArray(object) || typeof object !== "object") return null;
    const entries = Object.entries(object);
    return entries.length && entries.every(([, value]) => ["boolean", "string", "number"].includes(typeof value)
      && (typeof value !== "number" || Number.isFinite(value))) ? entries : null;
  } catch {
    return null;
  }
}

function render() {
  document.querySelector("#breadcrumb").textContent = labels[view];
  for (const a of document.querySelectorAll("#navigation a")) {
    if (a.hash === "#" + view) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  }
  const count = data?.tasks.filter(task => task.status === "needs_review").length || 0;
  const badge = document.querySelector("#review-count");
  badge.textContent = count;
  badge.hidden = count === 0;
  if (!data) {
    content.innerHTML = empty("Create a project with a game design document to start the pipeline.", button("New project", "new", "", "primary"));
    document.querySelector("#toolbar").replaceChildren();
  } else {
    document.querySelector("#toolbar").innerHTML = button(data.project.paused ? "Resume runner" : "Pause runner", "pause", "", "quiet") +
      (view !== "overview" && view !== "library" ? openBuildAction() : button("Tools", "tools"));
    if (view === "workbench" && content.querySelector("#workbench")?.dataset.project === project) {
      workbenchControls();
    } else {
      content.innerHTML = {overview, workbench, pipeline, library, review: reviews, tests}[view]();
      if (view === "workbench") {
        workbenchControls();
        loadWorkbench().catch(error => flash(error.message, true));
      }
    }
  }
  content.setAttribute("aria-busy", "false");
}
function openDialog(title, body) {
  clearInterval(logTimer);
  selectedRun = null;
  dialog.innerHTML = `<div class="dialog-head"><h2>${e(title)}</h2>${button("Close", "close", "", "quiet sm")}</div>
    <div class="dialog-body">${body}</div>`;
  if (!dialog.open) dialog.showModal();
}
function openAsset(id) {
  const asset = data.artifacts.find(item => item.id === id);
  if (!asset) return;
  const alternatives = data.artifacts.filter(item => item.id !== id && item.role === asset.role &&
    item.task === asset.task && item.digest !== asset.digest && item.run !== "submission");
  const other = alternatives[0];
  openDialog(asset.name, `<div class="asset">${assetMarkup(asset)}</div>
    <p class="copy">${e(titleFor(asset.task))} · ${e(date(asset.created))} · ${filesize(asset.size)}</p>
    <div class="actions">${link("Download", asset.url + "?download=1", "primary")}${asset.kind === "web_build" ? link("Play", formatBuild(asset), "", true) : ""}
    ${["document","report","log"].includes(asset.kind) ? link("Read file", asset.url, "", true) : ""}
    ${asset.run !== "submission" ? button("Open run", "run", asset.run) : ""}</div>
    ${other ? `<div class="asset"><h3>Previous distinct version</h3>${assetMarkup(other)}
    <p class="copy">${e(date(other.created))}</p>${link("Download previous version", other.url + "?download=1")}</div>` : ""}`);
}
function field(label, inner) { return `<label class="form-field">${e(label)}${inner}</label>`; }
function uploadForm(task, role, file) {
  const ready = data.inputs.some(input => input.task === task.id && input.role === role);
  return `<form data-form="upload" data-task="${e(task.id)}" data-role="${e(role)}">
  ${field(file.label + (ready ? " · received" : ""), `<input required type="file" name="file" accept="${e(file.extensions.join(","))}">`)}
  <div class="actions"><button class="button sm" type="submit">${ready ? "Replace input" : "Add input"}</button></div></form>`;
}
function openTask(id) {
  const task = data.tasks.find(item => item.id === id);
  if (!task) return;
  const canRun = !task.blocked_by.length && !task.missing.length && !isRunning() && !data.project.paused;
  const files = task.files ? Object.entries(task.files).map(([role, file]) => uploadForm(task, role, file)).join("") : "";
  openDialog(task.title, `${tag(task.status)}<p class="copy">${e(task.instructions)}</p>
    ${task.blocked_by.length ? `<p class="copy">Requires ${e(task.blocked_by.map(titleFor).join(", "))}.</p>` : ""}
    ${task.message ? `<p class="copy">${e(task.message)}</p>` : ""}${files}
    <div class="actions">${canRun ? button(task.current ? "Run a new attempt" : "Run task", "execute", task.id, "primary") : ""}
    ${task.current ? button(task.status === "needs_review" ? "Review this run" : "Open current run", "run", task.current) : ""}</div>`);
}
function openRun(id) {
  const run = data.runs.find(item => item.id === id);
  if (!run) return;
  const files = data.artifacts.filter(asset => asset.run === id);
  const task = data.tasks.find(item => item.id === run.task);
  const visual = files.find(asset => asset.kind === "video") || files.find(asset => asset.kind === "image");
  const pendingReview = task.status === "needs_review" && task.current === id;
  const reopenReview = task.status === "approved" && task.current === id;
  const review = pendingReview || reopenReview;
  const blocking = run.details.blocking_action;
  const form = review ? `<form class="review-form" data-form="review" data-id="${e(id)}" data-task="${e(run.task)}">
    <h3>${pendingReview ? "Review this version" : "Request another pass"}</h3>
    ${blocking && pendingReview ? `<p class="copy">Play the build and watch the input capture. The production agent records timed findings before approval.</p>` : ""}
    ${field("Your name", '<input name="reviewer" required maxlength="100" value="Developer">')}
    ${field("Feedback", '<textarea name="note" maxlength="12000" placeholder="What works or what should change?"></textarea>')}
    ${files.length ? field("Attach to an artifact", `<select name="artifact"><option value="">Entire run</option>
    ${files.map(asset => `<option value="${e(asset.id)}">${e(asset.name)}</option>`).join("")}</select>`) : ""}
    ${visual?.kind === "video" ? field("Timestamp in seconds (optional)", '<input type="number" min="0" max="36000" step="0.1" name="seconds">') : ""}
    <div class="actions">${pendingReview ? '<button class="button primary" type="submit" value="approve">Approve</button>' : ""}
    <button class="button" type="submit" value="changes">Request changes</button></div></form>` : "";
  openDialog(task.title, `${tag(run.status)}<p class="copy">${e(run.details.message || "Tool running…")}</p>
    ${blocking ? `<p class="copy"><strong>${e(blocking)}</strong> · ${e(run.details.blocking_intent)}<br>${e(run.details.blocking_camera)}</p>` : ""}
    ${run.details.blocking_revision ? `<p class="copy">Revise ${e(run.details.blocking_revision.area)} · ${e(run.details.blocking_revision.fix)}</p>` : ""}
    ${visual ? `<div class="asset">${assetMarkup(visual)}</div>` : ""}
    ${files.map(asset => `<div class="list-row"><span><strong>${e(asset.name)}</strong><small>${filesize(asset.size)}</small></span>
       ${button("Open", "asset", asset.id, "sm")}</div>`).join("")}
    ${form}${run.status === "running" ? '<pre id="live-log">Waiting for the tool log…</pre>' : ""}
    <div class="actions">${button("Open task", "task", task.id)}</div>`);
  selectedRun = run.id;
  if (run.status === "running") {
    const pull = async () => {
      try {
        const payload = await api(`/api/log?project=${encodeURIComponent(project)}&run=${encodeURIComponent(id)}`);
        const output = document.querySelector("#live-log");
        if (output && selectedRun === id && payload.log) output.textContent = payload.log;
      } catch {}
    };
    pull();
    logTimer = setInterval(pull, 1000);
  }
}
function createDialog() {
  openDialog("Start a game project", `<form data-form="new">
    ${field("Project name", '<input name="title" required maxlength="120" placeholder="Your game title">')}
    ${field("Game design document", '<textarea name="gdd" class="gdd" required placeholder="Paste the brief and what the player should feel and do."></textarea>')}
    ${field("Or load a Markdown file", '<input type="file" id="gdd-file" accept=".md,.txt">')}
    <div class="actions"><button class="button primary" type="submit">Create project</button></div></form>`);
}
async function refresh() {
  const requested = project;
  if (!requested) { data = null; render(); return; }
  const previousRun = data?.runs.find(run => run.id === selectedRun);
  const refreshFiles = content.querySelector("#workbench")?.dataset.project === requested;
  const updated = await api("/api/project?project=" + encodeURIComponent(requested));
  if (requested !== project) return;
  data = updated;
  render();
  if (refreshFiles) await loadWorkbench(false);
  const currentRun = data.runs.find(run => run.id === selectedRun);
  if (dialog.open && previousRun?.status === "running" && currentRun && currentRun.status !== "running") openRun(currentRun.id);
}
async function connect(id) {
  events?.close();
  clearInterval(logTimer);
  clearTimeout(reconnectTimer);
  if (dialog.open) dialog.close();
  data = null;
  workInfo = null;
  project = id;
  localStorage.setItem("game-studio-project", id || "");
  await refresh();
  if (!id || id !== project) return;
  const last = data.events[0]?.seq || 0;
  events = new EventSource(`/api/events?project=${encodeURIComponent(id)}&after=${last}`);
  events.onopen = () => {clearTimeout(reconnectTimer); connected(true);};
  events.onerror = () => {clearTimeout(reconnectTimer); reconnectTimer = setTimeout(() => connected(false), 1700);};
  events.onmessage = () => refresh().catch(error => flash(error.message, true));
}
function fillProjects() {
  projectSelect.innerHTML = projects.length ? projects.map(item => `<option value="${e(item.id)}">${e(item.title)}</option>`).join("") :
    '<option value="">No project yet</option>';
}
async function bootstrap() {
  const result = await api("/api/hello");
  token = result.token;
  previewOrigin = result.preview;
  projects = result.projects;
  const stored = localStorage.getItem("game-studio-project");
  const selected = new URLSearchParams(location.search).get("project");
  const initial = projects.find(item => item.id === selected)?.id || projects.find(item => item.id === stored)?.id || projects[0]?.id;
  fillProjects();
  if (initial) projectSelect.value = initial;
  connected(true);
  await connect(initial);
}
function navigate() {
  if (document.body.classList.contains("preview-expanded")) setPreviewExpanded(false);
  const [page, section] = location.hash.slice(1).split("/");
  view = Object.hasOwn(labels, page) ? page : "overview";
  workSection = Object.hasOwn(workSections, section) ? section : "scene";
  render();
}
function readBodyFile(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result.split(",")[1]);
    reader.onerror = () => reject(Error("The file could not be read."));
    reader.readAsDataURL(file);
  });
}

document.addEventListener("click", async event => {
  const target = event.target.closest("[data-action]");
  if (!target) return;
  const {action, id} = target.dataset;
  try {
    if (action === "new") createDialog();
    if (action === "close") dialog.close();
    if (action === "gdd") openDialog("Game design document", `<pre>${e(data.project.gdd)}</pre>`);
    if (action === "work-reload") await loadWorkbench();
    if (action === "work-size") sizePreview(id);
    if (action === "work-expand") setPreviewExpanded(target.getAttribute("aria-expanded") !== "true");
    if (action === "work-jump") {
      if (document.body.classList.contains("preview-expanded")) setPreviewExpanded(false);
      const controls = content.querySelector("#work-controls");
      controls.focus({preventScroll:true});
      controls.scrollIntoView({block:"start"});
    }
    if (action === "work-edit") {
      const option = content.querySelector("#work-file").selectedOptions[0];
      await openWorkingFile(option.value, option.dataset.scope);
    }
    if (action === "work-produce") {
      const option = content.querySelector("#work-file").selectedOptions[0];
      const id = project;
      target.disabled = true;
      flash("Production tool running. Check the run history for evidence.");
      const result = await api("/api/produce", {project:id, operation:option.dataset.operation, specification:option.value});
      if (project === id) {
        await refresh();
        openRun(result.run);
        flash(result.message, result.status === "failed");
      }
    }
    if (action === "task") openTask(id);
    if (action === "run") openRun(id);
    if (action === "asset") openAsset(id);
    if (action === "filter") { assetFilter = id; render(); }
    if (action === "tools") openDialog("Production tools", Object.entries(data.capabilities).map(([name, tool]) =>
      `<div class="list-row"><span><strong>${e(name)}</strong><small>${e(tool.version || tool.message || "Not found")}</small></span>
      ${tag(tool.available ? "ready" : tool.available === null ? "needs_input" : "blocked")}</div>`).join("") + `<form data-form="produce"><h3>Run a production tool</h3>
      ${field("Operation", '<select name="operation"><option value="speech_generate">Generate text-to-speech voiceover</option><option value="character_review">Review character design and poses</option><option value="build_rig">Build character rig</option><option value="render_rig">Render character motion</option><option value="browser_route">Test browser route</option><option value="synfig_render">Render Synfig cinematic</option><option value="opentoonz_render">Render OpenToonz cinematic</option><option value="rigby_author">Rigby2D rig, animate and export</option><option value="blender_author">Author editable Blender character</option><option value="blender_export">Blender GLB export</option><option value="spine_export">Spine export</option></select>')}
      ${field("Project source specification", '<input name="specification" required placeholder="production/courier-rig.json">')}
      <button class="button primary" type="submit">Run tool</button></form>`);
    if (action === "pause") {
      target.disabled = true;
      await api("/api/pause", {project, paused: !data.project.paused});
      await refresh();
    }
    if (action === "execute") {
      target.disabled = true;
      const task = data.tasks.find(item => item.id === id);
      const started = await api("/api/run", {project, task: id, retry: Boolean(task.current)});
      await refresh();
      openRun(started.run);
    }
  } catch (error) {
    flash(error.message, true);
    if (dialog.open) {
      const message = document.createElement("p");
      message.className = "notice error";
      message.textContent = error.message;
      dialog.querySelector(".dialog-body").prepend(message);
    }
    target.disabled = false;
  }
});
document.addEventListener("submit", async event => {
  const form = event.target;
  if (!form.dataset.form) return;
  event.preventDefault();
  const fields = Object.fromEntries(new FormData(form));
  const control = event.submitter;
  try {
    if (control) control.disabled = true;
    switch (form.dataset.form) {
    case "new": {
      const slug = fields.title.toLowerCase().normalize("NFKD").replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 54);
      const id = slug || "game-" + Date.now().toString(36);
      await api("/api/start", {project: id, title: fields.title, gdd: fields.gdd});
      projects.unshift({id, title: fields.title});
      fillProjects();
      projectSelect.value = id;
      location.hash = "overview";
      await connect(id);
      flash("Project created. Open the brief task for the next step.");
      break;
    }
    case "upload": {
      if (!fields.file.size || fields.file.size > 15 * 1024 * 1024) throw Error("Choose a non-empty file below 15 MB. Use the CLI for larger assets.");
      await api("/api/upload", {project, task: form.dataset.task, role: form.dataset.role,
        name: fields.file.name, content: await readBodyFile(fields.file)});
      await refresh();
      openTask(form.dataset.task);
      flash("Artifact submitted and versioned.");
      break;
    }
    case "produce": {
      flash("Production tool running. Check the run history for evidence.");
      const result = await api("/api/produce", {project, operation:fields.operation, specification:fields.specification});
      await refresh();
      openRun(result.run);
      flash(result.message, result.status === "failed");
      break;
    }
    case "work-edit": {
      const id = project;
      const edit = {project: id, file: form.dataset.path, scope: form.dataset.scope, digest: form.dataset.digest};
      const settings = Array.from(form.querySelectorAll("[data-key]"));
      if (control?.value === "undo") edit.undo = true;
      else if (settings.length) {
        edit.text = JSON.stringify(Object.fromEntries(settings.map(({dataset, value, valueAsNumber}) =>
          [dataset.key, dataset.type === "boolean" ? value === "true" : dataset.type === "number" ? valueAsNumber : value])), null, 2) + "\n";
      }
      else if (Object.hasOwn(fields, "text")) edit.text = fields.text;
      else {
        if (!fields.replacement?.size || fields.replacement.size > 15 * 1024 * 1024)
          throw Error("Choose a replacement below 15 MB.");
        edit.replacementName = fields.replacement.name;
        edit.content = await readBodyFile(fields.replacement);
      }
      await api("/api/workspace", edit);
      if (project !== id) break;
      dialog.close();
      await refresh();
      if (edit.scope === "game") await loadWorkbench();
      flash(edit.undo ? "Previous version restored. Rerun the affected checks." : "Edit saved. Rerun the affected checks.", false, true);
      break;
    }
    case "review": {
      await api("/api/review", {project, task: form.dataset.task, run: form.dataset.id,
        decision: control.value, reviewer: fields.reviewer, note: fields.note, artifact: fields.artifact || null,
        seconds: fields.seconds ? Number(fields.seconds) : null});
      dialog.close();
      await refresh();
      flash(control.value === "approve" ? "Version approved." : "Feedback recorded. Affected work is ready for revision.");
      break;
    }
    }
  } catch (error) {
    const message = document.createElement("p");
    message.className = "notice error";
    message.textContent = error.message;
    form.prepend(message);
  } finally {
    if (control) control.disabled = false;
  }
});
dialog.addEventListener("close", () => {clearInterval(logTimer); selectedRun = null;});
dialog.addEventListener("change", async event => {
  if (event.target.id === "gdd-file" && event.target.files[0]) {
    dialog.querySelector('[name="gdd"]').value = await event.target.files[0].text();
  }
});
content.addEventListener("change", event => {
  if (event.target.id === "work-file") workbenchToolAction();
});
content.addEventListener("input", event => {
  if (event.target.id === "work-search") filterWorkbenchFiles();
});
content.addEventListener("keydown", event => {
  if (event.target.id !== "work-search") return;
  if (event.key === "Escape" && event.target.value) {
    event.preventDefault();
    event.target.value = "";
    filterWorkbenchFiles();
  } else if (event.key === "Enter") {
    event.preventDefault();
    content.querySelector('[data-action="work-edit"]')?.click();
  }
});
document.addEventListener("keydown", event => {
  if (event.key === "Escape" && document.body.classList.contains("preview-expanded")) {
    event.preventDefault();
    setPreviewExpanded(false);
  }
});
document.querySelector("#new-project").addEventListener("click", createDialog);
projectSelect.addEventListener("change", () => connect(projectSelect.value).catch(error => flash(error.message, true)));
addEventListener("hashchange", navigate);
addEventListener("resize", alignWorkTab);
navigate();
bootstrap().catch(error => {connected(false); flash(error.message, true);});
