import { Skia } from '@shopify/react-native-skia';
import type { SkImage, SkRuntimeEffect } from '@shopify/react-native-skia';

/**
 * GPU-Shader (SkSL, Phase-6-Politur „grenzenlos"). Echte prozedurale Texturen +
 * Beleuchtung statt flacher Vektor-Füllungen:
 *  - BACKDROP: animierter atmosphärischer Hintergrund (Bildschirmraum) — driftende
 *    Nebel/Aurora + Lichtblob + Vignette, lebt über die Zeit.
 *  - GROUND: prozeduraler Boden (Welt-Koordinaten → pant stabil mit) — Gras bzw.
 *    Schlachtfeld-Erde per fBm-Noise, mit Wind-Schimmer und Halmspitzen-Glanz.
 *
 * Kompilierung ist null-sicher: schlägt `Make` fehl (alte GPU/Treiber), liefert
 * der Helfer `null` und die Aufrufer fallen auf die bisherigen Verläufe zurück.
 */

/**
 * RAUSCH-KACHEL: Boden und Hintergrund brauchen je Bildpunkt mehrfaches fBm-Rauschen.
 * Das hängt nicht von der Zeit ab, also wird es EINMAL beim Start in ein nahtlos
 * wiederholbares Bild gerechnet; die Shader lesen es nur noch (1 Zugriff statt ~40
 * Hash-Rechnungen je Bildpunkt und Bild). Kanäle: r = grobes fBm, g = feines fBm
 * (Halme), b = Einzelrauschen (Sprenkel).
 */
const NOISE_TILE = 512; // Weltpixel je Kachel
const NOISE_RES = 2; // Bildpunkte je Weltpixel
const NOISE_CELLS = 28; // grobe Rauschzellen je Kachel (ganzzahlig → nahtlos)
const NOISE_SRC = `
float hash21(float2 p){
  p = fract(p * float2(123.34, 456.21));
  p += dot(p, p + 45.32);
  return fract(p.x * p.y);
}
float vnoise(float2 p, float per){
  float2 i = floor(p);
  float2 f = fract(p);
  float a = hash21(mod(i, per));
  float b = hash21(mod(i + float2(1.0, 0.0), per));
  float c = hash21(mod(i + float2(0.0, 1.0), per));
  float d = hash21(mod(i + float2(1.0, 1.0), per));
  float2 u = f * f * (3.0 - 2.0 * f);
  return mix(mix(a, b, u.x), mix(c, d, u.x), u.y);
}
float fbm(float2 p, float per){
  float v = 0.0;
  float a = 0.5;
  for (int i = 0; i < 5; i++){
    v += a * vnoise(p, per);
    p = p * 2.0 + float2(7.0, 3.0);
    per *= 2.0;
    a *= 0.5;
  }
  return v;
}
half4 main(float2 fc){
  float2 t = fc / ${(NOISE_TILE * NOISE_RES).toFixed(1)};
  return half4(fbm(t * ${NOISE_CELLS.toFixed(1)}, ${NOISE_CELLS.toFixed(1)}), fbm(t * 120.0, 120.0), vnoise(t * 460.0, 460.0), 1.0);
}
`;

const NOISE_LIB = `
float hash21(float2 p){
  p = fract(p * float2(123.34, 456.21));
  p += dot(p, p + 45.32);
  return fract(p.x * p.y);
}
float vnoise(float2 p){
  float2 i = floor(p);
  float2 f = fract(p);
  float a = hash21(i);
  float b = hash21(i + float2(1.0, 0.0));
  float c = hash21(i + float2(0.0, 1.0));
  float d = hash21(i + float2(1.0, 1.0));
  float2 u = f * f * (3.0 - 2.0 * f);
  return mix(mix(a, b, u.x), mix(c, d, u.x), u.y);
}
float fbm(float2 p){
  float v = 0.0;
  float a = 0.5;
  for (int i = 0; i < 5; i++){
    v += a * vnoise(p);
    p = p * 2.02 + float2(7.1, 3.3);
    a *= 0.5;
  }
  return v;
}
`;

