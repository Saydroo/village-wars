import React, { useEffect, useMemo, useState } from 'react';
import { StyleSheet, View } from 'react-native';
import { dungeonCapacity, dungeonEnemyPool, findUnitDefinition, fitArmy, resolveDifficulty, type FactionId, type GameConfig } from '@village-wars/shared';
import { DungeonBattleView, preloadDungeonBattle } from '../components/battle/DungeonBattleView';
import { SquadPicker } from '../components/dungeon/SquadPicker';
import { AmountRow, Bar, Chip } from '../components/ui/Bits';
import { GameButton } from '../components/ui/GameButton';
import { Icon, UnitPicture } from '../components/ui/Icon';
import { JuicyButton } from '../components/ui/JuicyButton';
import { Card, ErrorBar, Loading, SectionTitle } from '../components/ui/Panel';
import { ScreenFrame } from '../components/ui/ScreenFrame';
import { Txt } from '../components/ui/Txt';
import { useAppStore } from '../store';
import { colors, radius, space } from '../theme';

function fmtDate(iso: string | null): string {
  if (!iso) return '–';
  try {
    return (
      new Date(iso).toLocaleString('de-DE', {
        timeZone: 'Europe/Berlin',
        weekday: 'short',
        day: '2-digit',
        month: '2-digit',
        hour: '2-digit',
        minute: '2-digit',
      }) + ' Uhr'
    );
  } catch {
    return iso;
  }
}

/** Einheiten mit Bild und Anzahl. */
function Units({ config, faction, units, kindsOnly }: { config: GameConfig; faction: FactionId; units: Record<string, number>; kindsOnly?: boolean }): React.ReactElement {
  const list = Object.entries(units).filter(([, n]) => n > 0);
  if (list.length === 0) return <Txt v="label" tone="soft">keine</Txt>;
  return (
    <View style={styles.units}>
      {list.map(([type, n]) => {
        const def = findUnitDefinition(config, type, faction);
        return (
          <View key={type} style={styles.unit} accessible accessibilityLabel={`${kindsOnly ? '' : `${n} `}${def?.display_name ?? type}`}>
            <UnitPicture type={type} role={def?.role} size={40} />
            <Txt v="tiny" center numberOfLines={1} adjustsFontSizeToFit>{kindsOnly ? '' : `${n}× `}{def?.display_name ?? type}</Txt>
          </View>
        );
      })}
    </View>
  );
}

/**
 * Dungeon (PvE, Phase 5): Schwierigkeit und Trupp wählen, dann Welle für Welle kämpfen. Vorher
 * sieht man nur, welche Arten von Gegnern warten, nicht wie viele; jede Welle läuft als Aufzeichnung (DungeonBattleView) ab.
 */
