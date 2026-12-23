import type { Server as HttpServer } from 'node:http';
import { Server as IOServer, type Socket } from 'socket.io';
import type { BattleErrorPayload, DeployUnitPayload } from '@village-wars/shared';
import { deployUnitSchema } from '@village-wars/shared';
import { env } from '../env';
import { logger } from '../logger';
import { verifyAccessToken } from '../utils/jwt';
import { query } from '../db/pool';
import {
  isQueued,
  joinQueue,
  leaveQueue,
  markAttackEnd,
  markAttackStart,
  setOnlineRating,
  setPlayerOffline,
  setPlayerOnline,
  type MatchOutcome,
} from '../services/matchmakingService';
import {
  claimBattleSlot,
  deployIntoBattle,
  getActiveBattleId,
  getOwnedBattleId,
  prepareBattle,
  retreatBattle,
  startBattleLoop,
  surrenderBattle,
} from '../services/battleService';
import {
  getWarContextForPlayer,
  pickEnemyDefender,
  type WarContext,
} from '../services/clanWarService';
import { getMembership } from '../services/clanService';

/**
 * Socket.io-Schicht (Phase 3). JWT-authentifizierter Echtzeit-Kanal für
 * Matchmaking und Kämpfe. Event-Verträge gemäß Abschnitt 8 des Briefings.
 *
 *   Client -> Server: matchmaking:join | matchmaking:cancel |
 *                     battle:start | battle:deploy_unit | battle:surrender |
 *                     battle:retreat
 *   Server -> Client: matchmaking:matched | battle:setup |
 *                     battle:state_update | battle:ended | battle:error |
 *                     battle:retreated
 *
 * Session-Bindung: Suche (Warteschlange) und Kampf-Session gehören dem Socket,
 * der sie gestartet hat (Socket-ID als Besitzer). Steuer-Events und der
 * Disconnect wirken nur darauf — ein spät erkannter alter Socket (Ping-Timeout
 * nach App-Neustart, ~45 s) räumt nie die Suche/den Kampf einer neuen Verbindung ab.
 */

interface SocketData {
  playerId: string;
  trophies: number;
  /**
   * Abbruch-Zähler: matchmaking:cancel, battle:retreat und disconnect erhöhen ihn.
   * Eine Kampf-Vorbereitung, die mit einem älteren Stand gestartet wurde, gilt
   * danach als abgebrochen (siehe onMatched).
   */
  matchEpoch: number;
}

/**
 * Antwort auf ein Steuer-Event ohne eigenen Kampf. Der Code sagt dem Client, dass
 * es auf dem Server keinen Kampf (mehr) gibt — er verlässt dann die Kampfansicht,
 * statt in Vorkampf/Kampf hängen zu bleiben (z. B. nach einem Verbindungswechsel).
 */
const NO_ACTIVE_BATTLE: BattleErrorPayload = { message: 'Kein aktiver Kampf', code: 'no_active_battle' };

/** Kein Kampf und keine Suche mehr → Spieler gilt nicht mehr als Angreifer (wieder als Verteidiger matchbar). */
function endAttackIfIdle(playerId: string): void {
  if (!getActiveBattleId(playerId) && !isQueued(playerId)) markAttackEnd(playerId);
}

let io: IOServer | null = null;

export function initSockets(httpServer: HttpServer): IOServer {
  io = new IOServer(httpServer, {
    cors: { origin: env.CORS_ORIGIN === '*' ? true : env.CORS_ORIGIN.split(',').map((s) => s.trim()) },
  });

  // JWT-Handshake: Token aus auth.token oder Authorization-Header.
  io.use((socket, next) => {
    try {
      const raw =
        (socket.handshake.auth?.token as string | undefined) ??
        socket.handshake.headers.authorization?.replace(/^Bearer\s+/i, '');
      if (!raw) throw new Error('Token fehlt');
      const payload = verifyAccessToken(raw);
      (socket.data as SocketData).playerId = payload.sub;
      next();
    } catch (err) {
      next(err instanceof Error ? err : new Error('Auth fehlgeschlagen'));
    }
  });

  io.on('connection', onConnection);

  logger.info('Socket.io initialisiert (Matchmaking + Battle)');
  return io;
}

