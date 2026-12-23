import React, { useEffect, useRef, useState } from 'react';
import { Animated, Easing, StyleSheet, View } from 'react-native';
import type { BattleEndedPayload } from '@village-wars/shared';
import { playCue } from '../../rendering/effects';
import { colors, gradient, radius, space } from '../../theme';
import { AmountRow, Bar, Chip } from '../ui/Bits';
import { GameButton } from '../ui/GameButton';
import { Icon } from '../ui/Icon';
import { Txt } from '../ui/Txt';
import { useBack } from '../ui/useBack';

/**
 * Sieg-/Niederlage-Sequenz (Game-Juice-Spec 5.2). Sieg: goldener Schein, die Karte federt ein,
 * der Trophäen-Zähler tickt hoch. Niederlage: sachlich und ruhig. Bei „Effekte reduzieren"
 * erscheint das Ergebnis ohne Animation.
 */
interface Props {
  ended: BattleEndedPayload;
  reduceEffects: boolean;
  onClose: () => void;
}

const LOOK = {
  win: { title: 'SIEG!', icon: 'rangliste', top: '#FFD766', bottom: '#E79A17', border: colors.gold },
  draw: { title: 'Unentschieden', icon: 'armee', top: '#6EA8F5', bottom: '#2F68BE', border: '#6EA8F5' },
  loss: { title: 'Niederlage', icon: 'fahne', top: '#8796B2', bottom: '#51617F', border: '#8796B2' },
} as const;

export function BattleResultOverlay({ ended, reduceEffects, onClose }: Props): React.ReactElement {
  const win = ended.result === 'attacker_win';
  const draw = ended.result === 'draw';
  const look = LOOK[win ? 'win' : draw ? 'draw' : 'loss'];
  const isFriendly = ended.mode === 'friendly';
  const cardScale = useRef(new Animated.Value(reduceEffects ? 1 : 0.6)).current;
  const glow = useRef(new Animated.Value(0)).current;
  const [trophyShown, setTrophyShown] = useState(reduceEffects ? ended.trophies_change : 0);
  useBack(onClose);

  useEffect(() => {
    playCue(win ? 'victory' : draw ? 'reward' : 'defeat');
    if (reduceEffects) return;
    // Karte federt ein.
    Animated.spring(cardScale, { toValue: 1, useNativeDriver: true, friction: 5, tension: 90 }).start();
    // Goldener Schein nur bei Sieg.
    if (win) {
      Animated.sequence([
        Animated.timing(glow, { toValue: 1, duration: 260, useNativeDriver: true }),
        Animated.timing(glow, { toValue: 0.35, duration: 600, useNativeDriver: true }),
      ]).start();
    }
    // Trophäen-Zähler hochticken.
    const anim = new Animated.Value(0);
    const id = anim.addListener(({ value }) => setTrophyShown(Math.round(value)));
    Animated.timing(anim, { toValue: ended.trophies_change, duration: 700, easing: Easing.out(Easing.cubic), useNativeDriver: false }).start();
    return () => anim.removeListener(id);
  }, [cardScale, glow, win, draw, reduceEffects, ended.trophies_change]);

  const loot = ended.loot.wood + ended.loot.stone > 0;
  return (
    <View style={styles.overlay}>
      {win ? <Animated.View style={[styles.glow, { opacity: glow }]} pointerEvents="none" /> : null}
      <Animated.View style={[styles.card, { borderColor: look.border, transform: [{ scale: cardScale }] }]}>
        <View style={[styles.head, { backgroundColor: look.bottom, backgroundImage: gradient(look.top, look.bottom) }]}>
          <Icon name={look.icon} size={96} style={styles.trophy} />
          <Txt v="display" tone="white" edge center>{look.title}</Txt>
          {isFriendly ? <Chip tone="blue" icon="armee" style={styles.friendly}>Übungskampf</Chip> : null}
        </View>
        <View style={styles.body}>
          <Line label="Zerstörung">
            <Bar value={ended.destruction_pct} max={100} height={22} color="#F2711C" label={`${ended.destruction_pct} %`} style={styles.bar} />
          </Line>
          {isFriendly ? (
            <Txt v="small" tone="soft" center>Nur zur Übung: keine Beute, keine Trophäen, keine Verluste.</Txt>
          ) : (
            <>
              <Line label="Beute">
                {loot ? <AmountRow amounts={ended.loot} sign="+" size="md" /> : <Txt v="label" tone="soft">keine</Txt>}
              </Line>
              <Line label="Trophäen">
                <View style={styles.trophies}>
                  <Icon name="rangliste" size={26} />
                  <Txt v="title" tone={ended.trophies_change >= 0 ? 'good' : 'bad'}>{trophyShown > 0 ? '+' : ''}{trophyShown}</Txt>
                </View>
              </Line>
            </>
          )}
          <GameButton title="Zurück zum Dorf" icon="haus" size="lg" onPress={onClose} />
        </View>
      </Animated.View>
    </View>
  );
}

function Line({ label, children }: { label: string; children: React.ReactNode }): React.ReactElement {
  return (
    <View style={styles.line}>
      <Txt v="label" tone="soft" style={styles.lineLabel}>{label}</Txt>
      {children}
    </View>
  );
}

const styles = StyleSheet.create({
  overlay: { ...StyleSheet.absoluteFill, zIndex: 20, alignItems: 'center', justifyContent: 'center', padding: space.xl, backgroundColor: colors.scrim },
  glow: { ...StyleSheet.absoluteFill, backgroundColor: 'rgba(247,190,59,0.55)' },
  card: { width: '100%', maxWidth: 380, borderRadius: radius.xl, borderWidth: 3, backgroundColor: colors.paper },
  head: { alignItems: 'center', paddingTop: 54, paddingBottom: space.md, borderTopLeftRadius: radius.xl - 3, borderTopRightRadius: radius.xl - 3 },
  trophy: { position: 'absolute', top: -46 },
  friendly: { alignSelf: 'center' },
  body: { padding: space.lg, gap: space.md },
  line: { flexDirection: 'row', alignItems: 'center', gap: space.md, minHeight: 34 },
  lineLabel: { width: 84 },
  bar: { flex: 1 },
  trophies: { flexDirection: 'row', alignItems: 'center', gap: 6 },
});