export function DungeonScreen(): React.ReactElement {
  const {
    config, player, dungeonStatus, dungeonArmy, dungeonLastWave, dungeonDifficulty, dungeonBattlePlaying, p5Loading, p5Error,
    loadDungeon, setDungeonDifficulty, startDungeonRun, doDungeonWave, finishDungeonBattle, resetDungeonResult, activeSkins,
  } = useAppStore();
  const [size, setSize] = useState<{ w: number; h: number } | null>(null);
  /** Selbst gewählter Trupp; null = automatisch aus der ganzen Armee gefüllt. */
  const [picked, setPicked] = useState<Record<string, number> | null>(null);

  const loadResearch = useAppStore((s) => s.loadResearch);
  useEffect(() => {
    void loadDungeon();
    void loadResearch();
  }, [loadDungeon, loadResearch]);

  // Kampfplatz und Figuren laden schon hier, dann beginnt die Welle ohne Wartezeit.
  const units = useAppStore((s) => s.army?.units);
  const levels = useAppStore((s) => s.research?.unit_levels);
  const pool = useMemo(
    () => (config ? dungeonEnemyPool(config, resolveDifficulty(config, dungeonStatus?.run?.difficulty ?? dungeonDifficulty)) : []),
    [config, dungeonStatus?.run?.difficulty, dungeonDifficulty],
  );
  const types = [...(units ?? []).filter((u) => u.quantity > 0), ...pool].map((u) => u.unit_type).join('|');
  useEffect(() => preloadDungeonBattle(types.split('|')), [types]);

  if (!config || !player) return <ScreenFrame title="Dungeon" icon="dungeon" art="dungeon"><Loading /></ScreenFrame>;

  const faction = player.faction;
  const run = dungeonStatus?.run ?? null;
  const totalWaves = dungeonStatus?.total_waves ?? config.dungeon.structure.waves;
  const running = run?.status === 'in_progress';
  const result = dungeonLastWave;
  const difficulties = config.dungeon.difficulties;
  const chosen = resolveDifficulty(config, dungeonDifficulty);
  const capacity = dungeonCapacity(config, chosen, player.village_level);
  const ready = Object.fromEntries((units ?? []).filter((u) => u.quantity > 0).map((u) => [u.unit_type, u.quantity]));
  const wanted = Object.entries(picked ?? ready).map(([type, n]) => [type, Math.min(n, ready[type] ?? 0)] as const).filter(([, n]) => n > 0);
  const squad = fitArmy(config, Object.fromEntries(wanted), capacity);
  const difficulty = difficulties.find((d) => d.id === (run?.difficulty ?? dungeonDifficulty))?.display_name ?? run?.difficulty ?? '';
  const done = run?.waves_completed ?? 0;
  const bossNext = done >= totalWaves;
  const waveName = result?.is_boss ? 'Endboss' : `Welle ${result?.wave ?? ''}`;

  if (dungeonBattlePlaying && result?.replay) {
    return (
      <View style={styles.battle} onLayout={(e) => setSize({ w: e.nativeEvent.layout.width, h: e.nativeEvent.layout.height })}>
        {size ? (
          <DungeonBattleView
            width={size.w}
            height={size.h}
            replay={result.replay}
            isBoss={result.is_boss}
            waveLabel={waveName}
            unitSkins={activeSkins.units}
            onDone={finishDungeonBattle}
          />
        ) : null}
      </View>
    );
  }

  const open = dungeonStatus?.open === true;
  return (
    <ScreenFrame
      title="Dungeon"
      icon="dungeon" art="dungeon"
      subtitle={open ? `Offen bis ${fmtDate(dungeonStatus?.closes_at ?? null)}` : `Öffnet ${fmtDate(dungeonStatus?.opens_at ?? null)}`}
      right={<Chip tone={open ? 'green' : 'red'} style={styles.chip}>{open ? 'Offen' : 'Geschlossen'}</Chip>}
      top={p5Error ? <ErrorBar message={p5Error} onClose={() => useAppStore.setState({ p5Error: null })} /> : undefined}
    >
      {result?.finished ? (
        <Card tone="gold">
          <View style={styles.head}>
            <Icon name={result.run.status === 'won' ? 'rangliste' : 'totenkopf'} size={60} />
            <View style={styles.flex}>
              <Txt v="title">{result.run.status === 'won' ? 'Dungeon bezwungen!' : 'Dein Lauf ist zu Ende'}</Txt>
              <Txt tone="soft">{result.run.waves_completed} von {totalWaves} Wellen{result.run.boss_defeated ? ' und der Endboss' : ''} geschafft · {difficulty}</Txt>
            </View>
          </View>
          <Txt v="label" tone="soft">Letzte Gegner</Txt>
          <Units config={config} faction={faction} units={result.enemies_faced} />
          {result.rewards ? (
            <>
              <Txt v="label" tone="soft">Belohnung{result.rewards.tier_label ? ` (${result.rewards.tier_label})` : ''}</Txt>
              <AmountRow amounts={{ gold: result.rewards.gold, gems: result.rewards.gems }} sign="+" size="lg" />
            </>
          ) : null}
          <GameButton
            title="Weiter"
            size="lg"
            onPress={() => {
              resetDungeonResult();
              void loadDungeon();
            }}
          />
        </Card>
      ) : result ? (
        <Card tone={result.cleared ? 'gold' : 'dim'}>
          <View style={styles.head}>
            <Icon name={result.cleared ? 'haken' : 'kreuz'} size={36} />
            <Txt v="heading" style={styles.flex}>{waveName} {result.cleared ? 'bezwungen!' : 'nicht geschafft'}</Txt>
          </View>
          <Txt v="label" tone="soft">Gegner</Txt>
          <Units config={config} faction={faction} units={result.enemies_faced} />
        </Card>
      ) : null}

      {running ? (
        <Card>
          <View style={styles.head}>
            <Txt v="heading" style={styles.flex}>Dein Lauf</Txt>
            <Chip tone="blue">{difficulty}</Chip>
          </View>
          <Txt v="label" tone="soft">Dein Trupp</Txt>
          <Units config={config} faction={faction} units={dungeonArmy} />
          <GameButton
            title={bossNext ? 'Endboss angreifen' : `Welle ${done + 1} angreifen`}
            icon={bossNext ? 'totenkopf' : 'angriff'}
            tone="orange"
            size="lg"
            loading={p5Loading}
            onPress={() => void doDungeonWave()}
          />
        </Card>
      ) : result?.finished ? null : !open ? (
        <Card style={styles.head}>
          <Icon name="schloss" size={52} />
          <View style={styles.flex}>
            <Txt v="heading">Der Dungeon ist gerade geschlossen</Txt>
            <Txt tone="soft">Er öffnet jeden Samstag um 5 Uhr.</Txt>
          </View>
        </Card>
      ) : dungeonStatus?.completed_this_week ? (
        <Card style={styles.head}>
          <Icon name="mond" size={48} />
          <Txt v="heading" style={styles.flex}>Dein Dungeon-Lauf für diese Woche ist vorbei. Nächsten Samstag geht es weiter.</Txt>
        </Card>
      ) : (
        <Card>
          <Txt v="heading">Schwierigkeit wählen</Txt>
          <View style={styles.levels}>
            {difficulties.map((d) => {
              const on = d.id === dungeonDifficulty;
              return (
                <JuicyButton key={d.id} onPress={() => setDungeonDifficulty(d.id)} wrapStyle={styles.levelWrap} style={[styles.level, on && styles.levelOn]}
                  accessibilityRole="radio" accessibilityState={{ checked: on }} accessibilityLabel={`${d.display_name}, ${d.reward_multiplier}-fache Beute, ${dungeonCapacity(config, d, player.village_level)} Plätze`}>
                  <Txt v="heading" tone={on ? 'white' : 'ink'} edge={on}>{d.display_name}</Txt>
                  <View style={styles.facts}>
                    <Txt v="small" tone={on ? 'white' : 'soft'}>{String(d.reward_multiplier).replace('.', ',')}× Beute</Txt>
                    <Icon name="platz" size={15} />
                    <Txt v="small" tone={on ? 'white' : 'soft'}>{dungeonCapacity(config, d, player.village_level)}</Txt>
                  </View>
                </JuicyButton>
              );
            })}
          </View>
          <Txt v="heading">Diese Gegner warten</Txt>
          <Units config={config} faction={config.dungeon.npc_faction as FactionId} units={Object.fromEntries(pool.map((p) => [p.unit_type, 1]))} kindsOnly />
          <SquadPicker config={config} faction={faction} levels={levels} ready={ready} squad={squad} capacity={capacity} onChange={setPicked} />
          <Txt tone="soft">
            Dein Trupp kämpft gegen {totalWaves} Wellen{dungeonStatus?.has_boss ? ' und einen Endboss' : ''}. Gefallene Einheiten sind verloren, der Rest deiner Armee bleibt zu Hause.
          </Txt>
          <GameButton title="Dungeon betreten" icon="dungeon" tone="purple" size="lg" loading={p5Loading} disabled={Object.keys(squad).length === 0} onPress={() => void startDungeonRun(squad)} />
        </Card>
      )}

      <SectionTitle icon="frage">Diese Wellen warten auf dich</SectionTitle>
      <Card>
        <Bar value={done + (run?.boss_defeated ? 1 : 0)} max={totalWaves + (config.dungeon.structure.final_boss ? 1 : 0)} label={`${done} von ${totalWaves} Wellen`} color="#7A4BD6" height={22} />
        <View style={styles.waves}>
          {Array.from({ length: totalWaves }, (_, i) => i + 1).map((w) => <Wave key={w} done={done >= w} next={running && done + 1 === w} label={`Welle ${w}`} />)}
          {config.dungeon.structure.final_boss ? <Wave boss done={!!run?.boss_defeated} next={running && bossNext} label="Endboss" /> : null}
        </View>
      </Card>
    </ScreenFrame>
  );
}

