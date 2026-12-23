import React, { useEffect, useState } from 'react';
import { StyleSheet, View } from 'react-native';
import { highestLevel } from '@village-wars/shared';
import { AmountRow, Bar, Chip } from '../components/ui/Bits';
import { formatSeconds } from '../components/ui/Countdown';
import { confirm } from '../components/ui/ConfirmDialog';
import { GameButton } from '../components/ui/GameButton';
import { Icon, type IconName } from '../components/ui/Icon';
import { Card, Loading, SectionTitle } from '../components/ui/Panel';
import { ScreenFrame } from '../components/ui/ScreenFrame';
import { Txt } from '../components/ui/Txt';
import { fmt, formatMinutes } from '../components/ui/format';
import { useAppStore } from '../store';
import { gradient, space } from '../theme';

/** Held (Roadmap P6): Werte, Zustand, Fähigkeit und Aufwertung. Heldenhalle Stufe N erlaubt Heldenstufe N. */
export function HeroScreen(): React.ReactElement {
  const hero = useAppStore((s) => s.hero);
  const player = useAppStore((s) => s.player);
  const config = useAppStore((s) => s.config);
  const hallLevel = useAppStore((s) => highestLevel(s.buildings, 'hero_hall'));
  const loadHero = useAppStore((s) => s.loadHero);
  const startLevelUp = useAppStore((s) => s.startHeroLevelUpAction);
  const cancelLevelUp = useAppStore((s) => s.cancelHeroLevelUpAction);
  const [now, setNow] = useState(Date.now());

  useEffect(() => {
    void loadHero();
    const t = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(t);
  }, [loadHero]);

  if (!hero || !config || !player) return <ScreenFrame title="Held" icon="held" art="held"><Loading /></ScreenFrame>;

  if (hero.no_hall) {
    return (
      <ScreenFrame title="Held" icon="held" art="held">
        <Card tone="gold" style={styles.center}>
          <Icon name="held" size={96} />
          <Txt v="title" center>Dein Held wartet auf dich</Txt>
          <Txt tone="soft" center>Baue die Heldenhalle, dann zieht er mit in den Kampf. Das geht ab Rathaus Stufe 5.</Txt>
        </Card>
      </ScreenFrame>
    );
  }

  const left = (iso: string | null) => (iso ? Math.max(0, Math.floor((Date.parse(iso) - now) / 1000)) : 0);
  const leveling = left(hero.leveling_until);
  const resting = left(hero.regenerates_until);
  const ready = leveling === 0 && resting === 0;
  const ability = config.heroes?.faction_heroes?.[player.faction]?.ability;
  const cost = config.heroes?.level_costs?.find((c) => c.to_level === hero.level + 1);
  const maxLevel = config.heroes?.max_level ?? 10;

  const levelUp = () => {
    if (!cost) return;
    confirm({
      title: 'Held aufwerten?', icon: 'held', yes: 'Aufwerten', cost: { gold: cost.gold }, onYes: () => void startLevelUp(),
      text: `Die Aufwertung auf Stufe ${hero.level + 1} dauert ${formatMinutes(cost.minutes)}.`,
    });
  };
  const cancel = () =>
    confirm({
      title: 'Aufwertung abbrechen?', icon: 'zeit', yes: 'Abbrechen', tone: 'red', no: 'Weiter', onYes: () => void cancelLevelUp(),
      text: 'Das bezahlte Gold bekommst du nicht zurück.',
    });

  return (
    <ScreenFrame title="Held" icon="held" art="held" right={<AmountRow amounts={{ gold: player.gold }} tone="white" size="md" free="0" />}>
      <Card style={styles.hero}>
        <View style={styles.stage}><Icon name="held" size={130} /></View>
        <View style={styles.name}>
          <Txt v="display" center numberOfLines={1} adjustsFontSizeToFit>{hero.display_name ?? 'Held'}</Txt>
          <Chip tone="gold" icon="stern" style={styles.level}>Stufe {hero.level} von {maxLevel}</Chip>
        </View>
        <View style={styles.stats}>
          <Stat icon="herz" value={fmt(hero.base_hp ?? 0)} label="Leben" />
          <Stat icon="schwert" value={fmt(hero.base_dps ?? 0)} label="Schaden pro Sekunde" />
        </View>
        {ready ? (
          <View style={styles.state}><Icon name="haken" size={26} /><Txt v="heading" tone="good">Bereit für den Kampf</Txt></View>
        ) : leveling > 0 ? (
          <View style={styles.state}>
            <Icon name="hoch" size={26} />
            <Txt v="heading" style={styles.flex}>Wird aufgewertet: {formatSeconds(leveling)}</Txt>
            <GameButton title="Abbrechen" tone="red" size="sm" onPress={cancel} />
          </View>
        ) : (
          <View style={styles.state}><Icon name="mond" size={26} /><Txt v="heading" tone="warn">Erholt sich noch {formatSeconds(resting)}</Txt></View>
        )}
      </Card>

      {ability ? (
        <Card style={styles.row}>
          <Icon name="blitz" size={42} />
          <View style={styles.flex}><Txt v="heading">Fähigkeit</Txt><Txt tone="soft">{ability}</Txt></View>
        </Card>
      ) : null}

      {hero.level >= maxLevel ? (
        <Card tone="gold" style={styles.row}><Icon name="krone" size={42} /><Txt v="heading">Höchste Stufe erreicht</Txt></Card>
      ) : hallLevel <= hero.level ? (
        <Card tone="dim" style={styles.row}>
          <Icon name="schloss" size={42} />
          <View style={styles.flex}>
            <Txt v="heading">Stufe {hero.level + 1} ist noch gesperrt</Txt>
            <Txt v="small" tone="soft">Baue die Heldenhalle auf Stufe {hero.level + 1} aus. Deine hat Stufe {hallLevel}.</Txt>
            <Bar value={hallLevel} max={hero.level + 1} />
          </View>
        </Card>
      ) : cost ? (
        <>
          <SectionTitle icon="hoch">Nächste Stufe</SectionTitle>
          <GameButton size="lg" disabled={!ready} label={`Held auf Stufe ${hero.level + 1} aufwerten`} onPress={levelUp}>
            <View style={styles.price}>
              <Txt v="heading" tone="white" edge>Auf Stufe {hero.level + 1} aufwerten</Txt>
              <View style={styles.costLine}>
                <AmountRow amounts={{ gold: cost.gold }} have={player} tone="white" />
                <Icon name="zeit" size={18} />
                <Txt v="label" tone="white" edge>{formatMinutes(cost.minutes)}</Txt>
              </View>
            </View>
          </GameButton>
        </>
      ) : null}
    </ScreenFrame>
  );
}

