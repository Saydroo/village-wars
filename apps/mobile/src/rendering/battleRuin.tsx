import React, { useEffect, useMemo } from 'react';
import { ClipOp, Skia, type SkCanvas, type SkPaint, type SkPath } from '@shopify/react-native-skia';
import { useSharedValue, type SharedValue } from 'react-native-reanimated';
import { footprintTiles, lerpColor, type BattleBuilding } from '@village-wars/shared';
import { BuildingSprite } from './buildingSprite';
import { useBuildingLevelSprites } from './humanBuildingAssets';
import { LOOK_BOUNDS, LOOK_ORIGIN, recordLook, type LiveLook } from './liveLook';
import { box, burst, ink } from './battleWeapons';
import type { VillageAnim } from './villageAnim';
import { RUIN_MS, rgba, type Rgba } from './effects/battleFx';

/**
 * ZERSTÖRUNG IM KAMPF: Das Gebäude ruckt, platzt in Bruchstücke, eine Staubwolke rollt
 * heraus, Trümmer fliegen — zurück bleibt eine Ruine im Thema der Stufe.
 *
 * Die Bruchstücke sind Ausschnitte des echten Gebäudebilds, die Ruinen Blender-Bilder
 * (ruine_anime.py), im Manifest als Typ `ruin_1` (Mauer) bis `ruin_4` (Rathaus). Alles
 * ergibt sich auf dem UI-Thread aus der Kampf-Uhr; Koordinaten relativ zum Fußpunkt.
 */

/** So lange ruckt das Gebäude, bevor es platzt. */
export const JOLT_MS = 110;
/** Fallbeschleunigung in px/ms². */
const G = 0.0012;

/** Farben je Stufe (ART_STYLE 2.8): Staub, Blitz der Explosion, Trümmer. */
const THEMES: readonly [dust: string, flash: string, ...bits: string[]][] = [
  ['#d8be98', '#ffb23e', '#8c5835', '#a86c3c', '#3068bc', '#d6cec1'],
  ['#cfc6b8', '#ffb23e', '#a39a8f', '#d6cfc3', '#3068bc', '#8c5835'],
  ['#c9c6c4', '#ffb23e', '#b4bac4', '#5e6472', '#3068bc', '#d9d4cc'],
  ['#bfd3e2', '#8debff', '#86e9ff', '#cfd5de', '#3068bc', '#f0be4e'],
  ['#e6ddcb', '#ffd24a', '#f0be4e', '#ece8e1', '#3068bc', '#ffdf8a'],
  ['#e6e9f5', '#ffd24a', '#f0eef6', '#f0be4e', '#3068bc', '#c9ccda'],
  ['#8f98b8', '#c9f6ff', '#5e6684', '#8e97b5', '#24448e', '#c9f6ff'],
  ['#ebd3a4', '#ffa63a', '#f3e3c4', '#f0be4e', '#3068bc', '#ffa63a'],
  ['#cfc4ee', '#b9a6ff', '#4b3fa8', '#ece7f6', '#f0be4e', '#5da8ff'],
  ['#eef0fa', '#bff4ff', '#f6f4fa', '#f0be4e', '#bff4ff', '#3068bc'],
];
interface Tones { dust: [edge: Rgba, base: Rgba, lit: Rgba]; flash: Rgba; bits: { fill: Rgba; edge: Rgba }[] }
const dark = (c: string, q: number) => rgba(lerpColor(c, '#2a2233', q));
const TONES = THEMES.map(([dust, flash, ...bits]): Tones => ({
  dust: [dark(dust, 0.5), rgba(dust), rgba(lerpColor(dust, '#ffffff', 0.55))],
  flash: rgba(flash),
  bits: bits.map((c) => ({ fill: rgba(c), edge: dark(c, 0.7) })),
}));
const WHITE: Rgba = [1, 1, 1, 1];

/** Was die Szene je Gebäude für seine Zerstörung kennt. */
export interface Wreck { ruin: string; size: number; tones: Tones; seed: number }

const ruinType = (type: string) => `ruin_${Math.min(4, footprintTiles(type)[0])}`;
const ruinLevel = (level: number) => Math.min(TONES.length, Math.max(1, level));

export function wreckOf(b: BattleBuilding): Wreck {
  const level = ruinLevel(b.level);
  return { ruin: `${ruinType(b.building_type)}|${level}`, size: Math.min(4, footprintTiles(b.building_type)[0]), tones: TONES[level - 1]!, seed: b.gx * 31 + b.gy * 17 + 1 };
}

