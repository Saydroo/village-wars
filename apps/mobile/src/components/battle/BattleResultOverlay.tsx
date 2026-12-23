import React, { useEffect, useRef, useState } from 'react';
import { Animated, Easing, Image, StyleSheet, View, useWindowDimensions } from 'react-native';
import type { BattleEndedPayload } from '@village-wars/shared';
import { playCue } from '../../rendering/effects';
import { colors, gradient, radius, shadows, space } from '../../theme';
import { AMOUNT_ICONS, AMOUNT_NAMES, Bar } from '../ui/Bits';
import { Confetti, Rays } from '../ui/Celebrate';
import { GameButton } from '../ui/GameButton';
import { DECOR } from '../ui/headerSources';
import { Icon, type IconName } from '../ui/Icon';
import { SectionTitle } from '../ui/Panel';
import { Ribbon } from '../ui/Ribbon';
import { Txt } from '../ui/Txt';
import { fmt } from '../ui/format';
import { useBack } from '../ui/useBack';

/**
 * Sieg-/Niederlage-Sequenz (Game-Juice-Spec 5.2). Sieg: Strahlenkranz, Lorbeer, jubelnde Truppen, Konfetti,
 * alle Zahlen zaehlen hoch. Niederlage: sachlich und ruhig. Bei „Effekte reduzieren" steht alles sofort still da.
 */
interface Props {
  ended: BattleEndedPayload;
  reduceEffects: boolean;
  onClose: () => void;
}

const LOOK = {
  win: { title: 'Sieg!', icon: 'rangliste', tone: 'blue', border: colors.gold },
  draw: { title: 'Unentschieden', icon: 'armee', tone: 'blue', border: '#6EA8F5' },
  loss: { title: 'Niederlage', icon: 'fahne', tone: 'grey', border: '#8796B2' },
} as const;

export function BattleResultOverlay({ ended, reduceEffects, onClose }: Props): React.ReactElement {
  const { width, height } = useWindowDimensions();
  const win = ended.result === 'attacker_win';
  const draw = ended.result === 'draw';
  const look = LOOK[win ? 'win' : draw ? 'draw' : 'loss'];
  const friendly = ended.mode === 'friendly';
  const card = useRef(new Animated.Value(reduceEffects ? 1 : 0)).current;
  const emblem = useRef(new Animated.Value(reduceEffects ? 1 : 0)).current;
  /** Anteil der hochgezaehlten Zahlen, 0 bis 1. */
  const [counted, setCounted] = useState(reduceEffects ? 1 : 0);
  useBack(onClose);

  useEffect(() => {
    playCue(win ? 'victory' : draw ? 'reward' : 'defeat');
    if (reduceEffects) return;
    Animated.sequence([
      Animated.spring(emblem, { toValue: 1, useNativeDriver: true, friction: 4.5, tension: 80 }),
    ]).start();
    Animated.timing(card, { toValue: 1, duration: 360, delay: 220, easing: Easing.out(Easing.back(1.5)), useNativeDriver: true }).start();
    const n = new Animated.Value(0);
    const id = n.addListener(({ value }) => setCounted(value));
    Animated.timing(n, { toValue: 1, duration: 900, delay: 560, easing: Easing.out(Easing.cubic), useNativeDriver: false }).start();
    return () => {
      n.stopAnimation();
      n.removeListener(id);
    };
  }, [card, emblem, win, draw, reduceEffects]);

  const count = (v: number) => Math.round(v * counted);
  const pct = count(ended.destruction_pct);
  const loot = (['wood', 'stone'] as const).filter((k) => ended.loot[k] > 0);
  const change = count(ended.trophies_change);
  return (
    <View style={styles.overlay}>
      {win ? <View pointerEvents="none" style={styles.rays}><Rays size={Math.min(760, width * 1.9)} still={reduceEffects} /></View> : null}

      <Animated.View style={[styles.emblem, { transform: [{ scale: emblem.interpolate({ inputRange: [0, 1], outputRange: [0.3, 1] }) }] }]}>
        {win ? (
          <>
            <Image source={DECOR.jubel_miliz.src} style={[styles.cheer, { left: -4, width: 118 * DECOR.jubel_miliz.ratio }]} fadeDuration={0} accessible={false} />
            <Image source={DECOR.jubel_ritter.src} style={[styles.cheer, { right: -8, height: 132, width: 132 * DECOR.jubel_ritter.ratio }]} fadeDuration={0} accessible={false} />
            <Image source={DECOR.lorbeer.src} style={styles.wreath} fadeDuration={0} accessible={false} />
          </>
        ) : null}
        <Icon name={look.icon} size={win ? 112 : 132} style={win ? styles.cup : styles.sign} />
        <Ribbon title={look.title} tone={look.tone} width={330} v="display" style={styles.ribbon} />
      </Animated.View>

      <Animated.View style={[styles.card, { borderColor: look.border, opacity: card, transform: [{ translateY: card.interpolate({ inputRange: [0, 1], outputRange: [60, 0] }) }] }]}>
        <View style={styles.pct}>
          <Txt v="label" tone="soft">Zerstörung</Txt>
          <Txt v="title" tone={win ? 'good' : 'ink'}>{pct} %</Txt>
        </View>
        <Bar value={pct} max={100} height={20} color={win ? '#4DB53A' : '#F2711C'} />
        {friendly ? (
          <Txt v="small" tone="soft" center>Übungskampf: keine Beute, keine Trophäen, keine Verluste.</Txt>
        ) : (
          <>
            <SectionTitle tone="ink">{loot.length > 0 ? 'Deine Beute' : 'Keine Beute'}</SectionTitle>
            <View style={styles.tiles}>
              {loot.map((k) => <Tile key={k} icon={AMOUNT_ICONS[k]} label={AMOUNT_NAMES[k]} value={`+${fmt(count(ended.loot[k]))}`} />)}
              <Tile icon="rangliste" label="Trophäen" value={`${change > 0 ? '+' : ''}${change}`} tone={ended.trophies_change >= 0 ? 'good' : 'bad'} />
            </View>
          </>
        )}
        <GameButton title="Zurück zum Dorf" icon="haus" size="lg" onPress={onClose} />
      </Animated.View>
      {win && !reduceEffects ? <Confetti width={width} height={height} /> : null}
    </View>
  );
}

