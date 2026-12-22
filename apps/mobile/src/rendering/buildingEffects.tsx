import React, { useContext, useMemo } from 'react';
import { Group, Path, Circle, RadialGradient, BlurMask, ColorMatrix, Image as SkiaImage, vec, type SkImage, type SkPoint, type Transforms3d } from '@shopify/react-native-skia';
import { useDerivedValue, type SharedValue } from 'react-native-reanimated';
import { VillageAnimContext, sel, type AnimValues } from './villageAnim';

/**
 * Bewegte Effekte der Anime-Gebäude (zuerst das Rathaus, Stufe 4–10).
 *
 * Die Effekte kommen aus Blender (design/blender/_scripts/town_hall_anime.py):
 * alles, was sich bewegt (Wolken, Schwebe-Inseln, Sonnenstrahlen, Flügel …), ist
 * dort als eigenes Bild gerendert und NICHT im Grundbild enthalten. Hier werden
 * diese Ebenen hinter (z = back) bzw. vor (z = front) das Grundbild gelegt und
 * bewegt. Blitze, Kaminrauch und Lampenschein entstehen hier prozedural an den
 * Punkten, die Blender mitliefert.
 *
 * UI-THREAD: Alle bewegten Werte rechnet EIN abgeleiteter Reanimated-Wert je
 * Gebäude (Worklet `computeFx`) aus der Dorf-Uhr; die Zeichenknoten hängen über
 * `select()` daran. React rendert das Gebäude dafür nicht neu.
 *
 * Ohne laufende Uhr (Kampf, „Effekte reduzieren") → Ruhebild: alle Ebenen an
 * ihrer Ruheposition, kein Blitz, kein Rauch, Lampen ohne Flackern. Die Ebenen
 * werden immer gezeichnet, weil das Grundbild sie nicht enthält.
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

/** Reine Zahlen für das Worklet (keine Bilder — die bleiben auf dem JS-Thread). */
interface LayerSpec {
  move: Vec2;
  period: number;
  phase: number;
  spin: number;
  swing: number;
  /** Ohne Drehpunkt dreht sich die Ebene nicht (wie zuvor). */
  pivot: boolean;
}
interface FxSpec {
  f: EffectFrame;
  layers: LayerSpec[];
  glowCount: number;
  smoke: Vec2[];
  every: number;
  bolts: EffectBolt[];
}

/** Höchstens so viele Blitze gleichzeitig (ein langer + ein zweiter). */
const MAX_BOLTS = 2;
/** Höchstens so viele Verästelungen je Blitz. */
const MAX_BRANCHES = 2;
const NO_PATH = 'M 0 0';

/** Deterministischer Zufall 0..1 aus einer ganzen Zahl (gleiches Bild auf jedem Gerät). */
function hash(n: number): number {
  'worklet';
  let x = (Math.floor(Math.abs(n)) % 2147483647) | 0;
  x = Math.imul(x ^ (x >>> 16), 0x7feb352d);
  x = Math.imul(x ^ (x >>> 15), 0x846ca68b);
  x ^= x >>> 16;
  return (x >>> 0) / 4294967296;
}

