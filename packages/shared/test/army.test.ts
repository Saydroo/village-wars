import { test } from 'node:test';
import assert from 'node:assert/strict';
import { armyCapacity, dungeonCapacity, fitArmy, housingUsed, pickSquad, resolveDifficulty } from '../src/index';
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

test('dungeonCapacity: Grenze der Schwierigkeit, aber nie mehr als die eigene Armee', () => {
  const normal = resolveDifficulty(cfg, 'normal');
  assert.equal(dungeonCapacity(cfg, { ...normal, army_housing: 22 }, 10), 22);
  assert.equal(dungeonCapacity(cfg, { ...normal, army_housing: 999 }, 3), armyCapacity(cfg, 3));
  assert.equal(dungeonCapacity(cfg, { ...normal, army_housing: undefined }, 3), armyCapacity(cfg, 3));
});

test('pickSquad: nur vorhandene Einheiten und höchstens so viel Platz wie erlaubt', () => {
  const ready = { knight: 5, archer: 10 };
  assert.deepEqual(pickSquad(cfg, ready, { knight: 2, archer: 4, militia: 0 }, 10), { squad: { knight: 2, archer: 4 }, problem: null });
  assert.match(pickSquad(cfg, ready, { knight: 3, archer: 2 }, 10).problem!, /11 von 10/);
  for (const falsch of [{ knight: 6 }, { militia: 1 }, { constructor: 1 }, { archer: 1.5 }]) {
    assert.equal(pickSquad(cfg, ready, falsch as unknown as Record<string, number>, 99).squad, null, JSON.stringify(falsch));
  }
});
