import React from 'react';
import { Group, Path, Circle, RadialGradient, BlurMask, ColorMatrix, Image as SkiaImage, vec, type SkImage } from '@shopify/react-native-skia';

/**
 * Bewegte Effekte der Anime-Gebäude (zuerst das Rathaus, Stufe 4–10).
 *
 * Die Effekte kommen aus Blender (design/blender/_scripts/town_hall_anime.py):
 * alles, was sich bewegt (Wolken, Schwebe-Inseln, Sonnenstrahlen, Flügel …), ist
 * dort als eigenes Bild gerendert und NICHT im Grundbild enthalten. Hier werden
 * diese Ebenen hinter (z = back) bzw. vor (z = front) das Grundbild gelegt und
 * mit der Uhr bewegt. Blitze, Kaminrauch und Lampenschein entstehen hier
 * prozedural an den Punkten, die Blender mitliefert.
 *
 * t = null → Ruhebild (Kampf, „Effekte reduzieren"): alle Ebenen an ihrer
 * Ruheposition, kein Blitz, kein Rauch, Lampen ohne Flackern. Die Ebenen werden
 * immer gezeichnet, weil das Grundbild sie nicht enthält.
 *
 * Koordinaten: Punkte und Boxen in 0..1 des Grundbilds; Bewegungen und Radien in
 * Weltpixeln bei Zoom 1; Zeiten in Sekunden; Winkel in Grad.
 */

export type Vec2 = [number, number];

export interface EffectLayer {
  image: SkImage;
  /** Lage [l, t, r, b] in 0..1 des Grundbilds (Ruheposition). */
  box: [number, number, number, number];
  z: 'back' | 'front';
  /** Hin-und-her-Bewegung (Weltpixel), als Sinus über `period` Sekunden. */
  move?: Vec2;
  period?: number;
  /** Phasenversatz in Perioden (0..1). */
  phase?: number;
  /** Dauerdrehung in Grad pro Sekunde um `pivot`. */
  spin?: number;
  /** Pendeln (Amplitude in Grad) um `pivot`, Sinus über `period`. */
  swing?: number;
  pivot?: Vec2;
}

export interface EffectGlow {
  at: Vec2;
  /** Radius in Weltpixeln. */
  r: number;
  color: string;
}

export interface EffectBolt {
  /** Start an der Wolke (bewegt sich mit Ebene `layer`). */
  a: Vec2;
  b: Vec2;
  layer: number;
}

export interface BuildingEffects {
  layers: EffectLayer[];
  glows: EffectGlow[];
  smoke: Vec2[];
  lightning?: { every: number; color: string; bolts: EffectBolt[] };
}

/** Lage des Grundbilds in Weltpixeln. */
export interface EffectFrame {
  ix: number;
  iy: number;
  w: number;
  h: number;
}

/** Deterministischer Zufall 0..1 aus einer ganzen Zahl (gleiches Bild auf jedem Gerät). */
function hash(n: number): number {
  let x = (Math.floor(Math.abs(n)) % 2147483647) | 0;
  x = Math.imul(x ^ (x >>> 16), 0x7feb352d);
  x = Math.imul(x ^ (x >>> 15), 0x846ca68b);
  x ^= x >>> 16;
  return (x >>> 0) / 4294967296;
}

function layerMotion(l: EffectLayer, t: number | null): { dx: number; dy: number; deg: number } {
  if (t === null) return { dx: 0, dy: 0, deg: 0 };
  const s = Math.sin(2 * Math.PI * (t / (l.period ?? 4) + (l.phase ?? 0)));
  return {
    dx: (l.move?.[0] ?? 0) * s,
    dy: (l.move?.[1] ?? 0) * s,
    deg: (l.spin ? (l.spin * t) % 360 : 0) + (l.swing ? l.swing * s : 0),
  };
}

