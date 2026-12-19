function triangleArea(vertices, triangles, index) {
  const a = triangles[index] * 2;
  const b = triangles[index + 1] * 2;
  const c = triangles[index + 2] * 2;
  return (vertices[b] - vertices[a]) * (vertices[c + 1] - vertices[a + 1])
       - (vertices[b + 1] - vertices[a + 1]) * (vertices[c] - vertices[a]);
}

function slotOrientation(pose, skeleton, slot) {
  const { a, b, c, d } = pose.world[skeleton.slots[slot].bone];
  return Math.sign(a * d - b * c);
}

export function reviewMeshDeformation(character, setupPose, transitions = []) {
  const { skeleton, pose } = character;
  const setupMeshes = new Map();
  const failures = [];
  const minimumAreaRatio = 0.0001;
  const sequences = skeleton.animations.map(clip => ({
    name: clip.name, duration: clip.duration,
    sample: seconds => character.sample(clip.name, seconds)
  }));
  for (const { from, to, at, mix } of transitions) {
    sequences.push({
      name: from, to, at, duration: mix,
      start() {
        character.play(from, false, 0);
        character.update(at);
        character.play(to, false, mix);
      },
      sample: (_, elapsed) => character.update(elapsed)
    });
  }
  for (const clip of sequences) {
    const clipFailures = new Map();
    const steps = Math.max(60, Math.ceil(clip.duration * 60));
    clip.start?.();
    for (let sample = 0; sample <= steps; sample++) {
      const seconds = clip.duration * sample / steps;
      clip.sample(seconds, sample ? clip.duration / steps : 0);
      for (const { slot, attachment, triangles, positions } of pose.quads(skeleton)) {
        if (!triangles?.length) continue;
        const key = JSON.stringify([slot, attachment.name]);
        if (!setupMeshes.has(key)) {
          // Evaluate the mesh in the bind pose even when it is swapped in mid-clip.
          const rest = setupPose.worldVertices(skeleton, slot, attachment);
          const orientation = slotOrientation(setupPose, skeleton, slot);
          const areas = [];
          for (let i = 0; i < triangles.length; i += 3) {
            areas.push(triangleArea(rest, triangles, i) * orientation);
          }
          setupMeshes.set(key, areas);
        }
        const areas = setupMeshes.get(key);
        const vertices = positions.flat();
        const orientation = slotOrientation(pose, skeleton, slot);
        for (let i = 0; i < triangles.length; i += 3) {
          const triangle = i / 3;
          const baseline = areas[triangle];
          const area = triangleArea(vertices, triangles, i) * orientation;
          const ratio = area / baseline;
          const issue = !Number.isFinite(baseline) || !Number.isFinite(area) ? "non-finite triangle"
            : baseline === 0 ? "degenerate setup triangle"
            : ratio < 0 ? "inverted triangle"
              : ratio < minimumAreaRatio ? "collapsed triangle" : null;
          if (!issue) continue;
          const issueKey = JSON.stringify([key, issue]);
          const failure = clipFailures.get(issueKey);
          const areaRatio = Number.isFinite(ratio) ? ratio : null;
          if (failure && (areaRatio === null || failure.areaRatio <= areaRatio)) continue;
          clipFailures.set(issueKey, {
            clip: clip.name, slot: skeleton.slots[slot].name, attachment: attachment.name,
            ...(clip.to ? { to: clip.to, at: clip.at, mix: clip.duration } : {}),
            issue, triangle, seconds, areaRatio
          });
        }
      }
    }
    failures.push(...clipFailures.values());
  }
  return { passed: failures.length === 0, failures };
}

export function reviewContacts(character, contacts) {
  return contacts.map(({ clip, anchor, target, start, end, tolerance }) => {
    const steps = Math.max(1, Math.ceil((end - start) * 60));
    let error = -1;
    let seconds = start;
    let observed = null;
    for (let sample = 0; sample <= steps; sample++) {
      const time = start + (end - start) * sample / steps;
      character.sample(clip, time);
      const point = character.anchor(anchor);
      const distance = point && Math.hypot(point[0] - target[0], point[1] - target[1]);
      if (!Number.isFinite(distance)) {
        return { clip, anchor, target, tolerance, seconds: time, observed: null, error: null, passed: false };
      }
      if (distance > error) {
        error = distance;
        seconds = time;
        observed = point;
      }
    }
    return { clip, anchor, target, tolerance, seconds, observed, error, passed: error <= tolerance };
  });
}

