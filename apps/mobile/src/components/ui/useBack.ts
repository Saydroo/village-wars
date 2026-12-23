import { useEffect, useRef } from 'react';
import { BackHandler } from 'react-native';

/** Zurueck-Taste des Geraets: schliesst das oberste Fenster bzw. geht einen Bildschirm zurueck. */
export function useBack(onBack: (() => void) | undefined): void {
  const ref = useRef(onBack);
  ref.current = onBack;
  const active = !!onBack;
  useEffect(() => {
    if (!active) return undefined;
    const sub = BackHandler.addEventListener('hardwareBackPress', () => {
      ref.current?.();
      return true;
    });
    return () => sub.remove();
  }, [active]);
}