function onConnection(socket: Socket): void {
  const data = socket.data as SocketData;
  const playerId = data.playerId;

  // WICHTIG: Handler SYNCHRON registrieren, bevor irgendein await läuft — sonst
  // geht ein direkt nach dem Connect gepuffertes Client-Event (z.B.
  // matchmaking:join) verloren (Socket.io puffert eingehende Events nicht).
  data.trophies = 0;
  data.matchEpoch = 0;
  setPlayerOnline(playerId);

  // Trophäen und Rathausstufe asynchron nachladen (danach richtet sich die Gegnersuche).
  void query('SELECT trophies, village_level FROM players WHERE id = $1', [playerId])
    .then((pr) => {
      const row = pr.rows[0] as { trophies: number; village_level: number } | undefined;
      if (!row) return;
      data.trophies = Number(row.trophies);
      setOnlineRating(playerId, { trophies: data.trophies, townHall: Number(row.village_level) });
    })
    .catch(() => undefined);

  // Clan-Room beitreten (Live-Chat-Broadcast, Roadmap P9). Room-Name inline
  // gehalten, damit kein Rück-Import auf clanChatService nötig ist (Zyklus-frei).
  void getMembership(playerId)
    .then((m) => {
      if (m) void socket.join(`clan:${m.clanId}`);
    })
    .catch(() => undefined);

  logger.info('Socket verbunden', { playerId, socketId: socket.id });

  /** Kampf-Session DIESES Sockets (nie die einer anderen Verbindung desselben Spielers). */
  const ownBattleId = (): string | undefined => getOwnedBattleId(playerId, socket.id);

  /**
   * Darf dieser Socket einen neuen Kampf beginnen? Eigener laufender Kampf → nein
   * („Es läuft bereits ein Kampf"). Ein nie begonnener Kampf einer ANDEREN
   * Verbindung (App-Neustart: alter Socket noch nicht als getrennt erkannt) wird
   * kostenlos verworfen; ein begonnener bleibt und blockiert (claimBattleSlot).
   */
  const claimSlotOrError = (): boolean => {
    if (claimBattleSlot(playerId, socket.id)) return true;
    socket.emit('battle:error', { message: 'Es läuft bereits ein Kampf' });
    return false;
  };

  socket.on('matchmaking:join', () => {
    if (!claimSlotOrError()) return;
    markAttackStart(playerId);
    const epoch = data.matchEpoch;
    joinQueue(
      playerId,
      (outcome) => void onMatched(socket, playerId, outcome, { epoch }),
      socket.id,
    );
    socket.emit('matchmaking:searching', { trophies: data.trophies });
  });

  socket.on('matchmaking:cancel', () => {
    data.matchEpoch += 1; // eine gerade laufende Kampf-Vorbereitung verwerfen
    leaveQueue(playerId, socket.id);
    endAttackIfIdle(playerId);
    socket.emit('matchmaking:cancelled', {});
  });

  socket.on('clanwar:join', () => {
    if (!claimSlotOrError()) return;
    void startClanWarBattle(socket, playerId);
  });

  socket.on('friendly:challenge', (payload: { target_player_id?: string } = {}) => {
    if (!claimSlotOrError()) return;
    void startFriendlyBattle(socket, playerId, payload.target_player_id);
  });

  socket.on('battle:start', (payload: { battle_id?: string } = {}) => {
    const battleId = ownBattleId();
    if (!battleId || (payload.battle_id && payload.battle_id !== battleId)) {
      // z. B. Vorkampf inzwischen verworfen (Verbindungswechsel) — sonst hinge der Client.
      socket.emit('battle:error', NO_ACTIVE_BATTLE);
      return;
    }
    startBattleLoop(battleId);
  });

  socket.on('battle:deploy_unit', (payload: DeployUnitPayload) => {
    const battleId = ownBattleId();
    if (!battleId) {
      socket.emit('battle:error', NO_ACTIVE_BATTLE);
      return;
    }
    const parsed = deployUnitSchema.safeParse(payload);
    if (!parsed.success) {
      socket.emit('battle:error', { message: 'Ungültige Deploy-Daten' });
      return;
    }
    const res = deployIntoBattle(battleId, parsed.data);
    if (!res.ok) socket.emit('battle:error', { message: res.reason ?? 'Deploy fehlgeschlagen' });
  });

  socket.on('battle:surrender', () => {
    const battleId = ownBattleId();
    // Ohne eigenen Kampf käme sonst nie ein battle:ended — „Aufgeben" ginge ins Leere.
    if (!battleId) {
      socket.emit('battle:error', NO_ACTIVE_BATTLE);
      return;
    }
    surrenderBattle(battleId);
  });

  // Rückzug aus dem Vorkampf („Zurückziehen", Kampf nie gestartet): Session beim
  // Server abmelden, damit die nächste Gegnersuche sofort klappt. Kostenlos, solange
  // der Kampf nicht begonnen hat; sonst wie battle:surrender. Idempotent.
  socket.on('battle:retreat', () => {
    data.matchEpoch += 1; // auch eine gerade laufende Kampf-Vorbereitung verwerfen
    leaveQueue(playerId, socket.id);
    const battleId = ownBattleId();
    const outcome = battleId ? retreatBattle(battleId) : 'none';
    if (outcome === 'discarded' && battleId) void socket.leave(battleId);
    endAttackIfIdle(playerId); // bei 'surrendered' räumt finalizeBattle
    socket.emit('battle:retreated', { battle_id: battleId ?? null, outcome });
  });

  socket.on('disconnect', (reason) => {
    data.matchEpoch += 1; // laufende Kampf-Vorbereitung verwerfen
    leaveQueue(playerId, socket.id);
    setPlayerOffline(playerId);
    // Nur die Session DIESES Sockets: nie begonnen (Vorkampf, App gekillt) →
    // kostenlos verwerfen; begonnen → Aufgabe wie bisher. Die Session einer
    // neueren Verbindung bleibt unangetastet.
    const battleId = ownBattleId();
    const battle = battleId ? retreatBattle(battleId) : 'none';
    endAttackIfIdle(playerId);
    logger.info('Socket getrennt', { playerId, socketId: socket.id, reason, battle });
  });
}

