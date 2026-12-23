import React, { useEffect, useMemo, useState } from 'react';
import { FlatList, KeyboardAvoidingView, StyleSheet, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import type { CastleResponse, ClanBanner, ClanChatMessage, ClanDetailResponse, ClanSummary, ClanWarResponse, GameConfig, Player } from '@village-wars/shared';
import { findUnitDefinition } from '@village-wars/shared';
import { bindClanChatHandler } from '../api/socket';
import { BannerEditor } from '../components/clan/BannerEditor';
import { ClanBannerView } from '../components/clan/ClanBannerView';
import { Bar, Chip, Tabs } from '../components/ui/Bits';
import { Field } from '../components/ui/Field';
import { confirm } from '../components/ui/ConfirmDialog';
import { GameButton } from '../components/ui/GameButton';
import { Icon, UnitPicture } from '../components/ui/Icon';
import { JuicyButton } from '../components/ui/JuicyButton';
import { Card, Empty, ErrorBar, Loading, SectionTitle } from '../components/ui/Panel';
import { ScreenFrame } from '../components/ui/ScreenFrame';
import { Txt } from '../components/ui/Txt';
import { fmt } from '../components/ui/format';
import { useAppStore } from '../store';
import { colors, fonts, gradient, radius, space } from '../theme';

type Tab = 'members' | 'castle' | 'war' | 'chat';

/** Clan (Phase 4): beitreten, gründen, Mitglieder, Burg, Krieg und Chat. */
export function ClanScreen(): React.ReactElement {
  const { config, player, clanDetail, clanList, castle, war, clanLoading, clanError, loadClanHome } = useAppStore();
  const [tab, setTab] = useState<Tab>('members');
  const [mode, setMode] = useState<'browse' | 'create'>('browse');

  useEffect(() => {
    void loadClanHome();
  }, [loadClanHome]);

  const errorBar = <ErrorBar message={clanError} onClose={() => useAppStore.setState({ clanError: null })} />;
  if (!config || !player || (clanLoading && !clanDetail && clanList.length === 0)) {
    return <ScreenFrame title="Clan" icon="clan" art="clan" top={errorBar}><Loading /></ScreenFrame>;
  }

  if (clanDetail) {
    const { clan, members } = clanDetail;
    const role = members.find((m) => m.player_id === player.id)?.role ?? 'member';
    const manager = role === 'leader' || role === 'co_leader';
    return (
      <ScreenFrame
        title="Clan"
        icon="clan" art="clan"
        fixed={tab === 'chat'}
        top={
          <View style={styles.top}>
            <View style={styles.clanHead}>
              <ClanBannerView banner={clan.banner} size={60} />
              <View style={styles.flex}>
                <Txt v="title" tone="white" edge numberOfLines={1} adjustsFontSizeToFit>{clan.name}</Txt>
                <Txt v="small" tone="blueSoft">[{clan.tag}] · {clan.member_count} von {config.clan.max_members} Mitgliedern</Txt>
                <View style={styles.numbers}>
                  <View style={styles.number}><Icon name="stern" size={18} /><Txt v="label" tone="gold">{fmt(clan.season_points)} Punkte</Txt></View>
                  <View style={styles.number}><Icon name="angriff" size={18} /><Txt v="label" tone="gold">{fmt(clan.total_wins)} Siege</Txt></View>
                </View>
              </View>
            </View>
            <Tabs
              tabs={[{ id: 'members', title: 'Mitglieder' }, { id: 'castle', title: 'Burg' }, { id: 'war', title: 'Krieg' }, { id: 'chat', title: 'Chat' }]}
              active={tab}
              onChange={setTab}
            />
            {errorBar}
          </View>
        }
      >
        {tab === 'members' ? <MembersTab config={config} player={player} detail={clanDetail} />
          : tab === 'castle' ? <CastleTab config={config} player={player} castle={castle} />
          : tab === 'war' ? <WarTab war={war} clanId={player.clan_id} canStart={manager} />
          : <ChatTab player={player} />}
      </ScreenFrame>
    );
  }

  const unlock = config.clan.unlock_town_hall_level;
  if (player.village_level < unlock) {
    return (
      <ScreenFrame title="Clan" icon="clan" art="clan" top={errorBar}>
        <Card style={styles.center}>
          <Icon name="schloss" size={72} />
          <Txt v="title" center>Clans gibt es ab Rathaus Stufe {unlock}</Txt>
          <Txt tone="soft" center>Dein Rathaus hat Stufe {player.village_level}. Baue es weiter aus, um einem Clan beizutreten.</Txt>
          <Bar value={player.village_level} max={unlock} label={`${player.village_level} von ${unlock}`} height={22} style={styles.stretch} />
        </Card>
      </ScreenFrame>
    );
  }

  return (
    <ScreenFrame
      title="Clan"
      icon="clan" art="clan"
      top={
        <View style={styles.top}>
          <Tabs tabs={[{ id: 'browse', title: 'Beitreten', icon: 'suche' }, { id: 'create', title: 'Gründen', icon: 'fahne' }]} active={mode} onChange={setMode} />
          {errorBar}
        </View>
      }
    >
      {mode === 'browse' ? <Browse config={config} clans={clanList} /> : <Create config={config} />}
    </ScreenFrame>
  );
}

// --- Ohne Clan: suchen oder gründen ---
function Browse({ config, clans }: { config: GameConfig; clans: ClanSummary[] }): React.ReactElement {
  const { searchClans, joinClanAction } = useAppStore();
  const [search, setSearch] = useState('');
  return (
    <>
      <View style={styles.search}>
        <Field wrapStyle={styles.flex} value={search} onChangeText={setSearch} placeholder="Name oder Kürzel" autoCapitalize="none" returnKeyType="search" onSubmitEditing={() => void searchClans(search)} />
        <GameButton title="Suchen" tone="blue" onPress={() => void searchClans(search)} />
      </View>
      {clans.length === 0 ? <Empty icon="clan" dark>Kein Clan gefunden. Gründe doch selbst einen!</Empty> : null}
      {clans.map((c) => (
        <Card key={c.id} style={styles.row}>
          <ClanBannerView banner={c.banner} size={48} />
          <View style={styles.flex}>
            <Txt v="heading" numberOfLines={1}>{c.name}</Txt>
            <Txt v="small" tone="soft">[{c.tag}] · {c.member_count} von {config.clan.max_members} · {fmt(c.season_points)} Punkte</Txt>
          </View>
          <GameButton title="Beitreten" size="sm" label={`${c.name} beitreten`} onPress={() => void joinClanAction(c.id)} />
        </Card>
      ))}
    </>
  );
}

function Create({ config }: { config: GameConfig }): React.ReactElement {
  const { createClanAction, clanLoading } = useAppStore();
  const opt = config.clan.banner_options;
  const [name, setName] = useState('');
  const [tag, setTag] = useState('');
  const [banner, setBanner] = useState<ClanBanner>({
    shape: opt.shapes[0] ?? 'shield',
    primary_color: opt.colors[0] ?? '#c0392b',
    secondary_color: opt.colors[4] ?? '#f0c040',
    symbol: opt.symbols[0] ?? 'sword',
    symbol_color: opt.colors[8] ?? '#ecf0f1',
  });
  const valid = name.trim().length >= config.clan.name_length_min && tag.length >= config.clan.tag_length_min;
  return (
    <Card style={styles.form}>
      <Field label="Name deines Clans" value={name} onChangeText={setName} placeholder="z. B. Drachenwacht" maxLength={config.clan.name_length_max} />
      <Field
        label={`Kürzel (${config.clan.tag_length_min} bis ${config.clan.tag_length_max} Zeichen)`}
        value={tag}
        onChangeText={(t) => setTag(t.toUpperCase().replace(/[^A-Z0-9]/g, ''))}
        placeholder="DRGN"
        autoCapitalize="characters"
        maxLength={config.clan.tag_length_max}
      />
      <BannerEditor config={config} banner={banner} onChange={setBanner} />
      <GameButton title="Clan gründen" icon="fahne" size="lg" disabled={!valid} loading={clanLoading} onPress={() => void createClanAction({ name: name.trim(), tag, banner })} />
    </Card>
  );
}

// --- Im Clan ---
const ROLE = { leader: { icon: 'krone', name: 'Anführer' }, co_leader: { icon: 'stern', name: 'Vize' }, member: { icon: 'held', name: 'Mitglied' } } as const;

function MembersTab({ config, player, detail }: { config: GameConfig; player: Player; detail: ClanDetailResponse }): React.ReactElement {
  const { changeMemberRole, startFriendlyBattle, leaveClanAction } = useAppStore();
  const { clan, members } = detail;
  const myRole = members.find((m) => m.player_id === player.id)?.role ?? 'member';
  const leave = () =>
    confirm({ title: 'Clan verlassen?', icon: 'clan', yes: 'Verlassen', tone: 'red', no: 'Bleiben', text: `Du verlässt ${clan.name}.`, onYes: () => void leaveClanAction() });
  return (
    <>
      {members.map((m) => {
        const self = m.player_id === player.id;
        // Befördern: Mitglied → Vize (Anführer und Vize), Vize → Anführer (nur Anführer, Übergabe).
        const promote = !self && ((m.role === 'member' && myRole !== 'member') || (m.role === 'co_leader' && myRole === 'leader'));
        const demote = !self && myRole === 'leader' && m.role === 'co_leader';
        const role = ROLE[m.role as keyof typeof ROLE] ?? ROLE.member;
        return (
          <Card key={m.player_id} tone={self ? 'gold' : 'plain'}>
            <View style={styles.member}>
              <Icon name={role.icon} size={34} />
              <View style={styles.flex}>
                <Txt v="heading" numberOfLines={1}>{m.username}{self ? ' (du)' : ''}</Txt>
                <Txt v="small" tone="soft" numberOfLines={1}>{role.name} · {config.factions[m.faction]?.display_name ?? m.faction} · Rathaus {m.village_level}</Txt>
              </View>
              <View style={styles.number}><Icon name="rangliste" size={20} /><Txt v="heading">{fmt(m.trophies)}</Txt></View>
            </View>
            {self ? null : (
              <View style={styles.memberActions}>
                <GameButton title="Übungskampf" icon="angriff" tone="orange" size="sm" style={styles.flex} label={`Übungskampf gegen ${m.username}`} onPress={() => startFriendlyBattle(m.player_id)} />
                {promote ? <GameButton icon="hoch" tone="paper" size="sm" label={`${m.username} befördern`} onPress={() => void changeMemberRole(m.player_id, 'promote')} /> : null}
                {demote ? (
                  <GameButton tone="paper" size="sm" label={`${m.username} zurückstufen`} onPress={() => void changeMemberRole(m.player_id, 'demote')}>
                    <Icon name="hoch" size={20} style={styles.down} />
                  </GameButton>
                ) : null}
              </View>
            )}
          </Card>
        );
      })}
      <GameButton title="Clan verlassen" tone="red" size="sm" style={styles.leave} onPress={leave} />
    </>
  );
}

/** Eigene Einheiten zum Antippen: eine davon wird gespendet oder stationiert. */
function UnitPicker({ config, player, units, verb, onPick }: {
  config: GameConfig; player: Player; units: { id: string; unit_type: string; quantity: number }[]; verb: string; onPick: (type: string) => void;
}): React.ReactElement {
  return (
    <View style={styles.units}>
      {units.map((u) => {
        const def = findUnitDefinition(config, u.unit_type, player.faction);
        const name = def?.display_name ?? u.unit_type;
        return (
          <JuicyButton key={u.id} onPress={() => onPick(u.unit_type)} style={styles.unit} accessibilityRole="button" accessibilityLabel={`${name} ${verb}, ${u.quantity} vorhanden`}>
            <UnitPicture type={u.unit_type} role={def?.role} size={50} />
            <Txt v="tiny" center numberOfLines={1} adjustsFontSizeToFit>{name}</Txt>
            <Chip tone="blue" style={styles.unitCount}>{u.quantity}</Chip>
          </JuicyButton>
        );
      })}
    </View>
  );
}

function CastleTab({ config, player, castle }: { config: GameConfig; player: Player; castle: CastleResponse | null }): React.ReactElement {
  const { army, donateAction, donationRequests, myDonationRequest, loadDonations, createDonationAction, cancelDonationAction, donateToRequestAction } = useAppStore();
  const mine = useMemo(() => (army?.units ?? []).filter((u) => u.quantity > 0), [army]);

  useEffect(() => {
    void loadDonations();
  }, [loadDonations]);

  if (!castle) return <Loading />;
  if (castle.castle_level <= 0) return <Empty icon="clan" dark>Baue zuerst eine Clan-Burg. Das geht ab Rathaus Stufe 5.</Empty>;

  const unitName = (type: string) => findUnitDefinition(config, type, player.faction)?.display_name ?? type;
  const others = donationRequests.filter((r) => r.player_id !== player.id);
  return (
    <>
      <Card>
        <View style={styles.member}>
          <Icon name="clan" size={40} />
          <View style={styles.flex}>
            <Txt v="heading">Deine Burg · Stufe {castle.castle_level}</Txt>
            <Bar value={castle.housing_used} max={castle.housing_capacity} height={22} label={`${castle.housing_used} von ${castle.housing_capacity} Plätzen`} />
          </View>
        </View>
        {castle.defenders.length === 0 ? <Txt tone="soft">Noch verteidigt niemand dein Dorf. Tippe unten auf eine Einheit, um sie in die Burg zu schicken.</Txt> : (
          <View style={styles.units}>
            {castle.defenders.map((d) => (
              <View key={d.id} style={styles.unit} accessible accessibilityLabel={`${d.quantity} ${unitName(d.unit_type)} in der Burg`}>
                <UnitPicture type={d.unit_type} role={findUnitDefinition(config, d.unit_type, player.faction)?.role} size={50} />
                <Txt v="tiny" center numberOfLines={1} adjustsFontSizeToFit>{unitName(d.unit_type)}</Txt>
                <Chip tone="gold" style={styles.unitCount}>{d.quantity}</Chip>
              </View>
            ))}
          </View>
        )}
        <Txt v="label" tone="soft">Aus deiner Armee in die Burg schicken</Txt>
        {mine.length === 0 ? <Txt tone="soft">Du hast gerade keine Einheiten. Bilde in der Armee welche aus.</Txt>
          : <UnitPicker config={config} player={player} units={mine} verb="in die Burg schicken" onPick={(t) => void donateAction(t, 1)} />}
      </Card>

      <SectionTitle icon="geschenk">Truppen-Anfragen</SectionTitle>
      <Card tone={myDonationRequest ? 'gold' : 'plain'}>
        {myDonationRequest ? (
          <>
            <Txt v="heading">Deine Anfrage läuft</Txt>
            <Bar value={myDonationRequest.received} max={myDonationRequest.capacity} height={22} label={`${myDonationRequest.received} von ${myDonationRequest.capacity} Plätzen gefüllt`} />
            {myDonationRequest.requested_unit_type ? <Txt v="small" tone="soft">Wunsch: {unitName(myDonationRequest.requested_unit_type)}</Txt> : null}
            <GameButton title="Anfrage beenden" tone="red" size="sm" onPress={() => void cancelDonationAction()} />
          </>
        ) : (
          <>
            <Txt tone="soft">Bitte deinen Clan um Einheiten für deine Burg.</Txt>
            <GameButton title="Truppen anfordern" onPress={() => void createDonationAction()} />
          </>
        )}
      </Card>
      {others.length === 0 ? <Txt v="small" tone="blueSoft" center>Gerade bittet niemand sonst um Truppen.</Txt> : null}
      {others.map((r) => (
        <Card key={r.id}>
          <Txt v="heading">{r.username} braucht Truppen</Txt>
          <Bar value={r.received} max={r.capacity} height={22} label={`${r.received} von ${r.capacity} Plätzen gefüllt`} />
          {r.requested_unit_type ? <Txt v="small" tone="soft">Wunsch: {unitName(r.requested_unit_type)}</Txt> : null}
          {mine.length === 0 ? <Txt tone="soft">Du hast gerade keine Einheiten zum Spenden.</Txt>
            : <UnitPicker config={config} player={player} units={mine} verb="spenden" onPick={(t) => void donateToRequestAction(r.id, t, 1)} />}
        </Card>
      ))}
    </>
  );
}

function WarTab({ war, clanId, canStart }: { war: ClanWarResponse | null; clanId: string | null; canStart: boolean }): React.ReactElement {
  const { startWarAction, startClanWarBattle } = useAppStore();
  const current = war?.war ?? null;
  if (!current) {
    return (
      <Card style={styles.center}>
        <Icon name="fahne" size={72} />
        <Txt v="title" center>Gerade ist Frieden</Txt>
        <Txt tone="soft" center>{canStart ? 'Suche einen gegnerischen Clan und führe deinen in den Krieg.' : 'Nur Anführer und Vize können einen Krieg starten.'}</Txt>
        {canStart ? <GameButton title="Gegner suchen" icon="suche" tone="orange" size="lg" onPress={() => void startWarAction()} /> : null}
      </Card>
    );
  }
  const isA = current.clan_a_id === clanId;
  const mine = isA ? current.clan_a_points : current.clan_b_points;
  const theirs = isA ? current.clan_b_points : current.clan_a_points;
  return (
    <Card style={styles.center}>
      <Txt v="title" center>Der Krieg läuft</Txt>
      <View style={styles.score}>
        <View style={[styles.side, styles.sideMine]}><Txt v="label" tone="white">Dein Clan</Txt><Txt v="display" tone="white" edge>{fmt(mine)}</Txt></View>
        <Icon name="angriff" size={48} />
        <View style={[styles.side, styles.sideTheirs]}><Txt v="label" tone="white">Gegner</Txt><Txt v="display" tone="white" edge>{fmt(theirs)}</Txt></View>
      </View>
      <Txt tone="soft" center>Jeder Angriff bringt so viele Punkte, wie du Prozent zerstörst.</Txt>
      <GameButton title="Für den Clan angreifen" icon="angriff" tone="orange" size="lg" style={styles.stretch} onPress={() => startClanWarBattle()} />
    </Card>
  );
}

/** Clan-Chat (Roadmap P9): neueste Nachricht unten, neue kommen live über den Socket. */
function ChatTab({ player }: { player: Player }): React.ReactElement {
  const insets = useSafeAreaInsets();
  const chat = useAppStore((s) => s.clanChat);
  const hasMore = useAppStore((s) => s.clanChatHasMore);
  const loading = useAppStore((s) => s.clanChatLoading);
  const loadChat = useAppStore((s) => s.loadClanChat);
  const loadMore = useAppStore((s) => s.loadMoreClanChat);
  const send = useAppStore((s) => s.sendClanMessageAction);
  const append = useAppStore((s) => s.appendClanChatMessage);
  const [draft, setDraft] = useState('');

  useEffect(() => {
    void loadChat();
    return bindClanChatHandler((m) => append(m));
  }, [loadChat, append]);

  const submit = () => {
    const text = draft.trim();
    if (!text) return;
    setDraft('');
    void send(text);
  };

  return (
    <KeyboardAvoidingView style={styles.flex} behavior="padding">
      {loading && chat.length === 0 ? <Loading /> : chat.length === 0 ? (
        <View style={[styles.flex, styles.middle]}><Empty icon="chat" dark>Noch keine Nachrichten. Sag Hallo!</Empty></View>
      ) : (
        <FlatList
          inverted
          data={chat}
          keyExtractor={(m) => m.id}
          contentContainerStyle={styles.messages}
          onEndReached={() => void loadMore()}
          onEndReachedThreshold={0.3}
          ListFooterComponent={hasMore ? <Txt v="small" tone="blueSoft" center>Lade ältere …</Txt> : undefined}
          renderItem={({ item }: { item: ClanChatMessage }) => {
            const mine = item.player_id === player.id;
            return (
              <View style={[styles.bubble, mine && styles.bubbleMine]}>
                {mine ? null : <Txt v="small" style={styles.author}>{item.username}</Txt>}
                <Txt>{item.body}</Txt>
              </View>
            );
          }}
        />
      )}
      <View style={[styles.write, { paddingBottom: insets.bottom + space.sm }]}>
        <Field wrapStyle={styles.flex} value={draft} onChangeText={setDraft} placeholder="Nachricht schreiben" maxLength={500} multiline />
        <GameButton title="Senden" disabled={!draft.trim()} onPress={submit} />
      </View>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  middle: { justifyContent: 'center' },
  stretch: { alignSelf: 'stretch' },
  center: { alignItems: 'center', gap: space.md, padding: space.lg },
  top: { gap: space.sm },
  clanHead: { flexDirection: 'row', alignItems: 'center', gap: space.md, padding: space.md, borderRadius: radius.lg, backgroundColor: colors.navy },
  numbers: { flexDirection: 'row', gap: space.lg, marginTop: 2 },
  number: { flexDirection: 'row', alignItems: 'center', gap: 4 },
  search: { flexDirection: 'row', alignItems: 'center', gap: space.sm },
  row: { flexDirection: 'row', alignItems: 'center', gap: space.md },
  form: { gap: space.md },
  member: { flexDirection: 'row', alignItems: 'center', gap: space.md },
  memberActions: { flexDirection: 'row', gap: space.sm },
  down: { transform: [{ rotate: '180deg' }] },
  leave: { alignSelf: 'center', marginTop: space.sm },
  units: { flexDirection: 'row', flexWrap: 'wrap', gap: space.sm },
  unit: { width: 74, alignItems: 'center', paddingVertical: 5, paddingHorizontal: 2, borderRadius: radius.md, backgroundColor: colors.cardDim, borderWidth: 1.5, borderColor: '#BFA36C' },
  unitCount: { position: 'absolute', top: -5, right: -4, paddingVertical: 1 },
  score: { flexDirection: 'row', alignItems: 'center', gap: space.md },
  side: { flex: 1, alignItems: 'center', paddingVertical: space.md, borderRadius: radius.lg },
  sideMine: { backgroundColor: colors.royal, backgroundImage: gradient('#6EA8F5', '#2F68BE') },
  sideTheirs: { backgroundColor: '#CF3B36', backgroundImage: gradient('#F47A6B', '#CF3B36') },
  messages: { padding: space.md, gap: space.sm },
  bubble: { alignSelf: 'flex-start', maxWidth: '82%', paddingHorizontal: space.md, paddingVertical: space.sm, borderRadius: radius.lg, borderBottomLeftRadius: 4, backgroundColor: colors.card },
  bubbleMine: { alignSelf: 'flex-end', borderBottomLeftRadius: radius.lg, borderBottomRightRadius: 4, backgroundColor: '#FFE39A' },
  author: { color: colors.royal, fontFamily: fonts.display, fontWeight: 'normal' },
  write: { flexDirection: 'row', alignItems: 'center', gap: space.sm, padding: space.sm, backgroundColor: colors.navy },
});
