'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {check,summarize}=require('./chest_survey');
const {profiles}=require('../project/rig-profiles');
const survey=require('../project/chest-survey');
const reference=require('../project/rig-coverage');

test('standing chest comparison reproduces the smaller arm study',()=>{
  const rows=summarize(profiles.map(check));
  assert.equal(rows.n,13);
  assert.deepEqual([rows.any.narrow,rows.any.original,rows.any.wide],[0,0,12]);
});

test('standing survey counts reconcile with the original paired audit',()=>{
  assert.equal(survey.n,reference.overall.n);
  const a=survey.any;
  assert.equal(a.original,reference.overall.standing.parts.Chest);
  assert.equal(a.narrow,a.original-a.narrowRemoved+a.narrowAdded);
  assert.equal(a.wide,a.original-a.wideRemoved+a.wideAdded);
  assert.equal(a.persist+a.sensitive,a.original);
  assert.deepEqual(Object.keys(survey.bySurface),['L arm','R arm']);
  assert.deepEqual(survey.bySurface['L arm'],a);
  assert.deepEqual(survey.bySurface['R arm'],a);
});
