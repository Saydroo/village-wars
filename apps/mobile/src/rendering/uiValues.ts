import type { SharedValue } from 'react-native-reanimated';
import { runOnUISync } from 'react-native-worklets';

/**
 * ALLE ANIMIERTEN WERTE EINER KARTE MIT EINER ABFRAGE LESEN.
 *
 * Bei jedem Neuaufbau (Antippen, Ausbau, neue Daten) fragt Skia jede animierte Prop
 * einzeln per `.value` ab. Jede Abfrage hält JS an, bis der UI-Thread sein aktuelles Bild
 * fertig hat (~5–50 ms). Bei ~900 Props und ~45 Werten stand die App 2–4 s still.
 *
 * `batched(v)` meldet einen Wert an: Die erste Abfrage in einem JS-Durchlauf holt alle
 * angemeldeten Werte auf einmal, die übrigen kommen aus diesem Zwischenspeicher. Die
 * Animation selbst läuft auf dem UI-Thread und ist davon unberührt.
 */
type Any = SharedValue<unknown>;

const known = new WeakSet<object>();
let registry: Array<WeakRef<Any>> = [];
let cache: Map<Any, unknown> | null = null;

function readAll(): Map<Any, unknown> {
  const live: Any[] = [];
  registry = registry.filter((r) => {
    const v = r.deref();
    if (v) live.push(v);
    return v !== undefined;
  });
  const values = runOnUISync((list: Any[]) => {
    'worklet';
    const out: unknown[] = [];
    for (let i = 0; i < list.length; i++) out.push(list[i]!.value);
    return out;
  }, live);
  return new Map(live.map((v, i) => [v, values[i]]));
}

export function batched<T>(v: SharedValue<T>): SharedValue<T> {
  if (known.has(v)) return v;
  known.add(v);
  const d = Object.getOwnPropertyDescriptor(v, 'value');
  if (!d?.get || !d.configurable) return v; // andere Reanimated-Version → langsam, aber richtig
  const readOne = d.get;
  const key = v as Any;
  registry.push(new WeakRef(key));
  Object.defineProperty(v, 'value', {
    ...d,
    get() {
      if (!cache) {
        cache = readAll();
        setTimeout(() => {
          cache = null;
        }, 0);
      }
      return cache.has(key) ? cache.get(key) : readOne.call(v); // im selben Durchlauf neu angemeldet
    },
  });
  return v;
}
