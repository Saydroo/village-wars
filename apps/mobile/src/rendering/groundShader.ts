/**
 * BODEN-SHADER (SkSL): Meer und Wiese in EINER Fläche, in Welt-Koordinaten.
 * Nur Text und Farben, ohne App-Importe — die PC-Vorschau (design/blender/_scripts/
 * boden_vorschau.mjs) zeichnet mit genau diesem Quelltext.
 *
 * `map` ist die Landkarte aus boden_anime.py: r = Abstand zur Graskante, g = Abstand
 * zur Wasserlinie, b = Wiesenflecken (0..1 gleichverteilt, Schwellwert = Flächenanteil).
 * `noise` ist dasselbe Bild, aber gekachelt: b läuft an den Rändern nahtlos weiter (Meer, Wolken).
 * `tile` ist die Graskachel aus boden_export.py: r = dunkle, g = helle Halme.
 * Alle Kanten sind hart (Cel-Look); sie bleiben in jeder Zoomstufe scharf, weil nur
 * weiche Abstandswerte gespeichert sind.
 */
export interface GroundPalette {
  base: string; light: string; dark: string; bladeDark: string; bladeLight: string; edge: string; line: string;
  sea: string; seaLight: string; shallow: string; wave: string;
}

/** Je Jahreszeit: `grass` = eigenes Dorf, `battle` = gegnerisches Dorf im Abendlicht, damit man den Kampf sofort erkennt. */
export const GROUND_PALETTES = {
  spring: {
    grass: {
      base: '#8CD058', light: '#A6DF68', dark: '#78C04E', bladeDark: '#62AA44', bladeLight: '#CBF28A', edge: '#72B84A', line: '#356B2E',
      sea: '#3DB2D4', seaLight: '#52C2DF', shallow: '#8AE2E4', wave: '#F6FEFF',
    },
    battle: {
      base: '#B8CE62', light: '#CFDD74', dark: '#A1BB53', bladeDark: '#88A447', bladeLight: '#E8EC94', edge: '#96B04E', line: '#4A5C2A',
      sea: '#4597BE', seaLight: '#58A8CB', shallow: '#93CDD4', wave: '#FFF4EA',
    },
  },
  summer: {
    grass: {
      base: '#82C250', light: '#97D05C', dark: '#6DB046', bladeDark: '#5A9C3C', bladeLight: '#B4E070', edge: '#64A843', line: '#2F6330',
      sea: '#36A9CE', seaLight: '#46B8D8', shallow: '#74D6DF', wave: '#F2FDFF',
    },
    battle: {
      base: '#AEC156', light: '#C5D065', dark: '#97AE49', bladeDark: '#7F973E', bladeLight: '#DDE080', edge: '#8CA345', line: '#465426',
      sea: '#3F8FB8', seaLight: '#519FC4', shallow: '#86C6CF', wave: '#FFF6E4',
    },
  },
  autumn: {
    grass: {
      base: '#B5B04A', light: '#DBBB54', dark: '#9B9F41', bladeDark: '#7F8436', bladeLight: '#F0DB84', edge: '#A3913C', line: '#5A4A22',
      sea: '#3A9ABD', seaLight: '#4BA9C9', shallow: '#82CBD0', wave: '#FBFAF0',
    },
    battle: {
      base: '#A39E5C', light: '#C4AE6A', dark: '#8A8850', bladeDark: '#706E40', bladeLight: '#DECB92', edge: '#8F8148', line: '#4A4028',
      sea: '#43809F', seaLight: '#5491AE', shallow: '#8DB6BA', wave: '#FFF0DC',
    },
  },
  winter: {
    grass: {
      base: '#DEEAF9', light: '#F0F7FF', dark: '#C9DAF1', bladeDark: '#AFC5E3', bladeLight: '#FFFFFF', edge: '#D2E1F5', line: '#5877A8',
      sea: '#3E95C2', seaLight: '#52A6CE', shallow: '#A6DDED', wave: '#FFFFFF',
    },
    battle: {
      base: '#DDD5EC', light: '#EDE6F6', dark: '#C8BEDF', bladeDark: '#ADA1CC', bladeLight: '#FFF8FF', edge: '#CFC5E3', line: '#5E5590',
      sea: '#4A7FB0', seaLight: '#5C8FBE', shallow: '#A3BFDD', wave: '#FFF3F6',
    },
  },
} satisfies Record<string, Record<'grass' | 'battle', GroundPalette>>;

const PALETTE_KEYS = ['base', 'light', 'dark', 'bladeDark', 'bladeLight', 'edge', 'line', 'sea', 'seaLight', 'shallow', 'wave'] as const;

