import type { BattleBuilding, BattleState, BattleUnit } from '../types/combat';
import { footprintAim, footprintBounds } from './footprints';

/**
 * Wegsuche der Angreifer. Je Einheitentyp gibt es eine WEGKARTE: für jede Kachel die
 * Kosten bis zu einer Stelle, von der aus ein passendes Gebäude in Reichweite ist.
 * Laufen kostet die Strecke, eine stehende Mauer zusätzlich die Zeit zum Durchbrechen
 * (als Laufstrecke gerechnet, gewichtet mit combat.wall_breach_weight: Ein langer Umweg
 * unter Beschuss ist schlechter als ein kurzer Durchbruch). Einheiten nehmen dadurch offene Wege und erreichbare
 * Gebäude zuerst und schlagen nur dann eine Mauer ein, wenn sich das lohnt.
 *
 * Alle Einheiten eines Typs teilen eine Karte; neu gerechnet wird nur, wenn ein Gebäude
 * fällt oder eine Einheit dazukommt. Nur Mauern sind Hindernisse (durch die übrigen
 * Gebäude laufen Einheiten wie bisher). Hängt allein vom Kampf-Zustand ab, also
 * deterministisch: feste Reihenfolge, Gleichstand gewinnt die kleinere Kachelnummer.
 */

const EPS = 1e-9;
/** Freier Rand um das Dorf, damit ein Weg außen herum führen kann (Kacheln). */
const MARGIN = 2;
/** So viele Kacheln schaut eine Einheit auf ihrem Weg voraus, um Ecken gerade abzukürzen. */
const LOOKAHEAD = 12;
/** Nachbarkacheln: erst gerade, dann schräg. */
const DIRS: ReadonlyArray<readonly [number, number, number]> = [
  [1, 0, 1], [-1, 0, 1], [0, 1, 1], [0, -1, 1],
  [1, 1, Math.SQRT2], [1, -1, Math.SQRT2], [-1, 1, Math.SQRT2], [-1, -1, Math.SQRT2],
];

interface Field {
  cost: Float64Array;
  /** Nächste Kachel auf dem Weg (-1 = am Ziel). */
  next: Int32Array;
  /** Index des Zielgebäudes in state.buildings (-1 = keins erreichbar). */
  goal: Int32Array;
}

export interface Nav {
  version: string;
  x0: number;
  y0: number;
  w: number;
  h: number;
  /** Index der stehenden Mauer je Kachel in state.buildings, sonst -1. */
  walls: Int32Array;
  hasWalls: boolean;
  fields: Map<string, Field>;
}

/** Nächster Schritt: ein Gebäude ansteuern bzw. angreifen ODER nur zu einem Wegpunkt laufen. */
export type PathStep = { target: BattleBuilding } | { via: { x: number; y: number } };

const navs = new WeakMap<BattleState, Nav>();

/** Karte der stehenden Mauern; bleibt gleich, bis ein Gebäude fällt oder eine Einheit dazukommt. */
export function navOf(state: BattleState): Nav {
  let alive = 0;
  for (const b of state.buildings) if (b.alive) alive++;
  const version = `${alive}|${state.units.length}`;
  const old = navs.get(state);
  if (old && old.version === version) return old;

  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const b of state.buildings) {
    const f = footprintBounds(b.building_type, b.gx, b.gy);
    x0 = Math.min(x0, f.minX); y0 = Math.min(y0, f.minY);
    x1 = Math.max(x1, f.maxX); y1 = Math.max(y1, f.maxY);
  }
  if (x0 > x1) x0 = y0 = x1 = y1 = 0;
  x0 = Math.floor(x0) - MARGIN; y0 = Math.floor(y0) - MARGIN;
  const w = Math.ceil(x1) + MARGIN - x0;
  const h = Math.ceil(y1) + MARGIN - y0;
  const walls = new Int32Array(w * h).fill(-1);
  let hasWalls = false;
  state.buildings.forEach((b, i) => {
    if (!b.alive || b.category !== 'wall') return;
    walls[(Math.floor(b.gy) - y0) * w + Math.floor(b.gx) - x0] = i;
    hasWalls = true;
  });
  const nav: Nav = { version, x0, y0, w, h, walls, hasWalls, fields: new Map() };
  navs.set(state, nav);
  return nav;
}

/** Kachel unter (x,y); außerhalb der Karte die nächste Randkachel (dort stehen nie Mauern). */
function tileAt(nav: Nav, x: number, y: number): number {
  const tx = Math.min(Math.max(Math.floor(x) - nav.x0, 0), nav.w - 1);
  const ty = Math.min(Math.max(Math.floor(y) - nav.y0, 0), nav.h - 1);
  return ty * nav.w + tx;
}