const BACKDROP_SRC = `
uniform shader noise;
uniform float2 u_res;
uniform float u_time;
half4 main(float2 fc){
  float2 uv = fc / u_res;
  // Grund-Verlauf (tiefes Türkis oben → fast schwarz unten)
  float3 top = float3(0.09, 0.20, 0.19);
  float3 bot = float3(0.02, 0.05, 0.05);
  float3 col = mix(top, bot, clamp(uv.y, 0.0, 1.0));
  // driftende Nebelbänder
  float n = noise.eval((uv * float2(3.0, 2.2) + float2(u_time * 0.025, u_time * 0.01)) * ${((NOISE_TILE * NOISE_RES) / NOISE_CELLS).toFixed(4)}).r;
  float bands = smoothstep(0.42, 0.78, n);
  col += float3(0.04, 0.16, 0.11) * bands;
  // weicher wandernder Lichtblob
  float2 lc = float2(0.5 + 0.20 * sin(u_time * 0.05), 0.40 + 0.10 * cos(u_time * 0.04));
  float d = distance(uv, lc);
  col += float3(0.10, 0.14, 0.09) * smoothstep(0.55, 0.0, d);
  // Vignette
  float vig = smoothstep(1.15, 0.25, distance(uv, float2(0.5, 0.45)));
  col *= mix(0.5, 1.0, vig);
  return half4(col, 1.0);
}
`;

const GROUND_SRC = `
uniform shader noise;
uniform float u_time;
uniform float u_grass;   // 1 = Gras, 0 = Schlachtfeld
half4 main(float2 p){
  // p = Welt-Koordinaten (stabil beim Pannen)
  float wind = sin(u_time * 0.6 + p.x * 0.02) * 1.1;
  half3 t = noise.eval((p + float2(0.0, wind)) * ${NOISE_RES.toFixed(1)}).rgb;
  float n = t.r;
  float3 grassA = float3(0.33, 0.58, 0.24);
  float3 grassB = float3(0.15, 0.35, 0.13);
  float3 dirtA  = float3(0.46, 0.28, 0.21);
  float3 dirtB  = float3(0.27, 0.15, 0.12);
  float3 hi = mix(dirtA, grassA, u_grass);
  float3 lo = mix(dirtB, grassB, u_grass);
  float3 col = mix(lo, hi, clamp(n * 1.15, 0.0, 1.0));
  // hellere Halmspitzen
  col = mix(col, col * 1.18, smoothstep(0.55, 0.82, float(t.g)));
  // feine dunkle Sprenkel (Erdklümpchen)
  col *= 0.9 + 0.2 * n;
  col = mix(col, col * 0.82, smoothstep(0.85, 0.95, float(t.b)));
  return half4(col, 1.0);
}
`;

/**
 * MATERIAL-Shader für Gebäudeflächen: prozeduraler Stein-Quaderverband / Holz-
 * planken / Putz / Metall — flächengenau über eine Welt-UV-Projektion (u_o +
 * u_ux/u_vy = Ursprung + Flächen-Achsen), damit Steinlagen waagerecht und Planken
 * der Wand folgen und beim Pannen stabil bleiben. `u_shade` = Richtungslicht.
 */