// ---------------------------------------------------------------------------
// Blitz (Stufe 7): feste Zeitfenster, je Fenster ein Einschlag zu einem
// zufälligen Zeitpunkt. Kein Zustand → jedes Bild ergibt sich allein aus t.
// ---------------------------------------------------------------------------

const STRIKE_LEN = 0.6; // s

interface Strike {
  slot: number;
  /** Helligkeit 0..1 (Flackern: Blitz, Pause, Nachschlag, Ausglühen). */
  I: number;
  bolts: number[];
}

/**
 * Einschlag zur Zeit t. Jeder Einschlag zeigt einen der LANGEN Blitze (Wolke →
 * Turm), manchmal zusätzlich einen zweiten (z.B. den kurzen Bogen zur Blitzstange).
 */
function strikeAt(every: number, bolts: EffectBolt[], t: number): Strike | null {
  const nBolts = bolts.length;
  const ev = Math.max(1.2, every);
  const slot = Math.floor(t / ev);
  const dt = t - slot * ev - (0.2 + hash(slot * 3 + 1) * (ev - STRIKE_LEN - 0.4));
  if (dt < 0 || dt > STRIKE_LEN || nBolts === 0) return null;
  let I: number;
  if (dt < 0.05) I = 1;
  else if (dt < 0.1) I = 0.15;
  else if (dt < 0.17) I = 0.9;
  else if (dt < 0.22) I = 0.1;
  else I = (1 - (dt - 0.22) / (STRIKE_LEN - 0.22)) ** 2;
  const lens = bolts.map((b) => Math.hypot(b.b[0] - b.a[0], b.b[1] - b.a[1]));
  const maxLen = Math.max(...lens);
  const long = lens.map((l, i) => (l >= 0.6 * maxLen ? i : -1)).filter((i) => i >= 0);
  const first = long[Math.floor(hash(slot * 3 + 2) * long.length)]!;
  const picked = [first];
  if (nBolts > 1 && hash(slot * 3 + 3) > 0.45) picked.push((first + 1 + Math.floor(hash(slot * 5 + 7) * (nBolts - 1))) % nBolts);
  return { slot, I, bolts: picked };
}

function pathOf(pts: Vec2[]): string {
  return pts.map((p, i) => `${i === 0 ? 'M' : 'L'} ${p[0].toFixed(1)} ${p[1].toFixed(1)}`).join(' ');
}

/**
 * Gezackter Blitzkanal von a nach b mit 1–2 Verästelungen. Der Kanal wölbt sich
 * leicht von `away` weg (Gebäudemitte), damit er nicht quer über Dächer läuft.
 */
function boltGeometry(a: Vec2, b: Vec2, seed: number, away: Vec2): { main: string; branches: string[] } {
  const dx = b[0] - a[0];
  const dy = b[1] - a[1];
  const len = Math.hypot(dx, dy) || 1;
  const side = (-dy / len) * ((a[0] + b[0]) / 2 - away[0]) + (dx / len) * ((a[1] + b[1]) / 2 - away[1]) >= 0 ? 1 : -1;
  const nx = (-dy / len) * side;
  const ny = (dx / len) * side;
  const bow = len * 0.14;
  const segs = Math.max(5, Math.round(len / 9));
  const amp = Math.min(14, len * 0.16);
  const pts: Vec2[] = [a];
  for (let i = 1; i < segs; i++) {
    const f = i / segs + ((hash(seed * 211 + i) - 0.5) * 0.4) / segs;
    const off = (hash(seed * 101 + i) - 0.5) * 2 * amp * Math.sin(Math.PI * f) ** 0.6 + bow * Math.sin(Math.PI * f);
    pts.push([a[0] + dx * f + nx * off, a[1] + dy * f + ny * off]);
  }
  pts.push(b);
  const branches: string[] = [];
  const nb = len > 40 ? 1 + Math.floor(hash(seed * 7 + 3) * 2) : 0;
  const dir = Math.atan2(dy, dx);
  for (let k = 0; k < nb; k++) {
    const p0 = pts[1 + Math.floor(hash(seed * 13 + k) * (segs - 2))]!;
    const ang = dir + side * (0.45 + hash(seed * 19 + k) * 0.4); // Äste nach außen, nie übers Dach
    const bl = len * (0.18 + hash(seed * 23 + k) * 0.15);
    const bp: Vec2[] = [p0];
    for (let j = 1; j <= 3; j++) {
      const f = j / 3;
      const jit = (hash(seed * 29 + k * 5 + j) - 0.5) * bl * 0.3;
      bp.push([p0[0] + Math.cos(ang) * bl * f - Math.sin(ang) * jit, p0[1] + Math.sin(ang) * bl * f + Math.cos(ang) * jit]);
    }
    branches.push(pathOf(bp));
  }
  return { main: pathOf(pts), branches };
}