function centerOf(nav: Nav, t: number): { x: number; y: number } {
  return { x: nav.x0 + (t % nav.w) + 0.5, y: nav.y0 + Math.floor(t / nav.w) + 0.5 };
}

/**
 * Ist die gerade Strecke frei von stehenden Mauern? Die Startkachel zählt nicht (eine
 * Einheit, die selbst in einer Mauerlücke steht, gilt nicht als blockiert); `ignore`
 * nimmt die Kachel der Mauer aus, die gerade das Ziel ist.
 */
export function lineIsFree(nav: Nav, ax: number, ay: number, bx: number, by: number, ignore = -1): boolean {
  if (!nav.hasWalls) return true;
  const dx = bx - ax;
  const dy = by - ay;
  const len = Math.sqrt(dx * dx + dy * dy);
  if (len < EPS) return true;
  const steps = Math.max(1, Math.ceil(len * 4));
  const sx = Math.floor(ax), sy = Math.floor(ay);
  for (let i = 0; i <= steps; i++) {
    const x = Math.floor(ax + (dx * i) / steps);
    const y = Math.floor(ay + (dy * i) / steps);
    if ((x === sx && y === sy) || x < nav.x0 || y < nav.y0 || x >= nav.x0 + nav.w || y >= nav.y0 + nav.h) continue;
    const t = (y - nav.y0) * nav.w + x - nav.x0;
    if (t !== ignore && nav.walls[t]! >= 0) return false;
  }
  return true;
}

/** Freie Bahn bis zu der Stelle, an der die Einheit stehen bleibt und angreift? */
function reachesStraight(nav: Nav, u: BattleUnit, b: BattleBuilding, ignore = -1): boolean {
  const aim = footprintAim(b.building_type, b.gx, b.gy, u.x, u.y);
  const dx = aim.x - u.x;
  const dy = aim.y - u.y;
  const d = Math.sqrt(dx * dx + dy * dy);
  if (d <= u.range + EPS) return true;
  const f = (d - u.range) / d;
  return lineIsFree(nav, u.x, u.y, u.x + dx * f, u.y + dy * f, ignore);
}

/** Wegkarte vom Ziel aus aufbauen (Dijkstra mit Binärheap, sortiert nach Kosten, dann Kachel). */
function buildField(nav: Nav, state: BattleState, range: number, isGoal: (b: BattleBuilding) => boolean, breach: (b: BattleBuilding) => number): Field {
  const size = nav.w * nav.h;
  const cost = new Float64Array(size).fill(Infinity);
  const next = new Int32Array(size).fill(-1);
  const goal = new Int32Array(size).fill(-1);
  const toGoal = new Float64Array(size).fill(Infinity);
  const heap: number[] = [];
  const key: number[] = [];
  const less = (a: number, b: number): boolean => key[a]! < key[b]! || (key[a] === key[b] && heap[a]! < heap[b]!);
  const swap = (a: number, b: number): void => {
    [heap[a], heap[b]] = [heap[b]!, heap[a]!];
    [key[a], key[b]] = [key[b]!, key[a]!];
  };
  const push = (t: number, k: number): void => {
    let i = heap.push(t) - 1;
    key.push(k);
    for (let p = (i - 1) >> 1; i > 0 && less(i, p); i = p, p = (i - 1) >> 1) swap(i, p);
  };
  const pop = (): number => {
    const top = heap[0]!;
    const t = heap.pop()!;
    const k = key.pop()!;
    if (heap.length > 0) {
      heap[0] = t;
      key[0] = k;
      for (let i = 0; ; ) {
        const l = 2 * i + 1;
        const m = l + 1 < heap.length && less(l + 1, l) ? l + 1 : l;
        if (m >= heap.length || !less(m, i)) break;
        swap(i, m);
        i = m;
      }
    }
    return top;
  };

  // Ziele: alle Kacheln, von deren Mitte aus ein passendes Gebäude in Reichweite ist.
  state.buildings.forEach((b, i) => {
    if (!b.alive || !isGoal(b)) return;
    const f = footprintBounds(b.building_type, b.gx, b.gy);
    const r = Math.ceil(range);
    for (let y = Math.max(f.minY - r, nav.y0); y < Math.min(f.maxY + r, nav.y0 + nav.h); y++) {
      for (let x = Math.max(f.minX - r, nav.x0); x < Math.min(f.maxX + r, nav.x0 + nav.w); x++) {
        const aim = footprintAim(b.building_type, b.gx, b.gy, x + 0.5, y + 0.5);
        const d = Math.sqrt((aim.x - x - 0.5) ** 2 + (aim.y - y - 0.5) ** 2);
        const t = (y - nav.y0) * nav.w + x - nav.x0;
        if (d > range + EPS || d >= toGoal[t]!) continue;
        toGoal[t] = d;
        goal[t] = i;
        cost[t] = 0;
      }
    }
  });
  for (let t = 0; t < size; t++) if (cost[t] === 0) push(t, 0);

  const done = new Uint8Array(size);
  while (heap.length > 0) {
    const n = pop();
    if (done[n]) continue;
    done[n] = 1;
    const nx = n % nav.w;
    const ny = Math.floor(n / nav.w);
    const wall = nav.walls[n]!;
    const enter = cost[n]! + (wall >= 0 ? breach(state.buildings[wall]!) : 0);
    for (const [dx, dy, len] of DIRS) {
      const x = nx + dx;
      const y = ny + dy;
      if (x < 0 || y < 0 || x >= nav.w || y >= nav.h) continue;
      const t = y * nav.w + x;
      if (done[t]) continue;
      // Schräg nur, wenn keine der vier beteiligten Kacheln eine Mauer trägt (kein Durchschlüpfen an Ecken).
      if (dx !== 0 && dy !== 0 && (wall >= 0 || nav.walls[t]! >= 0 || nav.walls[ny * nav.w + x]! >= 0 || nav.walls[y * nav.w + nx]! >= 0)) continue;
      const c = enter + len;
      if (c >= cost[t]! - EPS) continue;
      cost[t] = c;
      next[t] = n;
      goal[t] = goal[n]!;
      push(t, c);
    }
  }
  return { cost, next, goal };
}

