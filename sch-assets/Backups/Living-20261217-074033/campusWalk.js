// X and Z use glTF coordinates. Room entrances face the central aisle.
export const rooms = { English: 61, Maths: 71, Science: 81, Computing: 91 };
const receptions = { Admissions: 49, Counselling: 81 };
export const walkStops = ['Student entry', 'Corridor', ...Object.keys(rooms), ...Object.keys(receptions)];

function accessible(x, z) {
  if (z > 45) {
    if (z > 55.45 && z < 64.45 && x > 35 && x < 95) {
      const nearTree = [63, 68].some(tree => Math.hypot(x - tree, z - 58) < 0.65);
      const nearPot = [37, 42, 56, 74, 89, 92].some(pot => Math.abs(x - pot) < 1.06)
        && (Math.abs(z - 57.3) < 0.82 || Math.abs(z - 63.9) < 0.82);
      const nearSeat = Math.abs(x - 54) < 1.25 && Math.abs(z - 59.8) < 0.59
        || Math.abs(x - 86) < 1.25 && Math.abs(z - 61.8) < 0.59;
      return !nearTree && !nearPot && !nearSeat;
    }
    return Object.values(receptions).some(center => {
      const offset = Math.abs(center - x);
      if (z >= 54.6 && z <= 55.45) return offset < 0.83;
      return z > 49.2 && z < 54.6 && offset < 3.04;
    });
  }
  if (z >= -3.6 && z < 6.5 && x > 73 && x < 76.7) return true;
  if (z >= -4.45 && z < -3.55 && x > 74.36 && x < 76.6) return true;
  if (z > -7.6 && z <= -4.4 && x > 56.4 && x < 95.6) return true;
  return Object.values(rooms).some(center => {
    const offset = Math.abs(center - x);
    if (offset < 0.62 && z <= -7.55 && z > -17.08) return true;
    if (offset > 4.43) return false;
    return (z < -15.42 && z > -16.42) || (z < -8.38 && z > -9.05 && x > center - 0.62);
  });
}

export function walkingControls(canvas, camera, draw) {
  const events = new AbortController();
  const options = { signal: events.signal };
  const held = new Set();
  let active = false, drag, frame, last;
  function stop() {
    held.clear();
    cancelAnimationFrame(frame);
    frame = null;
    drag = null;
  }
  function tick(time) {
    frame = null;
    if (!held.size) return;
    const step = Math.max(0, Math.min(0.1, (time - last) / 1000)) * 3.1;
    last = time;
    const forward = Number(held.has('w')) - Number(held.has('s'));
    const right = Number(held.has('d')) - Number(held.has('a'));
    const { x, z } = camera.position;
    const angle = camera.rotation.y;
    // Normalise diagonals and slide along obstacles in steps of at most 6 cm.
    const count = Math.max(1, Math.ceil(step / .06));
    const stride = step / (count * Math.max(1, Math.hypot(right, forward)));
    const dx = (right * Math.cos(angle) - forward * Math.sin(angle)) * stride;
    const dz = (-forward * Math.cos(angle) - right * Math.sin(angle)) * stride;
    const pos = camera.position;
    for (let i = 0; i < count; i++) {
      if (accessible(pos.x + dx, pos.z)) pos.x += dx;
      if (accessible(pos.x, pos.z + dz)) pos.z += dz;
    }
    if (pos.x !== x || pos.z !== z) draw();
    frame = requestAnimationFrame(tick);
  }
  function move(key, pressed) {
    if (!active) return;
    if (pressed) held.add(key);
    else held.delete(key);
    if (!frame && held.size) {
      last = performance.now() - 16;
      frame = requestAnimationFrame(tick);
    }
  }
  function keyboard(e) {
    if (!active || e.ctrlKey || e.metaKey || e.altKey) return;
    const key = e.key.toLowerCase();
    if (['w','a','s','d'].includes(key)) move(key, e.type === 'keydown');
    if (e.type === 'keydown' && key.startsWith('arrow')) {
      e.preventDefault();
      camera.rotation.y += ({arrowleft: 0.1, arrowright: -0.1})[key] || 0;
      tilt(({arrowup: 0.08, arrowdown: -0.08})[key] || 0);
      draw();
    }
  }
  function tilt(change) {
    camera.rotation.x = Math.min(1.25, Math.max(-1.25, camera.rotation.x + change));
  }
  window.addEventListener('keydown', keyboard, options);
  window.addEventListener('keyup', keyboard, options);
  window.addEventListener('blur', stop, options);
  canvas.addEventListener('pointerdown', e => {
    if (!active) return;
    canvas.setPointerCapture(e.pointerId);
    drag = e;
  }, options);
  canvas.addEventListener('pointermove', e => {
    if (!drag || e.pointerId !== drag.pointerId) return;
    camera.rotation.y -= (e.clientX - drag.clientX) * 0.005;
    tilt((drag.clientY - e.clientY) * 0.005);
    drag = e;
    draw();
  }, options);
  canvas.addEventListener('lostpointercapture', () => { drag = null; }, options);
  return {
    move,
    show(name) {
      stop();
      active = walkStops.includes(name);
      if (!active) return;
      const entry = name === 'Student entry';
      camera.position.set(receptions[name] ?? rooms[name] ?? 75.5, 1.74, receptions[name] ? 53.75 : entry ? 6 : rooms[name] ? -8.85 : -6);
      camera.rotation.set(entry ? 0.26 : 0, name === 'Corridor' ? -Math.PI / 2 : 0, 0, 'YXZ');
    },
    dispose() { stop(); events.abort(); }
  };
}
