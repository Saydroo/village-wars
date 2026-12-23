import { test } from 'node:test';
import assert from 'node:assert/strict';
import { armyCapacity } from '@village-wars/shared';
import { api, registerPlayer, giveUnits, grant, sql, getGameConfig } from '../harness';

/** Macht alle laufenden Trainings eines Spielers sofort fällig (statt echtem Warten). */
async function finishTraining(playerId: string): Promise<void> {
  await sql(`UPDATE unit_training_queue SET finish_at = NOW() - INTERVAL '1 second' WHERE player_id = $1`, [
    playerId,
  ]);
}

test('Training einreihen: zieht Ressourcen ab + erscheint als laufendes Training', async () => {
  const p = await registerPlayer();
  const before = await api('GET', '/api/player/me', { token: p.token });
  const woodBefore = before.body.player.wood;

  const res = await api('POST', '/api/units/train', {
    token: p.token,
    body: { unit_type: 'militia', quantity: 5 },
  });
  assert.equal(res.status, 201);
  assert.equal(res.body.training.length, 5, 'je Einheit ein Platz in der Reihe');

  const cfg = getGameConfig();
  const militiaWood = (cfg.units_common.militia as { cost: { wood: number } }).cost.wood;
  assert.equal(res.body.player.wood, woodBefore - militiaWood * 5);
});

test('Fertiges Training landet in der Armee (getArmy settelt)', async () => {
  const p = await registerPlayer();
  await api('POST', '/api/units/train', { token: p.token, body: { unit_type: 'militia', quantity: 5 } });
  await finishTraining(p.id);
  const army = await api('GET', '/api/units/me', { token: p.token });
  assert.equal(army.status, 200);
  const militia = army.body.units.find((u: any) => u.unit_type === 'militia');
  assert.ok(militia, 'Milizionäre sollten in der Armee sein');
  assert.equal(militia.quantity, 5);
  assert.equal(army.body.training.length, 0);
});

test('Einheiten entlassen reduziert die Menge', async () => {
  const p = await registerPlayer();
  await api('POST', '/api/units/train', { token: p.token, body: { unit_type: 'militia', quantity: 5 } });
  await finishTraining(p.id);
  const army = await api('GET', '/api/units/me', { token: p.token });
  const unitId = army.body.units.find((u: any) => u.unit_type === 'militia').id;

  const res = await api('DELETE', `/api/units/${unitId}`, { token: p.token, body: { quantity: 2 } });
  assert.equal(res.status, 200);
  const militia = res.body.units.find((u: any) => u.unit_type === 'militia');
  assert.equal(militia.quantity, 3);
});

test('Nicht freigeschaltete Einheit (zu niedriges Rathaus) → 400', async () => {
  const p = await registerPlayer(); // village_level 1
  const cfg = getGameConfig();
  // Eine gemeinsame Einheit mit unlock > 1 finden (z.B. Ritter/Katapult).
  const locked = Object.entries(cfg.units_common).find(
    ([k, v]) => k !== 'description' && typeof v === 'object' && (v as any).unlock_town_hall_level > 1,
  );
  assert.ok(locked, 'es sollte eine erst später freigeschaltete Einheit geben');
  const res = await api('POST', '/api/units/train', {
    token: p.token,
    body: { unit_type: locked![0], quantity: 1 },
  });
  assert.equal(res.status, 400);
});

test('Unbekannte Einheit → 400', async () => {
  const p = await registerPlayer();
  const res = await api('POST', '/api/units/train', {
    token: p.token,
    body: { unit_type: 'phantom_unit', quantity: 1 },
  });
  assert.equal(res.status, 400);
});

test('Zu wenig Ressourcen → 400', async () => {
  const p = await registerPlayer();
  await grant(p.id, { wood: 0, stone: 0, gold: 0 });
  const res = await api('POST', '/api/units/train', {
    token: p.token,
    body: { unit_type: 'militia', quantity: 10 },
  });
  assert.equal(res.status, 400);
});

test('Kaserne Stufe 5: Ausbildung dauert 20 % kürzer', async () => {
  const p = await registerPlayer();
  const seconds = async (): Promise<number> => {
    await sql(`DELETE FROM unit_training_queue WHERE player_id = $1`, [p.id]);
    await grant(p.id, { wood: 1000 });
    const res = await api('POST', '/api/units/train', { token: p.token, body: { unit_type: 'militia', quantity: 10 } });
    assert.equal(res.status, 201);
    const [q] = await sql<{ s: string }>(
      `SELECT EXTRACT(EPOCH FROM (MAX(finish_at) - MIN(started_at))) AS s FROM unit_training_queue WHERE player_id = $1`,
      [p.id],
    );
    return Math.round(Number(q!.s));
  };
  const normal = await seconds();
  await sql(
    `INSERT INTO buildings (player_id, building_type, level, grid_x, grid_y) VALUES ($1, 'barracks', 5, 5, 5)`,
    [p.id],
  );
  assert.equal(await seconds(), Math.ceil(normal * 0.8));
});

test('Armee-Limit: fertige und laufende Einheiten zählen, darüber → 400', async () => {
  const p = await registerPlayer();
  await grant(p.id, { wood: 1000 });
  await giveUnits(p.id, 'militia', armyCapacity(getGameConfig(), 1) - 2);
  const train = (quantity: number) =>
    api('POST', '/api/units/train', { token: p.token, body: { unit_type: 'militia', quantity } });
  const tooMany = await train(3);
  assert.equal(tooMany.status, 400);
  assert.match(JSON.stringify(tooMany.body), /Kein Platz in der Armee/);
  assert.equal((await train(2)).status, 201);
  assert.equal((await train(1)).status, 400);
});

test('Ausbildung läuft nacheinander: fünfmal eine Einheit dauert so lange wie fünf auf einmal', async () => {
  const train = async (counts: number[]): Promise<number[]> => {
    const p = await registerPlayer();
    await grant(p.id, { wood: 1000 });
    for (const quantity of counts) {
      const res = await api('POST', '/api/units/train', { token: p.token, body: { unit_type: 'militia', quantity } });
      assert.equal(res.status, 201);
    }
    const rows = await sql<{ s: string }>(
      `SELECT EXTRACT(EPOCH FROM finish_at - MIN(started_at) OVER ()) AS s
         FROM unit_training_queue WHERE player_id = $1 ORDER BY finish_at`,
      [p.id],
    );
    return rows.map((r) => Math.round(Number(r.s)));
  };
  const each = (getGameConfig().units_common.militia as { train_time_seconds: number }).train_time_seconds;
  const expected = [1, 2, 3, 4, 5].map((n) => n * each);
  assert.deepEqual(await train([5]), expected);
  assert.deepEqual(await train([1, 1, 1, 1, 1]), expected);
});

test('Ausbildung: fertige Einheiten kommen einzeln an, der Rest läuft weiter', async () => {
  const p = await registerPlayer();
  await api('POST', '/api/units/train', { token: p.token, body: { unit_type: 'militia', quantity: 5 } });
  const each = (getGameConfig().units_common.militia as { train_time_seconds: number }).train_time_seconds;
  await sql(
    `UPDATE unit_training_queue SET started_at = started_at - $2 * INTERVAL '1 second',
            finish_at = finish_at - $2 * INTERVAL '1 second' WHERE player_id = $1`,
    [p.id, each * 2.5],
  );
  const army = await api('GET', '/api/units/me', { token: p.token });
  assert.equal(army.body.units.find((u: any) => u.unit_type === 'militia').quantity, 2);
  assert.equal(army.body.training.length, 3);
});
