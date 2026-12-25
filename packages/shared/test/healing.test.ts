import { test } from 'node:test';
import assert from 'node:assert/strict';
import { damageFactorVs, deployUnit, deriveUnitVisual, findUnitDefinition, initBattleState, patientsOf, simulateDungeonWave, stepBattle, type BattleState, type BattleUnit } from '../src/index';
import { cfg } from './helpers';

const DT = 1 / cfg.combat.tick_rate_per_second;
const heal = findUnitDefinition(cfg, 'healer', 'humans')!.heal_per_second;
const gap = cfg.combat.healer_follow.distance_tiles;

type Gebaeude = { building_type: string; level: number; x: number; y: number };
/** Kampf gegen ein Rathaus (ohne Türme), dazu nach Wunsch weitere Gebäude. */
function kampf(army: Record<string, number>, extra: Gebaeude[] = []): BattleState {
  return initBattleState(cfg, {
    battleId: 'b', attackerId: 'a', attackerFaction: 'humans', defenderId: 'd', defenderFaction: 'humans', isBot: true, army,
    defenderBuildings: [{ building_type: 'town_hall', level: 1, x: 20, y: 20 }, ...extra].map(({ x, y, ...b }, i) => ({ id: `g${i}`, ...b, grid_x: x, grid_y: y })),
  });
}
function setze(s: BattleState, unit_type: string, x: number, y: number): BattleUnit {
  const vorher = s.units.length;
  deployUnit(cfg, s, { unit_type, x, y });
  assert.equal(s.units.length, vorher + 1, `${unit_type} steht auf dem Feld`);
  return s.units[vorher]!;
}
const abstand = (a: BattleUnit, b: BattleUnit) => Math.hypot(a.x - b.x, a.y - b.y);

test('Heilerin: heilt den am schwersten Verletzten, nicht den nächsten', () => {
  const s = kampf({ knight: 2, healer: 1 });
  const nah = setze(s, 'knight', 10, 30), fern = setze(s, 'knight', 12, 30), h = setze(s, 'healer', 10, 31);
  nah.hp = nah.max_hp * 0.8;
  fern.hp = fern.max_hp * 0.3;
  const vorher = [nah.hp, fern.hp];
  stepBattle(cfg, s, DT);
  assert.equal(nah.hp, vorher[0]);
  assert.ok(Math.abs(fern.hp - vorher[1]! - heal * DT) < 1e-9, 'voller Heilwert für den Schwerverletzten');
  assert.equal(h.target_id, fern.id);
});

test('Heilerin: zwei heilen nie gleichzeitig dieselbe Einheit', () => {
  const s = kampf({ knight: 1, healer: 3 });
  const k = setze(s, 'knight', 10, 30);
  for (const x of [9, 10, 11]) setze(s, 'healer', x, 31);
  k.hp = k.max_hp * 0.2;
  const vorher = k.hp;
  stepBattle(cfg, s, DT);
  assert.ok(Math.abs(k.hp - vorher - heal * DT) < 1e-9);
});

test('Erzengel: heilt und schlägt im selben Moment zu, gegen Einheiten mit halbem Schaden', () => {
  const def = findUnitDefinition(cfg, 'archangel', 'humans')!;
  const s = kampf({ knight: 1, archangel: 1 });
  const e = setze(s, 'archangel', 17, 21), k = setze(s, 'knight', 16, 21), haus = s.buildings[0]!;
  k.hp = k.max_hp * 0.4;
  const vorher = [k.hp, haus.hp];
  stepBattle(cfg, s, DT);
  assert.ok(Math.abs(k.hp - vorher[0]! - def.heal_per_second * DT) < 1e-9, 'der Ritter wird geheilt');
  assert.ok(haus.hp < vorher[1]!, 'das Rathaus verliert Leben');
  assert.equal(e.target_id, haus.id, 'das Ziel bleibt das Gebäude, nicht der Verletzte');
  assert.equal(damageFactorVs(cfg, 'archangel', 'unit'), 0.5);
});

