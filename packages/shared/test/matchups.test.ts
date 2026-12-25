import { test } from 'node:test';
import assert from 'node:assert/strict';
import { damageFactorFrom, damageFactorVs, deployUnit, findUnitDefinition, getUnitCombatStats, initBattleState, simulateDungeonWave, stepBattle, dungeonTraits, unitTraits } from '../src/index';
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
  for (const [unit, building, art] of [['militia', 'storage_wood', 'resource'], ['archer', 'cannon', 'defense'], ['knight', 'gold_mine', 'resource'], ['axeman', 'cannon', 'defense'], ['shieldbearer', 'storage_wood', 'resource'], ['crossbowman', 'cannon', 'defense'], ['catapult', 'watchtower', 'defense'], ['mage', 'cannon', 'defense'], ['mage', 'storage_wood', 'resource']] as const) {
    const f = damageFactorVs(cfg, unit, art);
    assert.notEqual(f, 1, `${unit} gegen ${art} hat einen Wert`);
    assert.ok(approx(treffer(cfg, unit, building).aus, treffer(ohne, unit, building).aus * f), `${unit} gegen ${building}`);
  }
  // Ohne Eintrag bleibt alles beim Alten.
  assert.equal(treffer(cfg, 'militia', 'town_hall').aus, treffer(ohne, 'militia', 'town_hall').aus);
});

test('Schaden durch Wachturm und Kanone folgt der Einheit', () => {
  for (const [unit, building] of [['knight', 'watchtower'], ['axeman', 'watchtower'], ['shieldbearer', 'watchtower'], ['shieldbearer', 'cannon'], ['crossbowman', 'watchtower'], ['archer', 'cannon'], ['militia', 'cannon'], ['lancer', 'cannon']] as const) {
    const f = damageFactorFrom(cfg, unit, building);
    assert.notEqual(f, 1);
    assert.ok(approx(treffer(cfg, unit, building).ein, treffer(ohne, unit, building).ein * f), `${unit} von ${building}`);
  }
  assert.equal(damageFactorFrom(cfg, 'knight', 'cannon'), 1);
});

