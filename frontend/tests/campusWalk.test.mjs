import assert from 'node:assert/strict';
import { test } from 'node:test';
import { PerspectiveCamera } from 'three';
import { walkingControls, rooms } from '../src/modules/landing/components/campusWalk.js';

function walker(t) {
  let callback;
  globalThis.window = new EventTarget();
  globalThis.requestAnimationFrame = fn => { callback = fn; return 1; };
  globalThis.cancelAnimationFrame = () => { callback = null; };
  const camera = new PerspectiveCamera();
  const control = walkingControls(new EventTarget(), camera, () => {});
  t.after(() => {
    control.dispose();
    delete globalThis.window;
    delete globalThis.requestAnimationFrame;
    delete globalThis.cancelAnimationFrame;
  });
  function go(keys, metres) {
    for (const key of keys) control.move(key, true);
    let now = performance.now();
    for (let i = 0; i < Math.round(metres * 60 / 3.1); i++) {
      callback(now);
      now += 1000 / 60;
    }
    for (const key of keys) control.move(key, false);
    callback(now);
  }
  return { go, show: control.show, pos: camera.position };
}

for (const [name, x] of Object.entries(rooms)) {
  test(name + ' can be entered from the corridor and exited again', t => {
    const { go, show, pos } = walker(t);
    show('Student entry');
    go('w', 12);
    go(x < 75.5 ? 'a' : 'd', Math.abs(x - 75.5));
    go('w', 16);
    assert.ok(Math.abs(pos.x - x) < .2 && Math.abs(pos.z + 17) < .2);
    go('s', 11);
    go(x < 75.5 ? 'd' : 'a', Math.abs(x - 75.5));
    go('s', 13);
    assert.ok(pos.z > 6);
  });
}

test('walk between both reception desks around the bench', t => {
  const { go, show, pos } = walker(t);
  show('Admissions');
  go('s', 7.2);
  go('d', 32);
  go('w', 10.6);
  assert.ok(Math.abs(pos.x - 81) < .1 && Math.abs(pos.z - 50.35) < .15);
  go('s', 10.6);
  go('a', 32);
  go('w', 10.6);
  assert.ok(Math.abs(pos.x - 49) < .1 && Math.abs(pos.z - 50.35) < .15);
});

test('walking diagonally preserves speed and desks block movement', t => {
  const { go, show, pos } = walker(t);
  show('Admissions');
  const from = pos.clone();
  go('wd', 2);
  assert.ok(Math.abs(pos.distanceTo(from) - 2) < .08);
  go('w', 12);
  assert.ok(pos.z >= 49.2);
});
