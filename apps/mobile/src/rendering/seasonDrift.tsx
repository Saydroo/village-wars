import React, { useMemo } from 'react';
import { Picture, Skia, createPicture, type SkCanvas, type SkPaint, type SkPath, type SkPicture } from '@shopify/react-native-skia';
import { useDerivedValue, useSharedValue, type SharedValue } from 'react-native-reanimated';
import type { MapSeason } from '@village-wars/shared';
import { batched } from './uiValues';
import { recordFrame } from './pictureRing';

/**
 * WETTER DER JAHRESZEIT (Bildschirmraum, über der Karte): Blütenblätter im Frühling,
 * Laub im Herbst, Schneeflocken im Winter. Im Sommer schweben die Glühpunkte des Dorfs.
 *
 * Alles liegt in EINER Aufnahme je Uhr-Schritt; jede Bahn ist geschlossen über die Zeit
 * gerechnet (kein Zustand, kein Zufall je Bild).
 */
interface Look {
  /** Stückzahl auf einer vollen Handyfläche. */
  count: number;
  /** Kantenlänge in Bildschirmpunkten (kleinste, größte). */
  size: [number, number];
  /** Fall- und Windgeschwindigkeit in Bildschirmpunkten je Sekunde. */
  fall: [number, number];
  wind: number;
  /** Seitliches Pendeln (Punkte) und Drehen (Grad je Sekunde). */
  sway: number;
  spin: number;
  fills: string[];
  line: string;
  shape: 'petal' | 'leaf' | 'flake';
}

const LOOKS: Record<Exclude<MapSeason, 'summer'>, Look> = {
  spring: { count: 20, size: [4.5, 7], fall: [16, 30], wind: 13, sway: 16, spin: 50, fills: ['#FFD3E0', '#F7AFC6', '#FFF1F6'], line: '#C9708F', shape: 'petal' },
  autumn: { count: 18, size: [6, 9], fall: [20, 38], wind: 16, sway: 24, spin: 70, fills: ['#E8843A', '#F2BE45', '#CF4A3C'], line: '#6E3418', shape: 'leaf' },
  winter: { count: 44, size: [1.7, 3.6], fall: [20, 46], wind: 9, sway: 10, spin: 0, fills: ['#FFFFFF'], line: '#8EABD6', shape: 'flake' },
};

const EMPTY = createPicture(() => undefined);

/** Umriss in Einheitsgröße (Halbachse 1). */
function outline(shape: Look['shape']): SkPath {
  if (shape === 'petal') return Skia.Path.MakeFromSVGString('M0 1 C-0.9 0.45 -0.75 -0.75 -0.18 -0.95 L0 -0.68 L0.18 -0.95 C0.75 -0.75 0.9 0.45 0 1 Z')!;
  return Skia.Path.MakeFromSVGString('M0 1.25 L0 0.9 C-0.8 0.55 -0.75 -0.35 0 -1.05 C0.75 -0.35 0.8 0.55 0 0.9 Z')!;
}

interface Kit { fills: SkPaint[]; line: SkPaint; path: SkPath }

/** Gleichmäßig gestreute Zahl 0..1 (fest je Stück). */
const spread = (i: number, k: number) => ((Math.sin(i * 12.9898 + k * 78.233) * 43758.5453) % 1 + 1) % 1;

function drawDrift(canvas: SkCanvas, kit: Kit, look: Look, bits: number[][], width: number, height: number, t: number): void {
  'worklet';
  const W = width + 40;
  const H = height + 40;
  for (let i = 0; i < bits.length; i++) {
    const [x0, y0, size, fall, phase, freq] = bits[i] as [number, number, number, number, number, number];
    const wave = Math.sin(phase + t * freq);
    const x = (((x0 + look.wind * t + look.sway * wave) % W) + W) % W - 20;
    const y = ((y0 + fall * t) % H) - 20;
    if (look.shape === 'flake') {
      canvas.drawCircle(x, y, size + 0.9, kit.line);
      canvas.drawCircle(x, y, size, kit.fills[0]!);
      continue;
    }
    canvas.save();
    canvas.translate(x, y);
    canvas.rotate(phase * 57 + look.spin * t * (i % 2 ? 1 : -1), 0, 0);
    // Schmaler und breiter werden = das Blatt dreht sich im Fallen
    canvas.scale(size * (0.35 + 0.65 * Math.abs(Math.cos(phase + t * freq * 1.3))), size);
    canvas.drawPath(kit.path, kit.fills[i % kit.fills.length]!);
    canvas.drawPath(kit.path, kit.line);
    canvas.restore();
  }
}

interface Props {
  season: MapSeason;
  width: number;
  height: number;
  /** UI-Uhr in ms (steht sie, steht auch das Wetter). */
  clock: SharedValue<number>;
}

export function SeasonDrift({ season, width, height, clock }: Props): React.ReactElement | null {
  const look = season === 'summer' ? null : LOOKS[season];
  const kit = useMemo<Kit | null>(() => {
    if (!look) return null;
    const line = Skia.Paint();
    line.setAntiAlias(true);
    line.setColor(Skia.Color(look.line));
    if (look.shape === 'flake') line.setAlphaf(0.5);
    else {
      line.setStyle(1); // Kontur
      line.setStrokeWidth(0.2);
    }
    const fills = look.fills.map((c) => {
      const p = Skia.Paint();
      p.setAntiAlias(true);
      p.setColor(Skia.Color(c));
      return p;
    });
    return { fills, line, path: outline(look.shape) };
  }, [look]);
  const bits = useMemo(() => {
    if (!look) return [];
    const n = Math.round(look.count * Math.min(1.6, Math.max(0.5, (width * height) / (400 * 800))));
    const between = (r: [number, number], k: number) => r[0] + (r[1] - r[0]) * k;
    // Große Stücke fallen schneller: wirkt wie Tiefe
    return Array.from({ length: n }, (_, i) => {
      const k = spread(i, 3);
      return [spread(i, 1) * (width + 40), spread(i, 2) * (height + 40), between(look.size, k), between(look.fall, 0.7 * k + 0.3 * spread(i, 4)), spread(i, 5) * 6.28, 0.7 + 0.8 * spread(i, 6)];
    });
  }, [look, width, height]);
  const ring = useSharedValue<SkPicture[]>([]);
  const picture = useDerivedValue(() => {
    // Der allererste Durchlauf rechnet im JS-Thread, dort lässt sich `ring` nicht füllen.
    if (clock.value === 0 || !Object.isExtensible(ring.value)) return EMPTY;
    const t = clock.value / 1000;
    return recordFrame(ring.value, (canvas) => {
      'worklet';
      if (look && kit) drawDrift(canvas, kit, look, bits, width, height, t);
    });
  });
  return look ? <Picture picture={batched(picture)} /> : null;
}
