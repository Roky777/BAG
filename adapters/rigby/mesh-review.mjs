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
