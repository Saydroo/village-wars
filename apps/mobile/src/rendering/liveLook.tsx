import type { ReactElement } from 'react';
import { Skia, drawAsPicture, type SkPicture, type SkRect } from '@shopify/react-native-skia';
import type { SharedValue } from 'react-native-reanimated';
import { VillageAnimContext, type VillageAnim } from './villageAnim';

/**
 * BEWEGTE OPTIK FÜR DEN KAMPF: nimmt ein Gebäude mit denselben React-Bausteinen auf
 * wie das Dorf und hält die Aufnahme am Leben. `refreshLook` überträgt auf dem
 * UI-Thread die aktuellen Werte (Fahnen, Lichter, Rauch …) und spielt sie in
 * dasselbe Bild — einmal je Optik, egal wie viele gleiche Gebäude im Dorf stehen.
 *
 * Das ist genau der Weg, den Skias <Canvas> intern geht (Container.native.ts), nur dass
 * das Ergebnis in einem Bild landet statt auf dem Bildschirm. Fehlen die internen
 * Bausteine nach einem Update der Bibliothek, bleibt es beim stehenden Bild.
 */
type Reconciler = typeof import('@shopify/react-native-skia/lib/typescript/src/sksg/Reconciler');
type RecorderModule = typeof import('@shopify/react-native-skia/lib/typescript/src/sksg/Recorder/ReanimatedRecorder');
type VisitorModule = typeof import('@shopify/react-native-skia/lib/typescript/src/sksg/Recorder/Visitor');
type NativeRecorder = ReturnType<InstanceType<RecorderModule['ReanimatedRecorder']>['getRecorder']>;

const internals = (() => {
  try {
    const { SkiaSGRoot } = require('@shopify/react-native-skia/src/sksg/Reconciler') as Reconciler;
    const { ReanimatedRecorder } = require('@shopify/react-native-skia/src/sksg/Recorder/ReanimatedRecorder') as RecorderModule;
    const { visit } = require('@shopify/react-native-skia/src/sksg/Recorder/Visitor') as VisitorModule;
    return [SkiaSGRoot, ReanimatedRecorder, visit].every((x) => typeof x === 'function') ? { SkiaSGRoot, ReanimatedRecorder, visit } : null;
  } catch {
    return null;
  }
})();

/** Aufnahmen gelten nur für positive Koordinaten → Fußpunkt der Optik liegt hier. */
export const LOOK_ORIGIN = 1000;
export const LOOK_BOUNDS = Skia.XYWHRect(0, 0, 2 * LOOK_ORIGIN, 2 * LOOK_ORIGIN);

export interface LiveLook {
  picture: SkPicture;
  /** null = stehendes Bild. */
  recorder: NativeRecorder | null;
  values: SharedValue<unknown>[];
}

/** Aktuelle Werte in das Bild übernehmen (UI-Thread). */
export function refreshLook(look: LiveLook): void {
  'worklet';
  if (!look.recorder) return;
  look.recorder.applyUpdates(look.values);
  look.recorder.play(look.picture);
}

/**
 * Optik aufnehmen; `anim` = null → stehendes Bild. `dispose` beendet die Bewegung und
 * gehört in den Aufräumteil des Aufrufers.
 */
export async function recordLook(element: ReactElement, bounds: SkRect, anim: VillageAnim | null): Promise<{ look: LiveLook; dispose: () => void }> {
  if (!anim || !internals) return { look: { picture: await drawAsPicture(element, bounds), recorder: null, values: [] }, dispose: () => undefined };
  const root = new internals.SkiaSGRoot(Skia);
  await root.render(<VillageAnimContext.Provider value={anim}>{element}</VillageAnimContext.Provider>);
  const rec = new internals.ReanimatedRecorder(Skia);
  internals.visit(rec, root.sg.children);
  const values = rec.getSharedValues();
  const recorder = rec.getRecorder();
  const tmp = Skia.PictureRecorder();
  tmp.beginRecording(bounds);
  const picture = tmp.finishRecordingAsPicture();
  recorder.play(picture);
  return {
    look: { picture, recorder: values.length > 0 ? recorder : null, values },
    dispose: () => void root.unmount(),
  };
}
