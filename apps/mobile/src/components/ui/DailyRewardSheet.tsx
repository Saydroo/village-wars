import React, { useEffect, useRef } from 'react';
import { Animated, Easing, Image, Modal, StyleSheet, View, useWindowDimensions } from 'react-native';
import type { DailyRewardView } from '@village-wars/shared';
import { useAppStore } from '../../store';
import { colors, gradient, radius, shadows, space } from '../../theme';
import { AMOUNT_ICONS, AmountRow, type Amounts } from './Bits';
import { Confetti, Rays } from './Celebrate';
import { GameButton } from './GameButton';
import { DECOR } from './headerSources';
import { Icon } from './Icon';
import { Ribbon } from './Ribbon';
import { Txt } from './Txt';
import { fmt } from './format';

const DARK = 'rgba(8,18,42,0.74)';

/**
 * Tägliche Belohnung: erscheint nach dem Anmelden, solange heute noch nichts abgeholt ist.
 * Zeigt alle sieben Tage auf einen Blick; der heutige Tag ist hervorgehoben.
 */
export function DailyRewardSheet(): React.ReactElement | null {
  const showDailyReward = useAppStore((s) => s.showDailyReward);
  const dailyStatus = useAppStore((s) => s.dailyStatus);
  const dailyClaimed = useAppStore((s) => s.dailyClaimed);
  const claimDaily = useAppStore((s) => s.claimDaily);
  const dismissDailyReward = useAppStore((s) => s.dismissDailyReward);
  const reduce = useAppStore((s) => s.reduceEffects);
  const { width, height } = useWindowDimensions();

  if (!showDailyReward || !dailyStatus) return null;

  const ladder = dailyStatus.ladder;
  const todayIndex = (dailyStatus.next_streak_day - 1) % ladder.length;
  const claimed = dailyClaimed !== null;
  const days = (n: number) => `${n} ${n === 1 ? 'Tag' : 'Tage'}`;

  return (
    <Modal transparent statusBarTranslucent navigationBarTranslucent animationType="fade" visible onRequestClose={dismissDailyReward}>
      <View style={styles.backdrop}>
        <View style={styles.rays} pointerEvents="none"><Rays size={Math.min(720, width * 1.8)} still={reduce} /></View>
        <View style={styles.top}>
          <Chest open={claimed} still={reduce} />
          <Ribbon title="Tägliche Belohnung" width={330} style={styles.ribbon} />
        </View>
        <View style={styles.card}>
          <View style={styles.body}>
            <View style={styles.streak}>
              <Icon name="event" size={24} />
              <Txt v="label" center style={styles.streakText}>
                {claimed
                  ? `${days(dailyStatus.streak)} in Folge`
                  : dailyStatus.streak_reset && dailyStatus.streak > 0
                    ? 'Schön, dass du wieder da bist! Deine Serie beginnt neu.'
                    : `Heute ist Tag ${dailyStatus.next_streak_day} in Folge`}
              </Txt>
            </View>
            <View style={styles.grid}>
              {ladder.map((tier, i) => (
                <Day key={tier.day} tier={tier} today={i === todayIndex} done={i < todayIndex || (claimed && i === todayIndex)} wide={i === ladder.length - 1} />
              ))}
            </View>
            {claimed && dailyClaimed ? (
              <>
                <View style={styles.got}>
                  <Icon name="haken" size={26} />
                  <AmountRow amounts={dailyClaimed as Amounts} sign="+" size="md" style={styles.gotRow} />
                </View>
                <GameButton title="Weiter" tone="blue" size="lg" onPress={dismissDailyReward} />
              </>
            ) : (
              <GameButton title="Abholen" size="lg" cue="reward" onPress={() => void claimDaily()} />
            )}
          </View>
        </View>
        {claimed && !reduce ? <Confetti width={width} height={height} /> : null}
      </View>
    </Modal>
  );
}