function Wave({ label, done, next, boss }: { label: string; done: boolean; next: boolean; boss?: boolean }): React.ReactElement {
  return (
    <View style={[styles.wave, boss && styles.waveBoss, next && styles.waveNext, done && styles.waveDone]} accessible accessibilityLabel={`${label}, ${done ? 'bezwungen' : 'Gegner unbekannt'}`}>
      <Icon name={done ? 'haken' : boss ? 'totenkopf' : 'frage'} size={30} />
      <Txt v="small" center tone={boss && !done ? 'white' : 'ink'}>{label}</Txt>
    </View>
  );
}

const styles = StyleSheet.create({
  battle: { flex: 1, backgroundColor: colors.night },
  chip: { alignSelf: 'center' },
  flex: { flex: 1, gap: 2 },
  head: { flexDirection: 'row', alignItems: 'center', gap: space.md },
  units: { flexDirection: 'row', flexWrap: 'wrap', gap: 6 },
  unit: { width: 78, alignItems: 'center', borderRadius: radius.sm, backgroundColor: colors.cardDim, paddingVertical: 4, paddingHorizontal: 2 },
  levels: { flexDirection: 'row', flexWrap: 'wrap', gap: space.sm },
  levelWrap: { width: '48.4%' },
  level: { minHeight: 56, alignItems: 'center', justifyContent: 'center', borderRadius: radius.md, backgroundColor: colors.card, borderWidth: 1.5, borderBottomWidth: 4, borderColor: '#BFA36C' },
  facts: { flexDirection: 'row', alignItems: 'center', gap: 4 },
  levelOn: { backgroundColor: colors.purple, borderColor: '#472589' },
  waves: { flexDirection: 'row', flexWrap: 'wrap', gap: space.sm },
  wave: { width: '22.8%', alignItems: 'center', gap: 2, paddingVertical: space.sm, borderRadius: radius.md, backgroundColor: colors.cardDim, borderWidth: 2, borderColor: 'transparent' },
  waveBoss: { backgroundColor: '#6B2A52' },
  waveNext: { borderColor: '#F2711C' },
  waveDone: { backgroundColor: '#D5F0C6' },
});
