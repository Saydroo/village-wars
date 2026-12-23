import React, { useEffect } from 'react';
import { StyleSheet, View } from 'react-native';
import type { SeasonPassReward, SeasonPassTierView } from '@village-wars/shared';
import { AmountRow, Bar, Chip } from '../components/ui/Bits';
import { confirm } from '../components/ui/ConfirmDialog';
import { GameButton } from '../components/ui/GameButton';
import { Icon } from '../components/ui/Icon';
import { Loading } from '../components/ui/Panel';
import { ScreenFrame } from '../components/ui/ScreenFrame';
import { Txt } from '../components/ui/Txt';
import { fmt } from '../components/ui/format';
import { useAppStore } from '../store';
import { colors, gradient, radius, space } from '../theme';

/** Season-Pass (Roadmap P7): Fortschritt, Premium-Freischaltung (Diamanten) und Belohnungsleiter. */
export function SeasonPassScreen(): React.ReactElement {
  const pass = useAppStore((s) => s.seasonPass);
  const gems = useAppStore((s) => s.player?.gems ?? 0);
  const loadSeasonPass = useAppStore((s) => s.loadSeasonPass);
  const unlock = useAppStore((s) => s.unlockSeasonPassAction);
  const claim = useAppStore((s) => s.claimSeasonPassAction);

  useEffect(() => {
    void loadSeasonPass();
  }, [loadSeasonPass]);

  if (!pass) return <ScreenFrame title="Season-Pass" icon="season" art="pass"><Loading /></ScreenFrame>;

  const askUnlock = () =>
    confirm({
      title: 'Premium freischalten?', icon: 'krone', yes: 'Freischalten', tone: 'purple', cost: { gems: pass.premium_cost_gems }, onYes: () => void unlock(),
      text: 'Du bekommst alle Premium-Belohnungen dieser Saison.',
    });

  return (
    <ScreenFrame
      title="Season-Pass"
      icon="season" art="pass"
      subtitle={`Saison ${pass.season_number}`}
      right={<AmountRow amounts={{ gems }} tone="white" size="md" free="0" />}
      top={
        <View style={styles.top}>
          <View style={styles.xp}>
            <View style={styles.tierNow}><Txt v="title" tone="white" edge>{pass.current_tier}</Txt></View>
            <View style={styles.flex}>
              <Txt v="label" tone="white">Stufe {pass.current_tier} von {pass.max_tier}</Txt>
              <Bar
                value={pass.next_tier_xp === null ? 1 : pass.xp}
                max={pass.next_tier_xp ?? 1}
                height={22}
                color="#7A4BD6"
                label={pass.next_tier_xp === null ? 'Höchste Stufe erreicht' : `${fmt(pass.xp)} / ${fmt(pass.next_tier_xp)} Punkte`}
              />
            </View>
          </View>
          <View style={styles.heads}>
            <View style={styles.badgeGap} />
            <Txt v="heading" tone="white" edge center style={styles.flex}>Gratis</Txt>
            <View style={[styles.flex, styles.premiumHead]}>
              <Icon name="krone" size={20} />
              <Txt v="heading" tone="gold" edge>Premium</Txt>
            </View>
          </View>
        </View>
      }
      footer={
        pass.premium_unlocked ? undefined : (
          <GameButton title="Premium freischalten" tone="purple" size="lg" icon="krone" onPress={askUnlock}>
            <AmountRow amounts={{ gems: pass.premium_cost_gems }} have={{ gems }} tone="white" size="md" />
          </GameButton>
        )
      }
      contentStyle={styles.list}
    >
      {pass.tiers.map((t) => <Tier key={t.tier} tier={t} premium={pass.premium_unlocked} onClaim={claim} />)}
    </ScreenFrame>
  );
}

function Tier({ tier, premium, onClaim }: { tier: SeasonPassTierView; premium: boolean; onClaim: (tier: number, track: 'free' | 'premium') => void }): React.ReactElement {
  return (
    <View style={styles.tier}>
      <View style={[styles.badge, tier.reached && styles.badgeReached]}><Txt v="heading" tone="white" edge>{tier.tier}</Txt></View>
      <Reward reward={tier.free} reached={tier.reached} claimed={tier.free_claimed} label={`Stufe ${tier.tier}, gratis`} onClaim={() => onClaim(tier.tier, 'free')} />
      <Reward premium reward={tier.premium} reached={tier.reached && premium} claimed={tier.premium_claimed} label={`Stufe ${tier.tier}, Premium`} onClaim={() => onClaim(tier.tier, 'premium')} />
    </View>
  );
}

function Reward({ reward, reached, claimed, premium, label, onClaim }: {
  reward: SeasonPassReward; reached: boolean; claimed: boolean; premium?: boolean; label: string; onClaim: () => void;
}): React.ReactElement {
  const empty = !(['wood', 'stone', 'gold', 'gems', 'gold_bars'] as const).some((k) => (reward[k] ?? 0) > 0);
  return (
    <View style={[styles.cell, premium && styles.cellPremium, claimed && styles.cellDone]}>
      <AmountRow amounts={reward} size="md" style={styles.amounts} />
      {empty ? <Txt v="small" tone="soft">–</Txt> : claimed ? (
        <Chip tone="green" icon="haken" style={styles.mid}>Abgeholt</Chip>
      ) : reached ? (
        <GameButton title="Abholen" size="sm" cue="reward" label={`${label}: abholen`} onPress={onClaim} />
      ) : (
        <Icon name="schloss" size={20} />
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1, gap: 3 },
  top: { gap: space.sm },
  xp: { flexDirection: 'row', alignItems: 'center', gap: space.md, backgroundColor: colors.navy, borderRadius: radius.lg, padding: space.md },
  tierNow: { width: 48, height: 48, borderRadius: 24, alignItems: 'center', justifyContent: 'center', backgroundColor: '#7446CF', backgroundImage: gradient('#A98AF2', '#7446CF'), borderWidth: 2.5, borderColor: colors.gold },
  heads: { flexDirection: 'row', gap: space.sm },
  premiumHead: { flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 4 },
  badgeGap: { width: 36 },
  list: { gap: space.sm },
  tier: { flexDirection: 'row', alignItems: 'center', gap: space.sm },
  badge: { width: 36, height: 36, borderRadius: 18, alignItems: 'center', justifyContent: 'center', backgroundColor: '#56709B', borderWidth: 2, borderColor: '#8AA4CE' },
  badgeReached: { backgroundColor: '#7446CF', borderColor: colors.gold },
  cell: { flex: 1, minHeight: 78, alignItems: 'center', justifyContent: 'center', gap: 5, padding: space.sm, borderRadius: radius.md, backgroundColor: colors.card, borderWidth: 1.5, borderColor: colors.line },
  cellPremium: { backgroundColor: '#FFF0C2', borderColor: colors.gold },
  cellDone: { backgroundColor: colors.cardDim, borderColor: '#BFA36C' },
  amounts: { justifyContent: 'center' },
  mid: { alignSelf: 'center' },
});
