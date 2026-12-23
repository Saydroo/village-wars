import React, { useEffect } from 'react';
import { TaskCard } from '../components/ui/TaskCard';
import { Loading } from '../components/ui/Panel';
import { ScreenFrame } from '../components/ui/ScreenFrame';
import { iconFromEmoji } from '../components/ui/Icon';
import { useAppStore } from '../store';

/** Tägliche Quests (Roadmap P4): Fortschritt und Belohnung. Neue Aufgaben gibt es täglich um Mitternacht UTC. */
export function QuestScreen(): React.ReactElement {
  const quests = useAppStore((s) => s.quests);
  const loadQuests = useAppStore((s) => s.loadQuests);
  const claimQuest = useAppStore((s) => s.claimQuestAction);

  useEffect(() => {
    void loadQuests();
  }, [loadQuests]);

  const done = quests?.quests.filter((q) => q.claimed).length ?? 0;
  return (
    <ScreenFrame title="Tägliche Quests" icon="quests" art="quests" subtitle={quests ? `${done} von ${quests.quests.length} abgeholt · jeden Tag neue Aufgaben` : undefined}>
      {!quests ? <Loading /> : quests.quests.map((q) => (
        <TaskCard
          key={q.id}
          icon={iconFromEmoji(q.icon, 'quests')}
          title={q.name}
          text={q.description}
          value={q.progress}
          target={q.target}
          reward={{ gold: q.reward_gold, gems: q.reward_gems }}
          state={q.claimed ? 'done' : q.progress >= q.target ? 'ready' : 'open'}
          onClaim={() => void claimQuest(q.id)}
        />
      ))}
    </ScreenFrame>
  );
}
