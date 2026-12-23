import type { Building, Player, UpgradeWallsResponse } from '@village-wars/shared';
import { getUpgradeCost, getBuildingMaxLevel, needsHigherTownHall, skipCostBars } from '@village-wars/shared';
import { query, withTransaction } from '../db/pool';
import { getGameConfig } from '../gameConfig';
import { badRequest, conflict, notFound } from '../utils/httpError';
import { mapBuilding, mapPlayer, BUILDING_COLUMNS, PLAYER_COLUMNS } from './mappers';
import { loadOwnedBuildings, settleResourcesTx } from './resourceService';
import { setOnlineRating } from './matchmakingService';
import { incrementQuestProgress } from './questService';

export interface UpgradeResult {
  building: Building;
  player: Player;
}

/**
 * Startet ein Gebäude-Upgrade: validiert Stufe, zieht Ressourcen ab (inkl.
 * Fraktions-Modifikatoren und Schmiede-Rabatt) und setzt den Bauzeit-Timer. Ohne
 * Bauzeit (Mauern) ist die neue Stufe sofort fertig.
 */
export async function startUpgrade(playerId: string, buildingId: string): Promise<UpgradeResult> {
  const config = getGameConfig();

  const result = await withTransaction(async (client) => {
    // Erst Produktion settlen, damit mit aktuellem Ressourcenstand bezahlt wird.
    await settleResourcesTx(client, playerId);

    const br = await client.query(
      `SELECT ${BUILDING_COLUMNS} FROM buildings WHERE id = $1 AND player_id = $2 FOR UPDATE`,
      [buildingId, playerId],
    );
    const brow = br.rows[0];
    if (!brow) throw notFound('Gebäude nicht gefunden');
    if (brow.is_upgrading) throw conflict('Gebäude wird bereits aufgewertet');

    const pr = await client.query(
      `SELECT faction, village_level, wood, stone, gold FROM players WHERE id = $1 FOR UPDATE`,
      [playerId],
    );
    const p = pr.rows[0] as {
      faction: Player['faction'];
      village_level: number;
      wood: string;
      stone: string;
      gold: string;
    };

    const type = brow.building_type as string;
    const targetLevel = Number(brow.level) + 1;

    const maxLevel = getBuildingMaxLevel(config, type);
    if (maxLevel === null) {
      throw badRequest('Für diesen Gebäudetyp sind (noch) keine Upgrade-Kosten konfiguriert');
    }
    if (targetLevel > maxLevel) {
      throw badRequest(`Maximalstufe (${maxLevel}) bereits erreicht`);
    }

    const owned = await loadOwnedBuildings(client, playerId);
    const cost = getUpgradeCost(config, type, targetLevel, p.faction, owned);
    if (!cost) throw badRequest('Keine Upgrade-Kostentabelle für diesen Gebäudetyp');

    if (needsHigherTownHall(type, targetLevel, Number(p.village_level))) {
      throw badRequest(`Stufe ${targetLevel} erst ab Rathaus-Level ${targetLevel} (aktuell ${p.village_level})`);
    }

    const wood = Number(p.wood);
    const stone = Number(p.stone);
    const gold = Number(p.gold);
    if (wood < cost.wood || stone < cost.stone || gold < cost.gold) {
      throw badRequest(
        `Nicht genug Ressourcen (benötigt: ${cost.wood} Holz, ${cost.stone} Stein, ${cost.gold} Gold)`,
      );
    }

    const upd =
      cost.build_time_minutes > 0
        ? await client.query(
            `UPDATE buildings
                SET is_upgrading = TRUE,
                    upgrade_started_at = NOW(),
                    upgrade_finish_at = NOW() + ($1 * INTERVAL '1 minute')
              WHERE id = $2
            RETURNING ${BUILDING_COLUMNS}`,
            [cost.build_time_minutes, buildingId],
          )
        : await client.query(
            `UPDATE buildings SET level = level + 1 WHERE id = $1 RETURNING ${BUILDING_COLUMNS}`,
            [buildingId],
          );
    const pupd = await client.query(
      `UPDATE players SET wood = wood - $1, stone = stone - $2, gold = gold - $3
        WHERE id = $4
      RETURNING ${PLAYER_COLUMNS}`,
      [cost.wood, cost.stone, cost.gold, playerId],
    );

    return {
      building: mapBuilding(upd.rows[0] as Record<string, unknown>),
      player: mapPlayer(pupd.rows[0] as Record<string, unknown>),
    };
  });
  // Quest-Fortschritt: 1 Upgrade gestartet.
  incrementQuestProgress(playerId, 'upgrades').catch(() => {});
  return result;
}

/**
 * Baut alle Mauersegmente der Stufe `level` um eine Stufe aus. Reicht der Stein nicht für
 * alle, werden so viele ausgebaut, wie bezahlbar sind.
 */
