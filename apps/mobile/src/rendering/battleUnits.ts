import { FilterMode, MipmapMode, type SkCanvas, type SkPaint } from '@shopify/react-native-skia';
import type { UnitFacing } from '@village-wars/shared';
import { HEAL_LIFT, HEAL_SPEED, drawGlow, drawHeal } from './battleHeal';
import { FLAME_SPEED, drawFlame } from './battleFlame';
import { STAR_LIFT, STAR_SPEED, drawMagic } from './battleMagic';
import { box, drawShot, drawStone, type Gun, type SceneWeapon } from './battleWeapons';
import type { Vec2 } from './buildingFxMath';
import type { UnitClip, UnitSheets } from './unitSheets';
import { rgba, type Rgba } from './effects/battleFx';

/**
 * EINHEITEN IM KAMPF: laufen fließend, schlagen zu, schießen, fallen und jubeln.
 *
 * Der Server meldet fünfmal je Sekunde Ort und Zustand. Alles dazwischen entsteht hier
 * auf dem UI-Thread aus der Kampf-Uhr: der Weg zwischen zwei Meldungen, der Bildwechsel
 * und der Moment, in dem ein Hieb trifft oder ein Pfeil abfliegt. Reine Optik.
 */

export interface SceneUnit {
  id: string; type: string; facing: UnitFacing;
  /** idle | walk | attack | victory | death */
  anim: string;
  /** Zuletzt gemeldeter Ort (Weltpixel). */
  x: number; y: number; depth: number; ratio: number; phase: number;
  /** Angriffspunkt (Weltpixel) auf einem Gebäude bzw. Kennung der angegriffenen (Heilerin: der geheilten) Einheit. */
  aim: Vec2 | null; foe: string;
  /** Wen sie nebenbei heilt (Erzengel), sonst leer. */
  ally: string;
  /** Zeitpunkt des Todes (ms der Kampf-Uhr), sonst null. */
  fell: number | null;
  bar: Rgba; body: Rgba; head: Rgba; outline: Rgba; defender: boolean;
}

/** Gedächtnis je Einheit auf dem UI-Thread. */
export interface Walker {
  /** Angezeigter Ort, dazu Start, Ziel und Beginn des laufenden Wegstücks. */
  x: number; y: number; fx: number; fy: number; tx: number; ty: number; t0: number;
  /** Ort ohne den Abstand beim Schlagen und wie weit die Figur gerade zurückgewichen ist. */
  bx: number; by: number; back: number;
  /** Laufende Bewegung, ihr Beginn und der zuletzt gezeigte Zeitpunkt. */
  anim: string; since: number; last: number;
  shot: Gun; arrow: boolean; stone: boolean; heal: boolean; star: boolean; flame: boolean;
  /** Heil-Licht, das neben dem Angriff herfliegt. */
  aid: Gun;
  /** Zeitpunkt, zu dem das letzte Heil-Licht bei dieser Einheit ankam. */
  healed: number;
}

/** Etwas länger als der Servertakt (200 ms), damit niemand zwischen zwei Meldungen stehen bleibt. */
const MOVE_MS = 225;
/** So weich geht die Figur beim Schlagen auf Abstand. */
const BACK_MS = 160;
/** Gefallene liegen kurz da und verblassen dann. */
const LIE_MS = 1300;
const FADE_MS = 400;
export const FALL_MS = LIE_MS + FADE_MS;
const ARROW_SPEED = 0.5; // px/ms
/** Steinkugeln fliegen langsam im hohen Bogen. */
const STONE_SPEED = 0.29;
const BODY_Y = -16;
/** So weit (Anteil der Strecke) trägt die Blickrichtung den Pfeil, bevor er zum Ziel zieht. */
const LAUNCH = 0.4;
/** Blickrichtung auf dem Schirm (Iso-Raster). */
export const LOOK: Record<UnitFacing, readonly [number, number]> = { az45: [-0.89, 0.45], az135: [0.89, -0.45], az225: [-0.89, -0.45], az315: [0.89, 0.45] };
const SHADOW = rgba('#00000044');
/** Pfeil und Hiebfunken zeichnet derselbe Code wie die Bolzen der Türme. */
const ARROW: SceneWeapon = { sheets: [], turn: 0, cols: 1, motion: null, kind: 'bolt', color: rgba('#ffffff'), core: rgba('#ffffff'), r: 7, muzzles: [[0, 0]], seed: 0 };

const noShot = (t: number): Gun => {
  'worklet';
  return { dir: 0, t, t0: -1e6, fly: 0, target: '', from: [0, 0], to: [0, 0] };
};

/** Das Licht folgt dem Verletzten, auch wenn er weiterläuft; kommt es an, leuchtet er. */
function follow(g: Gun, walkers: Record<string, Walker>, t: number): void {
  'worklet';
  const ally = walkers[g.target];
  if (!ally) return;
  g.to = [ally.x, ally.y + BODY_Y];
  if (t >= g.t0 + g.fly) ally.healed = Math.max(ally.healed, g.t0 + g.fly);
}