/** Ruinen der vorkommenden Größen und Stufen; laden nebenher, damit der Kampf nicht darauf wartet. */
export function useRuinLooks(buildings: BattleBuilding[], anim: VillageAnim | null): SharedValue<Record<string, LiveLook>> {
  const out = useSharedValue<Record<string, LiveLook>>({});
  const wanted = useMemo(
    () => [...new Map(buildings.map((b) => [wreckOf(b).ruin, { building_type: ruinType(b.building_type), level: ruinLevel(b.level) }])).entries()],
    [buildings],
  );
  const sprites = useBuildingLevelSprites(useMemo(() => wanted.map(([, w]) => w), [wanted]));
  useEffect(() => {
    let alive = true;
    const looks = wanted.flatMap(([key, { building_type: type, level }]) => {
      const sprite = sprites(type, level);
      if (!sprite) return [];
      const element = (
        <BuildingSprite type={type} level={level} maxLevel={TONES.length} cx={LOOK_ORIGIN} cy={LOOK_ORIGIN} selected={false} isUpgrading={false} reduceEffects={!anim} sprite={sprite} />
      );
      return [recordLook(element, LOOK_BOUNDS, anim).then((l) => ({ key, ...l }))];
    });
    void Promise.all(looks).then((done) => {
      if (alive) out.value = Object.fromEntries(done.map((d) => [d.key, d.look]));
    });
    return () => {
      alive = false;
      for (const l of looks) void l.then((d) => d.dispose());
    };
  }, [wanted, sprites, anim, out]);
  return out;
}

interface Chunk { path: SkPath; x: number; y: number; vx: number; up: number; spin: number; t0: number; fall: number }
interface Bit { x: number; y: number; vx: number; up: number; w: number; h: number; spin: number; t0: number; fall: number; tone: number }
interface Puff { x: number; y: number; dx: number; dy: number; r: number; t0: number; life: number; front: boolean }
/** Ein laufender Einsturz: Zeitpunkt, Ort und alle Teile. */
export interface Blast { t0: number; x: number; y: number; wreck: Wreck; high: number; chunks: Chunk[]; bits: Bit[]; puffs: Puff[] }

/** Flugzeit, bis etwas von y mit Schwung nach oben auf dem Boden (land) aufkommt. */
function fallTime(y: number, up: number, land: number): number {
  'worklet';
  return (up + Math.sqrt(up * up + 2 * G * Math.max(0, land - y))) / G;
}