function Stat({ icon, value, label }: { icon: IconName; value: string; label: string }): React.ReactElement {
  return (
    <View style={styles.stat}>
      <Icon name={icon} size={30} />
      <View><Txt v="title">{value}</Txt><Txt v="tiny" tone="soft">{label}</Txt></View>
    </View>
  );
}

const styles = StyleSheet.create({
  center: { alignItems: 'center' },
  hero: { padding: 0, overflow: 'hidden', gap: space.md, paddingBottom: space.md },
  stage: { alignItems: 'center', paddingVertical: space.md, backgroundColor: '#E2AE3E', backgroundImage: gradient('#FFE9AE', '#E2AE3E') },
  name: { alignItems: 'center', gap: 4, paddingHorizontal: space.md },
  level: { alignSelf: 'center' },
  stats: { flexDirection: 'row', gap: space.sm, paddingHorizontal: space.md },
  stat: { flex: 1, flexDirection: 'row', alignItems: 'center', gap: space.sm, padding: space.sm, borderRadius: 12, backgroundColor: '#F3E6C6' },
  state: { flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: space.sm, paddingHorizontal: space.md },
  flex: { flex: 1, gap: 2 },
  row: { flexDirection: 'row', alignItems: 'center', gap: space.md },
  price: { alignItems: 'center' },
  costLine: { flexDirection: 'row', alignItems: 'center', gap: 5 },
});