function clipOf(sheets: UnitSheets, u: SceneUnit, anim: string): UnitClip | null {
  'worklet';
  const clips = sheets[`${u.type}|${u.facing}`]?.clips;
  return clips ? (clips[anim] ?? clips.idle!) : null;
}

/** Alle Einheiten einen Zeitschritt weiter: Weg, Bewegungswechsel, Treffer. */
export function stepUnits(units: SceneUnit[], walkers: Record<string, Walker>, sheets: UnitSheets, t: number): void {
  'worklet';
  for (const u of units) {
    const w = (walkers[u.id] ??= {
      x: u.x, y: u.y, bx: u.x, by: u.y, back: 0, fx: u.x, fy: u.y, tx: u.x, ty: u.y, t0: t - MOVE_MS, anim: '', since: t, last: t,
      shot: noShot(t), arrow: false, stone: false, heal: false, star: false, flame: false, aid: noShot(t), healed: -1e6,
    });
    if (u.x !== w.tx || u.y !== w.ty) {
      w.fx = w.bx; w.fy = w.by; w.tx = u.x; w.ty = u.y; w.t0 = t;
    }
    const p = Math.min(1, (t - w.t0) / MOVE_MS);
    w.bx = w.fx + (w.tx - w.fx) * p;
    w.by = w.fy + (w.ty - w.fy) * p;
    // Erst ankommen, dann zuschlagen — sonst rutscht die Figur im Hieb über den Boden.
    const anim = u.anim === 'attack' && p < 1 && Math.abs(w.tx - w.fx) + Math.abs(w.ty - w.fy) > 1.5 ? 'walk' : u.anim;
    // Wer eine lange Waffe führt, hält beim Schlagen Abstand, sonst steckt das Pferd im Gebäude.
    if (u.fell === null) {
      const stand = anim === 'attack' ? sheets[`${u.type}|${u.facing}`]?.stand ?? 0 : 0;
      w.back += (stand - w.back) * Math.min(1, (t - w.last) / BACK_MS);
    }
    w.x = w.bx - LOOK[u.facing][0] * w.back;
    w.y = w.by - LOOK[u.facing][1] * w.back;
    const clip = clipOf(sheets, u, anim);
    if (anim !== w.anim) {
      const length = clip ? (clip.frames.length / clip.fps) * 1000 : 0;
      // Angriff beginnt sofort (die Hälfte mit dem zweiten Hieb), Schleifen versetzt, damit niemand im Gleichschritt läuft.
      // Das Katapult hat nur einen Schuss je Durchlauf und fängt immer mit dem Ausholen an.
      const skip = anim !== 'attack' ? u.phase / 10 : clip && clip.hits.length > 1 ? (u.phase % 2) * 0.5 : u.phase * 0.01;
      w.since = u.fell ?? t - skip * length;
      w.anim = anim;
      w.last = t;
    }
    if (clip && anim === 'attack') {
      const length = clip.frames.length / clip.fps;
      const before = (w.last - w.since) / 1000;
      const now = (t - w.since) / 1000;
      const reach = sheets[`${u.type}|${u.facing}`]!.reach;
      for (let k = 0; k < clip.hits.length; k++) {
        const hit = clip.hits[k]!;
        if (Math.floor((now - hit) / length) <= Math.floor((before - hit) / length)) continue;
        const look = LOOK[u.facing];
        const foe = u.foe ? walkers[u.foe] : undefined;
        const goal: Vec2 | null = u.aim ?? (foe ? [foe.x, foe.y] : null);
        const light = clip.heal?.[k];
        const star = clip.star?.[k];
        const flame = clip.flame?.[k];
        if (light && !goal) continue;
        const start = light ?? star ?? flame ?? clip.stone;
        const s = w.shot;
        s.t0 = t;
        s.target = u.foe;
        s.from = start ? [w.x + start[0], w.y + start[1]] : [w.x + look[0] * 14, w.y + look[1] * 14 + BODY_Y - 6];
        // Pfeile, Heil-Licht, Zaubersterne und Flammen fliegen bis zum Ziel, Hiebe treffen eine Armlänge weit.
        s.to = clip.arrow || light || star || flame
          ? goal ? [goal[0], goal[1] + BODY_Y] : [w.x + look[0] * 110, w.y + look[1] * 110 + BODY_Y]
          : [w.bx + look[0] * reach, w.by + look[1] * reach + BODY_Y];
        const dx = s.to[0] - s.from[0];
        const dy = s.to[1] - s.from[1];
        const far = Math.hypot(dx, dy);
        s.fly = light ? Math.min(620, Math.max(240, far / HEAL_SPEED)) : star ? Math.min(620, Math.max(220, far / STAR_SPEED)) : flame ? Math.min(560, Math.max(170, far / FLAME_SPEED)) : clip.stone ? Math.min(950, Math.max(560, far / STONE_SPEED)) : clip.arrow ? Math.min(500, Math.max(110, far / ARROW_SPEED)) : 0;
        // Es gibt nur vier Blickrichtungen: Der Pfeil fliegt in Blickrichtung ab und zieht dann zum Ziel.
        s.bend = light ? [0, -2 * HEAL_LIFT] : star ? [0, -2 * STAR_LIFT] : flame ? [0, 0] : [look[0] * far * LAUNCH - dx / 2, look[1] * far * LAUNCH - dy / 2];
        w.arrow = clip.arrow;
        w.stone = clip.stone !== null;
        w.heal = light !== undefined;
        w.star = star !== undefined;
        w.flame = flame !== undefined;
      }
    }
    // Heilt nebenbei: In jeder Bewegung fliegt einmal Licht zum Verletzten, der Angriff läuft weiter.
    const hurt = u.ally ? walkers[u.ally] : undefined;
    if (clip?.aid && hurt) {
      const length = clip.frames.length / clip.fps;
      for (let k = 0; k < clip.aid.at.length; k++) {
        const at = clip.aid.at[k]!;
        if (Math.floor(((t - w.since) / 1000 - at) / length) <= Math.floor(((w.last - w.since) / 1000 - at) / length)) continue;
        const [sx, sy] = clip.aid.from[k]!;
        const g = w.aid;
        g.t0 = t;
        g.target = u.ally;
        g.from = [w.x + sx, w.y + sy];
        g.fly = Math.min(620, Math.max(240, Math.hypot(hurt.x - g.from[0], hurt.y + BODY_Y - g.from[1]) / HEAL_SPEED));
        g.bend = [0, -2 * HEAL_LIFT];
      }
    }
    if (w.heal) follow(w.shot, walkers, t);
    if (w.aid.target) follow(w.aid, walkers, t);
    w.last = t;
  }
}

