import React, { useContext, useMemo } from 'react';
import {
  Group, Path, Circle, Line, Rect, RadialGradient, LinearGradient, BlurMask, ColorMatrix, Shader, ImageShader,
  Image as SkiaImage, vec, rect, type SkImage, type SkPoint, type Transforms3d, type Uniforms,
} from '@shopify/react-native-skia';
import { useDerivedValue, type SharedValue } from 'react-native-reanimated';
import { batched } from './uiValues';
import { VillageAnimContext, sel, type AnimValues } from './villageAnim';
import { clothEffect, shineEffect, sparkEffect, sparkSlots, sparkTurns, type SparkKind } from './shaders';
import {
  GLOW_ALPHA, PUFFS, computeFx, windAt,
  type EffectBolt, type EffectClock, type EffectFrame, type EffectOrbit, type EffectParts, type EffectSpot, type FxSpec, type LayerSpec, type SparkSpec, type Vec2,
} from './buildingFxMath';

export type { EffectBolt, EffectClock, EffectFrame, EffectOrbit, EffectParts, EffectSpot, Vec2 } from './buildingFxMath';

/**
 * Bewegte Effekte der Anime-Gebäude (zuerst das Rathaus, Stufe 1–10).
 *
 * Alles Bewegte (Fahnen, Banner, Büsche, Wolken, Schwebe-Inseln, Flügel …) ist in
 * Blender als eigenes Bild gerendert und NICHT im Grundbild enthalten
 * (design/blender/_scripts/town_hall_anime.py). Hier werden diese Ebenen hinter
 * (z = back) bzw. vor (z = front) das Grundbild gelegt und bewegt:
 *  - Stoff (cloth): ein Shader verformt das Bild im Wind und zeichnet Falten.
 *  - Licht (kind light): hellere Fensterscheiben, die flackern, plus Lichtschein.
 *  - Glanz (kind shine): ein Lichtband läuft über Gold, Stahl und Kristall.
 *  - Waffe (turn): Sammelbild mit allen Richtungen; ohne Ziel sieht sie sich ruhig um.
 *    Im Kampf zeichnet battleScene.tsx sie selbst, damit jedes Gebäude einzeln zielt.
 * Uhrzeiger, Glanzsterne, Kreisbahnen, Teilchen, Funken, Blitze und Rauch
 * entstehen hier an den Punkten, die Blender mitliefert.
 *
 * UI-THREAD: Alle bewegten Werte rechnet EIN abgeleiteter Reanimated-Wert je
 * Gebäude (Worklet `computeFx`) aus der Dorf-Uhr; die Zeichenknoten hängen über
 * `select()` daran. React rendert das Gebäude dafür nicht neu.
 *
 * Ohne laufende Uhr („Effekte reduzieren") → Ruhebild: alle Ebenen an
 * ihrer Ruheposition, Uhr auf 10:10, sonst nichts. Die Ebenen werden immer
 * gezeichnet, weil das Grundbild sie nicht enthält.
 *
 * Koordinaten: Punkte und Boxen in 0..1 des Grundbilds; Bewegungen und Radien in
 * Weltpixeln bei Zoom 1; Zeiten in Sekunden; Winkel in Grad.
 */

export interface EffectLayer {
  image: SkImage;
  /** Lage [l, t, r, b] in 0..1 des Grundbilds (Ruheposition). */
  box: [number, number, number, number];
  z: 'back' | 'front';
  /** Dungeon-Tor: nur zu sehen, solange es offen ist. */
  open?: boolean;
  /** Hin-und-her-Bewegung (Weltpixel), als Sinus über `period` Sekunden. */
  move?: Vec2;
  period?: number;
  /** Phasenversatz in Perioden (0..1). */
  phase?: number;
  /** Dauerdrehung in Grad pro Sekunde um `pivot`. */
  spin?: number;
  /** Pendeln (Amplitude in Grad) um `pivot`, Sinus über `period`. */
  swing?: number;
  /** Bildfolge (Figuren): je Zeitschritt von `period` 1 = sichtbar; `rest` = Bild fürs Ruhebild. */
  slots?: number[];
  rest?: boolean;
  /** Glocke: pendelt nur alle `ring` Sekunden und schwingt aus. */
  ring?: number;
  pivot?: Vec2;
  /** Stoff-/Blattwerk, das der Shader im Wind verformt; `amp` in Weltpixeln. */
  cloth?: 'flag' | 'banner' | 'bush';
  amp?: number;
  /** Zusatzebene über dem Grundbild: Fensterlicht bzw. Glanzmaske. */
  kind?: 'light' | 'shine';
  /** Lichtebene: Fenstermitten [x, y, Radius in Weltpixeln] für den Lichtschein. */
  windows?: [number, number, number][];
  warm?: boolean;
  /** Drehbare Waffe: `image` ist ein Sammelbild mit `turn` Richtungen in `cols` Spalten, `box` gilt je Richtung. */
  turn?: number;
  cols?: number;
  /** Geladenes Geschoss: nach dem Schuss kurz weg, bis nachgeladen ist. */
  load?: boolean;
}