export async function upgradeWalls(playerId: string, level: number): Promise<UpgradeWallsResponse> {
  const config = getGameConfig();
  const targetLevel = level + 1;

  const result = await withTransaction(async (client) => {
    await settleResourcesTx(client, playerId);
    const pr = await client.query(
      `SELECT faction, village_level, wood, stone, gold FROM players WHERE id = $1 FOR UPDATE`,
      [playerId],
    );
    const p = pr.rows[0] as
      | { faction: Player['faction']; village_level: number; wood: string; stone: string; gold: string }
      | undefined;
    if (!p) throw notFound('Spieler nicht gefunden');

    const cost = getUpgradeCost(config, 'wall', targetLevel, p.faction, await loadOwnedBuildings(client, playerId));
    if (!cost) throw badRequest('Maximalstufe bereits erreicht');
    if (needsHigherTownHall('wall', targetLevel, Number(p.village_level))) {
      throw badRequest(`Stufe ${targetLevel} erst ab Rathaus-Level ${targetLevel} (aktuell ${p.village_level})`);
    }

    const walls = await client.query(
      `SELECT id FROM buildings
        WHERE player_id = $1 AND building_type = 'wall' AND level = $2 AND is_upgrading = FALSE
        ORDER BY grid_x + grid_y, id FOR UPDATE`,
      [playerId, level],
    );
    if (walls.rows.length === 0) throw badRequest(`Keine Mauern auf Stufe ${level}`);

    const affordable = Math.min(
      walls.rows.length,
      ...(['wood', 'stone', 'gold'] as const)
        .filter((k) => cost[k] > 0)
        .map((k) => Math.floor(Number(p[k]) / cost[k])),
    );
    if (affordable < 1) {
      throw badRequest(`Nicht genug Ressourcen (benötigt: ${cost.stone} Stein je Mauer)`);
    }

    await client.query(`UPDATE buildings SET level = level + 1 WHERE id = ANY($1::uuid[])`, [
      walls.rows.slice(0, affordable).map((r) => r.id as string),
    ]);
    const pupd = await client.query(
      `UPDATE players SET wood = wood - $1, stone = stone - $2, gold = gold - $3
        WHERE id = $4
      RETURNING ${PLAYER_COLUMNS}`,
      [cost.wood * affordable, cost.stone * affordable, cost.gold * affordable, playerId],
    );
    return { upgraded: affordable, player: mapPlayer(pupd.rows[0] as Record<string, unknown>) };
  });
  incrementQuestProgress(playerId, 'upgrades', result.upgraded).catch(() => {});
  return result;
}

/**
 * Schließt ein laufendes Upgrade sofort gegen Goldbarren ab. Kosten aus der
 * degressiven build_time_skip-Staffelung (Mindestkosten gelten).
 */
export async function skipUpgrade(playerId: string, buildingId: string): Promise<UpgradeResult> {
  const config = getGameConfig();

  const result = await withTransaction(async (client) => {
    const br = await client.query(
      `SELECT ${BUILDING_COLUMNS} FROM buildings WHERE id = $1 AND player_id = $2 FOR UPDATE`,
      [buildingId, playerId],
    );
    const brow = br.rows[0];
    if (!brow) throw notFound('Gebäude nicht gefunden');
    if (!brow.is_upgrading || !brow.upgrade_finish_at) {
      throw badRequest('Gebäude wird nicht aufgewertet');
    }

    const remainingMinutes = Math.max(
      0,
      (new Date(brow.upgrade_finish_at as string).getTime() - Date.now()) / 60000,
    );
    const cost = skipCostBars(config, remainingMinutes);

    const pr = await client.query('SELECT gold_bars FROM players WHERE id = $1 FOR UPDATE', [
      playerId,
    ]);
    const bars = Number((pr.rows[0] as { gold_bars: string }).gold_bars);
    if (bars < cost) throw badRequest(`Nicht genug Goldbarren (benötigt: ${cost})`);

    const upd = await client.query(
      `UPDATE buildings
          SET level = level + 1, is_upgrading = FALSE,
              upgrade_started_at = NULL, upgrade_finish_at = NULL
        WHERE id = $1
      RETURNING ${BUILDING_COLUMNS}`,
      [buildingId],
    );
    const newLevel = Number((upd.rows[0] as { level: number }).level);

    if (brow.building_type === 'town_hall') {
      await client.query('UPDATE players SET village_level = $1 WHERE id = $2', [newLevel, playerId]);
    }

    const pupd = await client.query(
      `UPDATE players SET gold_bars = gold_bars - $1 WHERE id = $2 RETURNING ${PLAYER_COLUMNS}`,
      [cost, playerId],
    );

    return {
      building: mapBuilding(upd.rows[0] as Record<string, unknown>),
      player: mapPlayer(pupd.rows[0] as Record<string, unknown>),
    };
  });
  if (result.building.building_type === 'town_hall') setOnlineRating(playerId, { townHall: result.building.level });
  return result;
}

/**
 * Schließt fällige Upgrades ab: beim Abruf eines Spielers sofort für diesen (`playerId`), sonst
 * per Cron jede Minute für alle. Gebäudestufe und village_level (Rathaus) wechseln in einer
 * Anweisung, damit parallele Abrufe nie das eine ohne das andere sehen.
 */
export async function finishDueUpgrades(playerId?: string): Promise<number> {
  const res = await query(
    `WITH fertig AS (
       UPDATE buildings
          SET level = level + 1, is_upgrading = FALSE,
              upgrade_started_at = NULL, upgrade_finish_at = NULL
        WHERE is_upgrading = TRUE AND upgrade_finish_at <= NOW()
          AND ($1::uuid IS NULL OR player_id = $1::uuid)
      RETURNING player_id, building_type, level
     ), rathaus AS (
       UPDATE players p SET village_level = f.level
         FROM fertig f
        WHERE f.building_type = 'town_hall' AND p.id = f.player_id
     )
     SELECT player_id, building_type, level FROM fertig`,
    [playerId ?? null],
  );
  for (const r of res.rows as Array<{ player_id: string; building_type: string; level: number }>) {
    if (r.building_type === 'town_hall') setOnlineRating(r.player_id, { townHall: Number(r.level) });
  }
  return res.rows.length;
}