/** Truhe: ruckelt, bis man sie oeffnet; springt dann auf. */
function Chest({ open, still }: { open: boolean; still: boolean }): React.ReactElement {
  const v = useRef(new Animated.Value(0)).current;
  useEffect(() => {
    if (still) return;
    if (open) {
      v.setValue(0.55);
      const pop = Animated.spring(v, { toValue: 0, friction: 3.2, tension: 120, useNativeDriver: true });
      pop.start();
      return () => pop.stop();
    }
    const step = (toValue: number, duration: number) => Animated.timing(v, { toValue, duration, easing: Easing.inOut(Easing.quad), useNativeDriver: true });
    const shake = Animated.loop(Animated.sequence([Animated.delay(1300), step(1, 80), step(-1, 110), step(0.8, 100), step(-0.6, 90), step(0, 90)]));
    shake.start();
    return () => shake.stop();
  }, [v, open, still]);
  const art = open ? DECOR.truhe_auf : DECOR.truhe_zu;
  const h = open ? 158 : 124;
  return (
    <Animated.View style={[styles.chest, { transform: open ? [{ scale: v.interpolate({ inputRange: [-1, 0, 1], outputRange: [0.7, 1, 1.4] }) }] : [{ rotate: v.interpolate({ inputRange: [-1, 1], outputRange: ['-5deg', '5deg'] }) }] }]}>
      <Image source={art.src} style={{ width: h * art.ratio, height: h }} fadeDuration={0} accessible={false} />
    </Animated.View>
  );
}

function Day({ tier, today, done, wide }: { tier: DailyRewardView; today: boolean; done: boolean; wide: boolean }): React.ReactElement {
  const shown = (['gold_bars', 'gems', 'gold', 'stone', 'wood'] as const).filter((k) => tier[k] > 0);
  return (
    <View style={[styles.day, wide && styles.dayWide, today && styles.dayToday, done && !today && styles.dayDone]}>
      <Txt v="tiny" tone={today ? 'white' : 'soft'} center style={[styles.dayHead, today && styles.dayHeadToday]}>{today ? 'Heute' : `Tag ${tier.day}`}</Txt>
      <View style={[styles.dayItems, wide && styles.dayItemsWide]}>
        {shown.map((k) => (
          <View key={k} style={styles.dayItem}>
            <Icon name={AMOUNT_ICONS[k]} size={wide ? 24 : 18} />
            <Txt v="label" style={wide ? null : styles.dayAmount}>{fmt(tier[k])}</Txt>
          </View>
        ))}
      </View>
      {done ? <Icon name="haken" size={30} style={styles.check} /> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  backdrop: { flex: 1, backgroundColor: DARK, alignItems: 'center', justifyContent: 'center', padding: space.lg },
  rays: { position: 'absolute', left: 0, right: 0, top: '20%', height: 0, justifyContent: 'center' },
  top: { width: 330, height: 206, alignItems: 'center', justifyContent: 'center', zIndex: 2, marginBottom: -32 },
  chest: { position: 'absolute', bottom: 56 },
  ribbon: { position: 'absolute', bottom: 0 },
  card: { width: '100%', maxWidth: 440, borderRadius: radius.xl, backgroundColor: colors.paper, backgroundImage: gradient('#FFFAEC', '#F1DFB6'), borderWidth: 3, borderColor: colors.gold },
  body: { padding: space.lg, paddingTop: 42, gap: space.md },
  streak: { flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 6 },
  streakText: { flexShrink: 1 },
  grid: { flexDirection: 'row', flexWrap: 'wrap', gap: space.sm },
  day: { width: '31.4%', borderRadius: radius.md, overflow: 'hidden', backgroundColor: colors.card, borderWidth: 2, borderColor: '#CDAE6E', boxShadow: shadows.card },
  dayWide: { width: '100%', backgroundColor: '#FFF0C2', backgroundImage: gradient('#FFFBE6', '#FFE59E'), borderColor: '#EDA520' },
  dayToday: { borderColor: '#2A7420', borderWidth: 2.5, backgroundColor: '#EFFBE6' },
  dayDone: { opacity: 0.6 },
  dayHead: { paddingVertical: 3, backgroundColor: colors.cardDim },
  dayHeadToday: { backgroundColor: '#45A833' },
  /** Eine Zeile je Rohstoff: alle Tage sind gleich hoch, nichts wird abgeschnitten. */
  dayItems: { minHeight: 82, justifyContent: 'center', gap: 2, paddingVertical: 5, paddingLeft: 12 },
  dayItemsWide: { minHeight: 0, flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'center', columnGap: space.md, paddingLeft: 0, paddingVertical: space.sm },
  dayItem: { flexDirection: 'row', alignItems: 'center', gap: 4 },
  dayAmount: { fontSize: 12.5, lineHeight: 16 },
  check: { position: 'absolute', right: 2, bottom: 2 },
  got: { flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: space.sm, backgroundColor: '#EFFBE6', borderRadius: radius.md, padding: space.sm },
  gotRow: { justifyContent: 'center', flexShrink: 1 },
});