const MATERIAL_SRC = `
uniform float2 u_o;     // Flächen-Ursprung (Welt)
uniform float2 u_ux;    // horizontale Flächen-Achse
uniform float2 u_vy;    // vertikale Flächen-Achse (nach unten)
uniform float3 u_col;   // Basisfarbe
uniform float u_mat;    // 0 Stein, 1 Holz, 2 Putz, 3 Metall
uniform float u_shade;  // Richtungs-Helligkeit
uniform float u_time;
${NOISE_LIB}
half4 main(float2 p){
  float2 rel = p - u_o;
  float ulen = max(length(u_ux), 0.001);
  float vlen = max(length(u_vy), 0.001);
  float uu = dot(rel, u_ux) / ulen;   // Welt-Pixel entlang der Fläche (quer)
  float vv = dot(rel, u_vy) / vlen;   // Welt-Pixel entlang der Fläche (runter)
  float3 col = u_col;
  if (u_mat < 0.5) {
    // STEIN — Quaderverband mit Fugen + Tönung je Stein
    float course = 11.0;
    float row = floor(vv / course);
    float offs = mod(row, 2.0) * 0.5;
    float bw = 17.0;
    float bx = uu / bw + offs;
    float fx = fract(bx);
    float fy = fract(vv / course);
    float joint = smoothstep(0.0, 0.07, fx) * smoothstep(1.0, 0.93, fx) * smoothstep(0.0, 0.12, fy) * smoothstep(1.0, 0.86, fy);
    float tone = vnoise(float2(floor(bx), row) + 0.5);
    col *= 0.8 + 0.32 * tone;
    col = mix(col * 0.5, col, joint);
  } else if (u_mat < 1.5) {
    // HOLZ — senkrechte Planken + Maserung
    float pw = 9.5;
    float plank = floor(uu / pw);
    float fx = fract(uu / pw);
    float gap = smoothstep(0.0, 0.09, fx) * smoothstep(1.0, 0.91, fx);
    float grain = fbm(float2(uu * 0.1, vv * 0.45) + plank * 5.0);
    col *= 0.82 + 0.34 * grain;
    col = mix(col * 0.58, col, gap);
  } else if (u_mat < 2.5) {
    // PUTZ — glatt mit feinen Flecken
    float n = fbm(float2(uu, vv) * 0.09);
    col *= 0.9 + 0.18 * n;
  } else {
    // METALL/GOLD — glatt mit Glanzstreifen
    float n = vnoise(float2(uu, vv) * 0.3);
    float g = fract(uu * 0.018 - u_time * 0.06);
    float glint = smoothstep(0.46, 0.5, g) * smoothstep(0.54, 0.5, g);
    col *= 0.9 + 0.12 * n;
    col += u_col * glint * 0.6;
  }
  // Ambiente-Verdunkelung zum Fuß + Richtungslicht
  col *= 1.06 - 0.16 * clamp(vv / vlen, 0.0, 1.0);
  col *= u_shade;
  return half4(col, 1.0);
}
`;

/**
 * STOFF IM WIND: verschiebt die Abtastung eines Bilds (Fahne, Banner, Busch) und
 * legt harte Faltenschatten darüber (Cel-Look, passend zu den Blender-Bildern).
 * u_mode 0 = Fahne (links am Mast fest), 1 = Banner (oben fest), 2 = Busch (unten fest).
 */
const CLOTH_SRC = `
uniform shader img;
uniform float4 u_box;
uniform float u_t;
uniform float u_amp;
uniform float u_mode;
half4 main(float2 xy){
  float2 p = (xy - u_box.xy) / u_box.zw;
  float2 d = float2(0.0);
  float s = 0.0;
  if (u_mode < 0.5) {
    float k = clamp(p.x, 0.0, 1.0);
    k = k * (1.7 - 0.7 * k);
    float a = p.x * 7.5 - u_t * 5.6 + p.y * 0.9;
    d.y = u_amp * k * (sin(a) + 0.25 * sin(a * 1.9 + 1.0));
    d.x = u_amp * 0.4 * k * cos(a);
    s = cos(a) * smoothstep(0.02, 0.25, k);
  } else if (u_mode < 1.5) {
    float k = clamp(p.y, 0.0, 1.0);
    float a = p.y * 3.4 - u_t * 2.3;
    d.x = u_amp * k * sin(a);
    d.y = u_amp * 0.35 * k * cos(a * 0.8 + p.x * 3.0);
    s = sin(p.x * 7.5 + p.y * 2.4 - u_t * 2.3) * (0.3 + 0.7 * k);
  } else {
    float k = clamp(1.0 - p.y, 0.0, 1.0);
    d.x = u_amp * k * (sin(u_t * 1.7 + p.y * 2.0) + 0.35 * sin(u_t * 4.9 + p.x * 6.0));
    d.y = u_amp * 0.3 * k * sin(u_t * 3.1 + p.x * 5.0);
  }
  half4 c = img.eval(xy - d);
  s *= min(1.0, u_amp);
  float hi = smoothstep(0.45, 0.6, s) * 0.17;
  float lo = smoothstep(0.35, 0.5, -s) * 0.24;
  c.rgb = mix(c.rgb, half3(c.a), half(hi)) * half(1.0 - lo);
  return c;
}
`;

/** GLANZ: ein schräges Lichtband wandert über die Maske der Gold-/Stahl-/Kristallteile. */
const SHINE_SRC = `
uniform shader img;
uniform float u_c;
uniform float u_w;
half4 main(float2 xy){
  float d = xy.x + xy.y * 0.55 - u_c;
  float b = smoothstep(u_w, u_w * 0.55, abs(d)) * 0.8 + smoothstep(u_w * 0.3, u_w * 0.12, abs(d + u_w * 1.7)) * 0.5;
  half a = img.eval(xy).a * half(b);
  return half4(1.0, 0.985, 0.9, 1.0) * a;
}
`;