test('Heilerin: folgt der Truppe mit Abstand, geht nie allein auf ein Gebäude los', () => {
  const s = kampf({ knight: 2, healer: 1 });
  const h = setze(s, 'healer', 4, 34);
  const start = { x: h.x, y: h.y };
  for (let i = 0; i < 20; i++) stepBattle(cfg, s, DT);
  assert.deepEqual({ x: h.x, y: h.y }, start, 'ohne Truppe bleibt sie stehen');
  assert.equal(deriveUnitVisual(s, h).state, 'idle');
  const k = setze(s, 'knight', 8, 34);
  stepBattle(cfg, s, DT);
  assert.equal(deriveUnitVisual(s, h).state, 'walk', 'sie läuft hinterher');
  for (let i = 0; i < 200 && !s.finished; i++) stepBattle(cfg, s, DT);
  assert.ok(abstand(h, k) <= gap + 0.5, `bleibt bei der Truppe (${abstand(h, k).toFixed(2)})`);
  assert.ok(abstand(h, k) >= gap * 0.5, 'steht hinter ihr, nicht in ihr');
  k.hp = k.max_hp * 0.5;
  stepBattle(cfg, s, DT);
  const bild = deriveUnitVisual(s, h);
  assert.deepEqual([bild.state, bild.target_id], ['attack', k.id], 'steht und heilt: Heil-Animation Richtung Verletzter');
});

test('Heilerin: läuft nicht durch stehende Mauern', () => {
  // Geschlossener Mauerring um das Rathaus, die Truppe steht drinnen, die Heilerin draußen.
  const ring: Gebaeude[] = [];
  for (let i = 14; i <= 28; i++) for (const [x, y] of [[i, 14], [i, 28], [14, i], [28, i]] as const) {
    if (!ring.some((w) => w.x === x && w.y === y)) ring.push({ building_type: 'wall', level: 10, x, y });
  }
  const s = kampf({ knight: 1, healer: 1 }, ring);
  const k = setze(s, 'knight', 10, 18), h = setze(s, 'healer', 10, 19);
  k.x = 16.5; k.y = 18.5; k.dps = 0.001;
  k.wall_dps = 0.001;
  for (let i = 0; i < 100; i++) stepBattle(cfg, s, DT);
  assert.ok(h.x < 14, `wartet vor der Mauer (x ${h.x.toFixed(2)})`);
});

test('Kampf endet, wenn nur noch Heilerinnen übrig sind', () => {
  const s = kampf({ knight: 1, healer: 2 });
  const k = setze(s, 'knight', 10, 30);
  setze(s, 'healer', 10, 31);
  stepBattle(cfg, s, DT);
  assert.equal(s.finished, false);
  k.hp = 0;
  k.alive = false;
  stepBattle(cfg, s, DT);
  assert.equal(s.finished, true, 'auch mit einer Heilerin in der Reserve');
  const nur = kampf({ knight: 1, healer: 1 });
  setze(nur, 'healer', 10, 31);
  stepBattle(cfg, nur, DT);
  assert.equal(nur.finished, false, 'mit Kämpfern in der Reserve geht es weiter');
});

test('Dungeon: die Heilerin zieht mit der Truppe mit und hält sie länger am Leben', () => {
  const welle = (playerArmy: Record<string, number>) =>
    simulateDungeonWave(cfg, { playerArmy, playerFaction: 'humans', enemyGroups: [{ unit_type: 'knight', count: 6 }], enemyFaction: 'humans', captureReplay: true, replayIntervalTicks: 5 });
  const mit = welle({ knight: 6, healer: 2 });
  const spur = mit.replay!.frames.map((f) => f.units.find((u) => u.unit_type === 'healer' && u.side === 'player')?.x).filter((x) => x !== undefined);
  assert.ok(Math.max(...spur) > spur[0]! + 2, 'sie bleibt nicht am Start stehen');
  assert.ok((mit.survivors.knight ?? 0) > (welle({ knight: 6 }).survivors.knight ?? 0), 'mehr Ritter überleben');
});

test('Anzeige: patientsOf nennt dieselben Verletzten, die der Server heilt', () => {
  const s = kampf({ knight: 3, healer: 1, archangel: 1 });
  const a = setze(s, 'knight', 10, 30), b = setze(s, 'knight', 11, 30), c = setze(s, 'knight', 12, 30);
  const h = setze(s, 'healer', 10, 31), engel = setze(s, 'archangel', 11, 31);
  a.hp = a.max_hp * 0.3;
  b.hp = b.max_hp * 0.5;
  const share = (u: BattleUnit) => u.hp / u.max_hp;
  const wer = patientsOf(cfg, s.units, share);
  assert.equal(wer.get(h.id), a.id, 'die Heilerin nimmt den am schwersten Verletzten');
  assert.equal(wer.get(engel.id), b.id, 'der Erzengel nimmt den nächsten, nicht denselben');
  const vorher = [a.hp, b.hp, c.hp];
  stepBattle(cfg, s, DT);
  assert.ok(a.hp > vorher[0]! && b.hp > vorher[1]! && c.hp === vorher[2]!, 'genau diese beiden hat der Server geheilt');
  for (const u of [a, b, c]) u.hp = u.max_hp;
  assert.equal(patientsOf(cfg, s.units, share).size, 0, 'ohne Verletzte kein Licht');
});
