'use strict';

// Each worker accepts survey measurements via stdin only. It releases the
// individual drawings after counting one paired observation and reports totals.
const {readFileSync} = require('node:fs');
const assert = require('node:assert/strict');
const {audit} = require('./fit_intersections.js');
const model = require('../desk/fit-model.js');
const {minimax} = require('../work/waist-shape-v1/summary.json');
const {ratio,variants} = require('../work/fit-sweep-v1/protocol.json');
const fields = Object.keys(require('../work/fit-forms-v1/protocol.json').mm);
assert.equal(ratio,minimax.ratio);
assert.deepEqual(variants,['independent','linked']);

function invalid(row) {
  if (!fields.every(k => Number.isFinite(row[k]) && row[k] > 0)) return 'dimensions';
  const C = row.chestHeight, S = row.shoulderHeight;
  return 55 < .64*C && .64*C < C && C < (C+S)/2 && (C+S)/2 < S-24 ? null : 'order';
}

function counts() {
  return {contact:0, clear:0, pairs:0, byGroup:{}, byPart:{},
          byKind:{crossing:0,touching:0,coplanar:0}};
}

function record(out,result) {
  const rows = result.contacts;
  assert.equal(result.contactPairs,rows.reduce((n,r) => n+r.count,0));
  out[result.contactPairs ? 'contact' : 'clear']++;
  out.pairs += result.contactPairs;
  for (const [key,table] of [['group',out.byGroup],['part',out.byPart]]) {
    for (const name of new Set(rows.map(r => r[key]))) table[name] = (table[name] || 0)+1;
  }
  for (const kind of Object.keys(out.byKind)) {
    if (rows.some(r => r[kind] > 0)) out.byKind[kind]++;
  }
}

function draw(row,mode) {
  return audit(model.build(row,model.select(row,mode,ratio)));
}

function sweep(rows,run=draw) {
  const result = {
    n:rows.length, invalid:{dimensions:0,order:0}, errorCases:0,
    errors:{independent:0,linked:0}, valid:0,
    paired:{both:0,independentOnly:0,linkedOnly:0,neither:0},
    independent:counts(), linked:counts()
  };
  for (const row of rows) {
    const reason = invalid(row);
    if (reason) {result.invalid[reason]++; continue;}
    const evaluated = {};
    for (const mode of variants) {
      try {evaluated[mode] = run(row,mode);}
      catch {result.errors[mode]++;}
    }
    if (variants.some(mode => !evaluated[mode])) {result.errorCases++; continue;}
    result.valid++;
    for (const mode of variants) record(result[mode],evaluated[mode]);
    const a = evaluated.independent.contactPairs, b = evaluated.linked.contactPairs;
    result.paired[a ? (b ? 'both':'independentOnly') : (b ? 'linkedOnly':'neither')]++;
  }
  return result;
}

module.exports = {invalid,sweep};
if (require.main === module) process.stdout.write(JSON.stringify(sweep(JSON.parse(readFileSync(0,'utf8'))))+'\n');
