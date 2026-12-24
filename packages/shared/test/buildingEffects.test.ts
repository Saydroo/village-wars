import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  FACTION_IDS,
  buildingEffectText,
  buildingProductionPerHour,
  deployUnit,
  effectValue,
  exclusiveBuilding,
  getPlacementCost,
  getTrainCost,
  getUpgradeCost,
  highestLevel,
  initBattleState,
  resourceCap,
  stepBattle,
  tradeReturn,
  villageEffectPercent,
  type BattleState,
  type DefenderBuildingInput,
  type FactionId,
} from '../src/index';
import { cfg, approx } from './helpers';

const b = (building_type: string, level: number) => ({ building_type, level });
const MAX = cfg.town_hall_levels.max_level;

test('Jedes Spezialgebäude hat eine Wirkung oder einen Ertrag, der mit jeder Stufe steigt', () => {
  let count = 0;
  for (const f of FACTION_IDS) {
    for (const def of cfg.factions_exclusive_content[f]?.exclusive_buildings ?? []) {
      count += 1;
      assert.ok(def.effect || def.produces, `${def.id}: ohne Funktion`);
      for (let l = 2; l <= MAX; l += 1) {
        if (def.effect) {
          assert.ok(effectValue(def.effect, l) > effectValue(def.effect, l - 1), `${def.id} Stufe ${l}`);
          assert.notEqual(buildingEffectText(cfg, f, def.id, l), buildingEffectText(cfg, f, def.id, l - 1));
        } else {
          const at = (lvl: number) => buildingProductionPerHour(cfg, def.id, lvl, f)[def.produces!];
          assert.ok(at(l) > at(l - 1) && at(1) > 0, `${def.id} Stufe ${l}`);
        }
      }
    }
  }
  assert.equal(count, 10);
});

test('Alle Gebäude aller Fraktionen: Ausbaukosten auf jeder Stufe, steigend und mit je 2 Lagern derselben Stufe bezahlbar', () => {
  for (const f of FACTION_IDS) {
    const types = [
      ...Object.keys(cfg.buildings_common).filter((k) => typeof cfg.buildings_common[k] === 'object'),
      ...(cfg.factions_exclusive_content[f]?.exclusive_buildings ?? []).map((x) => x.id),
    ];
    for (const type of types) {
      if (type === 'town_hall') continue; // braucht bis zu 3 Lager (eigener Freigabestand)
      let prev = 0;
      for (let l = 2; l <= MAX; l += 1) {
        const cost = getUpgradeCost(cfg, type, l, f);
        assert.ok(cost, `${f}/${type} Stufe ${l}: Kosten fehlen`);
        const sum = cost.wood + cost.stone;
        assert.ok(sum > prev, `${f}/${type} Stufe ${l}: nicht teurer als Stufe ${l - 1}`);
        prev = sum;
        if (f !== 'humans') continue; // Baseline ohne Fraktions-Aufschlag
        const two = ['storage_wood', 'storage_stone', 'storage_gold'].flatMap((s) => [b(s, l), b(s, l)]);
        for (const r of ['wood', 'stone', 'gold'] as const) {
          assert.ok(cost[r] <= resourceCap(cfg, two, r), `${type} Stufe ${l}: ${r} ${cost[r]}`);
        }
      }
      assert.equal(getUpgradeCost(cfg, type, MAX + 1, f), null);
    }
  }
});

test('Spezialgebäude: Kosten = Baukosten × Faktor, gerundet; fremde Fraktion → null', () => {
  const s = cfg.exclusive_building_upgrades.levels.find((x) => x.level === 10)!;
  const base = getPlacementCost(cfg, 'trade_post', 'humans')!;
  const cost = getUpgradeCost(cfg, 'trade_post', 10, 'humans')!;
  assert.equal(cost.wood, base.wood * s.cost_factor);
  assert.equal(cost.build_time_minutes, base.build_time_minutes * s.time_factor);
  assert.equal(getUpgradeCost(cfg, 'trade_post', 2, 'orcs'), null);
});

