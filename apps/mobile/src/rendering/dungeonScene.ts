import { BlendMode, FilterMode, MipmapMode, Skia, type SkCanvas, type SkColorFilter, type SkImage, type SkPaint, type SkPath } from '@shopify/react-native-skia';
import { spreadUnits, type DungeonReplay, type UnitFacing, type UnitShift } from '@village-wars/shared';
import { box, ink } from './battleWeapons';
import { FALL_MS, LOOK, drawBlow, drawFigure, drawMended, stepUnits, type SceneUnit, type Walker } from './battleUnits';
import { unitRoom, type UnitSheets } from './unitSheets';
import { drawHpBar, type HpBar } from './hpBar';
import { rgba, type Rgba } from './effects/battleFx';

/**
 * DUNGEON-KAMPF: dieselben Figuren wie im normalen Kampf, hier auf dem Kampfplatz in der
 * Höhle (dungeon_arena.py). Die eigene Armee kommt vorn links herauf, die Gegner hinten rechts
 * aus dem Portal; die Kamera fährt mit. Reine Optik, den Kampf rechnet der Server.
 */

/** Einheit mit Größe (Boss) und Waffensymbol für Typen ohne eigene Figur. */
export interface ArenaUnit extends SceneUnit { size: number; icon: number }
/** Kamera: Bildmitte in Weltpixeln ab Bodenmitte. */
export interface View { x: number; y: number; zoom: number }
export interface ArenaKit { floor: SkImage; w: number; h: number; top: number; fires: readonly (readonly number[])[]; gate: readonly [number, number, number]; icons: Record<number, SkImage> }
export interface ArenaMemory { walkers: Record<string, Walker>; born: Record<string, number>; bars: Record<string, HpBar>; view: View | null; last: number; paint?: SkPaint; foe?: SkColorFilter; swirl?: SkPath[] }

/**
 * Feldmaß des Servers → Kampfplatz. Der Weg von der Treppe zum Tor läuft steil nach oben, so nutzt der Kampf
 * den hohen Schirm; die Reihen stehen quer dazu weit auseinander (dieselbe Achse hat dungeon_arena.py).
 */
const ALONG = [20.8, -18.7] as const;
const ACROSS = [54, 15] as const;
export function toArena(x: number, y: number): readonly [number, number] {
  const a = x - 12;
  const b = y - 12;
  return [a * ALONG[0] + b * ACROSS[0], a * ALONG[1] + b * ACROSS[1]];
}

/** Blickrichtung, die am besten zu dieser Bewegung auf dem Schirm passt. */
export function facingFor(dx: number, dy: number, before: UnitFacing): UnitFacing {
  if (Math.abs(dx) + Math.abs(dy) < 0.5) return before;
  let best = before;
  let most = -Infinity;
  for (const f of Object.keys(LOOK) as UnitFacing[]) {
    // Kleiner Vorteil für die bisherige Richtung, sonst zappelt die Figur an der Grenze.
    const p = LOOK[f][0] * dx + LOOK[f][1] * dy + (f === before ? 0.12 * Math.hypot(dx, dy) : 0);
    if (p > most) { most = p; best = f; }
  }
  return best;
}

/** So viel Abstand hält jede Figur auf dem Schirm zur Seite (Weltpixel), damit man jede einzeln sieht. */
const GAP = 60;
/** Bei großen Armeen reicht der Platz nicht für alle: Abstand = CROWD / Wurzel(Anzahl). */
const CROWD = 320;
/** In der Tiefe steht man um diesen Faktor enger. Weiter als die Schrägsicht verlangt (2), damit Köpfe und Waffen der hinteren Reihe frei bleiben. */
const DEPTH = 1.15;
/** Der Boden ist eine gedrehte Ellipse (R, LANG und DREH in dungeon_arena.py). So weit außen (1 = Kante) steht höchstens jemand. */
const FLOOR = { r: 6.2, long: 1.5, cos: Math.cos((15.85 * Math.PI) / 180), sin: Math.sin((15.85 * Math.PI) / 180), edge: 0.86 } as const;
/** Platz um eine vordere Feuerschale (halbe Breite, halbe Höhe) und ihre Mitte unter der Flamme: sonst stünde jemand darauf. */
const BOWL = { w: 36, h: 44, below: 22 } as const;
/** So weit rutscht eine Figur im Hieb höchstens je Meldung, sonst bricht der Hieb ab (stepUnits). */
const SETTLED_STEP = 1.4;
const BOSS_SIZE = 2;

