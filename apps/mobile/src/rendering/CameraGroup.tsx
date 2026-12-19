import React, { useSyncExternalStore } from 'react';
import { Group } from '@shopify/react-native-skia';
import type { WorldCamera } from './useWorldCamera';

interface Props {
  /** Kamera aus useWorldCamera (Live-Transform + Abo). */
  camera: Pick<WorldCamera, 'getTransform' | 'subscribe' | 'getVersion'>;
  /** Additiver Bildschirm-Versatz (Screen-Shake), zum Render-Zeitpunkt gelesen. */
  offset?: React.MutableRefObject<{ x: number; y: number }>;
  /** Die Welt in Welt-Koordinaten (Boden, Gebäude, Einheiten, Partikel). */
  children: React.ReactNode;
}

/**
 * Kamera-Group, die sich bei Pan/Zoom SELBST neu rendert, ohne den umgebenden
 * Canvas neu aufzubauen. Bei einer reinen Kamerabewegung bleibt `children`
 * dieselbe Element-Referenz → React überspringt die ganze Welt, und im Skia-Baum
 * ändert sich genau EIN Knoten: diese Transform. Vorher löste jede
 * Fingerbewegung einen vollen Kampf-Render aus (Boden, ~80 Gebäude, Einheiten,
 * bis zu 200 Partikel).
 *
 * Rendert der Besitzer aus anderem Grund neu (Live-Update, Animationstakt),
 * rendert diese Group mit und liest dabei Kamera UND Shake frisch.
 */
export function CameraGroup({ camera, offset, children }: Props): React.ReactElement {
  useSyncExternalStore(camera.subscribe, camera.getVersion);
  const { tx, ty, zoom } = camera.getTransform();
  const ox = offset?.current.x ?? 0;
  const oy = offset?.current.y ?? 0;
  return <Group transform={[{ translateX: tx + ox }, { translateY: ty + oy }, { scale: zoom }]}>{children}</Group>;
}