/**
 * Nächster Schritt einer Einheit zu einem Gebäude, das `isGoal` erfüllt; `nearest` ist das
 * davon nächstgelegene (Luftlinie). null, wenn nichts erreichbar ist.
 * `kind` unterscheidet die Wegkarten verschiedener Zielarten desselben Einheitentyps.
 */
export function planStep(
  state: BattleState,
  nav: Nav,
  u: BattleUnit,
  nearest: BattleBuilding,
  kind: string,
  isGoal: (b: BattleBuilding) => boolean,
  speed: number,
): PathStep | null {
  // Freie Bahn zum nächsten Gebäude: Kürzer geht es nicht.
  if (reachesStraight(nav, u, nearest)) return { target: nearest };

  const id = `${u.unit_type}|${kind}`;
  let field = nav.fields.get(id);
  if (!field) {
    // Die ganze Truppe schlägt gemeinsam zu: Je mehr Schaden auf dem Feld ist, desto schneller fällt eine Mauer.
    let force = 0;
    for (const o of state.units) if (o.alive) force += o.wall_dps ?? o.dps;
    const perTile = (speed * state.wall_breach_weight) / Math.max(force, 0.1);
    field = buildField(nav, state, u.range, isGoal, (b) => b.hp * perTile);
    nav.fields.set(id, field);
  }

  const start = tileAt(nav, u.x, u.y);
  const goal = field.goal[start]!;
  if (goal < 0) return null;
  const building = state.buildings[goal]!;
  if (building.alive && reachesStraight(nav, u, building)) return { target: building };

  // Dem Weg folgen, soweit er in gerader Linie frei ist; vor einer Mauer anhalten und sie einschlagen.
  let t = start;
  let via: { x: number; y: number } | null = null;
  for (let i = 0; i < LOOKAHEAD; i++) {
    const n = field.next[t]!;
    if (n < 0) break;
    const wall = nav.walls[n]!;
    if (wall >= 0) {
      const w = state.buildings[wall]!;
      if (w.alive && reachesStraight(nav, u, w, n)) return { target: w };
      break;
    }
    const c = centerOf(nav, n);
    if (!lineIsFree(nav, u.x, u.y, c.x, c.y)) break;
    via = c;
    t = n;
  }
  if (via) return { via };
  // Eng an einer Mauerecke: erst in die Mitte der eigenen Kachel, dann weiter.
  const own = centerOf(nav, start);
  if (Math.abs(own.x - u.x) > 1e-6 || Math.abs(own.y - u.y) > 1e-6) return { via: own };
  const n = field.next[start]!;
  return n < 0 ? { target: building } : { via: centerOf(nav, n) };
}
