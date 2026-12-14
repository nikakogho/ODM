'use strict';

// Compare three fixed standing references on the same normalized bodies.
const fs = require('node:fs');
const path = require('node:path');
const {createHash} = require('node:crypto');
const {standing,shape} = require('../desk/rig-model');
const {simulate,seeds,lengths} = require('../desk/rig-panels');
const {audit} = require('./rig_audit');
const {profiles} = require('../project/rig-profiles.json');
const {poses} = require('../project/rig-poses.json');

const rules = ['shared', 'thigh', 'individual'];
const flags = ['body', 'self', 'other', 'degenerate'];
const settings = {layout:'whole', ratio:1.2, resolution:28, iterations:48, repeat:96, epsilon:1e-8};
const root = path.resolve(__dirname, '..');
// Freeze data only. Tests recompute the whole result with the current model.
const assets = ['project/rig-profiles.json', 'project/rig-poses.json'];
function digests() {
  return Object.fromEntries(assets.map(file => [file,
    createHash('sha256').update(fs.readFileSync(path.join(root,file))).digest('hex')]));
}

function references(profile, shared) {
  // shape() scales all measured lengths by 640 / stature.
  const thigh = profile.thigh * (shared.stature / profile.stature);
  return {shared, thigh:{...shared, thigh}, individual:profile};
}

function edgeErrors(scene, reference, ratio) {
  let units = 0, percent = 0;
  const rest = seeds(shape(reference,standing(),ratio));
  for (const panel of scene.panels) {
    const p = panel.positions;
    const grid = rest.find(x => x.name === panel.name).points;
    for (const {i,j,distance} of lengths(grid)) {
      const current = Math.hypot(p[i]-p[j],p[i+1]-p[j+1],p[i+2]-p[j+2]);
      const delta = Math.abs(current - distance);
      units = Math.max(units,delta);
      percent = Math.max(percent,100*delta/distance);
    }
  }
  return {units,percent};
}

function measure(profile, pose, reference, iterations) {
  const {ratio,resolution,layout} = settings;
  const scene = simulate(profile, pose, layout, {ratio,resolution,reference,iterations});
  const peak = (key, family) => Math.max(...scene.scores
    .filter(x => !family || x.family === family).map(x => x[key]));
  const error = family => Math.max(peak('elongation',family),peak('shortening',family));
  const check = edgeErrors(scene, reference, ratio);
  if (Math.abs(check.percent-error()) > settings.epsilon) throw Error('Edge scores disagree');
  const result = {error:error(), units:check.units, upper:error('upper'), lower:error('lower'),
                  elongation:peak('elongation'), shortening:peak('shortening')};
  if (scene.scores.length !== 6 || !Object.values(result).every(Number.isFinite))
    throw Error('Missing or invalid panel scores');
  const crossings = audit(scene.panels, scene.body);
  for (const k of flags) result[k] = crossings[k].length > 0;
  return result;
}

function distribution(values) {
  const sorted = [...values].sort((x,y) => x-y), n = sorted.length;
  if (!n || !values.every(Number.isFinite)) throw Error('Missing or invalid scores');
  return {median:(sorted[(n-1)>>1] + sorted[n>>1])/2,
          p95:sorted[Math.ceil(n*0.95)-1], worst:sorted[n-1]};
}

function paired(rows, left, right) {
  function tally(metric) {
    const delta = rows.map(r => r[right][metric] - r[left][metric]);
    const lower = delta.filter(x => x < -settings.epsilon).length;
    const higher = delta.filter(x => x > settings.epsilon).length;
    return {lower, higher, same:rows.length-lower-higher};
  }
  const count = predicate => rows.filter(r => predicate(r[left],r[right])).length;
  const changes = {};
  for (const k of flags) changes[k] = {
    removed:count((a,b) => a[k] && !b[k]), added:count((a,b) => !a[k] && b[k])};
  return {...tally('error'), units:tally('units'), changes};
}

function summarize(rows) {
  const totals = {};
  for (const key of rules) {
    const entry = totals[key] = {};
    for (const metric of ['error','units','upper','lower','elongation','shortening'])
      entry[metric] = distribution(rows.map(r => r[key][metric]));
    for (const flag of flags) entry[flag] = rows.filter(r => r[key][flag]).length;
    const worst = rows.find(r => r[key].error === entry.error.worst);
    entry.worstCase = entry.error.worst <= settings.epsilon ? null :
      {profile:worst.profile, pose:worst.pose};
  }
  return {n:rows.length, ...totals, sharedToThigh:paired(rows,'shared','thigh'),
          sharedToIndividual:paired(rows,'shared','individual'),
          thighToIndividual:paired(rows,'thigh','individual')};
}

function difference(primary, repeat) {
  const out = {};
  for (const key of rules) {
    const pairs = primary.map((row,i) => {
      const again = repeat[i];
      if (row.profile !== again.profile || row.pose !== again.pose)
        throw Error('Changed case order');
      return [row[key],again[key]];
    });
    out[key] = {absoluteErrorChange:distribution(pairs.map(([a,b]) => Math.abs(a.error-b.error)))};
    for (const k of flags) out[key][k] = pairs.filter(([a,b]) => a[k] !== b[k]).length;
  }
  return out;
}

function run(iterations) {
  const shared = profiles.find(p => p.id === 'middle');
  const neutral = [], moving = [];
  for (const profile of profiles) {
    const refs = references(profile, shared);
    for (const pose of [standing(), ...poses]) {
      const row = {profile:profile.id, pose:pose.id};
      for (const rule of rules) row[rule] = measure(profile,pose,refs[rule],iterations);
      if (Math.abs(row.shared.upper-row.thigh.upper) > settings.epsilon)
        throw Error('Thigh-only rule changed upper reference');
      if (pose.id === 'stand' && row.individual.error > settings.epsilon)
        throw Error('Standing self-reference failed');
      if (profile === shared && rules.some(k => Math.abs(row[k].error-row.shared.error) > settings.epsilon))
        throw Error('Identical references disagree');
      (pose.id === 'stand' ? neutral : moving).push(row);
    }
  }
  if (!neutral.some(row => row.shared.error > settings.epsilon))
    throw Error('Shared reference had no effect');
  return {neutral,moving};
}

function report() {
  const hashes = digests();
  if (profiles.length !== 13 || poses.length !== 16 ||
      new Set(profiles.map(p=>p.id)).size !== 13 ||
      new Set(['stand', ...poses.map(p=>p.id)]).size !== 17) throw Error('Unexpected case grid');
  const primary = run(settings.iterations), repeat = run(settings.repeat);
  if (JSON.stringify(hashes) !== JSON.stringify(digests())) throw Error('Inputs changed during study');
  const result = {scope:'Continuous panel reference lengths in normalized drawings only.',
                  settings, shared:'middle', hashes};
  for (const phase of ['neutral','moving']) {
    result[phase] = summarize(primary[phase]);
    result[phase].repeat = summarize(repeat[phase]);
    result[phase].sensitivity = difference(primary[phase],repeat[phase]);
  }
  return result;
}

function serialize(result) {
  return JSON.stringify(result, (k,v) => typeof v === 'number' ? Number(v.toFixed(8)) : v, 2) + '\n';
}
if (require.main === module)
  fs.writeFileSync(path.join(root,'project/rig-adjust.json'), serialize(report()));
module.exports = {references, measure, distribution, paired, difference, digests, settings, report, serialize};