/** Was ein Verteidigungsgebäude verschießt und wo je Richtung die Mündung liegt (0..1 des Grundbilds). */
export interface EffectShot {
  kind: 'bolt' | 'ball' | 'orb' | 'lightning' | 'beam';
  color: string;
  core: string;
  /** Größe des Geschosses in Weltpixeln. */
  r: number;
  muzzles: Vec2[];
}

export type EffectGlow = EffectSpot;

/**
 * Bereich eines FLACHEN Einzelbilds, den der Stoff-Shader an Ort und Stelle
 * verformt (alte Gebäude: die Fahne ist fest ins Bild gezeichnet). Der Bereich
 * darf Mast/Dach nicht enthalten; `flip` = Mast rechts vom Tuch.
 */
export interface EffectWarp {
  box: [number, number, number, number];
  cloth: 'flag' | 'banner' | 'bush';
  amp: number;
  flip: boolean;
}

export interface BuildingEffects {
  layers: EffectLayer[];
  glows: EffectGlow[];
  smoke: Vec2[];
  /** Brandrauch (Ruinen): schmaler und dunkler als Kaminrauch. */
  soot?: boolean;
  lightning?: { every: number; color: string; bolts: EffectBolt[] };
  clocks: EffectClock[];
  twinkles: EffectSpot[];
  orbits: EffectOrbit[];
  parts: EffectParts[];
  arcs: EffectSpot[];
  warps: EffectWarp[];
  shot?: EffectShot;
}

/** Färbt ein Bild Richtung Weiß-Cyan auf (Wolke/Gebäude im Blitzlicht). */
export const LIGHTNING_TINT = [0.45, 0, 0, 0, 0.5, 0, 0.45, 0, 0, 0.55, 0, 0, 0.45, 0, 0.6, 0, 0, 0, 1, 0];

type V = SharedValue<AnimValues>;

interface Box { x: number; y: number; w: number; h: number }

function boxOf(l: { box: [number, number, number, number] }, f: EffectFrame): Box {
  return {
    x: f.ix + l.box[0] * f.w,
    y: f.iy + l.box[1] * f.h,
    w: (l.box[2] - l.box[0]) * f.w,
    h: (l.box[3] - l.box[1]) * f.h,
  };
}

// ---------------------------------------------------------------------------
// Stoff und Glanz: je Ebene ein Shader, dessen Werte auf dem UI-Thread laufen.
// ---------------------------------------------------------------------------

const CLOTH_MODE = { flag: 0, banner: 1, bush: 2 } as const;

/** Fahne, Banner oder Busch im Wind. Die Zeichenfläche ist um den Ausschlag größer als das Bild. */
const ClothLayer = React.memo(function ClothLayer({ image, b, cloth, amp, seed, clock, whole, flip }: {
  image: SkImage; b: Box; cloth: 'flag' | 'banner' | 'bush'; amp: number; seed: number; clock: SharedValue<number>;
  /** Gesetzt: `image` ist das ganze Gebäudebild an dieser Lage, `b` nur der Ausschnitt mit dem Stoff. */
  whole?: Box;
  flip?: boolean;
}) {
  const { x, y, w, h } = b;
  const mode = CLOTH_MODE[cloth];
  const uniforms = useDerivedValue(() => {
    const t = clock.value / 1000;
    return { u_box: flip ? [x + w, y, -w, h] : [x, y, w, h], u_t: t + seed * 1.37, u_amp: t > 0 ? amp * windAt(t, x) : 0, u_mode: mode };
  });
  const m = whole ? 0 : amp * 2;
  const src = whole ?? b;
  return (
    <Rect x={x - m} y={y - m} width={w + 2 * m} height={h + 2 * m}>
      <Shader source={clothEffect!} uniforms={batched(uniforms)}>
        <ImageShader image={image} fit="fill" rect={rect(src.x, src.y, src.w, src.h)} tx="decal" ty="decal" />
      </Shader>
    </Rect>
  );
});