/** Abstand von der Bodenmitte, 1 = Kante. */
function toEdge(x: number, y: number): number {
  const gx = y / 32 - x / 64;
  const gy = y / 32 + x / 64;
  return Math.hypot((gx * FLOOR.cos + gy * FLOOR.sin) / (FLOOR.r * FLOOR.long), (gy * FLOOR.cos - gx * FLOOR.sin) / FLOOR.r);
}

/** Hält eine auseinandergerückte Figur auf dem Boden und neben den vorderen Feuerschalen. */
function keepOnFloor(x: number, y: number, allowed: number, fires: ArenaKit['fires']): readonly [number, number] {
  for (const f of fires) {
    if (f[1]! < 0) continue;
    const dx = (x - f[0]!) / BOWL.w;
    const dy = (y - f[1]! - BOWL.below) / BOWL.h;
    const far = Math.hypot(dx, dy);
    if (far >= 1) continue;
    x = f[0]! + (far < 1e-3 ? 0 : dx / far) * BOWL.w;
    y = f[1]! + BOWL.below + (far < 1e-3 ? -1 : dy / far) * BOWL.h;
  }
  const k = Math.min(1, allowed / Math.max(1e-6, toEdge(x, y)));
  return [x * k, y * k];
}

type Listed = DungeonReplay['frames'][number]['units'];
/** Aufstellung zwischen zwei Meldungen: Einheiten, ihr echter Ort und ihr Versatz. */
export interface Troops { known: Map<string, ArenaUnit>; raw: Map<string, readonly [number, number]>; shifts: Map<string, UnitShift> }
export interface Orders {
  /** Heilerinnen: Sie zielen auf Verletzte der eigenen Seite statt auf den nächsten Gegner. */
  healers: ReadonlySet<string>;
  patients: ReadonlyMap<string, string> | null;
  /** Siegerseite im letzten Bild, sonst null. */
  winner: 'player' | 'enemy' | null;
  boss: boolean;
  fires: ArenaKit['fires'];
  now: number;
  look: (type: string, own: boolean) => Pick<ArenaUnit, 'icon' | 'bar' | 'body' | 'head' | 'outline'>;
}

