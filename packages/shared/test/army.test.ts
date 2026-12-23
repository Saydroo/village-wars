import { test } from 'node:test';
import assert from 'node:assert/strict';
import { armyCapacity, fitArmy, housingUsed } from '../src/index';
import { cfg } from './helpers';

const used = (army: Record<string, number>): number =>
  housingUsed(cfg, Object.entries(army).map(([unit_type, quantity]) => ({ unit_type, quantity })));

test('armyCapacity: jede Rathausstufe bringt mehr Platz', () => {
  for (let level = 2; level <= cfg.town_hall_levels.max_level; level++) {
    assert.ok(armyCapacity(cfg, level) > armyCapacity(cfg, level - 1), `Stufe ${level}`);
  }
});

test('fitArmy: passende Armee bleibt unverändert', () => {
  const army = { militia: 5, knight: 2 };
  assert.deepEqual(fitArmy(cfg, army, used(army)), army);
});

test('fitArmy: zu große Armee wird passend gekürzt und behält alle Typen', () => {
  const army = { archer: 60, knight: 24, militia: 24 };
  const out = fitArmy(cfg, army, 40);
  assert.equal(used(out), 40);
  assert.deepEqual(Object.keys(out).sort(), Object.keys(army).sort());
  for (const [type, n] of Object.entries(out)) assert.ok(n <= army[type as keyof typeof army]);
});

test('fitArmy: große Einheiten, die nicht mehr hineinpassen, bleiben zu Hause', () => {
  assert.deepEqual(fitArmy(cfg, { catapult: 3 }, 13), { catapult: 2 });
  assert.deepEqual(fitArmy(cfg, { catapult: 3 }, 5), {});
});