test('Ansturm: erst nach genug Anlauf, nur beim ersten Treffer, auch gegen Einheiten', () => {
  const { run_tiles, bonus_seconds } = m.lancer!.charge!;
  // Lebenspunkte eines Gebäudes, Tick für Tick; die Reiterin startet `weg` Felder vor der Kante.
  const verlauf = (unit: string, weg: number): number[] => {
    const state = initBattleState(cfg, {
      battleId: 'b', attackerId: 'a', attackerFaction: 'humans', defenderId: 'd', defenderFaction: 'humans', isBot: true,
      defenderBuildings: [{ id: 'g', building_type: 'town_hall', level: 10, grid_x: 20, grid_y: 20 }], army: { [unit]: 1 },
    });
    const u = deployUnit(cfg, state, { unit_type: unit, x: 20 - weg, y: 21 }).unit!;
    const b = state.buildings[0]!;
    const out: number[] = [];
    for (let i = 0; i < 400 && out.length < 5; i++) {
      const vor = b.hp;
      stepBattle(cfg, state, dt);
      if (b.hp < vor) out.push((vor - b.hp) / (u.dps * damageFactorVs(cfg, unit, 'other')));
    }
    return out;
  };
  const lang = verlauf('lancer', run_tiles + 3);
  assert.ok(approx(lang[0]!, dt + bonus_seconds), 'erster Stoß mit Ansturm');
  for (const s of lang.slice(1)) assert.ok(approx(s, dt), 'danach normaler Schaden');
  assert.ok(verlauf('lancer', 1).every((s) => approx(s, dt)), 'ohne Anlauf kein Ansturm');
  assert.ok(verlauf('knight', run_tiles + 3).every((s) => approx(s, dt)), 'andere Einheiten haben keinen');

  // Im Dungeon stehen sich die Gruppen weit genug gegenüber.
  const sek = (config: GameConfig) => simulateDungeonWave(config, { playerArmy: { lancer: 3 }, playerFaction: 'humans', enemyGroups: [{ unit_type: 'knight', count: 1, damage_multiplier: 0, hp_multiplier: 8 }], enemyFaction: 'humans' }).elapsed_seconds;
  assert.ok(sek(cfg) < sek(ohne) - bonus_seconds / 2, 'Ansturm wirkt im Dungeon');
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

test('Dungeon: die Lanzenreiterin reitet im Schritt des Ritters, im Dorfkampf bleibt sie schnell', () => {
  const weg = (config: GameConfig, unit: string): number => {
    const r = simulateDungeonWave(config, { playerArmy: { [unit]: 1 }, playerFaction: 'humans', enemyGroups: [{ unit_type: 'catapult', count: 1, damage_multiplier: 0, hp_multiplier: 50 }], enemyFaction: 'humans', captureReplay: true, replayIntervalTicks: 1, replayMaxFrames: 6 });
    const x = r.replay!.frames.map((f) => f.units.find((u) => u.side === 'player')!.x);
    return x[5]! - x[0]!;
  };
  const tempo = cfg.combat.unit_speed_tiles_per_second;
  const frei: GameConfig = { ...cfg, dungeon: { ...cfg.dungeon, unit_speed: {} } };
  assert.equal(cfg.dungeon.unit_speed!.lancer, findUnitDefinition(cfg, 'knight', 'humans')!.speed);
  assert.ok(Math.abs(weg(cfg, 'lancer') - weg(cfg, 'knight')) < 0.03, 'gleiches Tempo wie der Ritter');
  assert.ok(weg(frei, 'lancer') > weg(cfg, 'lancer') * 1.5, 'ohne Eintrag galoppiert sie');
  assert.equal(getUnitCombatStats(cfg, 'lancer', 'humans')!.speed, tempo.fast);
});

test('unitTraits: Vorteile zuerst, Werte aus der Config, Held ohne Eintrag', () => {
  for (const [unit, v] of Object.entries(m)) {
    const traits = unitTraits(cfg, unit, 'humans');
    const def = findUnitDefinition(cfg, unit, 'humans')!;
    const eigen = (def.range_tiles ? 1 : 0) + (def.splash_damage ? 1 : 0) + (def.heal_per_second > 0 ? 2 : 0); // Heilung: ein Vorteil, ein Nachteil
    const zeilen = (w?: object) => new Set(Object.values(w ?? {})).size; // gleiche Prozentwerte teilen sich eine Zeile
    assert.equal(traits.length, eigen + (v.charge ? 1 : 0) + zeilen(v.damage_vs_percent) + zeilen(v.damage_from_percent));
    assert.deepEqual(traits.map((t) => t.good), [...traits.map((t) => t.good)].sort((a, b) => Number(b) - Number(a)));
  }
  assert.ok(unitTraits(cfg, 'knight', 'humans').some((t) => t.good && t.text.includes('durch Wachtürme')), 'weniger Schaden durch Türme ist ein Vorteil');
  assert.ok(unitTraits(cfg, 'archer', 'humans').some((t) => !t.good && t.text.includes('Mauern und Verteidigung')), 'gleiche Werte in einer Zeile');
  assert.ok(unitTraits(cfg, 'shieldbearer', 'humans').some((t) => !t.good && t.text.endsWith('gegen Mauern, Lager und Rohstoffgebäude')), 'Aufzählung mit einem einzigen „und“');
  assert.ok(unitTraits(cfg, 'lancer', 'humans').some((t) => t.good && t.short === 'Ansturm'));
  assert.ok(unitTraits(cfg, 'mage', 'humans').some((t) => t.good && t.short === 'Fläche' && t.text.includes(`${cfg.combat.splash_radius_tiles} Feldern`)));
  const heilerin = unitTraits(cfg, 'healer', 'humans');
  assert.deepEqual(heilerin.map((t) => t.good), [true, false, false], 'heilt | greift nie an, heilt nicht doppelt');
  assert.ok(heilerin[0]!.text.includes(`${findUnitDefinition(cfg, 'healer', 'humans')!.heal_per_second} Leben`), 'Heilwert aus der Config');
  assert.deepEqual(unitTraits(cfg, 'hero', 'humans'), []);
});

test('dungeonTraits: nennt nur, was gegen Einheiten zählt', () => {
  const texte = (unit: string) => dungeonTraits(cfg, unit, 'humans').map((t) => t.text);
  assert.deepEqual(texte('spearman'), ['+50 % Schaden']);
  assert.deepEqual(texte('healer'), ['Heilt den Trupp', 'Greift nie an']);
  assert.deepEqual(texte('knight'), [], 'Vor- und Nachteile gegen Gebäude gehören nicht hierher');
});
