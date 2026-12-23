import React from 'react';
import { Modal, StyleSheet, View } from 'react-native';
import type { DailyRewardView } from '@village-wars/shared';
import { useAppStore } from '../../store';
import { colors, gradient, radius, space } from '../../theme';
import { AMOUNT_ICONS, AmountRow, type Amounts } from './Bits';
import { GameButton } from './GameButton';
import { Icon } from './Icon';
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

  if (!showDailyReward || !dailyStatus) return null;

  const ladder = dailyStatus.ladder;
  const todayIndex = (dailyStatus.next_streak_day - 1) % ladder.length;
  const claimed = dailyClaimed !== null;
  const days = (n: number) => `${n} ${n === 1 ? 'Tag' : 'Tage'}`;

  return (
    <Modal transparent statusBarTranslucent navigationBarTranslucent animationType="fade" visible onRequestClose={dismissDailyReward}>
      <View style={styles.backdrop}>
        <View style={styles.card}>
          <View style={styles.head}>
            <Icon name="geschenk" size={72} style={styles.gift} />
            <Txt v="title" tone="white" edge center>Tägliche Belohnung</Txt>
          </View>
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
      </View>
    </Modal>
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
            <Icon name={AMOUNT_ICONS[k]} size={wide ? 22 : 20} />
            <Txt v={wide ? 'label' : 'tiny'}>{fmt(tier[k])}</Txt>
          </View>
        ))}
      </View>
      {done ? <Icon name="haken" size={30} style={styles.check} /> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  backdrop: { flex: 1, backgroundColor: DARK, alignItems: 'center', justifyContent: 'center', padding: space.lg },
  card: { width: '100%', maxWidth: 440, borderRadius: radius.xl, backgroundColor: colors.paper, borderWidth: 3, borderColor: colors.gold },
  head: {
    alignItems: 'center', paddingTop: 38, paddingBottom: space.md, borderTopLeftRadius: radius.xl - 3, borderTopRightRadius: radius.xl - 3,
    backgroundColor: colors.royal, backgroundImage: gradient('#3B77CF', '#24528F'),
  },
  gift: { position: 'absolute', top: -38 },
  body: { padding: space.lg, gap: space.md },
  streak: { flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 6 },
  streakText: { flexShrink: 1 },
  grid: { flexDirection: 'row', flexWrap: 'wrap', gap: space.sm },
  day: { width: '31.4%', minHeight: 82, borderRadius: radius.md, overflow: 'hidden', backgroundColor: colors.card, borderWidth: 1.5, borderColor: colors.line },
  dayWide: { width: '100%', minHeight: 66, backgroundColor: '#FFF0C2', borderColor: colors.gold },
  dayToday: { borderColor: '#2A7420', borderWidth: 2.5, backgroundColor: '#EFFBE6' },
  dayDone: { opacity: 0.6 },
  dayHead: { paddingVertical: 3, backgroundColor: colors.cardDim },
  dayHeadToday: { backgroundColor: '#45A833' },
  dayItems: { flexGrow: 1, flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'center', columnGap: 7, rowGap: 1, padding: 4 },
  dayItemsWide: { columnGap: space.sm, paddingVertical: space.sm },
  dayItem: { flexDirection: 'row', alignItems: 'center', gap: 2 },
  check: { position: 'absolute', right: 2, bottom: 2 },
  got: { flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: space.sm, backgroundColor: '#EFFBE6', borderRadius: radius.md, padding: space.sm },
  gotRow: { justifyContent: 'center', flexShrink: 1 },
});
