import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mapSeasonAt, type MapSeasonConfig } from '../src/game/mapSeason';
import { cfg } from './helpers';

const starts = cfg.effects.map_season;
const on = (month: number, day: number) => mapSeasonAt(starts, new Date(2026, month - 1, day, 12));

test('Jahreszeit der Karte folgt dem Datum, auch genau am Wechseltag', () => {
  assert.equal(on(12, 23), 'winter');
  assert.equal(on(2, 28), 'winter');
  assert.equal(on(3, 1), 'spring');
  assert.equal(on(5, 31), 'spring');
  assert.equal(on(6, 1), 'summer');
  assert.equal(on(8, 31), 'summer');
  assert.equal(on(9, 1), 'autumn');
  assert.equal(on(11, 30), 'autumn');
  assert.equal(on(12, 1), 'winter');
});

test('Über Neujahr läuft der Winter weiter', () => {
  assert.equal(on(12, 31), 'winter');
  assert.equal(on(1, 1), 'winter');
});

test('Beginnt eine Jahreszeit erst im Januar, gilt davor noch die vorige', () => {
  const late: MapSeasonConfig = { spring: '04-01', summer: '07-01', autumn: '10-01', winter: '01-05' };
  assert.equal(mapSeasonAt(late, new Date(2027, 0, 2)), 'autumn');
  assert.equal(mapSeasonAt(late, new Date(2027, 0, 5)), 'winter');
});
