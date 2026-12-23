import { runOnUI } from 'react-native-worklets';

/** Beide JS-Umgebungen von Hermes bringen `gc()` mit; fehlt es, räumt die App eben später auf. */
const collect = (): void => {
  'worklet';
  const { gc } = globalThis as { gc?: () => void };
  if (typeof gc === 'function') gc();
};

/**
 * Nicht mehr gebrauchte Skia-Aufnahmen sofort freigeben (nach Bildschirmwechseln und im Kampf). Hermes sieht nur deren
 * winzige Hüllen, nicht den Speicher dahinter, und räumt deshalb viel zu selten auf:
 * Ohne diesen Anstoß wächst die App je Kampf um rund 25 MB (Messung: kampf_serie.sh).
 * Erst JS, dann UI-Thread — die JS-Seite hält Verweise auf Werte des UI-Threads.
 */
export function freeMemory(): void {
  collect();
  runOnUI(collect)();
}