/** Lichtband, das alle paar Sekunden über Gold, Stahl und Kristall läuft. */
const ShineLayer = React.memo(function ShineLayer({ image, b, seed, clock }: {
  image: SkImage; b: Box; seed: number; clock: SharedValue<number>;
}) {
  const { x, y, w, h } = b;
  const uniforms = useDerivedValue(() => {
    const t = clock.value / 1000 + seed * 1.9;
    const band = w * 0.085;
    const p = Math.min(1, (t % 6.4) / 1.7); // 1,7 s Durchlauf, dann Pause (Band steht außerhalb)
    const from = x + y * 0.55 - band * 3;
    const to = x + w + (y + h) * 0.55 + band * 3;
    return { u_c: from + (to - from) * p, u_w: band };
  });
  return (
    <Rect x={x} y={y} width={w} height={h}>
      <Shader source={shineEffect!} uniforms={batched(uniforms)}>
        <ImageShader image={image} fit="fill" rect={rect(x, y, w, h)} tx="decal" ty="decal" />
      </Shader>
    </Rect>
  );
});

/** Zeichenknoten der Ebenen EINER Tiefe (Struktur fest, Werte animiert). */
function renderLayers(fx: BuildingEffects, f: EffectFrame, v: V, z: 'back' | 'front', litable: Set<number>, clock?: SharedValue<number>, from = 0, to = Infinity): React.ReactElement[] {
  const out: React.ReactElement[] = [];
  fx.layers.forEach((l, i) => {
    if (l.z !== z || i < from || i >= to) return;
    const b = boxOf(l, f);
    if (l.kind === 'shine') {
      if (clock && shineEffect) out.push(<ShineLayer key={`L${i}`} image={l.image} b={b} seed={i} clock={clock} />);
      return;
    }
    if (l.cloth && clock && clothEffect) {
      out.push(<ClothLayer key={`L${i}`} image={l.image} b={b} cloth={l.cloth} amp={l.amp ?? 2} seed={i} clock={clock} />);
      return;
    }
    if (l.turn) {
      // Fenster auf das Sammelbild: es zeigt immer nur die aktuelle Richtung.
      const rows = Math.ceil(l.turn / (l.cols ?? 1));
      out.push(
        <Group key={`L${i}`} transform={sel<Transforms3d>(v, `L${i}`)}>
          <Group clip={rect(b.x, b.y, b.w, b.h)}>
            <Group transform={sel<Transforms3d>(v, `L${i}F`)}>
              <SkiaImage image={l.image} x={b.x} y={b.y} width={b.w * (l.cols ?? 1)} height={b.h * rows} fit="fill" />
            </Group>
          </Group>
        </Group>,
      );
      return;
    }
    const pv = l.pivot ? vec(f.ix + l.pivot[0] * f.w, f.iy + l.pivot[1] * f.h) : undefined;
    const img = <SkiaImage image={l.image} x={b.x} y={b.y} width={b.w} height={b.h} fit="fill" />;
    if (l.kind === 'light') {
      const color = l.warm ? '#ffb84d' : '#6fe6ff';
      const moves = !!(l.move || l.spin || l.swing); // Fenster in festen Mauern: keine Bewegung abfragen
      out.push(
        <Group key={`L${i}`} transform={moves ? sel<Transforms3d>(v, `L${i}`) : undefined} origin={pv}>
          <Group opacity={sel<number>(v, `L${i}a`)}>{img}</Group>
          <Group opacity={sel<number>(v, `L${i}g`)} blendMode="screen">
            {windowGlow(l.windows ?? [], color, f)}
          </Group>
        </Group>,
      );
      return;
    }
    out.push(
      <Group key={`L${i}`} transform={sel<Transforms3d>(v, `L${i}`)} origin={pv}>
        {img}
        {litable.has(i) && (
          <Group opacity={sel<number>(v, `L${i}lit`)}>
            <SkiaImage image={l.image} x={b.x} y={b.y} width={b.w} height={b.h} fit="fill">
              <ColorMatrix matrix={LIGHTNING_TINT} />
            </SkiaImage>
          </Group>
        )}
      </Group>,
    );
  });
  return out;
}