/** Figur aus dem Sammelbild am Ursprung zeichnen; false = keine Bilder für diesen Typ. */
export function drawFigure(canvas: SkCanvas, paint: SkPaint, u: SceneUnit, w: Walker, sheets: UnitSheets, t: number): boolean {
  'worklet';
  const sheet = sheets[`${u.type}|${u.facing}`];
  const clip = clipOf(sheets, u, w.anim);
  if (!sheet || !clip) return false;
  const alpha = u.fell === null ? 1 : Math.min(1, Math.max(0, 1 - (t - u.fell - LIE_MS) / FADE_MS));
  if (alpha <= 0) return true;
  const n = Math.max(0, Math.floor(((t - w.since) / 1000) * clip.fps));
  const [x, y, b, h, ax, ay] = clip.frames[clip.loop ? n % clip.frames.length : Math.min(n, clip.frames.length - 1)]!;
  const s = sheet.scale;
  // Bodenschatten: bleibt beim Sprung liegen, so sieht man die Höhe. Beim Umfallen wandert er unter den Körper.
  const lie = u.fell === null ? 0 : Math.min(1, n / (clip.frames.length - 1)) ** 2;
  const r = sheet.shadow + (b * s * 0.4 - sheet.shadow) * lie;
  const flat = r * (0.4 - 0.06 * lie);
  paint.setColor(Float32Array.of(SHADOW[0], SHADOW[1], SHADOW[2], SHADOW[3] * alpha));
  canvas.drawOval(box((b / 2 - ax) * s * lie - r, ((h - ay) * s - flat * 1.3) * lie - flat, r * 2, flat * 2), paint);
  paint.setAlphaf(alpha);
  canvas.drawImageRectOptions(sheet.image, box(x, y, b, h), box(-ax * s, -ay * s, b * s, h * s), FilterMode.Linear, MipmapMode.None, paint);
  paint.setAlphaf(1);
  return true;
}

/** Schein der letzten Heilung: vor (`front`) bzw. hinter der Figur, am selben Ursprung wie `drawFigure`. */
export function drawMended(canvas: SkCanvas, paint: SkPaint, u: SceneUnit, w: Walker, t: number, front: boolean): void {
  'worklet';
  if (u.fell === null) drawGlow(canvas, paint, w.healed, t, front);
}

/** Fliegender Pfeil, Steinkugel, Heil-Licht, Zauberstern, Flammensichel bzw. Funken des letzten Hiebs. */
export function drawBlow(canvas: SkCanvas, paint: SkPaint, w: Walker, t: number): void {
  'worklet';
  if (w.heal) drawHeal(canvas, paint, w.shot, t);
  else if (w.star) drawMagic(canvas, paint, w.shot, t);
  else if (w.flame) drawFlame(canvas, paint, w.shot, t);
  else if (w.stone) drawStone(canvas, paint, w.shot, w.y, t);
  else drawShot(canvas, paint, ARROW, w.shot, w.x, w.y, t, null);
  if (w.aid.target) drawHeal(canvas, paint, w.aid, t);
}