export function groundSource(map: { x0: number; y0: number; q: number }, tile: { w: number; h: number; px: number }): string {
  const f = (n: number) => (Number.isInteger(n) ? n.toFixed(1) : String(n));
  return `
uniform shader map;
uniform shader noise;
uniform shader tile;
uniform float u_t;
${PALETTE_KEYS.map((k) => `uniform float3 c_${k};`).join('\n')}
const float AA = 0.55;
float3 at(float2 p){ return float3(map.eval((p - float2(${f(map.x0)}, ${f(map.y0)})) / ${f(map.q)}).rgb); }
float field(float2 p){ return float(noise.eval(p / ${f(map.q)}).b); }
float over(float v, float edge, float w){ return smoothstep(edge - w, edge + w, v); }
float3 rnd(float2 i){ return fract(sin(float3(dot(i, float2(12.9, 78.2)), dot(i, float2(39.3, 11.1)), dot(i, float2(73.1, 52.2)))) * 4375.5); }
// Wellenbogen: sichelförmiger Strich, der sich öffnet und wieder schließt
float crest(float2 p, float2 cell, float speed){
  p.x += cell.x * 0.5 * mod(floor(p.y / cell.y), 2.0);
  float2 i = floor(p / cell);
  float3 r = rnd(i);
  if (r.z < 0.4) return 0.0;
  float s = sin(3.1416 * fract(u_t * speed + r.x));
  float w = cell.x * (0.13 + 0.12 * r.y) * s;
  float2 d = p - (i + float2(0.32 + 0.36 * r.y, 0.38 + 0.3 * r.x)) * cell;
  if (w < 7.0) return 0.0;
  float k = d.x / w;
  if (abs(k) >= 1.0) return 0.0;
  return 1.0 - over(abs(d.y - w * 0.2 * k * k), 2.3 * (1.0 - k * k), AA);
}
half4 main(float2 p){
  float3 m = at(p);
  float land = (m.r - 0.5) * 64.0;
  float3 col;
  if (land < -0.8) {
    // MEER: zwei Blautöne, helles Flachwasser, Schaumkante und wandernde Schaumringe
    float d = m.g * 255.0;
    float2 q = float2(p.x, p.y * 2.0);
    float a = field(float2(p.x * 0.8 + u_t * 5.0, p.y * 0.95 + 300.0));
    float b = field(float2(900.0 - p.x * 1.3 + u_t * 7.0, p.y * 1.5 - 500.0));
    float wob = (a - 0.5) * 16.0 + 2.0 * sin(q.x * 0.045 + q.y * 0.03 + u_t * 0.9);
    col = mix(c_sea, c_seaLight, over(b, 0.62, 0.012));
    col = mix(c_shallow, col, over(d + wob, 46.0, AA));
    col = mix(mix(c_shallow, c_wave, 0.35), col, over(d + wob * 0.8, 20.0, AA));
    float cr = max(crest(p, float2(190.0, 74.0), 0.06), crest(p + float2(71.0, 31.0), float2(134.0, 98.0), 0.08));
    col = mix(col, mix(c_seaLight, c_wave, 0.68), cr * over(d, 58.0, 6.0));
    // Schaum an der Wasserlinie und ein Ring, der langsam hinausläuft
    float run = fract(u_t * 0.09 + a * 0.35);
    float ring = abs(d + wob * 0.5 - 8.0 - run * 34.0);
    col = mix(col, c_wave, (1.0 - over(ring, 2.3 * (1.0 - run), AA)) * over(b, 0.3, 0.03));
    col = mix(c_wave, col, over(d + wob * 0.25, 4.5, AA));
  } else {
    // WIESE: große Farbflecken, ihre Ränder laufen in Grashalme aus
    float saw = abs(fract(p.x / 10.0 + 0.35 * sin(p.x * 0.041)) * 2.0 - 1.0) * (0.65 + 0.35 * sin(p.x * 0.19 + p.y * 0.02));
    float f = at(p + float2(0.0, saw * 8.0 - 4.0)).b;
    col = mix(c_base, c_light, over(f, 0.70, 0.004));
    col = mix(c_dark, col, over(f, 0.27, 0.004));
    float row = floor(p.y / ${f(tile.h)});
    half4 g = tile.eval(float2(p.x + row * 193.0, p.y) * ${f(tile.px)});
    col = mix(col, c_bladeDark, float(g.r));
    col = mix(col, c_bladeLight, float(g.g));
    // Wolkenschatten ziehen langsam über die Wiese
    float c = field(float2(p.x * 0.34 + 260.0 - u_t * 3.0, p.y * 0.34 + 420.0 - u_t * 0.7));
    col *= mix(float3(1.0), float3(0.87, 0.91, 0.99), over(c, 0.70, 0.004));
    // Rand: dunkler Grassaum; Umrisslinie nur hinten (vorn hängt das Gras über die Klippe)
    if (land < 14.0) {
      col = mix(c_edge, col, over(land + saw * 3.0, 9.0, AA));
      if (at(p + float2(0.0, 5.0)).r > m.r) col = mix(c_line, col, over(land, 1.4, AA));
    }
  }
  return half4(half3(col), 1.0);
}
`;
}

function rgb(hex: string): [number, number, number] {
  return [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255) as [number, number, number];
}

/** Farb-Uniforms einer Palette; `tint` (Dorf-Theme-Skin, z. B. Frostlande) färbt nur die Wiese um. */
export function groundColors(pal: GroundPalette, tint?: string): Record<string, [number, number, number]> {
  const out: Record<string, [number, number, number]> = {};
  const t = tint ? rgb(tint) : null;
  const meadow = new Set<string>(['base', 'light', 'dark', 'bladeDark', 'bladeLight', 'edge']);
  const ref = rgb(pal.base).reduce((a, b) => a + b, 0) / 3;
  for (const k of PALETTE_KEYS) {
    const c = rgb(pal[k]);
    if (t && meadow.has(k)) {
      // Helligkeitsstufen der Wiese behalten, Farbton des Skins übernehmen
      const s = c.reduce((a, b) => a + b, 0) / 3 / ref;
      out[`c_${k}`] = t.map((v) => Math.min(1, v * (0.55 + 0.45 * s))) as [number, number, number];
    } else out[`c_${k}`] = c;
  }
  return out;
}
