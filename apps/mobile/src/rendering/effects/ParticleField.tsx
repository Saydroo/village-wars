import React from 'react';
import { Picture, Skia, createPicture, type SkColor, type SkPaint } from '@shopify/react-native-skia';
import type { Particle } from './particles';

/**
 * Rendert einen Partikel-Snapshot als einfache Skia-Primitive (Kreise/gestauchte
 * Ellipsen) — GPU-günstig, keine teuren Pfade. Wird INNERHALB der bestehenden
 * Canvas-Group (Welt-Koordinaten) gerendert, damit Partikel die Kamera-Transform
 * teilen. Münzen wirken durch horizontale Stauchung 3D (Spec 4).
 *
 * RENDER-PERFORMANCE: Alle Partikel werden direkt in EIN SkPicture gezeichnet
 * (ein einziger Skia-Knoten), statt pro Partikel eigene <Circle>/<Group>-Elemente
 * zu erzeugen. Bei bis zu 200 Partikeln (particle_cap) kostete der Abgleich dieser
 * Elemente auf dem Emulator ~50 ms pro Kampf-Render. Optik identisch zur
 * deklarativen Fassung: Farbe × opacity, Kantenglättung an, Münz-Stauchung um den
 * Partikelmittelpunkt.
 */
interface Props {
  particles: readonly Particle[];
  /** Zeit (ms) für die Münz-Rotation. */
  clock: number;
}

/** Großzügige Aufzeichnungsgrenze in Welt-Koordinaten (Partikel liegen im Grid). */
const BOUNDS = Skia.XYWHRect(-4000, -4000, 8000, 8000);
const WHITE = Skia.Color('#ffffff');
/** Farb-Parse-Cache: Partikel nutzen eine Handvoll fester Preset-Farben. */
const colorCache = new Map<string, SkColor>();
function colorOf(c: string): SkColor {
  let v = colorCache.get(c);
  if (!v) {
    v = Skia.Color(c);
    colorCache.set(c, v);
  }
  return v;
}

/** Farbe setzen und deren Alpha mit `opacity` multiplizieren (wie das opacity-Prop). */
function setPaint(paint: SkPaint, color: SkColor, opacity: number): void {
  paint.setColor(color);
  paint.setAlphaf(color[3]! * opacity);
}

export function ParticleField({ particles, clock }: Props): React.ReactElement | null {
  if (particles.length === 0) return null;
  const picture = createPicture((canvas) => {
    const paint = Skia.Paint();
    paint.setAntiAlias(true);
    for (const p of particles) {
      const opacity = Math.max(0, Math.min(1, p.life));
      if (p.type === 'coin') {
        const squash = Math.max(0.15, Math.abs(Math.sin(clock / 100 + p.spin)));
        canvas.save();
        // Wie <Group transform={[{ scaleX }]} origin={(x,y)}>: um den Mittelpunkt stauchen.
        canvas.translate(p.x, p.y);
        canvas.scale(squash, 1);
        canvas.translate(-p.x, -p.y);
        setPaint(paint, colorOf(p.color), opacity);
        canvas.drawCircle(p.x, p.y, p.size, paint);
        // Kleine weiße Glanzstelle oben links.
        setPaint(paint, WHITE, opacity * 0.7);
        canvas.drawCircle(p.x - p.size * 0.3, p.y - p.size * 0.3, p.size * 0.3, paint);
        canvas.restore();
        continue;
      }
      if (p.type === 'smoke') {
        // Rauch: weicher, größer werdend, schneller verblassend.
        setPaint(paint, colorOf(p.color), opacity * 0.5);
        canvas.drawCircle(p.x, p.y, p.size * (1.6 - p.life * 0.6), paint);
        continue;
      }
      setPaint(paint, colorOf(p.color), opacity);
      canvas.drawCircle(p.x, p.y, p.size, paint);
    }
  }, BOUNDS);
  return <Picture picture={picture} />;
}