function layerMotion(l: LayerSpec, t: number | null): { dx: number; dy: number; deg: number } {
  'worklet';
  if (t === null) return { dx: 0, dy: 0, deg: 0 };
  const s = Math.sin(2 * Math.PI * (t / l.period + l.phase));
  return {
    dx: l.move[0] * s,
    dy: l.move[1] * s,
    deg: l.pivot ? (l.spin ? (l.spin * t) % 360 : 0) + (l.swing ? l.swing * s : 0) : 0,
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
  'worklet';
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
  let maxLen = 0;
  const lens: number[] = [];
  for (let i = 0; i < nBolts; i++) {
    const b = bolts[i]!;
    const l = Math.hypot(b.b[0] - b.a[0], b.b[1] - b.a[1]);
    lens.push(l);
    if (l > maxLen) maxLen = l;
  }
  const long: number[] = [];
  for (let i = 0; i < nBolts; i++) if (lens[i]! >= 0.6 * maxLen) long.push(i);
  const first = long[Math.floor(hash(slot * 3 + 2) * long.length)]!;
  const picked = [first];
  if (nBolts > 1 && hash(slot * 3 + 3) > 0.45) picked.push((first + 1 + Math.floor(hash(slot * 5 + 7) * (nBolts - 1))) % nBolts);
  return { slot, I, bolts: picked };
}

function pathOf(pts: Vec2[]): string {
  'worklet';
  let s = '';
  for (let i = 0; i < pts.length; i++) {
    const p = pts[i]!;
    s += `${i === 0 ? 'M' : ' L'} ${p[0].toFixed(1)} ${p[1].toFixed(1)}`;
  }
  return s;
}

/**
 * Gezackter Blitzkanal von a nach b mit 1–2 Verästelungen. Der Kanal wölbt sich
 * leicht von `away` weg (Gebäudemitte), damit er nicht quer über Dächer läuft.
 */
function boltGeometry(a: Vec2, b: Vec2, seed: number, away: Vec2): { main: string; branches: string[] } {
  'worklet';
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

/**
 * Alle bewegten Werte eines Gebäudes zur Zeit t (s; null = Ruhebild) als
 * flaches Objekt — die Zeichenknoten lesen daraus per `select(v, key)`.
 */
function computeFx(sp: FxSpec, t: number | null): AnimValues {
  'worklet';
  const f = sp.f;
  const o: AnimValues = {};
  const st = t !== null && sp.bolts.length > 0 ? strikeAt(sp.every, sp.bolts, t) : null;
  const I = st ? st.I : 0;
  o.tint = 0.22 * I;
  // Ebenen: Versatz + Drehung (Drehpunkt = Ruhe-Drehpunkt als `origin`; weil
  // Verschiebungen vertauschen, entspricht das der Drehung um den mitbewegten Punkt).
  for (let i = 0; i < sp.layers.length; i++) {
    const m = layerMotion(sp.layers[i]!, t);
    o[`L${i}`] = [{ translateX: m.dx }, { translateY: m.dy }, { rotate: (m.deg * Math.PI) / 180 }];
    let lit = 0;
    if (st) for (let k = 0; k < st.bolts.length; k++) if (sp.bolts[st.bolts[k]!]!.layer === i) lit = st.I;
    o[`L${i}lit`] = lit * 0.7;
  }
  // Lampenschein: leichtes Flackern.
  for (let i = 0; i < sp.glowCount; i++) {
    const fl = t === null ? 1 : 0.82 + 0.1 * Math.sin(t * 9.1 + i * 2.3) + 0.08 * Math.sin(t * 23.7 + i * 5.1);
    o[`G${i}`] = 0.75 * fl;
  }
  // Kaminrauch: 5 Wölkchen je Punkt.
  for (let j = 0; j < sp.smoke.length; j++) {
    const p = sp.smoke[j]!;
    const px = f.ix + p[0] * f.w;
    const py = f.iy + p[1] * f.h;
    for (let k = 0; k < 5; k++) {
      const id = `S${j}_${k}`;
      if (t === null) {
        o[`${id}a`] = 0; o[`${id}x`] = px; o[`${id}y`] = py; o[`${id}r`] = 1;
        continue;
      }
      const ph = (((t / 2.8 + k / 5 + j * 0.37) % 1) + 1) % 1;
      o[`${id}a`] = Math.min(1, ph * 5) * (1 - ph) * 0.75;
      o[`${id}x`] = px + ph * 7 + Math.sin(t * 1.3 + k * 1.9) * 2.5 * ph;
      o[`${id}y`] = py - ph * 34;
      o[`${id}r`] = 2.2 + ph * 6.5;
    }
  }
  // Blitze: feste Plätze (MAX_BOLTS × MAX_BRANCHES); unbenutzte sind unsichtbar.
  for (let s = 0; s < MAX_BOLTS; s++) {
    const id = `B${s}`;
    const bi = st && s < st.bolts.length ? st.bolts[s]! : -1;
    if (bi < 0 || t === null) {
      o[`${id}I`] = 0; o[`${id}c`] = { x: 0, y: 0 }; o[`${id}cx`] = 0; o[`${id}cy`] = 0; o[`${id}main`] = NO_PATH;
      for (let k = 0; k < MAX_BRANCHES; k++) { o[`${id}br${k}`] = NO_PATH; o[`${id}br${k}I`] = 0; }
      continue;
    }
    const bolt = sp.bolts[bi]!;
    const lay = sp.layers[bolt.layer];
    const m = lay ? layerMotion(lay, t) : { dx: 0, dy: 0, deg: 0 };
    const a: Vec2 = [f.ix + bolt.a[0] * f.w + m.dx, f.iy + bolt.a[1] * f.h + m.dy];
    const b: Vec2 = [f.ix + bolt.b[0] * f.w, f.iy + bolt.b[1] * f.h];
    const g = boltGeometry(a, b, st!.slot * 31 + bi * 7, [f.ix + 0.5 * f.w, f.iy + 0.5 * f.h]);
    o[`${id}I`] = I;
    o[`${id}c`] = { x: b[0], y: b[1] };
    o[`${id}cx`] = b[0];
    o[`${id}cy`] = b[1];
    o[`${id}main`] = g.main;
    for (let k = 0; k < MAX_BRANCHES; k++) {
      const has = k < g.branches.length;
      o[`${id}br${k}`] = has ? g.branches[k]! : NO_PATH;
      o[`${id}br${k}I`] = has ? I : 0;
    }
  }
  return o;
}

/** Färbt ein Bild Richtung Weiß-Cyan auf (Wolke/Gebäude im Blitzlicht). */
export const LIGHTNING_TINT = [0.45, 0, 0, 0, 0.5, 0, 0.45, 0, 0, 0.55, 0, 0, 0.45, 0, 0.6, 0, 0, 0, 1, 0];
const WHITE = [0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 1, 0];

type V = SharedValue<AnimValues>;

/** Zeichenknoten der Ebenen EINER Tiefe (Struktur fest, Werte animiert). */
function renderLayers(fx: BuildingEffects, f: EffectFrame, v: V, z: 'back' | 'front', litable: Set<number>): React.ReactElement[] {
  const out: React.ReactElement[] = [];
  fx.layers.forEach((l, i) => {
    if (l.z !== z) return;
    const x = f.ix + l.box[0] * f.w;
    const y = f.iy + l.box[1] * f.h;
    const w = (l.box[2] - l.box[0]) * f.w;
    const h = (l.box[3] - l.box[1]) * f.h;
    const pv = l.pivot ? vec(f.ix + l.pivot[0] * f.w, f.iy + l.pivot[1] * f.h) : undefined;
    out.push(
      <Group key={`L${i}`} transform={sel<Transforms3d>(v, `L${i}`)} origin={pv}>
        <SkiaImage image={l.image} x={x} y={y} width={w} height={h} fit="fill" />
        {litable.has(i) && (
          <Group opacity={sel<number>(v, `L${i}lit`)}>
            <SkiaImage image={l.image} x={x} y={y} width={w} height={h} fit="fill">
              <ColorMatrix matrix={LIGHTNING_TINT} />
            </SkiaImage>
          </Group>
        )}
      </Group>,
    );
  });
  return out;
}

function renderGlows(glows: EffectGlow[], f: EffectFrame, v: V): React.ReactElement[] {
  return glows.map((g, i) => {
    const cx = f.ix + g.at[0] * f.w;
    const cy = f.iy + g.at[1] * f.h;
    const r = g.r * 1.6;
    return (
      <Circle key={`g${i}`} cx={cx} cy={cy} r={r} opacity={sel<number>(v, `G${i}`)}>
        <RadialGradient c={vec(cx, cy)} r={r} colors={[`${g.color}cc`, `${g.color}55`, `${g.color}00`]} positions={[0, 0.35, 1]} />
      </Circle>
    );
  });
}

function renderSmoke(points: Vec2[], v: V): React.ReactElement[] {
  const out: React.ReactElement[] = [];
  points.forEach((_, j) => {
    for (let k = 0; k < 5; k++) {
      const id = `S${j}_${k}`;
      const cx = sel<number>(v, `${id}x`);
      const cy = sel<number>(v, `${id}y`);
      const r = sel<number>(v, `${id}r`);
      out.push(
        <Group key={id} opacity={sel<number>(v, `${id}a`)}>
          <Circle cx={cx} cy={cy} r={r} color="#f4f1ea" />
          <Circle cx={cx} cy={cy} r={r} style="stroke" strokeWidth={0.9} color="#7d776d" opacity={0.55} />
        </Group>,
      );
    }
  });
  return out;
}

function renderLightning(color: string, v: V): React.ReactElement[] {
  const out: React.ReactElement[] = [];
  for (let s = 0; s < MAX_BOLTS; s++) {
    const id = `B${s}`;
    const I = sel<number>(v, `${id}I`);
    const main = sel<string>(v, `${id}main`);
    out.push(
      <Group key={id}>
        {/* Einschlag-Glühen am Ziel */}
        <Circle cx={sel<number>(v, `${id}cx`)} cy={sel<number>(v, `${id}cy`)} r={11} opacity={I}>
          <RadialGradient c={sel<SkPoint>(v, `${id}c`)} r={11} colors={['#ffffffee', `${color}88`, `${color}00`]} positions={[0, 0.35, 1]} />
        </Circle>
        {/* weicher Kanal, Äste, heller Kern */}
        <Group opacity={I}>
          <Path path={main} style="stroke" strokeWidth={5} strokeJoin="round" strokeCap="round" color={color} opacity={0.6}>
            <BlurMask blur={3} style="normal" />
          </Path>
        </Group>
        {Array.from({ length: MAX_BRANCHES }).map((__, k) => (
          <Group key={`br${k}`} opacity={sel<number>(v, `${id}br${k}I`)}>
            <Path path={sel<string>(v, `${id}br${k}`)} style="stroke" strokeWidth={3} strokeJoin="round" strokeCap="round" color={color} opacity={0.45}>
              <BlurMask blur={2} style="normal" />
            </Path>
            <Path path={sel<string>(v, `${id}br${k}`)} style="stroke" strokeWidth={0.8} strokeJoin="round" strokeCap="round" color="#ffffff" opacity={0.85} />
          </Group>
        ))}
        <Group opacity={I}>
          <Path path={main} style="stroke" strokeWidth={1.5} strokeJoin="round" strokeCap="round" color="#ffffff" />
        </Group>
      </Group>,
    );
  }
  return out;
}

interface FxImageProps {
  fx: BuildingEffects;
  /** Lage des Grundbilds in Weltpixeln. */
  frame: EffectFrame;
  image: SkImage;
  /** Treffer-Aufblitzen (Kampf) 0..1. */
  flash: number;
  /** Effekte ausgeschaltet („Effekte reduzieren") → Ruhebild. */
  still: boolean;
}

/**
 * Gebäudebild MIT Effekten: hintere Ebenen, Grundbild, Blitzlicht-Tönung,
 * Treffer-Flash, vordere Ebenen + Lampen + Rauch + Blitze. Im Dorf hängen alle
 * Bewegungen an der UI-Thread-Uhr, im Kampf (kein Kontext) bleibt das Ruhebild.
 */
export function BuildingFxImage({ fx, frame, image, flash, still }: FxImageProps): React.ReactElement {
  const anim = useContext(VillageAnimContext);
  const clock = still ? undefined : anim?.clock;
  const { ix, iy, w, h } = frame;
  const spec = useMemo<FxSpec>(
    () => ({
      f: { ix, iy, w, h },
      layers: fx.layers.map((l) => ({
        move: l.move ?? [0, 0],
        period: l.period ?? 4,
        phase: l.phase ?? 0,
        spin: l.spin ?? 0,
        swing: l.swing ?? 0,
        pivot: !!l.pivot,
      })),
      glowCount: fx.glows.length,
      smoke: fx.smoke,
      every: fx.lightning?.every ?? 0,
      bolts: fx.lightning?.bolts.map((b) => ({ a: b.a, b: b.b, layer: b.layer })) ?? [],
    }),
    [fx, ix, iy, w, h],
  );
  const v = useDerivedValue(() => {
    const c = clock ? clock.value : 0;
    return computeFx(spec, c > 0 ? c / 1000 : null);
  });
  const litable = useMemo(() => new Set((fx.lightning?.bolts ?? []).map((b) => b.layer)), [fx]);
  return (
    <Group>
      {renderLayers(fx, frame, v, 'back', litable)}
      <SkiaImage image={image} x={ix} y={iy} width={w} height={h} fit="contain" />
      {/* Blitzlicht: das Gebäude leuchtet beim Einschlag kurz bläulich auf */}
      {fx.lightning && (
        <Group opacity={sel<number>(v, 'tint')}>
          <SkiaImage image={image} x={ix} y={iy} width={w} height={h} fit="contain">
            <ColorMatrix matrix={LIGHTNING_TINT} />
          </SkiaImage>
        </Group>
      )}
      {/* Hit-Flash: dasselbe Sprite weiß eingefärbt darüber */}
      {flash > 0 && (
        <Group opacity={Math.min(1, flash)}>
          <SkiaImage image={image} x={ix} y={iy} width={w} height={h} fit="contain">
            <ColorMatrix matrix={WHITE} />
          </SkiaImage>
        </Group>
      )}
      {renderLayers(fx, frame, v, 'front', litable)}
      {renderGlows(fx.glows, frame, v)}
      {clock && renderSmoke(fx.smoke, v)}
      {clock && fx.lightning && renderLightning(fx.lightning.color, v)}
    </Group>
  );
}