/** Färbt ein Bild Richtung Weiß-Cyan auf (Wolke/Gebäude im Blitzlicht). */
export const LIGHTNING_TINT = [0.45, 0, 0, 0, 0.5, 0, 0.45, 0, 0, 0.55, 0, 0, 0.45, 0, 0.6, 0, 0, 0, 1, 0];

function renderLayer(
  l: EffectLayer, key: number, f: EffectFrame, t: number | null, lit: number,
): React.ReactElement {
  const m = layerMotion(l, t);
  const x = f.ix + l.box[0] * f.w + m.dx;
  const y = f.iy + l.box[1] * f.h + m.dy;
  const w = (l.box[2] - l.box[0]) * f.w;
  const h = (l.box[3] - l.box[1]) * f.h;
  const content = (
    <>
      <SkiaImage image={l.image} x={x} y={y} width={w} height={h} fit="fill" />
      {lit > 0 && (
        <Group opacity={lit * 0.7}>
          <SkiaImage image={l.image} x={x} y={y} width={w} height={h} fit="fill">
            <ColorMatrix matrix={LIGHTNING_TINT} />
          </SkiaImage>
        </Group>
      )}
    </>
  );
  if (m.deg !== 0 && l.pivot) {
    const pv = vec(f.ix + l.pivot[0] * f.w + m.dx, f.iy + l.pivot[1] * f.h + m.dy);
    return <Group key={key} transform={[{ rotate: (m.deg * Math.PI) / 180 }]} origin={pv}>{content}</Group>;
  }
  return <Group key={key}>{content}</Group>;
}

function renderLightning(fx: BuildingEffects, f: EffectFrame, t: number, st: Strike): React.ReactElement[] {
  const lt = fx.lightning!;
  const out: React.ReactElement[] = [];
  for (const bi of st.bolts) {
    const bolt = lt.bolts[bi]!;
    const lay = fx.layers[bolt.layer];
    const m = lay ? layerMotion(lay, t) : { dx: 0, dy: 0 };
    const a: Vec2 = [f.ix + bolt.a[0] * f.w + m.dx, f.iy + bolt.a[1] * f.h + m.dy];
    const b: Vec2 = [f.ix + bolt.b[0] * f.w, f.iy + bolt.b[1] * f.h];
    const g = boltGeometry(a, b, st.slot * 31 + bi * 7, [f.ix + 0.5 * f.w, f.iy + 0.5 * f.h]);
    out.push(
      <Group key={`bolt${bi}`}>
        <Circle cx={b[0]} cy={b[1]} r={11} opacity={st.I}>
          <RadialGradient c={vec(b[0], b[1])} r={11} colors={['#ffffffee', `${lt.color}88`, `${lt.color}00`]} positions={[0, 0.35, 1]} />
        </Circle>
        <Path path={g.main} style="stroke" strokeWidth={5} strokeJoin="round" strokeCap="round" color={lt.color} opacity={0.6 * st.I}>
          <BlurMask blur={3} style="normal" />
        </Path>
        {g.branches.map((p, k) => (
          <Path key={`bg${k}`} path={p} style="stroke" strokeWidth={3} strokeJoin="round" strokeCap="round" color={lt.color} opacity={0.45 * st.I}>
            <BlurMask blur={2} style="normal" />
          </Path>
        ))}
        {g.branches.map((p, k) => (
          <Path key={`bc${k}`} path={p} style="stroke" strokeWidth={0.8} strokeJoin="round" strokeCap="round" color="#ffffff" opacity={0.85 * st.I} />
        ))}
        <Path path={g.main} style="stroke" strokeWidth={1.5} strokeJoin="round" strokeCap="round" color="#ffffff" opacity={st.I} />
      </Group>,
    );
  }
  return out;
}

