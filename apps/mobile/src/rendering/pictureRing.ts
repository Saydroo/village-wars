import { Skia, type SkCanvas, type SkPicture } from '@shopify/react-native-skia';

/** So viele Aufnahmen bleiben gültig (rund 300 ms), falls React die Fläche gerade neu aufbaut und die letzte noch liest. */
const KEEP = 10;
const WORLD = Skia.XYWHRect(-4000, -4000, 8000, 8000);

/**
 * Bild für einen Zeitschritt aufnehmen und das älteste sofort freigeben (UI-Thread).
 *
 * Der Kampf nimmt gut 30 Bilder je Sekunde auf. Hermes sieht nur deren winzige Hüllen und
 * räumt viel zu selten auf: In einem Kampf von 2,5 Minuten wuchs die App so um 250 MB.
 * Die Zeichenfläche hält das gezeigte Bild selbst fest, die Hülle darf also weg.
 */
export function recordFrame(ring: SkPicture[], draw: (canvas: SkCanvas) => void): SkPicture {
  'worklet';
  const recorder = Skia.PictureRecorder();
  draw(recorder.beginRecording(WORLD));
  const picture = recorder.finishRecordingAsPicture();
  recorder.dispose();
  ring.push(picture);
  if (ring.length > KEEP) ring.shift()!.dispose();
  return picture;
}