/** Eine Meldung der Aufzeichnung (JS-Thread): Ort, Blick und Bewegung jeder Einheit, dicht stehende rücken auseinander. */
export function placeArena(troops: Troops, list: Listed, { healers, patients, winner, boss, fires, now, look }: Orders): ArenaUnit[] {
  const { known, raw, shifts } = troops;
  const places = new Map(list.map((u) => [u.id, toArena(u.x, u.y)] as const));
  const settled = new Set<string>();
  for (const r of list) {
    const [x, y] = places.get(r.id)!;
    const old = known.get(r.id);
    const was = raw.get(r.id);
    raw.set(r.id, [x, y]);
    let foe = '';
    let near = Infinity;
    for (const o of list) {
      if (o.side === r.side) continue;
      const d = (o.x - r.x) ** 2 + (o.y - r.y) ** 2;
      if (d < near) { near = d; foe = o.id; }
    }
    const patient = patients?.get(r.id) ?? '';
    const heals = healers.has(r.unit_type);
    if (heals) foe = patient;
    const dx = was ? x - was[0] : 0;
    const dy = was ? y - was[1] : 0;
    const moved = Math.hypot(dx, dy) > 0.8;
    if (!moved) settled.add(r.id);
    const to = foe ? places.get(foe)! : null;
    const own = r.side === 'player';
    const side = old?.facing ?? (own ? 'az135' : 'az45');
    known.set(r.id, {
      id: r.id, type: r.unit_type, x, y, depth: y, ratio: r.hp, foe, ally: winner || heals ? '' : patient, aim: null, fell: null, defender: !own,
      facing: moved ? facingFor(dx, dy, side) : to ? facingFor(to[0] - x, to[1] - y, side) : side,
      anim: winner ? (r.side === winner ? 'victory' : 'idle') : moved || !old ? 'walk' : foe ? 'attack' : 'idle',
      phase: old?.phase ?? known.size % 10, size: boss && !own ? BOSS_SIZE : 1, ...look(r.unit_type, own),
    });
  }
  const space = Math.min(GAP, CROWD / Math.sqrt(list.length));
  spreadUnits(
    list.map((u) => ({ id: u.id, x: places.get(u.id)![0], y: places.get(u.id)![1] * DEPTH, gap: known.get(u.id)!.size * space * unitRoom(u.unit_type), settled: settled.has(u.id) })),
    shifts,
    { settledStep: SETTLED_STEP },
  );
  for (const r of list) {
    const u = known.get(r.id)!;
    const s = shifts.get(r.id)!;
    const [x, y] = keepOnFloor(u.x + s[0], u.y + s[1] / DEPTH, Math.max(FLOOR.edge, toEdge(u.x, u.y)), fires);
    s[0] = x - u.x;
    s[1] = (y - u.y) * DEPTH;
    u.x = x;
    u.y = y;
    u.depth = y;
  }
  for (const [id, u] of known) {
    if (places.has(id)) continue;
    if (u.fell === null) known.set(id, { ...u, fell: now, anim: 'death', ratio: 0 });
    else if (now - u.fell > FALL_MS) known.delete(id);
  }
  return [...known.values()].sort((a, b) => a.depth - b.depth);
}

/** Kamera: alle Einheiten im Bild, so nah wie möglich. Der Kampf sitzt etwas unter der Mitte, darüber sieht man Höhle und Tor. */
export function frameArena(units: readonly ArenaUnit[], width: number, height: number): View {
  let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
  for (const u of units) {
    const half = 32 * u.size * unitRoom(u.type);   // Katapult und Pferd sind breiter
    x0 = Math.min(x0, u.x - half); x1 = Math.max(x1, u.x + half);
    y0 = Math.min(y0, u.y - 58 * u.size); y1 = Math.max(y1, u.y + 12);
  }
  const zoom = Math.max(0.78, Math.min(1.2, width / (x1 - x0 + 16), (height * 0.72) / (y1 - y0 + 24)));
  return { x: (x0 + x1) / 2, y: (y0 + y1) / 2 - 95 / zoom, zoom };
}

/** Überzug für Gegner: nur die blauen Flächen werden rot (Deckung = Blau minus Rot), Gesicht, Stahl und Gold bleiben. */
const FOE = [0, 0, 1.12, 0, 0, 0, 0.45, 0, 0, 0, 0, 0, 0.33, 0, 0, -2.7, 0, 2.7, 1, -1.12];
const FIRE: Rgba = rgba('#FF9A3C');
const GATE: Rgba = rgba('#B27BFF');
const VIOLET: Rgba = rgba('#7A3FE0');
const LILAC: Rgba = rgba('#AE78FF');
const PALE: Rgba = rgba('#E9D8FF');
/** Lagen der Spirale im Tor: Arme, Innen- und Außenradius (Anteil), Windung (rad), halbe Breite, Grad je Sekunde. */
const SWIRL = [[5, 0.12, 0.88, 2.6, 0.125, -24], [4, 0.15, 0.94, 3.6, 0.062, -52], [3, 0.06, 0.45, 4, 0.05, -92]] as const;
const SHADOW: Rgba = rgba('#00000044');
const EDGE: Rgba = rgba('#160F30');
const POP_MS = 320;

