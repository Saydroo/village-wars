import type { FactionId, TradeResponse } from '@village-wars/shared';
import { tradeReturn, villageEffectPercent } from '@village-wars/shared';
import { withTransaction } from '../db/pool';
import { getGameConfig } from '../gameConfig';
import { badRequest, notFound } from '../utils/httpError';
import { mapPlayer, PLAYER_COLUMNS } from './mappers';
import { loadOwnedBuildings, settleResourcesTx } from './resourceService';

/**
 * Handelsposten der Menschen: tauscht Holz gegen Stein oder umgekehrt zum Kurs der
 * höchsten Handelsposten-Stufe. Abgelehnt, wenn der Ertrag nicht ins Lager passt.
 */
export async function trade(
  playerId: string,
  from: 'wood' | 'stone',
  amount: number,
): Promise<TradeResponse> {
  const config = getGameConfig();
  const to = from === 'wood' ? 'stone' : 'wood';
  const label = { wood: 'Holz', stone: 'Stein' } as const;

  return withTransaction(async (client) => {
    const settled = await settleResourcesTx(client, playerId);
    const pr = await client.query(`SELECT faction FROM players WHERE id = $1`, [playerId]);
    if (!settled || !pr.rows[0]) throw notFound('Spieler nicht gefunden');
    const faction = (pr.rows[0] as { faction: FactionId }).faction;

    const rate = villageEffectPercent(config, faction, await loadOwnedBuildings(client, playerId), 'trade');
    if (rate <= 0) throw badRequest('Handelsposten benötigt (erst bauen)');

    const received = tradeReturn(amount, rate);
    if (received < 1) throw badRequest('Menge zu klein zum Tauschen');
    if (settled[from] < amount) throw badRequest(`Nicht genug ${label[from]} (vorhanden: ${settled[from]})`);
    if (settled[to] + received > settled.capacities[to]) {
      throw badRequest(`Dein Lager für ${label[to]} ist dafür zu voll`);
    }

    // `from`/`to` sind feste Spaltennamen (zod-Enum), keine Nutzereingabe.
    const upd = await client.query(
      `UPDATE players SET ${from} = ${from} - $1, ${to} = ${to} + $2 WHERE id = $3 RETURNING ${PLAYER_COLUMNS}`,
      [amount, received, playerId],
    );
    return { received, player: mapPlayer(upd.rows[0] as Record<string, unknown>) };
  });
}
