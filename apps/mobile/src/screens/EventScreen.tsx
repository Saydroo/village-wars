import React, { useEffect, useState } from 'react';
import { StyleSheet, View } from 'react-native';
import { Chip } from '../components/ui/Bits';
import { Icon, iconFromEmoji } from '../components/ui/Icon';
import { Card, Empty, Loading } from '../components/ui/Panel';
import { ScreenFrame } from '../components/ui/ScreenFrame';
import { TaskCard } from '../components/ui/TaskCard';
import { Txt } from '../components/ui/Txt';
import { useAppStore } from '../store';
import { gradient, space } from '../theme';

/** Verbleibende Zeit bis `endsAt`, z. B. „3 Tage 4 Std". */
function remaining(endsAt: string): string {
  const totalMin = Math.floor((Date.parse(endsAt) - Date.now()) / 60000);
  if (totalMin <= 0) return 'Beendet';
  const d = Math.floor(totalMin / 1440);
  const h = Math.floor((totalMin % 1440) / 60);
  return d > 0 ? `Noch ${d} ${d === 1 ? 'Tag' : 'Tage'} ${h} Std` : `Noch ${h} Std ${totalMin % 60} Min`;
}

/** Zeitlich begrenztes Event (Roadmap P7): Restzeit, Aufgaben und Belohnungen. */
export function EventScreen(): React.ReactElement {
  const event = useAppStore((s) => s.event);
  const loadEvents = useAppStore((s) => s.loadEvents);
  const claim = useAppStore((s) => s.claimEventAction);
  const [, force] = useState(0);

  useEffect(() => {
    void loadEvents();
    // Restzeit jede Minute aktualisieren.
    const id = setInterval(() => force((n) => n + 1), 60000);
    return () => clearInterval(id);
  }, [loadEvents]);

  const ev = event?.event;
  return (
    <ScreenFrame title="Event" icon="event" art="event">
      {!event ? <Loading /> : !ev ? (
        <Empty icon="event" dark>Gerade läuft kein Event. Schau bald wieder vorbei!</Empty>
      ) : (
        <>
          <Card tone="gold" style={[styles.banner, iconFromEmoji(ev.icon, 'event') === 'schnee' && styles.bannerWinter]}>
            <Icon name={iconFromEmoji(ev.icon, 'event')} size={76} />
            <View style={styles.text}>
              <Txt v="title" tone="white" edge>{ev.name}</Txt>
              {ev.description ? <Txt v="small" tone="white" edge>{ev.description}</Txt> : null}
              <Chip icon="zeit">{remaining(ev.ends_at)}</Chip>
            </View>
          </Card>
          {ev.challenges.map((c) => (
            <TaskCard
              key={c.id}
              icon={iconFromEmoji(ev.icon, 'event')}
              title={c.name}
              text={c.description}
              value={c.value}
              target={c.target}
              reward={c.reward}
              state={c.claimed ? 'done' : c.complete ? 'ready' : 'open'}
              onClaim={() => void claim(c.id)}
            />
          ))}
        </>
      )}
    </ScreenFrame>
  );
}

const styles = StyleSheet.create({
  banner: { flexDirection: 'row', alignItems: 'center', gap: space.md, backgroundColor: '#F2711C', backgroundImage: gradient('#FFA63F', '#E45A17') },
  bannerWinter: { backgroundColor: '#2F7FC4', backgroundImage: gradient('#6CC4F2', '#2A6DB8') },
  text: { flex: 1, gap: 4 },
});