/**
 * TEILCHENGRUPPE: zeichnet alle Teilchen einer Gruppe in EINEM Rechteck. Vorher war
 * jedes Teilchen ein eigener Zeichenknoten mit eigenen animierten Werten, die Skia
 * jedes Bild einzeln abholt — auf Stufe 10 fast die halbe Dauerlast des Dorfs.
 * u_p = [x, y, Größe, Deckkraft] je Platz (Deckkraft 0 = leer), u_r = Drehung.
 */
export type SparkKind = 'ember' | 'mote' | 'star' | 'rain' | 'feather' | 'orbit' | 'twinkle' | 'glow' | 'window' | 'impact';

const SPARK_LIB = `
float cov(float x){ return clamp(x / 0.6 + 0.5, 0.0, 1.0); }
half4 ink(float3 c, float a){ return half4(half3(c * a), half(a)); }
half4 over(half4 a, half4 b){ return a + b * (1.0 - a.a); }
// Vierzackiger Glanzstern mit Radius r
float star(float2 d, float r){
  float2 q = sqrt(abs(d) / r);
  float e = 1.0 + 0.36 * q.x * q.y / max((q.x + q.y) * (q.x + q.y), 0.001);
  return clamp((e - q.x - q.y) * r * 0.9 + 0.5, 0.0, 1.0);
}
`;

/** Aussehen je Art: d = Abstand zur Mitte (gedreht, unskaliert), s = Größe. `reach` = Radius in Weltpixeln. */
const SPARK_SHAPES: Record<SparkKind, { reach: number; body: string }> = {
  ember: { reach: 4, body: `
    float l = length(d);
    return over(ink(float3(1.0, 0.886, 0.627), cov(1.5 * s - l)), ink(col, 0.333 * cov(3.4 * s - l)));` },
  mote: { reach: 5.5, body: `
    float t = length(d) / (4.2 * s);
    if (t >= 1.0) return half4(0.0);
    return t < 0.3 ? ink(mix(float3(1.0), col, t / 0.3), mix(1.0, 0.733, t / 0.3)) : ink(col, 0.733 * (1.0 - t) / 0.7);` },
  star: { reach: 6.5, body: `
    return ink(col, star(d, 6.0 * s));` },
  rain: { reach: 6.5, body: `
    float2 a = d - float2(1.5, -5.0);
    float2 b = float2(-2.0, 10.0);
    return ink(col, cov(0.65 - length(a - b * clamp(dot(a, b) / 104.0, 0.0, 1.0))));` },
  feather: { reach: 9.5, body: `
    float2 q = d / s;
    float t = clamp((sqrt(max(64.0 + 8.0 * (q.y + 7.0), 0.0)) - 8.0) / 4.0, 0.0, 1.0);
    float w = q.y < 3.0 ? 6.8 * t * (1.0 - t) + 1.6 * t * t : 1.6 - 1.2 * (q.y - 3.0) / 3.5;
    float e = min(w - abs(q.x), min(q.y + 7.0, 6.5 - q.y)) * s;
    return over(ink(col, cov(e)), ink(float3(0.561, 0.651, 0.8), cov(e + 0.7)));` },
  orbit: { reach: 14, body: `
    float r = u_size * s;
    float g = max(0.0, 1.0 - length(d) / (r * 1.5));
    return over(ink(float3(1.0), star(d, r)), ink(col, 0.667 * g));` },
  // Lampen- und Fensterschein (size = Radius), Einschlag-Glühen eines Blitzes
  glow: { reach: 0, body: `
    float t = length(d) / size;
    return ink(col, t < 0.35 ? mix(0.8, 0.333, t / 0.35) : 0.333 * max(0.0, 1.0 - t) / 0.65);` },
  window: { reach: 0, body: `
    float t = length(d) / size;
    return ink(col, t < 0.45 ? mix(0.667, 0.25, t / 0.45) : 0.25 * max(0.0, 1.0 - t) / 0.55);` },
  impact: { reach: 11, body: `
    float t = length(d) / 11.0;
    return t < 0.35 ? ink(mix(float3(1.0), col, t / 0.35), mix(0.933, 0.533, t / 0.35)) : ink(col, 0.533 * max(0.0, 1.0 - t) / 0.65);` },
  twinkle: { reach: 0, body: `
    float g = max(0.0, 1.0 - length(d) / (size * 1.1));
    return over(ink(float3(1.0), star(d, size * 1.35 * s)), ink(col, 0.6 * g));` },
};