/** Einsturz würfeln (gleicher Platz = gleicher Ablauf). `area` = Bildfläche des Gebäudes, `calm` = „Effekte reduzieren". */
export function makeBlast(wreck: Wreck, area: readonly [number, number, number, number], x: number, y: number, t0: number, calm: boolean): Blast {
  'worklet';
  let s = wreck.seed;
  const rnd = (a: number, b: number) => {
    s = (s * 16807 + 11) % 2147483647;
    return a + ((s % 10007) / 10007) * (b - a);
  };
  const n = wreck.size;
  const [ax, ay, aw, ah] = area;
  const chunks: Chunk[] = [];
  const bits: Bit[] = [];
  const puffs: Puff[] = [];
  if (!calm) {
    // Bild in ein verzogenes Raster zerlegen.
    const k = n === 1 ? 2 : n === 4 ? 4 : 3;
    const grid: [number, number][] = [];
    for (let r = 0; r <= k; r++) {
      for (let c = 0; c <= k; c++) {
        const jx = c > 0 && c < k ? rnd(-0.26, 0.26) : 0;
        const jy = r > 0 && r < k ? rnd(-0.26, 0.26) : 0;
        grid.push([ax + ((c + jx) * aw) / k, ay + ((r + jy) * ah) / k]);
      }
    }
    for (let r = 0; r < k; r++) {
      for (let c = 0; c < k; c++) {
        const q = [grid[r * (k + 1) + c]!, grid[r * (k + 1) + c + 1]!, grid[(r + 1) * (k + 1) + c + 1]!, grid[(r + 1) * (k + 1) + c]!];
        const cx = (q[0]![0] + q[1]![0] + q[2]![0] + q[3]![0]) / 4;
        const cy = (q[0]![1] + q[1]![1] + q[2]![1] + q[3]![1]) / 4;
        const side = cx / (aw / 2);
        const up = rnd(0.05, 0.13) + 0.02 * n;
        const path = Skia.PathBuilder.Make().moveTo(q[0]![0], q[0]![1]).lineTo(q[1]![0], q[1]![1]).lineTo(q[2]![0], q[2]![1]).lineTo(q[3]![0], q[3]![1]).close().build();
        chunks.push({ path, x: cx, y: cy, vx: side * rnd(0.03, 0.07) + rnd(-0.015, 0.015), up, spin: (side < 0 ? -1 : 1) * rnd(0.03, 0.11), t0: JOLT_MS + rnd(0, 70) + (1 - r / k) * 50, fall: fallTime(cy, up, rnd(-4, 7) * n) });
      }
    }
    for (let i = 0; i < 2 + n * 6; i++) {
      const by = ay + ah * rnd(0.3, 0.75);
      const up = rnd(0.14, 0.3) + 0.03 * n;
      const flat = i % 2 === 0; // Bretter und Brocken im Wechsel
      const b = { x: aw * rnd(-0.2, 0.2), y: by, vx: rnd(-0.11, 0.11) * (0.6 + 0.2 * n), up, w: flat ? rnd(8, 13) : rnd(5, 8), h: flat ? 3.4 : rnd(4.5, 6.5), spin: rnd(-0.6, 0.6), t0: JOLT_MS + rnd(0, 120), tone: i % 4 };
      bits.push({ ...b, fall: fallTime(by, up, rnd(-9, 15) * n) });
    }
  }
  // Staub: ein Ring rollt am Boden nach außen, in der Mitte quillt eine Wolke hoch.
  const ring = (calm ? 3 : 4) + n * (calm ? 1 : 3);
  for (let i = 0; i < ring; i++) {
    const a = (i / ring) * 2 * Math.PI + rnd(-0.2, 0.2);
    const cos = Math.cos(a) * 32 * n;
    const sin = Math.sin(a) * 16 * n;
    puffs.push({ x: cos * 0.35, y: sin * 0.35 - 4, dx: cos * rnd(0.45, 0.75), dy: sin * rnd(0.45, 0.7) - rnd(2, 8), r: rnd(7, 10) + 3.6 * n, t0: JOLT_MS + rnd(-20, 130), life: rnd(800, 1300), front: sin > 0 });
  }
  for (let i = 0; i < n; i++) puffs.push({ x: aw * rnd(-0.16, 0.16), y: ay + ah * (0.72 - (0.3 * i) / n), dx: rnd(-8, 8), dy: -ah * rnd(0.12, 0.3), r: aw * rnd(0.19, 0.25), t0: JOLT_MS + i * 45, life: rnd(800, 1100), front: i % 2 === 0 });
  return { t0, x, y, wreck, high: ah, chunks, bits, puffs };
}

/** Speicher der Ausschnitte sofort freigeben. */
export function endBlast(b: Blast): void {
  'worklet';
  for (const c of b.chunks) c.path.dispose();
}

/** Jeder Ballen besteht aus vier Kugeln (Versatz x/y und Größe je Radius), damit er wie eine Wolke aussieht. */
const LOBES: readonly (readonly [number, number, number])[] = [[-0.58, 0.16, 0.58], [0.56, 0.2, 0.54], [0.2, -0.36, 0.6], [-0.24, -0.2, 0.68]];

/** Staubballen im Cel-Look: alle Umrisse, alle Schatten, alle Lichtseiten — so verschmelzen sie zu einer Wolke. */
function drawDust(canvas: SkCanvas, paint: SkPaint, b: Blast, front: boolean, age: number): void {
  'worklet';
  for (let pass = 0; pass < 3; pass++) {
    ink(paint, b.wreck.tones.dust[pass]!, 1);
    for (const p of b.puffs) {
      const q = (age - p.t0) / p.life;
      if (p.front !== front || q <= 0 || q >= 1) continue;
      const open = 1 - (1 - q) ** 3;
      const r = p.r * (0.35 + 0.65 * Math.min(1, open * 1.5)) * (1 - q ** 4);
      const x = p.x + p.dx * open;
      const y = p.y + p.dy * open;
      const flip = p.dx < 0 ? -1 : 1;
      for (const [lx, ly, lr] of LOBES) {
        const size = r * lr;
        // Licht von links oben: die Lichtseite ist etwas kleiner und versetzt, rechts unten bleibt die Schattensichel.
        const lit = pass === 2 ? size * 0.2 : 0;
        canvas.drawCircle(x + lx * r * flip - lit, y + ly * r - lit, pass === 0 ? size + 1.2 : pass === 1 ? size : size * 0.8, paint);
      }
    }
  }
}

