import React, { useEffect, useRef } from 'react';
import { Animated, Easing, Modal, StyleSheet, View } from 'react-native';
import { create } from 'zustand';
import { useAppStore } from '../../store';
import { colors, gradient, motion, radius, space, type ButtonTone } from '../../theme';
import type { Amounts } from './Bits';
import { AmountRow } from './Bits';
import { GameButton } from './GameButton';
import { Icon, type IconName } from './Icon';
import { Ribbon } from './Ribbon';
import { Txt } from './Txt';

interface Question {
  title: string;
  text: string;
  icon: IconName;
  /** Was es kostet; steht auf dem Ja-Knopf. */
  cost?: Amounts;
  yes: string;
  /** Rot fuer alles, was etwas wegnimmt. */
  tone?: ButtonTone;
  no?: string;
  onYes: () => void;
}

const useQuestion = create<{ q: Question | null }>(() => ({ q: null }));

/** Rueckfrage im Look des Spiels statt des Android-Dialogs. */
export const confirm = (q: Question): void => useQuestion.setState({ q });

/** Haengt einmal in App.tsx und zeigt die laufende Rueckfrage. */
export function ConfirmDialog(): React.ReactElement | null {
  const q = useQuestion((s) => s.q);
  const reduce = useAppStore((s) => s.reduceEffects);
  const v = useRef(new Animated.Value(1)).current;
  const close = () => useQuestion.setState({ q: null });
  useEffect(() => {
    if (!q || reduce) return;
    v.setValue(0);
    Animated.timing(v, { toValue: 1, duration: motion.base, easing: Easing.out(Easing.back(1.7)), useNativeDriver: true }).start();
  }, [q, reduce, v]);
  if (!q) return null;
  return (
    <Modal transparent statusBarTranslucent navigationBarTranslucent animationType="fade" visible onRequestClose={close}>
      <View style={styles.backdrop}>
        <Animated.View style={[styles.wrap, { transform: [{ scale: v.interpolate({ inputRange: [0, 1], outputRange: [0.8, 1] }) }] }]}>
          <View style={styles.card} accessibilityViewIsModal>
            <Icon name={q.icon} size={84} />
            <Txt center style={styles.text}>{q.text}</Txt>
            <View style={styles.buttons}>
              <GameButton title={q.no ?? 'Abbrechen'} tone="blue" style={styles.button} onPress={close} />
              <GameButton
                title={q.yes}
                tone={q.tone ?? 'green'}
                style={styles.button}
                onPress={() => {
                  close();
                  q.onYes();
                }}
              >
                {q.cost ? <AmountRow amounts={q.cost} tone="white" /> : null}
              </GameButton>
            </View>
          </View>
          <Ribbon title={q.title} width={320} v="heading" style={styles.ribbon} />
        </Animated.View>
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  backdrop: { flex: 1, backgroundColor: 'rgba(8,18,42,0.74)', alignItems: 'center', justifyContent: 'center', padding: space.lg },
  wrap: { width: '100%', maxWidth: 380 },
  card: { alignItems: 'center', gap: space.md, paddingTop: 52, padding: space.lg, borderRadius: radius.xl, borderWidth: 3, borderColor: colors.gold, backgroundColor: colors.paper, backgroundImage: gradient('#FFFAEC', '#F1DFB6') },
  ribbon: { position: 'absolute', top: -38, alignSelf: 'center' },
  text: { fontSize: 15, lineHeight: 21 },
  buttons: { flexDirection: 'row', gap: space.sm, alignSelf: 'stretch' },
  button: { flex: 1 },
});