function Tile({ icon, label, value, tone = 'ink' }: { icon: IconName; label: string; value: string; tone?: 'ink' | 'good' | 'bad' }): React.ReactElement {
  return (
    <View style={styles.tile} accessible accessibilityLabel={`${label}: ${value}`}>
      <Icon name={icon} size={46} />
      <Txt v="heading" tone={tone} numberOfLines={1} adjustsFontSizeToFit>{value}</Txt>
      <Txt v="tiny" tone="soft">{label}</Txt>
    </View>
  );
}

const styles = StyleSheet.create({
  overlay: { ...StyleSheet.absoluteFill, zIndex: 20, alignItems: 'center', justifyContent: 'center', padding: space.xl, backgroundColor: 'rgba(8,18,42,0.74)' },
  rays: { position: 'absolute', left: 0, right: 0, top: '30%', height: 0, justifyContent: 'center' },
  emblem: { width: 340, height: 224, alignItems: 'center', zIndex: 2, marginBottom: -34 },
  wreath: { position: 'absolute', top: 0, width: 200, height: 200 / DECOR.lorbeer.ratio },
  cheer: { position: 'absolute', bottom: 42, height: 118 },
  cup: { position: 'absolute', top: 34 },
  sign: { position: 'absolute', top: 24 },
  ribbon: { position: 'absolute', bottom: 0 },
  card: { width: '100%', maxWidth: 380, borderRadius: radius.xl, borderWidth: 3, backgroundColor: colors.paper, backgroundImage: gradient('#FFFAEC', '#F1DFB6'), padding: space.lg, paddingTop: 44, gap: space.md },
  pct: { flexDirection: 'row', alignItems: 'baseline', justifyContent: 'space-between', marginBottom: -space.sm },
  tiles: { flexDirection: 'row', gap: space.sm },
  tile: { flex: 1, alignItems: 'center', gap: 1, paddingVertical: space.sm, paddingHorizontal: 4, borderRadius: radius.lg, borderWidth: 2, borderColor: '#CDAE6E', backgroundColor: colors.card, boxShadow: shadows.card },
});
