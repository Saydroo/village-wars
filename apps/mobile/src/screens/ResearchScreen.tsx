import React, { useEffect, useState } from 'react';
import { Alert, StyleSheet, View } from 'react-native';
import { getResearchCost, highestLevel, researchDpsMultiplier, researchHpMultiplier, unitsForFaction } from '@village-wars/shared';
import { AmountRow, Chip } from '../components/ui/Bits';
import { Countdown } from '../components/ui/Countdown';
import { GameButton } from '../components/ui/GameButton';
import { Icon, UnitPicture, roleLabel } from '../components/ui/Icon';
import { Card, Loading } from '../components/ui/Panel';
import { ScreenFrame } from '../components/ui/ScreenFrame';
import { Txt } from '../components/ui/Txt';
import { formatMinutes } from '../components/ui/format';
import { useAppStore } from '../store';
import { colors, fonts, gradient, radius, space } from '../theme';

/** Labor (Roadmap P3): Truppenstufen erforschen. Labor Stufe N erlaubt Truppenstufe N. */
export function ResearchScreen(): React.ReactElement {
  const config = useAppStore((s) => s.config);
  const player = useAppStore((s) => s.player);
  const labLevel = useAppStore((s) => highestLevel(s.buildings, 'research_lab'));
  const research = useAppStore((s) => s.research);
  const loadResearch = useAppStore((s) => s.loadResearch);
  const startResearch = useAppStore((s) => s.startResearchAction);
  const cancelResearch = useAppStore((s) => s.cancelResearchAction);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    void loadResearch();
  }, [loadResearch]);

  if (!config || !player) return <ScreenFrame title="Labor" icon="labor" art="labor"><Loading /></ScreenFrame>;

  const units = unitsForFaction(config, player.faction);
  const active = research?.active ?? null;
  const maxLevel = config.unit_research.max_level;

  const start = (unitType: string) => {
    setBusy(true);
    void startResearch(unitType).finally(() => setBusy(false));
  };
  const cancel = () =>
    Alert.alert('Forschung abbrechen?', 'Das bezahlte Gold bekommst du nicht zurück.', [
      { text: 'Weiter forschen', style: 'cancel' },
      {
        text: 'Abbrechen',
        style: 'destructive',
        onPress: () => {
          setBusy(true);
          void cancelResearch().finally(() => setBusy(false));
        },
      },
    ]);

  return (
    <ScreenFrame
      title="Labor"
      icon="labor" art="labor"
      subtitle={labLevel > 0 ? `Stufe ${labLevel} · Truppen bis Stufe ${Math.min(labLevel, maxLevel)}` : 'Noch nicht gebaut'}
      right={<AmountRow amounts={{ gold: player.gold }} tone="white" size="md" free="0" />}
    >
      {labLevel < 1 ? (
        <Card tone="gold" style={styles.row}>
          <Icon name="bauen" size={44} />
          <Txt v="label" style={styles.flex}>Baue zuerst ein Labor. Das geht ab Rathaus Stufe 3.</Txt>
        </Card>
      ) : null}

      {active ? (
        <Card tone="gold" style={styles.row}>
          <UnitPicture type={active.unit_type} role={units.find((u) => u.id === active.unit_type)?.role} size={60} />
          <View style={styles.flex}>
            <Txt v="heading">{units.find((u) => u.id === active.unit_type)?.display_name ?? active.unit_type}</Txt>
            <Txt v="small" tone="soft">Forschung auf Stufe {active.target_level}</Txt>
            <Countdown until={[active.finishes_at]} prefix="Fertig in " style={styles.time} />
          </View>
          <GameButton title="Abbrechen" tone="red" size="sm" disabled={busy} onPress={cancel} />
        </Card>
      ) : null}

      {units.map((unit) => {
        const level = research?.unit_levels[unit.id] ?? 1;
        const next = level + 1;
        const maxed = level >= maxLevel;
        const cost = maxed ? null : getResearchCost(config, next);
        const running = active?.unit_type === unit.id;
        const hp = Math.round((researchHpMultiplier(config, level) - 1) * 100);
        const dps = Math.round((researchDpsMultiplier(config, level) - 1) * 100);
        return (
          <Card key={unit.id} style={styles.row}>
            <View style={styles.portrait}>
              <UnitPicture type={unit.id} role={unit.role} size={62} dim={player.village_level < unit.unlock_town_hall_level} />
            </View>
            <View style={styles.flex}>
              <Txt v="heading" numberOfLines={1} adjustsFontSizeToFit>{unit.display_name}</Txt>
              <Txt v="small" tone="soft">{roleLabel(unit.role)}{player.village_level < unit.unlock_town_hall_level ? ` · ab Rathaus ${unit.unlock_town_hall_level}` : ''}</Txt>
              {level > 1 ? <Txt v="small" tone="good">+{hp} % Leben · +{dps} % Schaden</Txt> : null}
              <Chip tone={maxed ? 'gold' : 'blue'} style={styles.level}>{maxed ? 'Höchste Stufe' : `Stufe ${level} von ${maxLevel}`}</Chip>
            </View>
            {maxed || running || labLevel < 1 ? null : labLevel < next ? (
              <View style={styles.lock}>
                <Icon name="schloss" size={26} />
                <Txt v="tiny" tone="soft" center>ab Labor{'\n'}Stufe {next}</Txt>
              </View>
            ) : cost ? (
              <GameButton size="sm" disabled={busy || !!active} label={`${unit.display_name} auf Stufe ${next} erforschen`} onPress={() => start(unit.id)}>
                <View style={styles.price}>
                  <Txt v="label" tone="white" edge>Stufe {next}</Txt>
                  <AmountRow amounts={{ gold: cost.gold }} have={player} tone="white" />
                  <Txt v="tiny" tone="white" edge>{formatMinutes(cost.minutes)}</Txt>
                </View>
              </GameButton>
            ) : null}
          </Card>
        );
      })}
    </ScreenFrame>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'center', padding: space.sm + 2, gap: space.md },
  flex: { flex: 1, gap: 2 },
  portrait: { width: 66, height: 70, borderRadius: radius.md, overflow: 'hidden', alignItems: 'center', justifyContent: 'flex-end', backgroundColor: '#8DB4EC', backgroundImage: gradient('#C6DCFA', '#7FA9E6'), borderWidth: 1.5, borderColor: '#4A76BC' },
  level: { marginTop: 2 },
  time: { color: colors.warn, fontSize: 14, fontFamily: fonts.display, fontWeight: 'normal', fontVariant: ['tabular-nums'] },
  lock: { alignItems: 'center', gap: 2, width: 72 },
  price: { alignItems: 'center' },
});
