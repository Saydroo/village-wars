import React, { useEffect } from 'react';
import { StyleSheet, View } from 'react-native';
import { Bar, Chip } from '../components/ui/Bits';
import { Icon, iconFromEmoji } from '../components/ui/Icon';
import { Card, Loading } from '../components/ui/Panel';
import { ScreenFrame } from '../components/ui/ScreenFrame';
import { TaskCard } from '../components/ui/TaskCard';
import { Txt } from '../components/ui/Txt';
import { useAppStore } from '../store';
import { colors, radius, space } from '../theme';

/** Erste Schritte (Roadmap P8): Aufgaben der Reihe nach; der offene Schritt steht hervorgehoben oben. */
export function OnboardingScreen(): React.ReactElement {
  const onboarding = useAppStore((s) => s.onboarding);
  const loadOnboarding = useAppStore((s) => s.loadOnboarding);
  const claimStep = useAppStore((s) => s.claimOnboardingStepAction);

  useEffect(() => {
    void loadOnboarding();
  }, [loadOnboarding]);

  if (!onboarding) return <ScreenFrame title="Erste Schritte" icon="schritte" art="quests"><Loading /></ScreenFrame>;

  const total = onboarding.steps.length;
  const done = onboarding.claimed_steps;
  return (
    <ScreenFrame
      title="Erste Schritte"
      icon="schritte" art="quests"
      top={<View style={styles.progress}><Bar value={done} max={total} height={22} color="#4DB53A" label={`${done} von ${total} geschafft`} /></View>}
    >
      {onboarding.all_complete ? (
        <Card tone="gold" style={styles.done}>
          <Icon name="rangliste" size={64} />
          <Txt v="title" center>Alles geschafft!</Txt>
          <Txt tone="soft" center>Du kennst jetzt die Grundlagen. Viel Erfolg, Häuptling!</Txt>
        </Card>
      ) : null}
      {onboarding.steps.map((step, i) => (
        <TaskCard
          key={step.id}
          icon={iconFromEmoji(step.icon, 'schritte')}
          title={step.title}
          text={step.description}
          value={step.complete ? 1 : step.value}
          target={step.complete ? 1 : Math.max(1, step.target)}
          progress={step.complete ? 'Geschafft' : undefined}
          reward={step.reward}
          state={step.claimed ? 'done' : !step.active ? 'locked' : step.complete ? 'ready' : 'open'}
          extra={<Chip>Schritt {i + 1}</Chip>}
          onClaim={() => void claimStep(step.id)}
        />
      ))}
    </ScreenFrame>
  );
}

const styles = StyleSheet.create({
  progress: { backgroundColor: colors.navy, borderRadius: radius.lg, padding: space.sm },
  done: { alignItems: 'center' },
});