/** Lampenschein: im Dorf flackernd (ein Shader), im Ruhebild feste Kreise ohne animierte Werte. */
function renderGlows(glows: EffectGlow[], f: EffectFrame, v: V, moving: boolean): React.ReactNode {
  if (moving) return renderSpots('G', v, 'glow', glows, f, 1.6);
  return glows.map((g, i) => {
    const cx = f.ix + g.at[0] * f.w;
    const cy = f.iy + g.at[1] * f.h;
    const r = g.r * 1.6;
    return (
      <Circle key={`g${i}`} cx={cx} cy={cy} r={r} opacity={GLOW_ALPHA}>
        <RadialGradient c={vec(cx, cy)} r={r} colors={[`${g.color}cc`, `${g.color}55`, `${g.color}00`]} positions={[0, 0.35, 1]} />
      </Circle>
    );
  });
}

/** Zeichentrick-Rauch: erst alle Umrisse, dann alle Füllungen → eine zusammenhängende Wolke. */
function renderSmoke(points: Vec2[], soot: boolean, v: V): React.ReactElement[] {
  const colors = soot ? ['#4b4550', '#77707c', '#9b949f'] : ['#9a9388', '#e3ddd2', '#fbf9f4'];
  const out: React.ReactElement[] = [];
  points.forEach((_, j) => {
    for (let pass = 0; pass < 3; pass++) {
      for (let k = 0; k < PUFFS; k++) {
        const id = `S${j}_${k}`;
        const key = ['ro', 'r', 'rh'][pass]!;
        const color = colors[pass]!;
        const q = pass === 2 ? 'h' : '';
        out.push(<Circle key={`${id}${key}`} cx={sel<number>(v, `${id}${q}x`)} cy={sel<number>(v, `${id}${q}y`)} r={sel<number>(v, `${id}${key}`)} color={color} />);
      }
    }
  });
  return out;
}

/** Vierzackiger Glanzstern um den Nullpunkt. */
function starPath(r: number): string {
  const q = r * 0.16;
  return `M 0 ${-r} Q ${q * 0.6} ${-q * 0.6} ${r} 0 Q ${q * 0.6} ${q * 0.6} 0 ${r} Q ${-q * 0.6} ${q * 0.6} ${-r} 0 Q ${-q * 0.6} ${-q * 0.6} 0 ${-r} Z`;
}

// ---------------------------------------------------------------------------
// Teilchengruppen: ein Shader je Gruppe (shaders.ts, sparkEffect).
// ---------------------------------------------------------------------------

