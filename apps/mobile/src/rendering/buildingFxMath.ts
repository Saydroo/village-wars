import type { AnimValues } from './villageAnim';

/**
 * RECHENTEIL der Gebäude-Effekte: reine Worklets ohne Skia-Objekte. Aus der Uhr
 * (Sekunden) und den festen Zahlen eines Gebäudes entstehen alle bewegten Werte;
 * die Zeichenknoten in buildingEffects.tsx hängen über `select()` daran.
 *
 * Kein Zustand: jedes Bild ergibt sich allein aus t. t = null → Ruhebild.
 */

export type Vec2 = [number, number];

/** Lage des Grundbilds in Weltpixeln. */
export interface EffectFrame {
  ix: number;
  iy: number;
  w: number;
  h: number;
}

export interface EffectBolt {
  /** Start an der Wolke (bewegt sich mit Ebene `layer`). */
  a: Vec2;
  b: Vec2;
  layer: number;
}

/** Kreisbahn: Mitte c (0..1), Halbachsen u/v (Weltpixel), du/dv > 0 = vor dem Gebäude. */
export interface EffectOrbit {
  c: Vec2;
  u: Vec2;
  v: Vec2;
  du: number;
  dv: number;
  n: number;
  period: number;
  r: number;
  color: string;
  kind: 'dot' | 'star' | 'bird' | 'ball';
}

/** Teilchen in einer Fläche w × h (Weltpixel) um `at` (0..1). */
export interface EffectParts {
  at: Vec2;
  w: number;
  h: number;
  n: number;
  period: number;
  kind: 'ember' | 'mote' | 'star' | 'rain' | 'feather' | 'meteor';
  color: string;
}

/** Uhr: Mitte (0..1), u = Vektor zur 3, v = Vektor zur 12 (Weltpixel, 60 % des Radius). */
export interface EffectClock {
  c: Vec2;
  u: Vec2;
  v: Vec2;
}

/** Punkt mit Radius (Weltpixel) und Farbe: Glanzstern, Lampe, Funkenkugel. */
export interface EffectSpot {
  at: Vec2;
  r: number;
  color: string;
}

/** Reine Zahlen für das Worklet (keine Bilder — die bleiben auf dem JS-Thread). */
export interface LayerSpec {
  move: Vec2;
  period: number;
  phase: number;
  spin: number;
  swing: number;
  ring: number;
  /** Ohne Drehpunkt dreht sich die Ebene nicht. */
  pivot: boolean;
  /** Bildfolge: je Zeitschritt von `period` 1 = sichtbar, 0 = aus; leer = immer sichtbar. */
  slots: number[];
  /** Bildfolge: dieses Bild zeigt das Ruhebild. */
  rest: boolean;
  /** 0 = keine Lichtebene, 1 = warmes Licht (flackert), 2 = Magie (pulsiert). */
  light: 0 | 1 | 2;
  /** Drehbare Waffe: Anzahl Richtungen im Sammelbild (0 = keine), Spalten, Bildgröße in Weltpixeln. */
  turn: number;
  cols: number;
  cell: Vec2;
}
/** Gruppe, die ein Shader zeichnet (shaders.ts, sparkEffect): Plätze, feste Werte, mit Drehung? */
export interface SparkSpec {
  slots: number;
  turns: boolean;
  fixed: Record<string, number | number[]>;
}
export interface FxSpec {
  f: EffectFrame;
  layers: LayerSpec[];
  glows: Vec2[];
  glowSpark: SparkSpec;
  smoke: Vec2[];
  /** Dicke der Wölkchen (1 = Kaminrauch). */
  smokeSize: number;
  every: number;
  bolts: EffectBolt[];
  twinkles: Vec2[];
  twinkleSpark: SparkSpec;
  orbits: EffectOrbit[];
  /** Je Kreisbahn/Teilchengruppe: Shader-Angaben oder null = einzelne Zeichenknoten. */
  orbitSparks: (SparkSpec | null)[];
  parts: EffectParts[];
  partSparks: (SparkSpec | null)[];
  /** Funkenkugeln; `g` = Farbgruppe, alle Bögen einer Gruppe werden EIN Pfad. */
  arcs: { at: Vec2; r: number; g: number }[];
  arcGroups: number;
  /** Einschlag-Glühen der Blitze. */
  impactSpark: SparkSpec;
  clocks: EffectClock[];
  /** Zeitzone in Minuten (Date.getTimezoneOffset), damit die Uhr die Ortszeit zeigt. */
  tz: number;
}

