import assert from 'node:assert/strict';
import test from 'node:test';
import { clusterApplicants } from '../career_platform/static/career_platform/clusters.js';

test('clusters preserve all applicants and count coincident points separately', () => {
  const data = [{id: 1, latitude: 0, longitude: 0}, {id: 2, latitude: 0, longitude: 0}, {id: 3, latitude: 10, longitude: 20}];
  const result = clusterApplicants(data, item => ({x: item.longitude * 100, y: item.latitude * 100}));
  assert.deepEqual(result.map(group => group.members.length), [2, 1]);
  assert.deepEqual(result.flatMap(group => group.members.map(item => item.id)).sort(), [1,2,3]);
  assert.equal(result[0].latitude, 0);
});

test('zoom separates nearby points without depending on panning', () => {
  const data = [{id: 1, latitude: 1, longitude: 1}, {id: 2, latitude: 2, longitude: 2}];
  assert.equal(clusterApplicants(data, p => ({x:p.longitude,y:p.latitude})).length, 1);
  assert.equal(clusterApplicants(data, p => ({x:p.longitude*100,y:p.latitude*100})).length, 2);
  assert.deepEqual(clusterApplicants([], () => {throw new Error('no points')}), []);
});