/** Offenes Tor: drei Lagen Spiralarme drehen sich verschieden schnell um einen hellen Kern (Pfade einmal gebaut). */
function drawSwirl(canvas: SkCanvas, paint: SkPaint, mem: ArenaMemory, gate: ArenaKit['gate'], time: number): void {
  'worklet';
  const r = gate[2];
  const layers = (mem.swirl ??= SWIRL.map(([arms, r0, r1, turn, wide]) => {
    const path = Skia.PathBuilder.Make();
    for (let k = 0; k < arms; k++) {
      for (let i = 0; i < 50; i++) {
        const back = i >= 25;
        const p = (back ? 49 - i : i) / 24;
        const a = (2 * Math.PI * k) / arms + turn * p;
        const far = r * (r0 + (r1 - r0) * p + (back ? -1 : 1) * wide * Math.sin(Math.PI * Math.pow(0.06 + 0.94 * p, 0.8)) ** 0.75);
        if (i === 0) path.moveTo(far * Math.cos(a), far * Math.sin(a));
        else path.lineTo(far * Math.cos(a), far * Math.sin(a));
      }
      path.close();
    }
    return path.build();
  }));
  const colors = [VIOLET, LILAC, PALE];
  canvas.save();
  canvas.translate(gate[0], gate[1]);
  for (let i = 0; i < layers.length; i++) {
    canvas.save();
    canvas.rotate(((time / 1000) * SWIRL[i]![5]) % 360, 0, 0);
    if (i === 2) canvas.drawCircle(0, 0, r * 0.25, ink(paint, LILAC, 1));
    canvas.drawPath(layers[i]!, ink(paint, colors[i]!, 1));
    canvas.restore();
  }
  canvas.drawCircle(0, 0, r * (0.14 + 0.012 * Math.sin(time / 420)), ink(paint, PALE, 1));
  canvas.restore();
}