/** Bereitet einen Clan-Krieg-Angriff vor (Gegner = zufälliges feindliches Mitglied). */
async function startClanWarBattle(socket: Socket, playerId: string): Promise<void> {
  const epoch = (socket.data as SocketData).matchEpoch;
  try {
    const ctx = await getWarContextForPlayer(playerId);
    if (!ctx) {
      socket.emit('battle:error', { message: 'Kein laufender Clan-Krieg' });
      return;
    }
    const defenderId = await pickEnemyDefender(ctx.warId, playerId);
    if (!defenderId) {
      socket.emit('battle:error', { message: 'Kein angreifbares Mitglied im feindlichen Clan' });
      return;
    }
    markAttackStart(playerId);
    await onMatched(socket, playerId, { defenderId, isBot: false }, { epoch, warContext: ctx });
  } catch (err) {
    endAttackIfIdle(playerId);
    socket.emit('battle:error', {
      message: err instanceof Error ? err.message : 'Clan-Krieg-Start fehlgeschlagen',
    });
  }
}

/**
 * Bereitet einen Freundschaftskampf vor (Roadmap P9): Übungskampf gegen das echte
 * Layout eines Clan-Kameraden — kein Loot/Trophäen/Verbrauch. Ziel muss im selben
 * Clan sein (nicht man selbst).
 */
async function startFriendlyBattle(
  socket: Socket,
  playerId: string,
  targetId?: string,
): Promise<void> {
  const epoch = (socket.data as SocketData).matchEpoch;
  try {
    if (!targetId || targetId === playerId) {
      socket.emit('battle:error', { message: 'Ungültiges Ziel für den Übungskampf' });
      return;
    }
    const [mine, theirs] = await Promise.all([getMembership(playerId), getMembership(targetId)]);
    if (!mine || !theirs || mine.clanId !== theirs.clanId) {
      socket.emit('battle:error', { message: 'Nur gegen Mitglieder deines Clans' });
      return;
    }
    markAttackStart(playerId);
    await onMatched(socket, playerId, { defenderId: targetId, isBot: false }, { epoch, friendly: true });
  } catch (err) {
    endAttackIfIdle(playerId);
    socket.emit('battle:error', {
      message: err instanceof Error ? err.message : 'Übungskampf-Start fehlgeschlagen',
    });
  }
}

interface MatchContext {
  /** Stand von SocketData.matchEpoch beim Start der Suche bzw. Herausforderung. */
  epoch: number;
  warContext?: WarContext | null;
  friendly?: boolean;
}

async function onMatched(
  socket: Socket,
  playerId: string,
  outcome: MatchOutcome,
  { epoch, warContext = null, friendly = false }: MatchContext,
): Promise<void> {
  const data = socket.data as SocketData;
  // Seit dem Start abgebrochen (matchmaking:cancel, battle:retreat, Disconnect)?
  const aborted = () => data.matchEpoch !== epoch || socket.disconnected;
  if (aborted()) {
    endAttackIfIdle(playerId);
    return;
  }
  try {
    // Deferred emit: Raum-ID steht erst nach prepareBattle fest.
    let battleIdRef = '';
    const emit = (event: string, p: unknown) => io?.to(battleIdRef).emit(event, p);

    const prepared = await prepareBattle(playerId, outcome, emit, warContext, friendly, socket.id);
    battleIdRef = prepared.battleId;
    if (aborted()) {
      // Abbruch kam, während prepareBattle lief: die Session ist trotzdem entstanden,
      // aber nie begonnen → kostenlos verwerfen statt battle:setup zu senden. Sonst
      // bliebe sie liegen und jede neue Suche scheiterte mit „Es läuft bereits ein Kampf".
      retreatBattle(prepared.battleId);
      endAttackIfIdle(playerId);
      return;
    }
    markAttackStart(playerId); // idempotent; falls ein fremder Abbruch das Flag zwischendurch geräumt hat
    await socket.join(prepared.battleId);

    socket.emit('matchmaking:matched', {
      battle_id: prepared.battleId,
      defender_username: prepared.setup.defender_username,
      defender_faction: prepared.setup.defender_faction,
      is_bot: prepared.setup.is_bot,
      mode: warContext ? 'clan_war' : friendly ? 'friendly' : 'solo',
    });
    socket.emit('battle:setup', prepared.setup);
  } catch (err) {
    endAttackIfIdle(playerId);
    if (aborted()) return; // niemand wartet mehr auf dieses Match
    socket.emit('battle:error', {
      message: err instanceof Error ? err.message : 'Matchmaking fehlgeschlagen',
    });
  }
}

export function getIO(): IOServer | null {
  return io;
}
