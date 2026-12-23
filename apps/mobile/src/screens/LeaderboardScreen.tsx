import React, { useEffect, useState } from 'react';
import { StyleSheet, View } from 'react-native';
import { ClanBannerView } from '../components/clan/ClanBannerView';
import { Tabs } from '../components/ui/Bits';
import { GameButton } from '../components/ui/GameButton';
import { Icon } from '../components/ui/Icon';
import { Card, Empty, ErrorBar, Loading } from '../components/ui/Panel';
import { ScreenFrame } from '../components/ui/ScreenFrame';
import { Txt } from '../components/ui/Txt';
import { fmt } from '../components/ui/format';
import { useAppStore } from '../store';
import { colors, gradient, space } from '../theme';

type Tab = 'solo' | 'clan';

/** Rangliste (Phase 4): Spieler nach Trophäen, Clans nach Saison-Punkten, seitenweise. */
export function LeaderboardScreen(): React.ReactElement {
  const { config, player, soloLeaderboard, clanLeaderboard, clanLoading, clanError, loadSoloLeaderboard, loadClanLeaderboard } = useAppStore();
  const [tab, setTab] = useState<Tab>('solo');
  const [page, setPage] = useState(1);

  useEffect(() => {
    if (tab === 'solo') void loadSoloLeaderboard(page);
    else void loadClanLeaderboard(page);
  }, [tab, page, loadSoloLeaderboard, loadClanLeaderboard]);

  const data = tab === 'solo' ? soloLeaderboard : clanLeaderboard;
  const totalPages = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1;
  const me = tab === 'solo'
    ? soloLeaderboard?.me && { rank: soloLeaderboard.me.rank, points: soloLeaderboard.me.trophies }
    : clanLeaderboard?.me && { rank: clanLeaderboard.me.rank, points: clanLeaderboard.me.season_points };

  return (
    <ScreenFrame
      title="Rangliste"
      icon="rangliste" art="rangliste"
      top={
        <View style={styles.top}>
          <Tabs
            tabs={[{ id: 'solo', title: 'Spieler', icon: 'held' }, { id: 'clan', title: 'Clans', icon: 'clan' }]}
            active={tab}
            onChange={(t) => {
              setTab(t);
              setPage(1);
            }}
          />
          <ErrorBar message={clanError} onClose={() => useAppStore.setState({ clanError: null })} />
        </View>
      }
      footer={
        <View style={styles.footer}>
          {me ? (
            <View style={styles.me}>
              <Txt v="heading" tone="white">{tab === 'solo' ? 'Dein Rang' : 'Dein Clan'}: {me.rank}</Txt>
              <Points value={me.points} solo={tab === 'solo'} light />
            </View>
          ) : null}
          {totalPages > 1 ? (
            <View style={styles.pager}>
              <GameButton icon="zurueck" size="sm" tone="blue" label="Vorherige Seite" disabled={page <= 1} onPress={() => setPage((p) => Math.max(1, p - 1))} />
              <Txt v="label" tone="blueSoft">Seite {data?.page ?? page} von {totalPages}</Txt>
              <GameButton size="sm" tone="blue" label="Nächste Seite" disabled={page >= totalPages} onPress={() => setPage((p) => Math.min(totalPages, p + 1))}>
                <Icon name="zurueck" size={20} style={styles.forward} />
              </GameButton>
            </View>
          ) : null}
        </View>
      }
      contentStyle={styles.list}
    >
      {clanLoading && !data ? <Loading /> : null}
      {tab === 'solo'
        ? (soloLeaderboard?.entries ?? []).map((e) => (
            <Row key={e.player_id} rank={e.rank} mine={e.player_id === player?.id} name={e.username} mark="du"
              sub={config?.factions[e.faction]?.display_name ?? e.faction} points={e.trophies} solo />
          ))
        : (clanLeaderboard?.entries ?? []).map((e) => (
            <Row key={e.clan_id} rank={e.rank} mine={e.clan_id === player?.clan_id} name={e.name} mark="dein Clan"
              sub={`[${e.tag}] · ${e.member_count} Mitglieder`} points={e.season_points} picture={<ClanBannerView banner={e.banner} size={38} />} />
          ))}
      {data && data.entries.length === 0 ? <Empty icon="rangliste" dark>Noch steht hier niemand. Hol dir den ersten Platz!</Empty> : null}
    </ScreenFrame>
  );
}

const MEDALS: Record<number, [string, string]> = { 1: ['#FFE07A', '#E7A11B'], 2: ['#E9EEF5', '#A9B5C6'], 3: ['#F0B684', '#BE7437'] };

function Row({ rank, name, mark, sub, points, solo, mine, picture }: {
  rank: number; name: string; mark: string; sub: string; points: number; solo?: boolean; mine: boolean; picture?: React.ReactNode;
}): React.ReactElement {
  const medal = MEDALS[rank];
  return (
    <Card tone={mine ? 'gold' : 'plain'} style={styles.row}>
      <View style={[styles.rank, medal ? { backgroundColor: medal[1], backgroundImage: gradient(medal[0], medal[1]) } : null]}>
        <Txt v={rank > 99 ? 'label' : 'heading'} tone={medal ? 'ink' : 'soft'}>{rank}</Txt>
      </View>
      {picture}
      <View style={styles.text}>
        <Txt v="heading" numberOfLines={1}>{name}{mine ? ` (${mark})` : ''}</Txt>
        <Txt v="small" tone="soft" numberOfLines={1}>{sub}</Txt>
      </View>
      <Points value={points} solo={solo} />
    </Card>
  );
}

function Points({ value, solo, light }: { value: number; solo?: boolean; light?: boolean }): React.ReactElement {
  return (
    <View style={styles.points}>
      <Icon name={solo ? 'rangliste' : 'stern'} size={22} />
      <Txt v="heading" tone={light ? 'gold' : 'ink'}>{fmt(value)}</Txt>
    </View>
  );
}

const styles = StyleSheet.create({
  top: { gap: space.sm },
  list: { gap: 6 },
  row: { flexDirection: 'row', alignItems: 'center', paddingVertical: space.sm, gap: space.sm + 2 },
  rank: { minWidth: 36, height: 36, borderRadius: 18, paddingHorizontal: 4, alignItems: 'center', justifyContent: 'center', backgroundColor: colors.cardDim },
  text: { flex: 1 },
  points: { flexDirection: 'row', alignItems: 'center', gap: 4 },
  forward: { transform: [{ rotate: '180deg' }] },
  footer: { gap: space.sm },
  me: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  pager: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
});
