import { test } from 'node:test';
import assert from 'node:assert/strict';
import { damageFactorFrom, damageFactorVs, deployUnit, findUnitDefinition, initBattleState, simulateDungeonWave, stepBattle, unitTraits } from '../src/index';
import type { GameConfig } from '../src/index';
import { approx, cfg } from './helpers';

const m = cfg.unit_matchups.units;
const dt = 1 / cfg.combat.tick_rate_per_second;
const ohne: GameConfig = { ...cfg, unit_matchups: { units: {} } };

/** Eine Einheit steht direkt an einem Gebäude: Schaden beider Seiten im ersten Treffer-Tick. */
function treffer(config: GameConfig, unit: string, building: string): { aus: number; ein: number } {
  const state = initBattleState(config, {
    battleId: 'b', attackerId: 'a', attackerFaction: 'humans', defenderId: 'd', defenderFaction: 'humans', isBot: true,
    defenderBuildings: [{ id: 'g', building_type: building, level: 1, grid_x: 20, grid_y: 20 }],
    army: { [unit]: 1 },
  });
  const u = deployUnit(config, state, { unit_type: unit, x: 19.5, y: 20.5 }).unit!;
  const b = state.buildings[0]!;
  stepBattle(config, state, dt);
  return { aus: b.max_hp - b.hp, ein: u.max_hp - u.hp };
}

test('unit_matchups: nur bekannte Einheiten, Zielarten und Verteidigungsgebäude', () => {
  const targets = ['defense', 'resource', 'wall', 'other', 'unit'];
  for (const [unit, v] of Object.entries(m)) {
    assert.ok(findUnitDefinition(cfg, unit, 'humans'), unit);
    for (const [t, p] of Object.entries(v.damage_vs_percent ?? {})) assert.ok(targets.includes(t) && p! > -100, `${unit}/${t}`);
    for (const [b, p] of Object.entries(v.damage_from_percent ?? {})) {
      assert.ok(cfg.unit_target_priorities.building_categories.defense.includes(b) && p > -100, `${unit}/${b}`);
    }
  }
});

test('Schaden gegen Gebäude folgt der Zielart', () => {
  for (const [unit, building, art] of [['militia', 'storage_wood', 'resource'], ['archer', 'cannon', 'defense'], ['knight', 'gold_mine', 'resource'], ['axeman', 'cannon', 'defense'], ['shieldbearer', 'storage_wood', 'resource'], ['crossbowman', 'cannon', 'defense'], ['longbowman', 'wall', 'wall'], ['catapult', 'watchtower', 'defense']] as const) {
    const f = damageFactorVs(cfg, unit, art);
    assert.notEqual(f, 1, `${unit} gegen ${art} hat einen Wert`);
    assert.ok(approx(treffer(cfg, unit, building).aus, treffer(ohne, unit, building).aus * f), `${unit} gegen ${building}`);
  }
  // Ohne Eintrag bleibt alles beim Alten.
  assert.equal(treffer(cfg, 'militia', 'town_hall').aus, treffer(ohne, 'militia', 'town_hall').aus);
});

test('Schaden durch Wachturm und Kanone folgt der Einheit', () => {
  for (const [unit, building] of [['knight', 'watchtower'], ['axeman', 'watchtower'], ['shieldbearer', 'watchtower'], ['shieldbearer', 'cannon'], ['crossbowman', 'watchtower'], ['longbowman', 'cannon'], ['archer', 'cannon'], ['militia', 'cannon']] as const) {
    const f = damageFactorFrom(cfg, unit, building);
    assert.notEqual(f, 1);
    assert.ok(approx(treffer(cfg, unit, building).ein, treffer(ohne, unit, building).ein * f), `${unit} von ${building}`);
  }
  assert.equal(damageFactorFrom(cfg, 'knight', 'cannon'), 1);
});

test('Schaden gegen Mauern geht in die Wegsuche ein', () => {
  const state = initBattleState(cfg, {
    battleId: 'b', attackerId: 'a', attackerFaction: 'humans', defenderId: 'd', defenderFaction: 'humans', isBot: true,
    defenderBuildings: [{ id: 'g', building_type: 'town_hall', level: 1, grid_x: 20, grid_y: 20 }], army: { archer: 1, axeman: 1, catapult: 1 },
  });
  for (const type of ['archer', 'axeman', 'catapult']) {
    const u = deployUnit(cfg, state, { unit_type: type, x: 5, y: 5 }).unit!;
    assert.ok(approx(u.wall_dps!, u.dps * damageFactorVs(cfg, type, 'wall')), type);
  }
});

test('Dungeon: Bonus gegen Einheiten, Forschung und Flächenschaden wirken', () => {
  const sek = (config: GameConfig, unit: string, level = 1) =>
    simulateDungeonWave(config, { playerArmy: { [unit]: 6 }, playerFaction: 'humans', playerUnitLevels: { [unit]: level }, enemyGroups: [{ unit_type: 'knight', count: 1, damage_multiplier: 0, hp_multiplier: 20 }], enemyFaction: 'humans' }).elapsed_seconds;
  assert.ok(sek(cfg, 'spearman') < sek(ohne, 'spearman'), 'Speerkämpfer besiegen Einheiten schneller');
  assert.ok(sek(cfg, 'militia', 5) < sek(cfg, 'militia', 1), 'erforschte Truppen sind stärker');

  // Ein Katapult trifft die Gruppe daneben nur mit dem eingestellten Anteil.
  const uebrig = (share: number) =>
    simulateDungeonWave({ ...cfg, dungeon: { ...cfg.dungeon, splash_share_percent: share, max_wave_seconds: 12 } }, { playerArmy: { militia: 12 }, playerFaction: 'humans', enemyGroups: [{ unit_type: 'catapult', count: 1, hp_multiplier: 50 }], enemyFaction: 'humans' }).survivors.militia ?? 0;
  assert.ok(uebrig(cfg.dungeon.splash_share_percent) > uebrig(50));
});

test('unitTraits: Vorteile zuerst, Werte aus der Config, Held ohne Eintrag', () => {
  for (const [unit, v] of Object.entries(m)) {
    const traits = unitTraits(cfg, unit, 'humans');
    const range = findUnitDefinition(cfg, unit, 'humans')!.range_tiles ? 1 : 0;
    const zeilen = (w?: object) => new Set(Object.values(w ?? {})).size; // gleiche Prozentwerte teilen sich eine Zeile
    assert.equal(traits.length, range + zeilen(v.damage_vs_percent) + zeilen(v.damage_from_percent));
    assert.deepEqual(traits.map((t) => t.good), [...traits.map((t) => t.good)].sort((a, b) => Number(b) - Number(a)));
  }
  assert.ok(unitTraits(cfg, 'knight', 'humans').some((t) => t.good && t.text.includes('durch Wachtürme')), 'weniger Schaden durch Türme ist ein Vorteil');
  assert.ok(unitTraits(cfg, 'archer', 'humans').some((t) => !t.good && t.text.includes('Mauern und Verteidigung')), 'gleiche Werte in einer Zeile');
  assert.ok(unitTraits(cfg, 'shieldbearer', 'humans').some((t) => !t.good && t.text.endsWith('gegen Mauern, Lager und Rohstoffgebäude')), 'Aufzählung mit einem einzigen „und“');
  assert.deepEqual(unitTraits(cfg, 'hero', 'humans'), []);
});
