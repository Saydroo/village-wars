import { test } from 'node:test';
import assert from 'node:assert/strict';
import { footprintAim, spreadUnits, type SpacedUnit, type UnitShift } from '../src/index';

const GAP = 0.6;
const OPT = { maxShift: 1.1, settledStep: 0.03 };
const unit = (id: string, x: number, y: number, settled = true): SpacedUnit => ({ id, x, y, gap: GAP, settled });
const shown = (list: SpacedUnit[], shifts: Map<string, UnitShift>) => list.map((u) => ({ x: u.x + shifts.get(u.id)![0], y: u.y + shifts.get(u.id)![1] }));
const closest = (p: { x: number; y: number }[]) => Math.min(...p.flatMap((a, i) => p.slice(i + 1).map((b) => Math.hypot(a.x - b.x, a.y - b.y))));

test('Abstand: sieben Einheiten auf derselben Stelle werden einzeln sichtbar', () => {
  const list = Array.from({ length: 7 }, (_, i) => unit(`u${i}`, 10, 10));
  const shifts = new Map<string, UnitShift>();
  for (let i = 0; i < 5; i++) spreadUnits(list, shifts, OPT);
  assert.ok(closest(shown(list, shifts)) > GAP * 0.85, `kleinster Abstand ${closest(shown(list, shifts))}`);
  assert.ok(list.every((u) => u.x === 10 && u.y === 10), 'der echte Ort bleibt unverändert');
});

test('Abstand: niemand rückt weiter als erlaubt, auch im Gedränge', () => {
  const list = Array.from({ length: 60 }, (_, i) => unit(`u${i}`, 10, 10));
  const shifts = new Map<string, UnitShift>();
  for (let i = 0; i < 10; i++) spreadUnits(list, shifts, OPT);
  for (const [dx, dy] of shifts.values()) assert.ok(Math.hypot(dx, dy) <= OPT.maxShift + 1e-6);
  assert.ok(closest(shown(list, shifts)) > 0.15, `kleinster Abstand ${closest(shown(list, shifts))}`);
});

test('Abstand: niemand steht in einem Gebäude oder einer Mauer', () => {
  const blocks = [{ building_type: 'town_hall', gx: 10, gy: 10 }, { building_type: 'wall', gx: 9, gy: 9 }];
  const list = Array.from({ length: 12 }, (_, i) => unit(`u${i}`, 9.5, 11.5));
  const shifts = new Map<string, UnitShift>();
  for (let i = 0; i < 8; i++) {
    spreadUnits(list, shifts, { ...OPT, blocks });
    for (const p of shown(list, shifts)) {
      for (const b of blocks) {
        const e = footprintAim(b.building_type, b.gx, b.gy, p.x, p.y);
        assert.ok(Math.hypot(p.x - e.x, p.y - e.y) > 0.75, `Figur im Gebäude ${b.building_type}: ${p.x}/${p.y}`);
      }
    }
  }
});

test('Abstand: wer zuschlägt, bleibt stehen, wenn eine neue Einheit dazukommt', () => {
  const list = [unit('a', 10, 10), unit('b', 10.7, 10)];
  const shifts = new Map<string, UnitShift>();
  for (let i = 0; i < 5; i++) spreadUnits(list, shifts, OPT);
  const before = shown(list, shifts);
  const more = [...list, unit('neu', 10.05, 10, false)];
  for (let i = 0; i < 5; i++) spreadUnits(more, shifts, OPT);
  const after = shown(more, shifts);
  for (let i = 0; i < 2; i++) assert.ok(Math.hypot(after[i]!.x - before[i]!.x, after[i]!.y - before[i]!.y) < 0.02);
  assert.ok(closest(after) > GAP * 0.85);
});

test('Abstand: im Stand kommt alles zur Ruhe, unterwegs kehrt eine Einheit auf ihren Weg zurück', () => {
  const list = Array.from({ length: 9 }, (_, i) => unit(`u${i}`, 10 + (i % 3) * 0.1, 10));
  const shifts = new Map<string, UnitShift>();
  for (let i = 0; i < 40; i++) spreadUnits(list, shifts, OPT);
  const before = shown(list, shifts);
  spreadUnits(list, shifts, OPT);
  shown(list, shifts).forEach((p, i) => assert.ok(Math.hypot(p.x - before[i]!.x, p.y - before[i]!.y) < 0.004, 'keine zappelnden Figuren'));
  const alone = new Map<string, UnitShift>([['u0', [0.8, 0]]]);
  for (let i = 0; i < 30; i++) spreadUnits([unit('u0', 10, 10, false)], alone, OPT);
  assert.ok(Math.abs(alone.get('u0')![0]) < 0.05);
});

test('Abstand: Angreifer reihen sich an der Wand auf statt weit dahinter', () => {
  const target = { building_type: 'town_hall', gx: 10, gy: 10 };
  const list = Array.from({ length: 7 }, (_, i): SpacedUnit => ({ ...unit(`u${i}`, 9.5, 12), gap: 0.8, target }));
  const shifts = new Map<string, UnitShift>();
  for (let i = 0; i < 8; i++) spreadUnits(list, shifts, { maxShift: 1.6, settledStep: 0.03, blocks: [target] });
  const p = shown(list, shifts);
  for (const q of p) {
    const e = footprintAim(target.building_type, target.gx, target.gy, q.x, q.y);
    assert.ok(Math.hypot(q.x - e.x, q.y - e.y) < 1.8, 'nah genug für den Hieb');
  }
  assert.ok(closest(p) > 0.55, `kleinster Abstand ${closest(p)}`);
});

test('Abstand: Reiterinnen brauchen mehr Platz als Fußsoldaten, auch gemischt an einer Wand', () => {
  const target = { building_type: 'town_hall', gx: 10, gy: 10 };
  const at = (gap: number) => (_: unknown, i: number): SpacedUnit => ({ ...unit(`${gap}-${i}`, 9.5, 12), gap, target });
  const riders = Array.from({ length: 5 }, at(1.28));
  const list = [...riders, ...Array.from({ length: 4 }, at(0.8))];
  const shifts = new Map<string, UnitShift>();
  for (let i = 0; i < 8; i++) spreadUnits(list, shifts, { maxShift: 1.6, settledStep: 0.03, blocks: [target] });
  const all = closest(shown(list, shifts));
  const own = closest(shown(riders, shifts));
  assert.ok(all > 0.5, `kleinster Abstand ${all}`);
  assert.ok(own > 0.7, `kleinster Abstand unter Reiterinnen ${own}`);
});

test('Abstand: gefallene Einheiten werden vergessen', () => {
  const shifts = new Map<string, UnitShift>();
  spreadUnits([unit('a', 1, 1), unit('b', 1, 1)], shifts, OPT);
  spreadUnits([unit('a', 1, 1)], shifts, OPT);
  assert.deepEqual([...shifts.keys()], ['a']);
});