function renderSmoke(points: Vec2[], f: EffectFrame, t: number): React.ReactElement[] {
  const out: React.ReactElement[] = [];
  points.forEach((p, j) => {
    const px = f.ix + p[0] * f.w;
    const py = f.iy + p[1] * f.h;
    for (let k = 0; k < 5; k++) {
      const ph = (((t / 2.8 + k / 5 + j * 0.37) % 1) + 1) % 1;
      const a = Math.min(1, ph * 5) * (1 - ph) * 0.75;
      const cx = px + ph * 7 + Math.sin(t * 1.3 + k * 1.9) * 2.5 * ph;
      const cy = py - ph * 34;
      const r = 2.2 + ph * 6.5;
      out.push(
        <Group key={`s${j}_${k}`} opacity={a}>
          <Circle cx={cx} cy={cy} r={r} color="#f4f1ea" />
          <Circle cx={cx} cy={cy} r={r} style="stroke" strokeWidth={0.9} color="#7d776d" opacity={0.55} />
        </Group>,
      );
    }
  });
  return out;
}

function renderGlows(glows: EffectGlow[], f: EffectFrame, t: number | null): React.ReactElement[] {
  return glows.map((g, i) => {
    const cx = f.ix + g.at[0] * f.w;
    const cy = f.iy + g.at[1] * f.h;
    const fl = t === null ? 1 : 0.82 + 0.1 * Math.sin(t * 9.1 + i * 2.3) + 0.08 * Math.sin(t * 23.7 + i * 5.1);
    const r = g.r * 1.6;
    return (
      <Circle key={`g${i}`} cx={cx} cy={cy} r={r} opacity={0.75 * fl}>
        <RadialGradient c={vec(cx, cy)} r={r} colors={[`${g.color}cc`, `${g.color}55`, `${g.color}00`]} positions={[0, 0.35, 1]} />
      </Circle>
    );
  });
}

/** Helligkeit des Blitzes 0..1 zur Zeit t (0 = kein Einschlag) — fürs Aufleuchten des Gebäudes. */
export function lightningIntensity(fx: BuildingEffects, t: number | null): number {
  if (t === null || !fx.lightning) return 0;
  return strikeAt(fx.lightning.every, fx.lightning.bolts, t)?.I ?? 0;
}

/**
 * Zeichnet die Effekte EINER Tiefe: 'back' vor dem Grundbild aufrufen, 'front'
 * danach. t in Sekunden, null = Ruhebild.
 */
export function renderBuildingEffects(
  fx: BuildingEffects, f: EffectFrame, t: number | null, z: 'back' | 'front',
): React.ReactElement {
  const st = t !== null && fx.lightning ? strikeAt(fx.lightning.every, fx.lightning.bolts, t) : null;
  const litLayers = new Set<number>();
  if (st) for (const bi of st.bolts) litLayers.add(fx.lightning!.bolts[bi]!.layer);
  const layers = fx.layers.map((l, i) => (l.z === z ? renderLayer(l, i, f, t, st && litLayers.has(i) ? st.I : 0) : null));
  if (z === 'back') return <Group>{layers}</Group>;
  return (
    <Group>
      {layers}
      {renderGlows(fx.glows, f, t)}
      {t !== null && renderSmoke(fx.smoke, f, t)}
      {t !== null && st && renderLightning(fx, f, t, st)}
    </Group>
  );
}