/** Wölkchen je Schornstein. */
export const PUFFS = 7;
/** Funkenbögen je Kugel. */
export const ARC_N = 2;

/** Höchstens so viele Blitze gleichzeitig (ein langer + ein zweiter). */
export const MAX_BOLTS = 2;
/** Höchstens so viele Verästelungen je Blitz. */
export const MAX_BRANCHES = 2;
export const NO_PATH = 'M 0 0';
/** Deckkraft des Lampenscheins (Ruhebild; im Dorf flackert er darum herum). */
export const GLOW_ALPHA = 0.75;

/** Deterministischer Zufall 0..1 aus einer ganzen Zahl (gleiches Bild auf jedem Gerät). */
function hash(n: number): number {
  'worklet';
  let x = (Math.floor(Math.abs(n)) % 2147483647) | 0;
  x = Math.imul(x ^ (x >>> 16), 0x7feb352d);
  x = Math.imul(x ^ (x >>> 15), 0x846ca68b);
  x ^= x >>> 16;
  return (x >>> 0) / 4294967296;
}

/** Bruchteil 0..1 (auch für negative Zahlen). */
function frac(x: number): number {
  'worklet';
  return x - Math.floor(x);
}

/**
 * Wind 0,45..1,35: ruhige Grundbrise plus Böen, die von links nach rechts durchs
 * Dorf ziehen (x = Lage in Weltpixeln). Er steuert nur die STÄRKE der Bewegung,
 * nie die Phase — sonst würden Fahnen beim Auffrischen springen.
 */
export function windAt(t: number, x: number): number {
  'worklet';
  const u = t - x / 260;
  const gust = Math.max(0, Math.sin(u * 0.62) * Math.sin(u * 0.23 + 1.1));
  return 0.62 + 0.14 * Math.sin(u * 0.9) + 0.6 * gust;
}

// ---------------------------------------------------------------------------
// Drehbare Waffen: Bild 0 zielt nach links unten (+gy), dann gegen den
// Uhrzeigersinn von oben gesehen; ein Viertel weiter zeigt nach rechts unten (+gx).
// ---------------------------------------------------------------------------

/** Eine Wache schaut so lange (s) in eine Richtung, bevor sie sich umsieht. */
const LOOK_S = 4.2;
/** Drehtempo beim Umsehen in Umdrehungen je Sekunde. */
const LOOK_SPEED = 0.34;

/** Eigene Zufallszahl je Gebäude aus seiner Lage, damit nicht alle im Gleichschritt schwenken. */
export function weaponSeed(x: number, y: number): number {
  'worklet';
  return Math.round(Math.abs(x) * 3 + Math.abs(y) * 7);
}

/** Blickrichtung (0..1 = volle Umdrehung) ohne Ziel: ruhiges Umsehen, meist zur Kamera hin. t = null → Grundstellung. */
export function idleTurn(t: number | null, seed: number): number {
  'worklet';
  const home = 1 / 8 + (hash(seed * 13 + 5) - 0.5) * 0.3;
  if (t === null) return home;
  const u = t / LOOK_S + hash(seed * 17 + 3);
  const slot = Math.floor(u);
  const a = (hash(seed * 31 + slot) - 0.5) * 0.4;
  const b = (hash(seed * 31 + slot + 1) - 0.5) * 0.4;
  const p = Math.min(1, ((u - slot) * LOOK_S * LOOK_SPEED) / Math.max(0.02, Math.abs(b - a)));
  return home + a + (b - a) * p * p * (3 - 2 * p);
}

/** Bildnummer im Sammelbild zu einer Blickrichtung. */
export function turnFrame(dir: number, n: number): number {
  'worklet';
  return ((Math.round(dir * n) % n) + n) % n;
}

/** Gerade nicht gezeigte Bilder einer Bildfolge liegen weit außerhalb und werden nicht gezeichnet. */
const HIDDEN = { dx: -1e5, dy: 0, deg: 0 };

