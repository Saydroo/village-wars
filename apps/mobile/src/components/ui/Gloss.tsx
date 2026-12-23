import React, { useEffect, useRef } from 'react';
import { Animated, Easing, StyleSheet, View } from 'react-native';
import { useAppStore } from '../../store';

/** Heller Glanz auf der oberen Haelfte eines Knopfs; liegt als erstes Kind darin. */
export function Gloss({ r = 9 }: { r?: number }): React.ReactElement {
  return <View pointerEvents="none" style={[styles.gloss, { borderRadius: r }]} />;
}

/** Laesst ein Symbol alle paar Sekunden kurz wackeln, solange hier etwas abzuholen ist. */
export function Nudge({ on, children }: { on: boolean; children: React.ReactNode }): React.ReactElement {
  const reduce = useAppStore((s) => s.reduceEffects);
  const v = useRef(new Animated.Value(0)).current;
  useEffect(() => {
    if (!on || reduce) return;
    const step = (toValue: number) => Animated.timing(v, { toValue, duration: 90, easing: Easing.inOut(Easing.quad), useNativeDriver: true });
    const loop = Animated.loop(Animated.sequence([Animated.delay(3200), step(1), step(-1), step(0.7), step(-0.4), step(0)]));
    loop.start();
    return () => {
      loop.stop();
      v.setValue(0);
    };
  }, [on, reduce, v]);
  return (
    <Animated.View style={{ transform: [{ rotate: v.interpolate({ inputRange: [-1, 1], outputRange: ['-13deg', '13deg'] }) }, { scale: v.interpolate({ inputRange: [-1, 0, 1], outputRange: [1.12, 1, 1.12] }) }] }}>
      {children}
    </Animated.View>
  );
}

const styles = StyleSheet.create({ gloss: { position: 'absolute', top: 2, left: 3, right: 3, height: '43%', backgroundColor: 'rgba(255,255,255,0.24)' } });
