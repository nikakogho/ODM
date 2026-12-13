'use strict';
// Only synthetic cases. No survey fetch and no individual records.
const test = require('node:test');
const assert = require('node:assert/strict');
const {invalid,sweep} = require('./fit_sweep.js');

const form = {waistWidth:300,waistDepth:200,chestWidth:300,chestDepth:250,
  hipWidth:350,shoulderWidth:400,waistCircumference:900,backLength:450,
  chestHeight:200,shoulderHeight:360};
const clear = {contactPairs:0,contacts:[]};
const hit = {contactPairs:4,contacts:[
  {group:'Band',part:'Stripe',torso:'Side',count:2,crossing:2},
  {group:'Band',part:'Stripe',torso:'Base',count:1,touching:1},
  {group:'Band',part:'Rim',torso:'Side',count:1,coplanar:1}]};

test('strict landmark order and all positive measurements', () => {
  assert.equal(invalid(form),null);
  for (const key of Object.keys(form)) {
    assert.equal(invalid({...form,[key]:0}),'dimensions');
    assert.equal(invalid({...form,[key]:Infinity}),'dimensions');
  }
  assert.equal(invalid({...form,chestHeight:55/.64}),'order');
  assert.equal(invalid({...form,shoulderHeight:248}),'order');
  assert.equal(invalid({...form,shoulderHeight:249}),null);
});

test('one observation per mode, group and part even for multiple surfaces', () => {
  const samples = ['both','independent','linked','neither'].map(which => ({...form,which}));
  const result = sweep(samples,(row,mode) => row.which === 'both' || row.which === mode ? hit : clear);
  assert.deepEqual(result.paired,{both:1,independentOnly:1,linkedOnly:1,neither:1});
  for (const mode of ['independent','linked']) {
    assert.deepEqual(result[mode],{contact:2,clear:2,pairs:8,byGroup:{Band:2},
      byPart:{Stripe:2,Rim:2},byKind:{crossing:2,touching:2,coplanar:2}});
  }
});

test('errors exclude both modes while preserving separate invalid and failed counts', () => {
  const samples = [{...form,hipWidth:0},{...form,chestHeight:80},
    {...form,fail:'independent'},{...form,fail:'both'},form];
  let calls=0;
  const result = sweep(samples,(row,mode) => {
    calls++;
    if (row.fail === mode || row.fail === 'both') throw Error('synthetic failure');
    return row.fail ? hit : clear;
  });
  assert.equal(calls,6);
  assert.deepEqual(result.invalid,{dimensions:1,order:1});
  assert.deepEqual(result.errors,{independent:2,linked:1});
  assert.equal(result.errorCases,2);
  assert.equal(result.valid,1);
  assert.equal(result.paired.neither,1);
  assert.equal(result.linked.contact,0);
});

test('actual model on synthetic dimensions produces two paired classifications', () => {
  const result = sweep([form]);
  assert.equal(result.valid,1);
  assert.equal(result.independent.clear+result.independent.contact,1);
  assert.equal(result.linked.clear+result.linked.contact,1);
  assert.equal(Object.values(result.paired).reduce((n,v) => n+v,0),1);
});
