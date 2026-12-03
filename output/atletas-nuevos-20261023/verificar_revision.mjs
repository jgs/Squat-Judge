import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { JSDOM } from 'jsdom';

const html = readFileSync(new URL('./revision-independiente.html', import.meta.url), 'utf8');
const dom = new JSDOM(html, {
  runScripts: 'dangerously', url: 'http://localhost/offline/output/atletas-nuevos-20261023/revision-independiente.html',
});
const w = dom.window, d = w.document, $ = id => d.getElementById(id);
const payload = JSON.parse($('catalog').textContent);
const checks = [];
function check(name, action) { action(); checks.push(name); }
check('25 sources, five barbell clips, no suggested observations', () => {
  assert.equal(payload.rows.length, 25);
  assert.equal(payload.rows.filter(r => r.movement === 'barbell_squat').length, 5);
  assert.ok(!/score_valid|shallow_reference|standard_reference|predictions/.test($('catalog').textContent));
  assert.equal($('verdict').value, '');
});
check('Canonical interval selected when opening a case', () => {
  assert.equal(Number($('start').value), payload.rows[0].review_start);
  assert.equal(Number($('end').value), payload.rows[0].review_end);
  assert.equal($('file-title').textContent, payload.rows[0].case_id);
});
check('Barbell filter returns five cases', () => {
  $('source').value = 'barbell'; $('source').dispatchEvent(new w.Event('change'));
  assert.equal($('list').children.length, 5);
  $('list').firstElementChild.click();
});
const row = payload.rows.find(r => r.case_id === $('file-title').textContent);
Object.defineProperty($('video'), 'duration', { configurable: true, value: row.duration });
check('Cannot save an incomplete or unconfirmed review', () => {
  $('save').click();
  assert.equal(JSON.parse(w.localStorage.getItem('squat_blind_review_20261026_v1') || '[]').length, 0);
  assert.ok($('status').classList.contains('danger'));
});
check('Review saves provenance and never approves training or independence', () => {
  $('reviewer').value = 'TEST ONLY — ephemeral DOM';
  $('verdict').value = 'not_evaluable';
  $('notes').value = 'Synthetic UI test, not an actual human observation.';
  $('confirmed').checked = true;
  $('save').click();
  const observations = JSON.parse(w.localStorage.getItem('squat_blind_review_20261026_v1'));
  assert.equal(observations.length, 1);
  assert.equal(observations[0].source_sha256, row.sha256);
  assert.equal(observations[0].training_approved, false);
  assert.equal(observations[0].independent_review_validated, false);
  assert.equal(w.localStorage.getItem('squat_video_manual_review_v1'), null);
  assert.equal($('export').disabled, false);
});
check('Changing interval invalidates confirmation', () => {
  $('end').dispatchEvent(new w.Event('change'));
  assert.equal($('confirmed').checked, false);
});
check('Switching cases clears the verdict and evidence', () => {
  $('list').lastElementChild.click();
  assert.equal($('verdict').value, '');
  assert.equal($('notes').value, '');
  assert.equal($('confirmed').checked, false);
});
console.log(JSON.stringify({ scope: 'DOM only; no media playback or real reviews simulated as evidence', passed: checks.length, checks }, null, 2));
w.close();