export function drawArena(
  canvas: SkCanvas, kit: ArenaKit, units: ArenaUnit[], sheets: UnitSheets, mem: ArenaMemory, goal: View, w: number, h: number, t: number, calm: boolean,
): void {
  'worklet';
  const paint = (mem.paint ??= Skia.Paint());
  paint.setAntiAlias(true);
  const dt = Math.min(100, t - mem.last);
  mem.last = t;
  // Kamera beginnt am Tor, aus dem die Gegner kommen, und zieht dann weich nach.
  const v = (mem.view ??= calm ? { ...goal } : { x: kit.gate[0] * 0.7, y: kit.gate[1] * 0.75, zoom: 0.9 });
  const k = calm ? 1 : 1 - Math.exp(-dt / 650);
  v.x += (goal.x - v.x) * k;
  v.y += (goal.y - v.y) * k;
  v.zoom += (goal.zoom - v.zoom) * k;
  const z = Math.max(v.zoom, w / kit.w, h / kit.h);
  // Der Bildrand bleibt immer außerhalb des Schirms.
  const cx = Math.max(-kit.w / 2 + w / 2 / z, Math.min(kit.w / 2 - w / 2 / z, v.x));
  const cy = Math.max(-kit.top + h / 2 / z, Math.min(kit.h - kit.top - h / 2 / z, v.y));

  canvas.save();
  canvas.translate(w / 2, h / 2);
  canvas.scale(z, z);
  canvas.translate(-cx, -cy);
  paint.setAlphaf(1);
  canvas.drawImageRectOptions(kit.floor, box(0, 0, kit.floor.width(), kit.floor.height()), box(-kit.w / 2, -kit.top, kit.w, kit.h), FilterMode.Linear, MipmapMode.None, paint);

  const time = calm ? 0 : t;
  drawSwirl(canvas, paint, mem, kit.gate, time);
  // Feuerschein und Tor atmen, Funken steigen auf.
  paint.setBlendMode(BlendMode.Plus);
  for (let i = -1; i < kit.fires.length; i++) {
    const gate = i < 0;
    const [fx, fy] = gate ? kit.gate : (kit.fires[i]! as readonly [number, number]);
    const c = gate ? GATE : FIRE;
    const f = 1 + 0.1 * Math.sin(time / (gate ? 620 : 95) + i * 2.1) + (gate ? 0 : 0.06 * Math.sin(time / 41 + i));
    const r = (gate ? kit.gate[2] * 1.5 : 34) * f;
    for (let j = 0; j < 3; j++) canvas.drawCircle(fx, fy, r * (1 - j * 0.3), ink(paint, c, gate ? 0.06 : 0.075));
    for (let j = 0; j < (gate ? 7 : 4) && !calm; j++) {
      const p = (t / (gate ? 2600 : 1500) + j / (gate ? 7 : 4) + i * 0.37) % 1;
      canvas.drawCircle(fx + Math.sin(p * 7 + j * 2.4 + i) * (gate ? 52 : 9), fy + (gate ? 58 : 2) - p * (gate ? 130 : 52), 2.3 * (1 - p * 0.6), ink(paint, c, 0.9 * (1 - p)));
    }
  }
  paint.setBlendMode(BlendMode.SrcOver);

  stepUnits(units, mem.walkers, sheets, t);
  for (let i = 0; i < units.length; i++) {
    const u = units[i]!;
    const walker = mem.walkers[u.id];
    if (!walker) continue;
    const born = (mem.born[u.id] ??= t + (calm ? -POP_MS : (i % 12) * 28));
    const pop = Math.max(0, Math.min(1, (t - born) / POP_MS));
    if (pop <= 0) continue;
    const s = u.size * (pop + 0.35 * Math.sin(pop * Math.PI));
    canvas.save();
    canvas.translate(walker.x, walker.y);
    canvas.scale(s, s);
    drawMended(canvas, paint, u, walker, t, false);
    const drawn = drawFigure(canvas, paint, u, walker, sheets, t);
    if (drawn && u.defender) {
      paint.setColorFilter((mem.foe ??= Skia.ColorFilter.MakeMatrix(FOE)));
      drawFigure(canvas, paint, u, walker, sheets, t);
      paint.setColorFilter(null);
    }
    drawMended(canvas, paint, u, walker, t, true);
    let top = drawn ? sheets[`${u.type}|${u.facing}`]!.top - 5 : -33;
    if (!drawn && u.fell === null) {
      // Noch keine eigene Figur: Wappenscheibe mit der Waffengattung, wippt beim Laufen.
      const hop = u.anim === 'walk' ? Math.abs(Math.sin(t / 130 + u.phase)) * 4 : u.anim === 'attack' ? Math.max(0, Math.sin(t / 150 + u.phase)) * 3 : 0;
      canvas.drawOval(box(-11, -3.5, 22, 8), ink(paint, SHADOW, 1));
      canvas.translate(0, -hop);
      canvas.drawCircle(0, -13, 14.2, ink(paint, EDGE, 1));
      canvas.drawCircle(0, -13, 12.4, ink(paint, u.body, 1));
      const icon = kit.icons[u.icon];
      paint.setAlphaf(1);
      if (icon) canvas.drawImageRectOptions(icon, box(0, 0, icon.width(), icon.height()), box(-9.5, -22.5, 19, 19), FilterMode.Linear, MipmapMode.None, paint);
      top = -33;
    }
    if (u.fell === null && u.ratio < 1) drawHpBar(canvas, paint, mem.bars, u.id, u.ratio, 0, top, 18.4, 2.6, u.bar, t);
    canvas.restore();
  }
  for (const u of units) if (mem.walkers[u.id]) drawBlow(canvas, paint, mem.walkers[u.id]!, t);
  canvas.restore();
}
