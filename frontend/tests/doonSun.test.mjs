import assert from 'node:assert/strict';
import {test} from 'node:test';
import {solarPosition,indiaMinutes} from '../src/modules/landing/components/doonSun.js';

test('Dehradun clock crosses midnight at 18:30 UTC',()=>{
  const midnight=Date.parse('2026-12-31T18:30:00Z');
  assert.equal(indiaMinutes(midnight),0);
  assert.equal(indiaMinutes(midnight-60000),1439);
});
test('Live solar vector follows east to west in a Y-up scene',()=>{
  const morning=Date.parse('2026-12-17T02:30:00Z');
  const a=solarPosition(morning),b=solarPosition(morning+8*3600000);
  assert.ok(a.x>0 && a.y>0 && b.x<0 && b.y>0);
  assert.ok(Math.abs(Math.hypot(a.x,a.y,a.z)-1)<1e-9);
  assert.ok(solarPosition(morning+14*3600000).y<0);
});
test('Preview tracks the seasonal horizon and restores the live instant',()=>{
  const winter=Date.parse('2026-12-21T00:00:00Z');
  const summer=Date.parse('2028-06-21T00:00:00Z');
  assert.ok(solarPosition(summer).sunset>solarPosition(winter).sunset+100);
  for(const date of [winter,summer]){
    const dusk=solarPosition(date,'Sunset');
    assert.ok(dusk.x<0 && dusk.y>0 && dusk.y<.05);
    assert.ok(solarPosition(date,'Day').y>.5);
    assert.ok(solarPosition(date,'Night').y<0);
    assert.equal(solarPosition(date).minute,330);
  }
});