/** Ist die Ebene zur Zeit t zu sehen? Die halbe Schrittweite Vorlauf hält Rundungsfehler von den Grenzen fern. */
function layerShown(l: LayerSpec, t: number | null): boolean {
  'worklet';
  const n = l.slots.length;
  if (n === 0) return true;
  if (t === null) return l.rest;
  const k = Math.floor((t / l.period) * n + 0.5) + Math.round(l.phase * n);
  return l.slots[((k % n) + n) % n] === 1;
}

export function layerMotion(l: LayerSpec, t: number | null): { dx: number; dy: number; deg: number } {
  'worklet';
  if (!layerShown(l, t)) return HIDDEN;
  if (t === null) return { dx: 0, dy: 0, deg: 0 };
  let s = Math.sin(2 * Math.PI * (t / l.period + l.phase));
  if (l.ring > 0) {
    // Glocke: läutet alle `ring` Sekunden und schwingt dann aus.
    const u = t % l.ring;
    s *= Math.min(1, u / 0.35) * Math.max(0, 1 - u / 4.2) ** 1.4;
  }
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

/** Uhrzeiger-Winkel [Stunde, Minute, Sekunde] in Radiant; t = null → 10:10. */
function handAngles(tz: number, t: number | null): [number, number, number] {
  'worklet';
  if (t === null) return [(10 + 1 / 6) * (Math.PI / 6), Math.PI / 3, 0];
  const s = Date.now() / 1000 - tz * 60;
  // Der Sekundenzeiger springt und federt kurz nach, wie bei einem echten Uhrwerk.
  const f = frac(s);
  const tick = Math.floor(s) - 1 + Math.min(1, f * 9) + (f < 0.3 ? Math.sin(f * 42) * 0.12 * (1 - f / 0.3) : 0);
  return [(s / 43200) * 2 * Math.PI, (s / 3600) * 2 * Math.PI, (tick / 60) * 2 * Math.PI];
}

/** Lage und Deckkraft eines Teilchens. ph = Lebenszeit 0..1, cyc = Nummer des Durchlaufs. */
function particle(q: EffectParts, i: number, k: number, t: number): { x: number; y: number; a: number; rot: number; s: number } {
  'worklet';
  const seed = i * 57 + k * 13;
  const life = t / q.period + k / q.n + hash(seed) * 0.35;
  const cyc = Math.floor(life);
  const ph = life - cyc;
  const rx = hash(seed + cyc * 101 + 1) - 0.5;
  const ry = hash(seed + cyc * 101 + 2);
  const fade = Math.sin(Math.PI * ph);
  switch (q.kind) {
    case 'ember':
      return { x: rx * q.w + Math.sin(t * 3 + k * 2) * 3 * ph, y: q.h * (0.5 - ph), a: Math.min(1, ph * 8) * (1 - ph), rot: 0, s: 1 - 0.5 * ph };
    case 'mote':
      return { x: rx * q.w + Math.sin(t * 0.9 + k * 1.7) * 5, y: q.h * (0.5 - (0.35 * ry + 0.65 * ph)), a: fade * 0.9, rot: 0, s: 0.7 + 0.5 * ry };
    case 'star': {
      // Kurz aufblitzen statt dauernd leuchten.
      const f = ph < 0.4 ? Math.sin((Math.PI * ph) / 0.4) : 0;
      return { x: rx * q.w, y: (ry - 0.5) * q.h, a: f, rot: ph * 1.4, s: 0.35 + 0.65 * f };
    }
    case 'rain':
      return { x: ((k + 0.5) / q.n - 0.5) * q.w + rx * 8 - ph * 6, y: (ph - 0.5) * q.h, a: Math.min(1, ph * 6) * Math.min(1, (1 - ph) * 5) * 0.75, rot: 0, s: 1 };
    case 'feather':
      return {
        x: rx * q.w + Math.sin(ph * 9 + k) * 9, y: (ph - 0.5) * q.h, a: Math.min(1, ph * 7) * Math.min(1, (1 - ph) * 4),
        rot: 0.6 * Math.cos(ph * 9 + k) + (rx > 0 ? 0.5 : -0.5), s: 0.85 + 0.3 * ry,
      };
    case 'meteor': {
      const f = ph / 0.11; // 0,11 der Periode sichtbar
      return f >= 1 ? { x: 0, y: 0, a: 0, rot: 0, s: 1 } : { x: q.w * (0.5 - f) + rx * 30, y: q.h * (f - 0.6) + ry * 14, a: Math.sin(Math.PI * f), rot: 0, s: 1 };
    }
  }
}

/** Shader-Werte einer Gruppe aus [x, y, Größe, Deckkraft]- und Winkel-Liste; freie Plätze bleiben leer. */
function sparkUniforms(q: SparkSpec, p: number[], r: number[]): Record<string, number | number[]> {
  'worklet';
  for (let k = p.length; k < q.slots * 4; k++) p.push(0);
  const u: Record<string, number | number[]> = { ...q.fixed, u_p: p };
  if (q.turns) {
    for (let k = r.length; k < q.slots; k++) r.push(0);
    u.u_r = r;
  }
  return u;
}

/**
 * Blitze: alle Kanäle eines Einschlags sind EIN Pfad, alle Verästelungen ein zweiter.
 * Zwischen den Einschlägen (fast immer) bleiben so nur vier leere Werte je Gebäude.
 */
function finishBolts(sp: FxSpec, o: AnimValues, st: Strike | null, t: number | null): AnimValues {
  'worklet';
  if (sp.bolts.length === 0) return o;
  const f = sp.f;
  let main = '';
  let branches = '';
  const hit: number[] = [];
  if (st && t !== null) {
    for (let s = 0; s < st.bolts.length && s < MAX_BOLTS; s++) {
      const bi = st.bolts[s]!;
      const bolt = sp.bolts[bi]!;
      const lay = sp.layers[bolt.layer];
      const m = lay ? layerMotion(lay, t) : { dx: 0, dy: 0, deg: 0 };
      const a: Vec2 = [f.ix + bolt.a[0] * f.w + m.dx, f.iy + bolt.a[1] * f.h + m.dy];
      const b: Vec2 = [f.ix + bolt.b[0] * f.w, f.iy + bolt.b[1] * f.h];
      const g = boltGeometry(a, b, st.slot * 31 + bi * 7, [f.ix + 0.5 * f.w, f.iy + 0.5 * f.h]);
      main += `${g.main} `;
      for (let k = 0; k < g.branches.length && k < MAX_BRANCHES; k++) branches += `${g.branches[k]!} `;
      hit.push(b[0], b[1], 1, st.I);
    }
  }
  o.BI = st ? st.I : 0;
  o.Bmain = main || NO_PATH;
  o.Bbr = branches || NO_PATH;
  o.Bhit = sparkUniforms(sp.impactSpark, hit, []);
  return o;
}

/**
 * Alle bewegten Werte eines Gebäudes zur Zeit t (s; null = Ruhebild) als
 * flaches Objekt — die Zeichenknoten lesen daraus per `select(v, key)`.
 */
export function computeFx(sp: FxSpec, t: number | null): AnimValues {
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
    const q = sp.layers[i]!;
    if (q.turn > 0) {
      const k = turnFrame(idleTurn(t, weaponSeed(f.ix, f.iy)), q.turn);
      o[`L${i}F`] = [{ translateX: -(k % q.cols) * q.cell[0] }, { translateY: -Math.floor(k / q.cols) * q.cell[1] }];
    }
    let lit = 0;
    if (st) for (let k = 0; k < st.bolts.length; k++) if (sp.bolts[st.bolts[k]!]!.layer === i) lit = st.I;
    o[`L${i}lit`] = lit * 0.7;
    const kind = sp.layers[i]!.light;
    if (kind === 1) {
      // Kerzenlicht: langsames Atmen + schnelles Flackern, je Gruppe versetzt.
      const p = i * 2.1;
      const a = t === null ? 0.25 : 0.42 + 0.2 * Math.sin(t * 1.1 + p) + 0.13 * Math.sin(t * 6.3 + p * 2) * Math.sin(t * 2.7 + p) + 0.07 * Math.sin(t * 15.1 + p);
      o[`L${i}a`] = a;
      o[`L${i}g`] = 0.12 + 0.5 * a;
    } else if (kind === 2) {
      const a = t === null ? 0.25 : 0.45 + 0.4 * Math.sin(t * 1.7 + i * 2.4);
      o[`L${i}a`] = a;
      o[`L${i}g`] = 0.12 + 0.5 * a;
    }
  }
  // Lampenschein: leichtes Flackern.
  if (sp.glows.length > 0) {
    const p: number[] = [];
    for (let i = 0; i < sp.glows.length; i++) {
      const at = sp.glows[i]!;
      const fl = t === null ? 1 : 0.82 + 0.1 * Math.sin(t * 9.1 + i * 2.3) + 0.08 * Math.sin(t * 23.7 + i * 5.1);
      p.push(f.ix + at[0] * f.w, f.iy + at[1] * f.h, 1, GLOW_ALPHA * fl);
    }
    o.G = sparkUniforms(sp.glowSpark, p, []);
  }
  // Kaminrauch: Wölkchen wachsen, treiben mit dem Wind ab und lösen sich auf,
  // indem sie schrumpfen (Zeichentrick-Rauch) — nicht durchsichtig werden.
  for (let j = 0; j < sp.smoke.length; j++) {
    const p = sp.smoke[j]!;
    const px = f.ix + p[0] * f.w;
    const py = f.iy + p[1] * f.h;
    const wind = t === null ? 0 : windAt(t, px);
    for (let k = 0; k < PUFFS; k++) {
      const id = `S${j}_${k}`;
      const ph = t === null ? 0 : frac(t / 3.4 + k / PUFFS + j * 0.37);
      const end = Math.max(0, (ph - 0.5) / 0.5);
      const r = t === null ? 0 : (3.4 + ph * 8.5) * Math.min(1, ph * 12) * (1 - end * end) * (0.85 + 0.3 * hash(k * 5 + 1)) * sp.smokeSize;
      const x = px + ph * ph * (12 + 12 * wind) + Math.sin(ph * 6 + k * 2.4) * 4 * ph;
      const y = py - ph * 40;
      o[`${id}x`] = x;
      o[`${id}y`] = y;
      o[`${id}hx`] = x - r * 0.16;
      o[`${id}hy`] = y - r * 0.2;
      o[`${id}r`] = r;
      o[`${id}ro`] = r > 0.3 ? r + 0.9 : 0;
      o[`${id}rh`] = r * 0.78;
    }
  }
  // Uhren: Ortszeit des Spielers.
  for (let i = 0; i < sp.clocks.length; i++) {
    const c = sp.clocks[i]!;
    const an = handAngles(sp.tz, t);
    const cx = f.ix + c.c[0] * f.w;
    const cy = f.iy + c.c[1] * f.h;
    for (let k = 0; k < 3; k++) {
      const len = k === 0 ? 0.72 : k === 1 ? 1.12 : 1.18;
      const s = Math.sin(an[k]!) * len;
      const q = Math.cos(an[k]!) * len;
      o[`K${i}_${k}`] = { x: cx + c.u[0] * s + c.v[0] * q, y: cy + c.u[1] * s + c.v[1] * q };
    }
  }
  // Ab hier nur sichtbar, wenn die Uhr läuft; die Schlüssel gibt es trotzdem immer
  // (ein fehlender Wert wäre für Skia ein ungültiger Zeichenbefehl).
  const on = t === null ? 0 : 1;
  const tt = t ?? 0;
  // Glanzsterne: jeder blitzt alle paar Sekunden kurz auf.
  if (sp.twinkles.length > 0) {
    const p: number[] = [];
    const r: number[] = [];
    for (let i = 0; i < sp.twinkles.length; i++) {
      const at = sp.twinkles[i]!;
      const ph = frac(tt / (3.4 + 2.4 * hash(i * 7 + 3)) + hash(i * 7 + 5));
      const s = ph < 0.24 ? Math.sin((Math.PI * ph) / 0.24) : 0;
      p.push(f.ix + at[0] * f.w, f.iy + at[1] * f.h, 0.25 + 0.95 * s, s * on);
      r.push((ph / 0.24) * 0.9 - 0.45);
    }
    o.T = sparkUniforms(sp.twinkleSpark, p, r);
  }
  // Kreisbahnen: hinter dem Turm (b) bzw. davor (f).
  for (let i = 0; i < sp.orbits.length; i++) {
    const q = sp.orbits[i]!;
    const spark = sp.orbitSparks[i];
    const pb: number[] = [];
    const pf: number[] = [];
    const turn: number[] = [];
    const cx = f.ix + q.c[0] * f.w;
    const cy = f.iy + q.c[1] * f.h;
    for (let k = 0; k < q.n; k++) {
      const an = 2 * Math.PI * (tt / q.period + k / q.n);
      const c = Math.cos(an);
      const s = Math.sin(an);
      const depth = q.du * c + q.dv * s;
      const front = Math.min(1, Math.max(0, depth * 6 + 0.5));
      const size = 1 + 0.18 * depth;
      const x = cx + q.u[0] * c + q.v[0] * s;
      let y = cy + q.u[1] * c + q.v[1] * s;
      let sx = size;
      let sy = size;
      let rot = 0;
      if (q.kind === 'bird') {
        // Schlagen, dann kurz gleiten; Blick in Flugrichtung.
        const beat = frac(tt / 2.6 + k * 0.37) < 0.62 ? Math.sin(tt * 13 + k * 2) : 0.55;
        sy = size * (0.35 + 0.75 * beat);
        y += -2.5 * beat + 3 * Math.sin(tt * 0.8 + k * 2);
        sx = -q.u[0] * s + q.v[0] * c >= 0 ? size : -size;
      } else if (q.kind === 'star') {
        sx = sy = size * (0.78 + 0.3 * Math.sin(tt * 4.3 + k * 1.9));
        rot = tt * 0.7;
      }
      if (spark) {
        pb.push(x, y, sx, (1 - front) * on);
        pf.push(x, y, sx, front * on);
        turn.push(rot);
        continue;
      }
      o[`O${i}_${k}`] = [{ translateX: x }, { translateY: y }, { rotate: rot }, { scaleX: sx }, { scaleY: sy }];
      o[`O${i}_${k}f`] = front * on;
      o[`O${i}_${k}b`] = (1 - front) * on;
    }
    if (spark) {
      o[`O${i}b`] = sparkUniforms(spark, pb, turn);
      o[`O${i}f`] = sparkUniforms(spark, pf, turn);
    }
  }
  // Teilchen: Funken, Lichtpunkte, Sterne, Regen, Federn, Sternschnuppen.
  for (let i = 0; i < sp.parts.length; i++) {
    const q = sp.parts[i]!;
    const cx = f.ix + q.at[0] * f.w;
    const cy = f.iy + q.at[1] * f.h;
    const spark = sp.partSparks[i];
    if (spark) {
      const p: number[] = [];
      const r: number[] = [];
      for (let k = 0; k < q.n; k++) {
        const m = particle(q, i, k, tt);
        p.push(cx + m.x, cy + m.y, m.s, m.a * on);
        r.push(m.rot);
      }
      o[`P${i}`] = sparkUniforms(spark, p, r);
      continue;
    }
    for (let k = 0; k < q.n; k++) {
      const m = particle(q, i, k, tt);
      o[`P${i}_${k}`] = [{ translateX: cx + m.x }, { translateY: cy + m.y }, { rotate: m.rot }, { scale: m.s }];
      o[`P${i}_${k}a`] = m.a * on;
    }
  }
  // Funkenbögen an der Blitzkugel: kurze Entladungen, die zwölfmal je Sekunde springen.
  const arcPaths: string[] = [];
  for (let g = 0; g < sp.arcGroups; g++) arcPaths.push('');
  for (let i = 0; i < sp.arcs.length; i++) {
    const q = sp.arcs[i]!;
    const cx = f.ix + q.at[0] * f.w;
    const cy = f.iy + q.at[1] * f.h;
    const step = Math.floor(tt * 12);
    const zap = on > 0 && (hash(Math.floor(tt / 0.55) * 7 + i) > 0.42 || I > 0);
    for (let k = 0; k < ARC_N; k++) {
      if (!zap) continue;
      const a0 = hash(step * 5 + k * 31 + i) * 2 * Math.PI;
      const pts: Vec2[] = [];
      for (let j = 0; j <= 4; j++) {
        const rr = q.r * (0.25 + 0.2 * j) * (0.85 + 0.3 * hash(step * 11 + k * 3 + j));
        const an = a0 + (hash(step * 17 + k * 7 + j) - 0.5) * 0.9;
        pts.push([cx + Math.cos(an) * rr, cy + Math.sin(an) * rr]);
      }
      arcPaths[q.g] += `${pathOf(pts)} `;
    }
  }
  for (let g = 0; g < sp.arcGroups; g++) o[`A${g}`] = arcPaths[g] || NO_PATH;
  return finishBolts(sp, o, st, t);
}
