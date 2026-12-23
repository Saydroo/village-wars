import React, { useEffect } from 'react';
import type { AchievementView } from '@village-wars/shared';
import { Chip } from '../components/ui/Bits';
import { iconFromEmoji } from '../components/ui/Icon';
import { Loading } from '../components/ui/Panel';
import { ScreenFrame } from '../components/ui/ScreenFrame';
import { TaskCard } from '../components/ui/TaskCard';
import { useAppStore } from '../store';

/** Erfolge (Roadmap P2): Fortschritt, Stufen und Belohnung. Abholbares steht oben. */
export function AchievementsScreen(): React.ReactElement {
  const achievements = useAppStore((s) => s.achievements);
  const loadAchievements = useAppStore((s) => s.loadAchievements);
  const claim = useAppStore((s) => s.claimAchievementAction);

  useEffect(() => {
    void loadAchievements();
  }, [loadAchievements]);

  const ready = achievements.filter((a) => a.claimable);
  const rest = achievements.filter((a) => !a.claimable);
  return (
    <ScreenFrame title="Erfolge" icon="erfolge" art="erfolge" subtitle={ready.length > 0 ? `${ready.length} zum Abholen bereit` : 'Belohnungen für große Taten'}>
      {achievements.length === 0 ? <Loading>Lade Erfolge …</Loading> : null}
      {[...ready, ...rest].map((a) => <Achievement key={a.id} a={a} onClaim={() => void claim(a.id)} />)}
    </ScreenFrame>
  );
}

function Achievement({ a, onClaim }: { a: AchievementView; onClaim: () => void }): React.ReactElement {
  // Abholbar ist die Summe aller erreichten, noch nicht abgeholten Stufen; sonst die nächste Stufe zeigen.
  const open = a.claimable ? a.tiers.slice(a.claimed_tier, a.reached_tier) : a.tiers.slice(a.reached_tier, a.reached_tier + 1);
  const reward = { gems: open.reduce((s, t) => s + t.gems, 0), gold_bars: open.reduce((s, t) => s + t.gold_bars, 0) };
  const maxed = a.next_threshold === null;
  return (
    <TaskCard
      icon={iconFromEmoji(a.icon, 'erfolge')}
      title={a.name}
      text={a.description}
      value={maxed ? 1 : a.value}
      target={maxed ? 1 : a.next_threshold!}
      progress={maxed ? 'Alle Stufen erreicht' : undefined}
      reward={reward}
      state={a.claimable ? 'ready' : maxed ? 'done' : 'open'}
      extra={<Chip tone={maxed ? 'gold' : 'paper'} icon="stern">{a.reached_tier}/{a.tiers.length}</Chip>}
      onClaim={onClaim}
    />
  );
}