test('Mehrere gleiche Spezialgebäude addieren sich nicht, Baustellen wirken nicht', () => {
  assert.equal(highestLevel([b('barracks', 2), b('barracks', 5)], 'barracks'), 5);
  const one = villageEffectPercent(cfg, 'undead', [b('bone_yard', 3)], 'unit_cost_discount');
  assert.ok(one > 0);
  assert.equal(villageEffectPercent(cfg, 'undead', [b('bone_yard', 3), b('bone_yard', 1)], 'unit_cost_discount'), one);
  assert.equal(villageEffectPercent(cfg, 'undead', [b('bone_yard', 0)], 'unit_cost_discount'), 0);
  assert.equal(villageEffectPercent(cfg, 'humans', [b('bone_yard', 3)], 'unit_cost_discount'), 0);
});

test('Kaserne: Stufe 1 normal, jede weitere 5 % kürzer (Stufe 10 = 45 %)', () => {
  const base = getTrainCost(cfg, 'militia', 10, 'humans')!;
  assert.deepEqual(getTrainCost(cfg, 'militia', 10, 'humans', [b('barracks', 1)]), base);
  const ten = getTrainCost(cfg, 'militia', 10, 'humans', [b('barracks', 10)])!;
  assert.equal(ten.train_time_seconds, Math.ceil(base.train_time_seconds * 0.55 - 1e-6));
  assert.equal(ten.wood, base.wood);
});

test('Kriegszelt nur für Nahkämpfer, Drachenhorst nur für Drachen, Knochenhof senkt Kosten', () => {
  const time = (u: string, f: FactionId, v: ReturnType<typeof b>[]) => getTrainCost(cfg, u, 20, f, v)!.train_time_seconds;
  assert.ok(time('orc_grunt', 'orcs', [b('war_tent', 1)]) < time('orc_grunt', 'orcs', []));
  assert.equal(time('archer', 'orcs', [b('war_tent', 1)]), time('archer', 'orcs', []));
  assert.equal(time('healer', 'orcs', [b('war_tent', 1)]), time('healer', 'orcs', []));
  assert.ok(time('dragon_whelp', 'dragonfolk', [b('dragon_roost', 1)]) < time('dragon_whelp', 'dragonfolk', []));
  assert.equal(time('militia', 'dragonfolk', [b('dragon_roost', 1)]), time('militia', 'dragonfolk', []));
  const wood = (v: ReturnType<typeof b>[]) => getTrainCost(cfg, 'skeleton_soldier', 100, 'undead', v)!.wood;
  assert.ok(wood([b('bone_yard', 1)]) < wood([]));
});

test('Schmiede: Rabatt nur auf Türme, Kanonen und Mauern', () => {
  const forge = [b('forge', 1)];
  for (const t of ['watchtower', 'cannon', 'wall']) {
    assert.ok(getUpgradeCost(cfg, t, 5, 'dwarves', forge)!.stone < getUpgradeCost(cfg, t, 5, 'dwarves')!.stone, t);
  }
  assert.deepEqual(getUpgradeCost(cfg, 'barracks', 5, 'dwarves', forge), getUpgradeCost(cfg, 'barracks', 5, 'dwarves'));
});

test('Gezeitenbrunnen hebt Holz und Stein, nicht Gold; Gruben schlagen den Steinbruch', () => {
  const tide = [b('tide_well', 1)];
  const p = (t: string, v = tide) => buildingProductionPerHour(cfg, t, 3, 'fishfolk', v);
  assert.ok(approx(p('lumber_camp').wood, p('lumber_camp', []).wood * 1.15));
  assert.ok(approx(p('quarry').stone, p('quarry', []).stone * 1.15));
  assert.equal(p('gold_mine').gold, p('gold_mine', []).gold);
  for (const [t, f] of [['boulder_quarry', 'giants'], ['deep_mine_shaft', 'dwarves']] as const) {
    const special = buildingProductionPerHour(cfg, t, 1, f).stone;
    assert.ok(special > buildingProductionPerHour(cfg, 'quarry', 1, f).stone, t);
  }
});

test('Handelsposten: Hin- und Rücktausch ist auf jeder Stufe ein Verlust', () => {
  const effect = exclusiveBuilding(cfg, 'humans', 'trade_post')!.effect!;
  for (let l = 1; l <= MAX; l += 1) {
    const rate = effectValue(effect, l);
    assert.ok(tradeReturn(tradeReturn(10_000, rate), rate) < 10_000, `Stufe ${l}: ${rate} %`);
  }
});

