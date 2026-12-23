import { useEffect, useState } from 'react';
import { Skia, loadData, type SkImage } from '@shopify/react-native-skia';

/**
 * Gemeinsamer Bildspeicher: jedes App-Bild wird EINMAL geladen und bleibt da.
 *
 * Vorher lud jede Ansicht ihre Bilder einzeln (`useImage` je Bild) und baute sich
 * nach JEDEM fertigen Bild komplett neu auf. Beim Kampfstart waren das ~100
 * Neuaufbauten der ganzen Szene; bei einem vollen Dorf stand die App dadurch
 * mehrere Sekunden still. Jetzt gibt es genau einen Neuaufbau, wenn alles da ist.
 */
const images = new Map<number, SkImage>();
const loading = new Map<number, Promise<void>>();
const fromEncoded = Skia.Image.MakeImageFromEncoded.bind(Skia.Image);

/**
 * Skia öffnet je Datei einen eigenen Thread (und im Dev-Build eine eigene Verbindung).
 * 156 Stufenbilder auf einmal blockierten sich gegenseitig: 5 s Warten im leeren Dorf.
 */
const MAX_PARALLEL = 8;
let running = 0;
const waiting: (() => void)[] = [];

/** Ein Bild laden, höchstens MAX_PARALLEL gleichzeitig. */
export async function loadImage(source: number): Promise<SkImage | null> {
  if (running >= MAX_PARALLEL) await new Promise<void>((go) => waiting.push(go));
  else running++;
  try {
    return await loadData<SkImage>(source, fromEncoded);
  } finally {
    // Platz direkt an den Nächsten weitergeben, sonst freigeben.
    const next = waiting.shift();
    if (next) next();
    else running--;
  }
}

function load(source: number): Promise<void> {
  if (images.has(source)) return Promise.resolve();
  let p = loading.get(source);
  if (!p) {
    p = loadImage(source)
      .then((img) => {
        if (img) images.set(source, img);
      })
      // Fehlt ein Bild, zeichnet der Renderer seine Vektor-Optik; der nächste Aufruf versucht es neu.
      .catch(() => undefined)
      .finally(() => loading.delete(source));
    loading.set(source, p);
  }
  return p;
}

/** Schon geladenes Bild oder null. */
export function cachedImage(source: number): SkImage | null {
  return images.get(source) ?? null;
}

/** Bilder vorab laden (z. B. während der Gegnersuche). */
export function preloadImages(sources: readonly number[]): Promise<void> {
  return Promise.all(sources.map(load)).then(() => undefined);
}

/**
 * Bilder in der Reihenfolge von `sources` (null = nicht da). `sources` muss
 * referenzstabil sein; das Ergebnis ist es auch und wechselt höchstens einmal.
 */
export function useImages(sources: readonly number[]): readonly (SkImage | null)[] {
  const [list, setList] = useState(() => sources.map((s) => images.get(s) ?? null));
  useEffect(() => {
    if (list.every(Boolean)) return undefined;
    let alive = true;
    void preloadImages(sources).then(() => {
      if (alive) setList(sources.map((s) => images.get(s) ?? null));
    });
    return () => {
      alive = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sources]);
  return list;
}
