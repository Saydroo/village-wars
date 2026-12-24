import { BlendMode, FilterMode, MipmapMode, Skia, type SkCanvas, type SkColorFilter, type SkImage, type SkPaint } from '@shopify/react-native-skia';
import type { UnitFacing } from '@village-wars/shared';
import { box, ink } from './battleWeapons';
import { LOOK, drawBlow, drawFigure, drawMended, stepUnits, type SceneUnit, type Walker } from './battleUnits';
import type { UnitSheets } from './unitSheets';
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
export interface ArenaKit { floor: SkImage; w: number; h: number; top: number; fires: readonly (readonly number[])[]; icons: Record<number, SkImage> }
export interface ArenaMemory { walkers: Record<string, Walker>; born: Record<string, number>; bars: Record<string, HpBar>; view: View | null; last: number; paint?: SkPaint; foe?: SkColorFilter }

/** Feldmaß des Servers → Kampfplatz: Weg etwas kürzer, Reihen etwas breiter, damit man die Figuren einzeln sieht. */
const ALONG = 0.7;
const ACROSS = 1.35;
export function toArena(x: number, y: number): readonly [number, number] {
  const a = (x - 12) * ALONG;
  const b = (y - 12) * ACROSS;
  return [(a + b) * 32, (b - a) * 16];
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

/** Überzug für Gegner: nur die blauen Flächen werden rot (Deckung = Blau minus Rot), Gesicht, Stahl und Gold bleiben. */
const FOE = [0, 0, 1.12, 0, 0, 0, 0.45, 0, 0, 0, 0, 0, 0.33, 0, 0, -2.7, 0, 2.7, 1, -1.12];
const FIRE: Rgba = rgba('#FF9A3C');
const GATE: Rgba = rgba('#B27BFF');
const SHADOW: Rgba = rgba('#00000044');
const EDGE: Rgba = rgba('#160F30');
const POP_MS = 320;

export function drawArena(
  canvas: SkCanvas, kit: ArenaKit, units: ArenaUnit[], sheets: UnitSheets, mem: ArenaMemory, goal: View, w: number, h: number, t: number, calm: boolean,
): void {
  'worklet';
  const paint = (mem.paint ??= Skia.Paint());
  paint.setAntiAlias(true);
  const dt = Math.min(100, t - mem.last);
  mem.last = t;
  // Kamera zieht weich nach; der erste Durchlauf steht sofort.
  const v = (mem.view ??= { ...goal });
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

  // Feuerschein und Portal atmen, Funken steigen auf.
  const time = calm ? 0 : t;
  paint.setBlendMode(BlendMode.Plus);
  for (let i = 0; i < kit.fires.length; i++) {
    const [fx, fy] = kit.fires[i]! as readonly [number, number];
    const gate = i >= kit.fires.length - 2;
    const c = gate ? GATE : FIRE;
    const f = 1 + 0.1 * Math.sin(time / (gate ? 620 : 95) + i * 2.1) + (gate ? 0 : 0.06 * Math.sin(time / 41 + i));
    const r = (gate ? 62 : 34) * f;
    for (let j = 0; j < 3; j++) canvas.drawCircle(fx, fy, r * (1 - j * 0.3), ink(paint, c, gate ? 0.06 : 0.075));
    for (let j = 0; j < 4 && !calm; j++) {
      const p = (t / (gate ? 2600 : 1500) + j / 4 + i * 0.37) % 1;
      canvas.drawCircle(fx + Math.sin(p * 7 + j * 2.4 + i) * (gate ? 34 : 9), fy + (gate ? 46 : 2) - p * (gate ? 96 : 52), 2.3 * (1 - p * 0.6), ink(paint, c, 0.9 * (1 - p)));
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