/** Plätze im Shader für n Teilchen (wenige feste Größen → wenige Übersetzungen). */
export function sparkSlots(n: number): number {
  return [4, 6, 8, 12, 16, 24].find((k) => n <= k) ?? n;
}

const sparkCache = new Map<string, SkRuntimeEffect | null>();

export function sparkEffect(kind: SparkKind, slots: number): SkRuntimeEffect | null {
  const key = kind + slots;
  let fx = sparkCache.get(key);
  if (fx === undefined) {
    const { reach, body } = SPARK_SHAPES[kind];
    const own = kind === 'twinkle' || kind === 'glow' || kind === 'window'; // eigene Farbe und Größe je Platz
    const turns = sparkTurns(kind);
    fx = compile(`
uniform float4 u_p[${slots}];
${turns ? `uniform float u_r[${slots}];` : ''}
${own ? `uniform float4 u_q[${slots}];` : 'uniform float3 u_col;'}
${kind === 'orbit' ? 'uniform float u_size;' : ''}
${SPARK_LIB}
half4 shape(float2 d, float s, float3 col, float size){${body}
}
half4 main(float2 xy){
  half4 o = half4(0.0);
  for (int i = 0; i < ${slots}; i++) {
    float4 p = u_p[i];
    float2 d = xy - p.xy;
    float reach = ${own ? 'u_q[i].w * 1.8' : reach.toFixed(1)};
    if (p.w > 0.004 && dot(d, d) < reach * reach) {
      ${turns ? 'float c = cos(u_r[i]); float n = sin(u_r[i]); d = float2(c * d.x + n * d.y, c * d.y - n * d.x);' : ''}
      o = over(shape(d, p.z, ${own ? 'u_q[i].rgb, u_q[i].w' : 'u_col, 0.0'}) * half(p.w), o);
    }
  }
  return o;
}
`);
    sparkCache.set(key, fx);
  }
  return fx;
}

/** Dreht sich die Art? (Sonst braucht der Shader keine Winkel.) */
export function sparkTurns(kind: SparkKind): boolean {
  return kind === 'star' || kind === 'feather' || kind === 'orbit' || kind === 'twinkle';
}

function compile(src: string): SkRuntimeEffect | null {
  try {
    return Skia.RuntimeEffect.Make(src) ?? null;
  } catch {
    return null;
  }
}

/** Rausch-Kachel (siehe NOISE_SRC); null → Aufrufer zeigen die Verläufe. */
function bakeNoise(): SkImage | null {
  try {
    const px = NOISE_TILE * NOISE_RES;
    const effect = compile(NOISE_SRC);
    const surface = Skia.Surface.MakeOffscreen(px, px);
    if (!effect || !surface) return null;
    const paint = Skia.Paint();
    paint.setShader(effect.makeShader([]));
    surface.getCanvas().drawPaint(paint);
    surface.flush();
    // Kein GPU-Bild behalten: es gehört zum Kontext dieses Threads, gezeichnet wird auf dem UI-Thread.
    const image = surface.makeImageSnapshot().makeNonTextureImage();
    surface.dispose();
    return image;
  } catch {
    return null;
  }
}

export const noiseImage: SkImage | null = bakeNoise();
export const backdropEffect: SkRuntimeEffect | null = noiseImage && compile(BACKDROP_SRC);
export const groundEffect: SkRuntimeEffect | null = noiseImage && compile(GROUND_SRC);
export const materialEffect: SkRuntimeEffect | null = compile(MATERIAL_SRC);

export const clothEffect: SkRuntimeEffect | null = compile(CLOTH_SRC);
export const shineEffect: SkRuntimeEffect | null = compile(SHINE_SRC);

/** Material-IDs für den MATERIAL-Shader. */
export const MAT = { stone: 0, wood: 1, plaster: 2, metal: 3 } as const;
