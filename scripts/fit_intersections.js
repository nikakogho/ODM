'use strict';
const assert = require('node:assert/strict');
const {createHash} = require('node:crypto');
const {readFileSync} = require('node:fs');
const model = require('../desk/fit-model.js');
const {forms} = require('../project/fit-forms.json');
const ratio = require('../work/waist-shape-v1/summary.json').minimax.ratio;

const {triangleContact,audit,EPS}=require('../desk/fit-intersections.js');

function report() {
  assert(Number.isFinite(ratio) && ratio > 0, 'Invalid linked ratio');
  assert(forms.length === 5 && new Set(forms.map(f => f.id)).size === forms.length,
    'Expected five distinct default forms');
  const cases = [];
  for (const form of forms) {
    for (const mode of ['independent','linked']) {
      const setting = model.select(form,mode,ratio);
      const result = audit(model.build(form,setting));
      cases.push({id:form.id, mode, setting, ...result});
    }
  }
  const sources = {};
  for (const path of ['desk/fit-model.js','project/fit-forms.json','work/waist-shape-v1/summary.json',
                      'desk/fit-intersections.js','scripts/fit_intersections.js']) {
    sources[path] = createHash('sha256').update(readFileSync(require.resolve('../'+path))).digest('hex');
  }
  return {
    scope:'Default drawings only. Torso surfaces against each other group. Zero-based triangle indices.',
    limits:'Counts include touches and coplanar overlap within projection tolerance. No enclosed-volume, part-to-part, motion, export or physical fit check.',
    toleranceMm:EPS, ratio, sources,
    casesWithContact:cases.filter(row => row.contactPairs > 0).length,
    contactPairs:cases.reduce((n,row) => n+row.contactPairs,0), cases
  };
}

module.exports = {triangleContact, audit, report};
if (require.main === module) process.stdout.write(JSON.stringify(report(),null,2)+'\n');
