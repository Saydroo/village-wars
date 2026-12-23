import type { GameConfig } from '@village-wars/shared';
import { logger } from '../logger';

/**
 * Matchmaking (Phase 3). In-Memory-Queue mit Online-Tracking und zeitbasierter
 * Toleranz-Erweiterung (Abschnitt 8 / config.pvp.matchmaking): Gegner müssen eine
 * ähnliche Rathausstufe UND ähnlich viele Trophäen haben. Es werden nur aktuell
 * verbundene (Online-)Gegner gematcht; nach bot_after_seconds kommt ein Bot-Dorf.
 *
 * Bewusst in-process gehalten (ein Server-Prozess = autoritativ), damit Phase 3
 * lokal ohne Redis testbar bleibt. Das Redis-Schlüsselschema aus der Spec
 * (matchmaking:queue:{trophy_range}) ließe sich hier 1:1 hinterlegen, sobald
 * mehrere Instanzen skaliert werden — die Pairing-Logik bliebe identisch.
 */

export interface MatchOutcome {
  defenderId: string | null;
  isBot: boolean;
}

interface Rating {
  trophies: number;
  /** Rathausstufe; null, bis sie nach dem Verbinden geladen ist (so lange kein Gegner). */
  townHall: number | null;
}

interface QueueEntry {
  playerId: string;
  joinedAt: number;
  onMatched: (outcome: MatchOutcome) => void;
  /** Verbindung (Socket-ID), die die Suche gestartet hat. */
  ownerId: string | null;
}

const online = new Map<string, Rating & { sockets: number }>();
const queue = new Map<string, QueueEntry>();
const attacking = new Set<string>(); // Spieler, die gerade aktiv angreifen
let loopHandle: ReturnType<typeof setInterval> | null = null;

export function setPlayerOnline(playerId: string): void {
  const cur = online.get(playerId);
  if (cur) cur.sockets += 1;
  else online.set(playerId, { trophies: 0, townHall: null, sockets: 1 });
}

/** Aktualisiert Trophäen und/oder Rathausstufe, falls der Spieler online ist. */
export function setOnlineRating(playerId: string, rating: Partial<Rating>): void {
  const cur = online.get(playerId);
  if (cur) Object.assign(cur, rating);
}

export function setPlayerOffline(playerId: string): void {
  const cur = online.get(playerId);
  if (!cur) return;
  cur.sockets -= 1;
  if (cur.sockets <= 0) online.delete(playerId);
  // Die Warteschlange räumt der Disconnect-Handler per leaveQueue(playerId, socketId):
  // hier pauschal zu löschen, beendete die Suche einer NEUEN Verbindung, wenn der
  // alte Socket erst spät (Ping-Timeout) als getrennt erkannt wird.
}

export function markAttackStart(playerId: string): void {
  attacking.add(playerId);
}
export function markAttackEnd(playerId: string): void {
  attacking.delete(playerId);
}

export function joinQueue(
  playerId: string,
  onMatched: (outcome: MatchOutcome) => void,
  ownerId: string | null = null,
): void {
  queue.set(playerId, { playerId, joinedAt: Date.now(), onMatched, ownerId });
}

/**
 * Nimmt den Spieler aus der Warteschlange. Mit `ownerId` nur, wenn die Suche von
 * dieser Verbindung stammt (eine neuere Verbindung desselben Spielers sucht
 * sonst ungestört weiter). Liefert, ob ein Eintrag entfernt wurde.
 */
export function leaveQueue(playerId: string, ownerId?: string): boolean {
  const entry = queue.get(playerId);
  if (!entry) return false;
  if (ownerId !== undefined && entry.ownerId !== ownerId) return false;
  queue.delete(playerId);
  return true;
}

export function isQueued(playerId: string): boolean {
  return queue.has(playerId);
}

/** Aktuelle Toleranz für einen Wartenden anhand der verstrichenen Wartezeit. */
function currentTolerance(config: GameConfig, waitedSeconds: number): { trophies: number; townHall: number } {
  const mm = config.pvp.matchmaking;
  let tol = { trophies: mm.base_tolerance_trophies, townHall: mm.base_tolerance_town_hall };
  for (const e of mm.expansions) {
    if (waitedSeconds >= e.after_seconds) tol = { trophies: e.tolerance_trophies, townHall: e.tolerance_town_hall };
  }
  return tol;
}

/** Größter Stufenunterschied, den die Suche am Ende zulässt; gilt auch für Bot-Dörfer. */
export function widestTownHallTolerance(config: GameConfig): number {
  return currentTolerance(config, Infinity).townHall;
}

/** Sucht einen Online-Gegner innerhalb der Toleranz: nächste Rathausstufe zuerst, dann nächster Trophäenwert. */
function findOpponent(playerId: string, tolerance: { trophies: number; townHall: number }): string | null {
  const own = online.get(playerId);
  if (!own || own.townHall === null) return null;
  let best: string | null = null;
  let bestLevels = Infinity;
  let bestTrophies = Infinity;
  for (const [pid, info] of online) {
    if (pid === playerId || info.townHall === null) continue;
    if (attacking.has(pid)) continue; // greift selbst gerade an
    const levels = Math.abs(info.townHall - own.townHall);
    const trophies = Math.abs(info.trophies - own.trophies);
    if (levels > tolerance.townHall || trophies > tolerance.trophies) continue;
    if (levels < bestLevels || (levels === bestLevels && trophies < bestTrophies)) {
      bestLevels = levels;
      bestTrophies = trophies;
      best = pid;
    }
  }
  return best;
}

function tick(config: GameConfig): void {
  const now = Date.now();
  const botAfterMs = config.pvp.matchmaking.bot_after_seconds * 1000;

  for (const entry of [...queue.values()]) {
    const waitedSeconds = (now - entry.joinedAt) / 1000;
    const tol = currentTolerance(config, waitedSeconds);
    const opponent = findOpponent(entry.playerId, tol);

    if (opponent) {
      queue.delete(entry.playerId);
      entry.onMatched({ defenderId: opponent, isBot: false });
      continue;
    }
    if (now - entry.joinedAt >= botAfterMs) {
      queue.delete(entry.playerId);
      entry.onMatched({ defenderId: null, isBot: true });
    }
  }
}

export function startMatchmaking(config: GameConfig): void {
  if (loopHandle) return;
  const intervalMs = Math.max(250, config.pvp.matchmaking.tick_seconds * 1000);
  loopHandle = setInterval(() => {
    try {
      tick(config);
    } catch (err) {
      logger.error('Matchmaking-Tick fehlgeschlagen', {
        error: err instanceof Error ? err.message : String(err),
      });
    }
  }, intervalMs);
  logger.info('Matchmaking-Loop gestartet', { tick_ms: intervalMs });
}

export function stopMatchmaking(): void {
  if (loopHandle) {
    clearInterval(loopHandle);
    loopHandle = null;
  }
}