/** Ruine (wächst aus dem Staub), dahinter liegender Staub, Explosion und Bruchstücke. Ursprung = Fußpunkt. */
export function drawCollapse(canvas: SkCanvas, paint: SkPaint, b: Blast, t: number, ruin: LiveLook | undefined, building: () => void): void {
  'worklet';
  const age = t - b.t0;
  drawDust(canvas, paint, b, false, age);
  const p = Math.min(1, Math.max(0, (age - JOLT_MS - 90) / 300));
  if (ruin && p > 0) {
    canvas.save();
    canvas.scale(0.8 + 0.2 * p, 1 - (1 - p) ** 2);
    canvas.translate(-LOOK_ORIGIN, -LOOK_ORIGIN);
    canvas.drawPicture(ruin.picture);
    canvas.restore();
  }
  const { size, tones, seed } = b.wreck;
  for (const c of b.chunks) {
    const u = age - c.t0;
    const gone = (u - c.fall) / 200; // unten angekommen: im Staub verschwinden
    if (gone >= 1) continue;
    const f = Math.max(0, Math.min(u, c.fall));
    const small = gone > 0 ? 1 - gone : 1;
    canvas.save();
    canvas.translate(c.x + c.vx * f, c.y - c.up * f + (G * f * f) / 2);
    canvas.rotate(c.spin * f, 0, 0);
    canvas.scale(small, small);
    canvas.translate(-c.x, -c.y);
    canvas.clipPath(c.path, ClipOp.Intersect, true);
    building();
    canvas.restore();
  }
  // Explosion: beim Rathaus drei nacheinander, sonst eine.
  if (b.chunks.length === 0) return;
  for (let i = 0; i < (size === 4 ? 3 : 1); i++) {
    const q = (age - 40 - i * 170) / 260;
    if (q <= 0 || q >= 1) continue;
    const r = (7 + 11 * size) * (0.5 + 0.8 * Math.sqrt(q)) * (i === 0 ? 1 : 0.7);
    const x = i === 0 ? 0 : (i === 1 ? -0.7 : 0.6) * 16 * size;
    const y = -b.high * (i === 0 ? 0.3 : i === 1 ? 0.5 : 0.18);
    burst(canvas, paint, x, y, r, 9, seed + i, tones.flash, Math.min(1, 2.2 * (1 - q)));
    burst(canvas, paint, x, y, r * 0.62 * (1 - q * 0.6), 9, seed + i + 0.35, WHITE, Math.min(1, 2 * (1 - q)));
  }
}

/** Was vor den Einheiten liegt: Trümmer und der vordere Staub (Weltkoordinaten). */
export function drawDebris(canvas: SkCanvas, paint: SkPaint, b: Blast, t: number): void {
  'worklet';
  const age = t - b.t0;
  canvas.save();
  canvas.translate(b.x, b.y);
  for (const d of b.bits) {
    const u = age - d.t0;
    if (u <= 0) continue;
    const f = Math.min(u, d.fall);
    // Einmal aufspringen, liegen bleiben, am Ende verschwinden.
    const hop = Math.min(1, Math.max(0, u - d.fall) / 190);
    const s = Math.min(1, (RUIN_MS - age) / 260);
    if (s <= 0) continue;
    const { fill, edge } = b.wreck.tones.bits[d.tone]!;
    canvas.save();
    canvas.translate(d.x + d.vx * (f + 60 * hop), d.y - d.up * f + (G * f * f) / 2 - Math.sin(Math.PI * hop) * 7);
    canvas.rotate(d.spin * (f + 90 * hop), 0, 0);
    canvas.scale(s, s);
    canvas.drawRect(box(-d.w / 2 - 1, -d.h / 2 - 1, d.w + 2, d.h + 2), ink(paint, edge, 1));
    canvas.drawRect(box(-d.w / 2, -d.h / 2, d.w, d.h), ink(paint, fill, 1));
    canvas.restore();
  }
  drawDust(canvas, paint, b, true, age);
  canvas.restore();
}