// Measure actual exported anchor motion at 60 Hz. Thresholds come from the action brief.
export function reviewMotion(character, cases = []) {
  return cases.map(test => {
    const {clip, anchor, other, metric, start, end, limit} = test;
    const steps = Math.max(1, Math.ceil((end - start) * 60));
    const dt = (end - start) / steps;
    const minimum = metric === "minimum_travel" || metric === "minimum_separation";
    let actual = metric === "minimum_separation" ? Infinity : 0;
    let first, previous, seconds = start;
    for (let index = 0; index <= steps; index++) {
      const time = start + index * dt;
      character.sample(clip, time);
      const point = character.anchor(anchor);
      const target = other ? character.anchor(other) : null;
      if (!point?.every(Number.isFinite) || (other && !target?.every(Number.isFinite))) {
        return {...test, passed:false, actual:null, seconds:time};
      }
      first ??= point;
      let value;
      if (metric === "maximum_speed") {
        value = previous ? Math.hypot(point[0]-previous[0], point[1]-previous[1])/dt : 0;
      } else if (metric.endsWith("separation")) {
        value = Math.hypot(point[0]-target[0], point[1]-target[1]);
      } else {
        value = Math.hypot(point[0]-first[0], point[1]-first[1]);
      }
      if (metric === "loop_gap" ? index === steps : metric === "minimum_separation" ? value < actual : value > actual) {
        actual = value;
        seconds = time;
      }
      previous = point;
    }
    return {...test, actual, seconds, passed:minimum ? actual >= limit : actual <= limit};
  });
}

function normalizedPixels(source) {
  const canvas = document.createElement("canvas");
  canvas.width = source.width;
  canvas.height = source.height;
  const context = canvas.getContext("2d", {willReadFrequently:true});
  context.drawImage(source, 0, 0);
  const bytes = context.getImageData(0, 0, canvas.width, canvas.height).data;
  let left = canvas.width, right = -1, top = canvas.height, bottom = -1;
  for (let y = 0; y < canvas.height; y++) {
    for (let x = 0; x < canvas.width; x++) {
      if (bytes[(y * canvas.width + x) * 4 + 3] < 128) continue;
      left = Math.min(left, x); right = Math.max(right, x);
      top = Math.min(top, y); bottom = Math.max(bottom, y);
    }
  }
  if (right < left) throw Error("Pose image has no opaque character pixels.");
  const width = right-left+1, height = bottom-top+1;
  const size = 256, scale = (size-16)/Math.max(width,height);
  const output = document.createElement("canvas");
  output.width = output.height = size;
  const painter = output.getContext("2d", {willReadFrequently:true});
  painter.drawImage(canvas,left,top,width,height,(size-width*scale)/2,(size-height*scale)/2,width*scale,height*scale);
  return {canvas:output, bytes:painter.getImageData(0,0,size,size).data};
}

export async function reviewPoseTargets(character, targets = []) {
  const results = [];
  for (const target of targets) {
    const image = new Image();
    image.src = target.image;
    await image.decode();
    character.sample(target.clip,target.time);
    const points = character.pose.quads(character.skeleton).flatMap(quad=>quad.positions);
    const xs=points.map(p=>p[0]),ys=points.map(p=>p[1]);
    const left=Math.min(...xs),right=Math.max(...xs),bottom=Math.min(...ys),top=Math.max(...ys);
    const camera={x:(left+right)/2,y:(bottom+top)/2,
      zoom:Math.min((character.canvas.width-20)/Math.max(1,right-left),(character.canvas.height-20)/Math.max(1,top-bottom))};
    character.draw(camera,[0,0,0,0]);
    const actual=normalizedPixels(character.canvas), expected=normalizedPixels(image);
    let union=0, shared=0, error=0;
    for (let i=0;i<actual.bytes.length;i+=4) {
      const a=actual.bytes[i+3]>=128,b=expected.bytes[i+3]>=128;
      if (!a&&!b) continue;
      union++;
      if (a&&b) shared++;
      for (let channel=0;channel<3;channel++) {
        error+=Math.abs((a?actual.bytes[i+channel]:48)-(b?expected.bytes[i+channel]:48));
      }
    }
    const overlap=shared/union, paintError=error/(union*3*255);
    results.push({...target,seconds:target.time,overlap,paintError,passed:overlap>=.80&&paintError<=.16,
      actualImage:actual.canvas.toDataURL(), referenceImage:expected.canvas.toDataURL()});
  }
  return results;
}