/** '#rrggbb' → [r, g, b] in 0..1. */
function rgb(hex: string): number[] {
  return [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
}

function sparkSpec(kind: SparkKind, n: number, fixed: SparkSpec['fixed']): SparkSpec {
  return { slots: sparkSlots(n), turns: sparkTurns(kind), fixed };
}

/** Punkte mit eigener Farbe und eigenem Radius (× `scale`): Glanzsterne, Lampen. */
function spotSpec(kind: SparkKind, spots: EffectSpot[], scale: number): SparkSpec {
  const q = spots.flatMap((s) => [...rgb(s.color), s.r * scale]);
  const spec = sparkSpec(kind, spots.length, {});
  while (q.length < spec.slots * 4) q.push(0);
  return { ...spec, fixed: { u_q: q } };
}

/** So weit reichen Teilchen über ihre Fläche hinaus (Pendeln + eigener Radius). */
const PART_MARGIN: Partial<Record<EffectParts['kind'], number>> = { ember: 7, mote: 11, star: 7, rain: 17 };

function renderSpark(key: string, v: V | null, kind: SparkKind, n: number, x: number, y: number, w: number, h: number, fixed?: Uniforms): React.ReactElement | null {
  const source = sparkEffect(kind, sparkSlots(n));
  if (!source) return null;
  return (
    <Rect key={key} x={x} y={y} width={w} height={h}>
      <Shader source={source} uniforms={fixed ?? sel<Uniforms>(v, key)} />
    </Rect>
  );
}

/** Ein Rechteck um alle Punkte; `reach` = Reichweite als Vielfaches des Radius. */
function renderSpots(key: string, v: V | null, kind: SparkKind, spots: { at: Vec2; r: number }[], f: EffectFrame, reach: number, fixed?: Uniforms): React.ReactElement | null {
  if (spots.length === 0) return null;
  const m = Math.max(...spots.map((s) => s.r)) * reach;
  const xs = spots.map((s) => f.ix + s.at[0] * f.w);
  const ys = spots.map((s) => f.iy + s.at[1] * f.h);
  const x = Math.min(...xs) - m;
  const y = Math.min(...ys) - m;
  return renderSpark(key, v, kind, spots.length, x, y, Math.max(...xs) + m - x, Math.max(...ys) + m - y, fixed);
}

/** Lichtschein der Fenster einer Lichtgruppe; feste Werte, das Flackern macht die Deckkraft der Gruppe. */
function windowGlow(windows: [number, number, number][], color: string, f: EffectFrame): React.ReactElement | null {
  const spots = windows.map(([x, y, r]) => ({ at: [x, y] as Vec2, r, color }));
  const { slots, fixed } = spotSpec('window', spots, 1);
  const u_p = spots.flatMap((s) => [f.ix + s.at[0] * f.w, f.iy + s.at[1] * f.h, 1, 1]);
  while (u_p.length < slots * 4) u_p.push(0);
  return renderSpots('W', null, 'window', spots, f, 1, { ...fixed, u_p });
}

function orbitShape(q: EffectOrbit): React.ReactElement {
  const r = q.r;
  switch (q.kind) {
    case 'bird': {
      const p = `M ${-r} 0 Q ${-r * 0.5} ${-r * 0.75} 0 0 Q ${r * 0.5} ${-r * 0.75} ${r} 0 Q ${r * 0.45} ${-r * 0.2} ${r * 0.12} ${r * 0.3} L ${-r * 0.12} ${r * 0.3} Q ${-r * 0.45} ${-r * 0.2} ${-r} 0 Z`;
      return (
        <>
          <Path path={p} style="stroke" strokeWidth={1.8} strokeJoin="round" color="#5b6b8c" />
          <Path path={p} color={q.color} />
        </>
      );
    }
    case 'ball':
      return (
        <>
          <Circle cx={0} cy={0} r={r + 0.9} color="#8a6420" />
          <Circle cx={0} cy={0} r={r} color={q.color} />
          <Circle cx={-r * 0.3} cy={-r * 0.35} r={r * 0.32} color="#ffffff" />
        </>
      );
    default:
      return (
        <>
          <Circle cx={0} cy={0} r={r * 1.5}>
            <RadialGradient c={vec(0, 0)} r={r * 1.5} colors={[`${q.color}aa`, `${q.color}00`]} />
          </Circle>
          <Circle cx={0} cy={0} r={r * 0.5} color="#ffffff" />
        </>
      );
  }
}

/** Kreisende Lichter, Sterne, Vögel: `side` b = Anteil hinter dem Gebäude, f = davor. */
function renderOrbits(orbits: EffectOrbit[], f: EffectFrame, v: V, side: 'b' | 'f'): React.ReactElement[] {
  const out: React.ReactElement[] = [];
  orbits.forEach((q, i) => {
    if (q.kind === 'star') {
      const rx = Math.hypot(q.u[0], q.v[0]) + q.r * 2;
      const ry = Math.hypot(q.u[1], q.v[1]) + q.r * 2;
      const el = renderSpark(`O${i}${side}`, v, 'orbit', q.n, f.ix + q.c[0] * f.w - rx, f.iy + q.c[1] * f.h - ry, 2 * rx, 2 * ry);
      if (el) out.push(el);
      return;
    }
    for (let k = 0; k < q.n; k++) {
      const id = `O${i}_${k}`;
      out.push(
        <Group key={id + side} opacity={sel<number>(v, id + side)} transform={sel<Transforms3d>(v, id)}>
          {orbitShape(q)}
        </Group>,
      );
    }
  });
  return out;
}

/** Sternschnuppe: Schweif + Stern (einzeln, deshalb eigener Zeichenknoten). */
function meteorShape(color: string): React.ReactElement {
  return (
    <>
      <Line p1={vec(0, 0)} p2={vec(34, -15)} strokeWidth={2.4} strokeCap="round">
        <LinearGradient start={vec(0, 0)} end={vec(34, -15)} colors={['#ffffff', `${color}99`, `${color}00`]} />
      </Line>
      <Path path={starPath(5.5)} color="#ffffff" />
    </>
  );
}

/** Regen und Sternschnuppen liegen hinter den vorderen Ebenen, der Rest ganz vorn. */
function renderParts(parts: EffectParts[], f: EffectFrame, v: V, kinds: EffectParts['kind'][]): React.ReactElement[] {
  const out: React.ReactElement[] = [];
  parts.forEach((q, i) => {
    if (!kinds.includes(q.kind)) return;
    if (q.kind !== 'meteor') {
      const m = PART_MARGIN[q.kind]!;
      const el = renderSpark(`P${i}`, v, q.kind, q.n, f.ix + q.at[0] * f.w - q.w / 2 - m, f.iy + q.at[1] * f.h - q.h / 2 - m, q.w + 2 * m, q.h + 2 * m);
      if (el) out.push(el);
      return;
    }
    for (let k = 0; k < q.n; k++) {
      const id = `P${i}_${k}`;
      out.push(
        <Group key={id} opacity={sel<number>(v, `${id}a`)} transform={sel<Transforms3d>(v, id)}>
          {meteorShape(q.color)}
        </Group>,
      );
    }
  });
  return out;
}

function renderClocks(clocks: EffectClock[], f: EffectFrame, v: V, seconds: boolean): React.ReactElement[] {
  return clocks.map((k, i) => {
    const c = vec(f.ix + k.c[0] * f.w, f.iy + k.c[1] * f.h);
    return (
      <Group key={`K${i}`}>
        <Line p1={c} p2={sel<SkPoint>(v, `K${i}_0`)} strokeWidth={2.1} strokeCap="round" color="#3b2b24" />
        <Line p1={c} p2={sel<SkPoint>(v, `K${i}_1`)} strokeWidth={1.4} strokeCap="round" color="#3b2b24" />
        {seconds && <Line p1={c} p2={sel<SkPoint>(v, `K${i}_2`)} strokeWidth={0.8} strokeCap="round" color="#c8322b" />}
        <Circle c={c} r={1.4} color="#3b2b24" />
      </Group>
    );
  });
}

/** Funkenbögen: je Farbe ein Pfad mit Schein und hellem Kern. */
function renderArcs(colors: string[], v: V): React.ReactElement[] {
  return colors.map((color, g) => {
    const path = sel<string>(v, `A${g}`);
    return (
      <Group key={`A${g}`} style="stroke" strokeJoin="round" strokeCap="round">
        <Path path={path} strokeWidth={3} color={color} opacity={0.4} />
        <Path path={path} strokeWidth={1.1} color="#ffffff" />
      </Group>
    );
  });
}

function renderLightning(l: NonNullable<BuildingEffects['lightning']>, f: EffectFrame, v: V): React.ReactElement {
  const main = sel<string>(v, 'Bmain');
  const branches = sel<string>(v, 'Bbr');
  return (
    <Group key="B">
      {/* Einschlag-Glühen am Ziel */}
      {renderSpots('Bhit', v, 'impact', l.bolts.map((b) => ({ at: b.b, r: 11 })), f, 1)}
      {/* weicher Kanal, Äste, heller Kern */}
      <Group opacity={sel<number>(v, 'BI')} style="stroke" strokeJoin="round" strokeCap="round">
        <Path path={main} strokeWidth={5} color={l.color} opacity={0.6}>
          <BlurMask blur={3} style="normal" />
        </Path>
        <Path path={branches} strokeWidth={3} color={l.color} opacity={0.45}>
          <BlurMask blur={2} style="normal" />
        </Path>
        <Path path={branches} strokeWidth={0.8} color="#ffffff" opacity={0.85} />
        <Path path={main} strokeWidth={1.5} color="#ffffff" />
      </Group>
    </Group>
  );
}

interface FxImageProps {
  fx: BuildingEffects;
  /** Lage des Grundbilds in Weltpixeln. */
  frame: EffectFrame;
  image: SkImage;
  /** Effekte ausgeschaltet („Effekte reduzieren") → Ruhebild. */
  still: boolean;
  /** Kampf: nur, was unter bzw. über der drehbaren Waffe liegt (die Waffe selbst fehlt dann). */
  part?: 'under' | 'over';
}

/** Lage der drehbaren Waffe in der Ebenenliste: [erste, letzte + 1]; null = keine. */
export function weaponRange(fx: BuildingEffects): [number, number] | null {
  const first = fx.layers.findIndex((l) => l.turn);
  if (first < 0) return null;
  let end = first;
  while (fx.layers[end]?.turn) end++;
  return [first, end];
}

/** Feste Zahlen einer Ebene für die Worklets. */
export function layerSpec(l: EffectLayer, f: EffectFrame): LayerSpec {
  return {
    move: l.move ?? [0, 0],
    period: l.period ?? 4,
    phase: l.phase ?? 0,
    spin: l.spin ?? 0,
    swing: l.swing ?? 0,
    ring: l.ring ?? 0,
    slots: l.slots ?? [],
    rest: l.rest ?? false,
    pivot: !!l.pivot,
    light: l.kind !== 'light' ? 0 : l.warm ? 1 : 2,
    turn: l.turn ?? 0,
    cols: l.cols ?? 1,
    cell: [(l.box[2] - l.box[0]) * f.w, (l.box[3] - l.box[1]) * f.h],
  };
}

const fxIds = new WeakMap<BuildingEffects, number>();
let nextFxId = 1;

/**
 * Wechseln die Effekte (Baustelle fertig, neue Stufe, „Effekte reduzieren"), beginnt das
 * Bild von vorn. Sonst läse Skia für ein Bild die Werte der alten Effekte: Fehlt darin
 * eine Shader-Angabe der neuen, stürzt die App ab (Gerätetest: stufenwechsel.sh).
 */
export function BuildingFxImage(props: FxImageProps): React.ReactElement {
  const anim = useContext(VillageAnimContext);
  const moving = !props.still && anim?.clock !== undefined;
  let id = fxIds.get(props.fx);
  if (id === undefined) fxIds.set(props.fx, (id = nextFxId++));
  return <FxImage key={`${id}${moving ? 'm' : 's'}`} {...props} />;
}

/**
 * Gebäudebild MIT Effekten: hintere Ebenen, Grundbild, Blitzlicht-Tönung,
 * vordere Ebenen + Lampen + Rauch + Blitze. Alle Bewegungen hängen an der
 * UI-Thread-Uhr des Kontexts; ohne Kontext bleibt das Ruhebild.
 */
function FxImage({ fx, frame, image, still, part }: FxImageProps): React.ReactElement {
  const anim = useContext(VillageAnimContext);
  const clock = still ? undefined : anim?.clock;
  const { ix, iy, w, h } = frame;
  const arcColors = useMemo(() => [...new Set(fx.arcs.map((a) => a.color))], [fx]);
  const spec = useMemo<FxSpec>(
    () => ({
      f: { ix, iy, w, h },
      layers: fx.layers.map((l) => layerSpec(l, { ix, iy, w, h })),
      glows: fx.glows.map((g) => g.at),
      glowSpark: spotSpec('glow', fx.glows, 1.6),
      smoke: fx.smoke,
      smokeSize: fx.soot ? 0.55 : 1,
      every: fx.lightning?.every ?? 0,
      bolts: fx.lightning?.bolts.map((b) => ({ a: b.a, b: b.b, layer: b.layer })) ?? [],
      twinkles: fx.twinkles.map((s) => s.at),
      twinkleSpark: spotSpec('twinkle', fx.twinkles, 1),
      orbits: fx.orbits,
      orbitSparks: fx.orbits.map((q) => (q.kind === 'star' ? sparkSpec('orbit', q.n, { u_col: rgb(q.color), u_size: q.r }) : null)),
      parts: fx.parts,
      partSparks: fx.parts.map((q) => (q.kind === 'meteor' ? null : sparkSpec(q.kind, q.n, { u_col: rgb(q.color) }))),
      arcs: fx.arcs.map((a) => ({ at: a.at, r: a.r, g: arcColors.indexOf(a.color) })),
      arcGroups: arcColors.length,
      impactSpark: { ...sparkSpec('impact', fx.lightning?.bolts.length ?? 0, { u_col: rgb(fx.lightning?.color ?? '#ffffff') }) },
      clocks: fx.clocks,
      tz: new Date().getTimezoneOffset(),
    }),
    [fx, arcColors, ix, iy, w, h],
  );
  const v = useDerivedValue(() => {
    const c = clock ? clock.value : 0;
    return computeFx(spec, c > 0 ? c / 1000 : null);
  });
  // Stoffbereiche: das Grundbild spart sie aus, der Shader zeichnet sie verformt.
  const warps = useMemo(() => fx.warps.map((q) => ({ ...q, b: boxOf(q, { ix, iy, w, h }) })), [fx, ix, iy, w, h]);
  const hole = useMemo(() => warps.map(({ b }) => `M ${b.x} ${b.y} h ${b.w} v ${b.h} h ${-b.w} Z`).join(' '), [warps]);
  const base = <SkiaImage image={image} x={ix} y={iy} width={w} height={h} fit="contain" />;
  const litable = useMemo(() => new Set((fx.lightning?.bolts ?? []).map((b) => b.layer)), [fx]);
  const weapon = part ? weaponRange(fx) : null;
  const under = (
    <>
      {clock && renderParts(fx.parts, frame, v, ['meteor'])}
      {clock && renderOrbits(fx.orbits, frame, v, 'b')}
      {renderLayers(fx, frame, v, 'back', litable, clock)}
      {clock && clothEffect && warps.length > 0 ? (
        <>
          <Group clip={hole} invertClip>{base}</Group>
          {warps.map((q, i) => (
            <ClothLayer key={`W${i}`} image={image} b={q.b} whole={{ x: ix, y: iy, w, h }} cloth={q.cloth} amp={q.amp} flip={q.flip} seed={i + ix * 0.01} clock={clock} />
          ))}
        </>
      ) : base}
      {/* Blitzlicht: das Gebäude leuchtet beim Einschlag kurz bläulich auf */}
      {fx.lightning && (
        <Group opacity={sel<number>(v, 'tint')}>
          <SkiaImage image={image} x={ix} y={iy} width={w} height={h} fit="contain">
            <ColorMatrix matrix={LIGHTNING_TINT} />
          </SkiaImage>
        </Group>
      )}
      {renderClocks(fx.clocks, frame, v, clock !== undefined)}
      {clock && renderParts(fx.parts, frame, v, ['rain'])}
      {renderLayers(fx, frame, v, 'front', litable, clock, 0, weapon?.[0])}
    </>
  );
  const over = (
    <>
      {weapon && renderLayers(fx, frame, v, 'front', litable, clock, weapon[1])}
      {renderGlows(fx.glows, frame, v, clock !== undefined)}
      {clock && renderSmoke(fx.smoke, fx.soot === true, v)}
      {clock && renderOrbits(fx.orbits, frame, v, 'f')}
      {clock && renderArcs(arcColors, v)}
      {clock && renderParts(fx.parts, frame, v, ['ember', 'mote', 'star'])}
      {clock && renderSpots('T', v, 'twinkle', fx.twinkles, frame, 1.8)}
      {clock && fx.lightning && renderLightning(fx.lightning, frame, v)}
    </>
  );
  return (
    <Group>
      {part !== 'over' && under}
      {part !== 'under' && over}
    </Group>
  );
}