// --- Kampf ---

function battle(faction: FactionId, defenderBuildings: DefenderBuildingInput[], army: Record<string, number>): BattleState {
  return initBattleState(cfg, {
    battleId: 'b', attackerId: 'a', attackerFaction: 'humans', defenderId: 'd', defenderFaction: faction,
    isBot: false, defenderBuildings, army,
  });
}
const at = (id: string, building_type: string, grid_x: number, grid_y: number, level = 1): DefenderBuildingInput => ({
  id, building_type, level, grid_x, grid_y,
});

test('Kanalschleuse: bremst Bodeneinheiten im Umkreis, nur solange sie steht, ausgenommene Einheiten nicht', () => {
  const run = (unit: string, lock: boolean, destroyed = false): number => {
    const s = battle('fishfolk', [at('th', 'town_hall', 30, 30), ...(lock ? [at('l', 'canal_lock', 10, 32)] : [])], { [unit]: 1 });
    if (destroyed) Object.assign(s.buildings.find((x) => x.id === 'l')!, { alive: false, hp: 0 });
    // Ohne Schleuse dient das Rathaus als Ziel; mit Schleuse zielt die Einheit ebenfalls auf ein Gebäude.
    const u = deployUnit(cfg, s, { unit_type: unit, x: 15.3, y: 32.5 }).unit!;
    const speed = u.speed;
    stepBattle(cfg, s, 0.2);
    assert.equal(u.speed, speed, 'Grundtempo bleibt nach dem Tick erhalten');
    return Math.hypot(u.x - 15.3, u.y - 32.5);
  };
  const free = run('militia', false);
  assert.ok(approx(run('militia', true), free * 0.8, 1e-6));
  assert.ok(approx(run('militia', true, true), free, 1e-6));
  // Fliegende Einheiten kommen später in immune_units: hier steht der Milizionär dafür.
  const lock = cfg.factions_exclusive_content.fishfolk.exclusive_buildings.find((b) => b.id === 'canal_lock')!;
  const effect = lock.effect as { immune_units: string[] };
  const before = effect.immune_units;
  effect.immune_units = ['militia'];
  try {
    assert.ok(approx(run('militia', true), free, 1e-6));
  } finally {
    effect.immune_units = before;
  }
});

test('Baumwipfel-Ausguck: Turm trifft weiter, nur im Umkreis und solange der Ausguck steht', () => {
  const range = cfg.buildings_common.watchtower as { range_tiles: number };
  const hit = (lookout: DefenderBuildingInput | null, alive = true): boolean => {
    const s = battle('elves', [at('w', 'watchtower', 20, 20), ...(lookout ? [lookout] : [])], { archer: 1 });
    if (lookout && !alive) Object.assign(s.buildings.find((x) => x.id === lookout.id)!, { alive: false, hp: 0 });
    // knapp außerhalb der normalen Reichweite (Reichweite + 0,5 ab der Turmkante)
    const u = deployUnit(cfg, s, { unit_type: 'archer', x: 20.5 - range.range_tiles - 0.5 - 0.3, y: 20.5 }).unit!;
    u.speed = 0;
    stepBattle(cfg, s, 0.2);
    return u.hp < u.max_hp;
  };
  assert.equal(hit(null), false);
  assert.equal(hit(at('o', 'treetop_lookout', 23, 20)), true);
  assert.equal(hit(at('o', 'treetop_lookout', 23, 20), false), false);
  assert.equal(hit(at('o', 'treetop_lookout', 35, 20)), false);
});

test('Mauer: eigenes HP-Wachstum aus der Config (30 % je Stufe)', () => {
  const wall = cfg.buildings_common.wall as { base_hp: number; hp_growth_per_level_percent: number };
  const s = battle('humans', [at('m1', 'wall', 5, 5, 1), at('m5', 'wall', 6, 5, 5)], {});
  assert.equal(s.buildings[0]!.max_hp, wall.base_hp);
  assert.equal(s.buildings[1]!.max_hp, Math.round(wall.base_hp * (1 + wall.hp_growth_per_level_percent / 100) ** 4));
});
