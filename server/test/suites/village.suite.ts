import { test } from 'node:test';
import assert from 'node:assert/strict';
import { api, registerPlayer, grant, setTownHallLevel, sql } from '../harness';

async function townHallId(playerId: string): Promise<string> {
  const v = await api('GET', `/api/village/${playerId}`);
  const th = v.body.buildings.find((b: any) => b.building_type === 'town_hall');
  assert.ok(th, 'Rathaus sollte existieren');
  return th.id;
}

test('GET /village/:playerId ist öffentlich + liefert Dorf + Rathaus', async () => {
  const p = await registerPlayer();
  const res = await api('GET', `/api/village/${p.id}`); // ohne Token
  assert.equal(res.status, 200);
  assert.ok(res.body.village);
  assert.equal(res.body.buildings.length, 1);
  assert.equal(res.body.buildings[0].building_type, 'town_hall');
  assert.equal(res.body.buildings[0].level, 1);
});

test('Gebäude platzieren: Holzfäller ist gratis → 201', async () => {
  const p = await registerPlayer();
  const res = await api('POST', '/api/village/buildings', {
    token: p.token,
    body: { building_type: 'lumber_camp', grid_x: 10, grid_y: 10 },
  });
  assert.equal(res.status, 201);
  assert.equal(res.body.building.building_type, 'lumber_camp');
});

test('Gebäude platzieren auf belegtem Feld → Fehler (4xx)', async () => {
  const p = await registerPlayer();
  // Auf die TATSÄCHLICHE Rathaus-Kachel platzieren (Grid-Mitte) — robust gegen
  // Grid-Größen-Änderungen (Migration 021: 44×44 → Rathaus bei 22,22, nicht 15,15).
  const v = await api('GET', `/api/village/${p.id}`);
  const th = v.body.buildings.find((b: any) => b.building_type === 'town_hall');
  assert.ok(th, 'Rathaus sollte existieren');
  const res = await api('POST', '/api/village/buildings', {
    token: p.token,
    body: { building_type: 'lumber_camp', grid_x: th.grid_x, grid_y: th.grid_y },
  });
  assert.ok(res.status >= 400 && res.status < 500, `erwartet 4xx, war ${res.status}`);
});

test('Rathaus-Upgrade starten: Startressourcen reichen exakt → Abzug + is_upgrading', async () => {
  const p = await registerPlayer();
  const thId = await townHallId(p.id);
  const res = await api('POST', `/api/village/buildings/${thId}/upgrade/start`, { token: p.token });
  assert.equal(res.status, 200);
  assert.equal(res.body.building.is_upgrading, true);
  // Stufe-2-Kosten = 500 Holz / 300 Stein → Bestand 500/300 → 0/0.
  assert.equal(res.body.player.wood, 0);
  assert.equal(res.body.player.stone, 0);
});

test('Upgrade erneut starten, während es läuft → 409', async () => {
  const p = await registerPlayer();
  const thId = await townHallId(p.id);
  await api('POST', `/api/village/buildings/${thId}/upgrade/start`, { token: p.token });
  const again = await api('POST', `/api/village/buildings/${thId}/upgrade/start`, { token: p.token });
  assert.equal(again.status, 409);
});

test('Fälliges Upgrade ist beim nächsten Abruf fertig, ohne auf den Minuten-Cron zu warten', async () => {
  const p = await registerPlayer();
  const thId = await townHallId(p.id);
  await api('POST', `/api/village/buildings/${thId}/upgrade/start`, { token: p.token });
  // Noch nicht fällig → Abruf ändert nichts.
  const early = await api('GET', `/api/village/${p.id}`);
  assert.equal(early.body.buildings[0].level, 1);
  assert.equal(early.body.buildings[0].is_upgrading, true);

  await sql(`UPDATE buildings SET upgrade_finish_at = NOW() - INTERVAL '1 second' WHERE id = $1`, [thId]);
  // Die App ruft beides gleichzeitig ab: Gebäudestufe und village_level müssen zusammenpassen.
  const [me, village] = await Promise.all([
    api('GET', '/api/player/me', { token: p.token }),
    api('GET', `/api/village/${p.id}`),
  ]);
  assert.equal(village.body.buildings[0].level, 2);
  assert.equal(village.body.buildings[0].is_upgrading, false);
  assert.equal(me.body.player.village_level, 2);
});

test('Abruf schließt nur Upgrades des abgerufenen Spielers ab', async () => {
  const a = await registerPlayer();
  const b = await registerPlayer();
  for (const p of [a, b]) {
    const id = await townHallId(p.id);
    await api('POST', `/api/village/buildings/${id}/upgrade/start`, { token: p.token });
    await sql(`UPDATE buildings SET upgrade_finish_at = NOW() - INTERVAL '1 second' WHERE id = $1`, [id]);
  }
  await api('GET', `/api/village/${a.id}`);
  const rows = await sql('SELECT player_id, level FROM buildings WHERE player_id = ANY($1::uuid[])', [[a.id, b.id]]);
  const level = (id: string) => Number((rows as any[]).find((r) => r.player_id === id).level);
  assert.equal(level(a.id), 2);
  assert.equal(level(b.id), 1);
});

test('Upgrade-Skip gegen Goldbarren → Stufe steigt + village_level synct', async () => {
  const p = await registerPlayer();
  const thId = await townHallId(p.id);
  await api('POST', `/api/village/buildings/${thId}/upgrade/start`, { token: p.token });
  await grant(p.id, { gold_bars: 1000 });
  const skip = await api('POST', `/api/village/buildings/${thId}/upgrade/skip`, { token: p.token });
  assert.equal(skip.status, 200);
  assert.equal(skip.body.building.level, 2);
  assert.equal(skip.body.building.is_upgrading, false);
  // Rathaus → village_level wird mitgezogen.
  const me = await api('GET', '/api/player/me', { token: p.token });
  assert.equal(me.body.player.village_level, 2);
});

test('Upgrade ohne Ressourcen → 400', async () => {
  const p = await registerPlayer();
  const thId = await townHallId(p.id);
  await grant(p.id, { wood: 0, stone: 0, gold: 0 });
  const res = await api('POST', `/api/village/buildings/${thId}/upgrade/start`, { token: p.token });
  assert.equal(res.status, 400);
});

test('Ausbau über die Rathausstufe → 400, nach dem Rathaus-Ausbau erlaubt', async () => {
  const p = await registerPlayer();
  const place = await api('POST', '/api/village/buildings', {
    token: p.token,
    body: { building_type: 'lumber_camp', grid_x: 10, grid_y: 10 },
  });
  const id = place.body.building.id;
  await sql('UPDATE buildings SET level = 1, is_upgrading = FALSE, upgrade_finish_at = NULL WHERE id = $1', [id]);
  await grant(p.id, { wood: 5000, stone: 5000 });

  const blocked = await api('POST', `/api/village/buildings/${id}/upgrade/start`, { token: p.token });
  assert.equal(blocked.status, 400);
  assert.match(JSON.stringify(blocked.body), /Rathaus-Level 2/);

  await setTownHallLevel(p.id, 2);
  await grant(p.id, { wood: 5000, stone: 5000 });
  const allowed = await api('POST', `/api/village/buildings/${id}/upgrade/start`, { token: p.token });
  assert.equal(allowed.status, 200);
  assert.equal(allowed.body.building.is_upgrading, true);
});

test('Gebäude einlagern → Inventar → aus Inventar platzieren', async () => {
  const p = await registerPlayer();
  const place = await api('POST', '/api/village/buildings', {
    token: p.token,
    body: { building_type: 'lumber_camp', grid_x: 12, grid_y: 8 },
  });
  const buildingId = place.body.building.id;

  const store = await api('POST', `/api/village/buildings/${buildingId}/store`, { token: p.token });
  assert.equal(store.status, 200);
  assert.ok(store.body.inventory.length >= 1);

  const list = await api('GET', '/api/village/inventory/list', { token: p.token });
  const invItem = list.body.inventory.find((i: any) => i.building_type === 'lumber_camp');
  assert.ok(invItem, 'eingelagertes Lager sollte im Inventar sein');

  const replace = await api('POST', `/api/village/inventory/${invItem.id}/place`, {
    token: p.token,
    body: { grid_x: 9, grid_y: 9 },
  });
  assert.equal(replace.status, 201);
  assert.equal(replace.body.building.building_type, 'lumber_camp');
});

test('Nicht-UUID-Gebäude-ID → 400 (zentrale 22P02-Abbildung), nicht 500', async () => {
  const p = await registerPlayer();
  const res = await api('POST', `/api/village/buildings/kein-uuid/upgrade/start`, { token: p.token });
  assert.equal(res.status, 400);
});

/** Legt ein Gebäude direkt in der DB an (Testhelfer). */
async function give(playerId: string, type: string, level: number, x: number, y = 3): Promise<void> {
  await sql(
    `INSERT INTO buildings (player_id, building_type, level, grid_x, grid_y) VALUES ($1, $2, $3, $4, $5)`,
    [playerId, type, level, x, y],
  );
}

test('Mauer-Ausbau ist sofort fertig; „alle Mauern" baut so viele aus, wie der Stein reicht', async () => {
  const p = await registerPlayer();
  await setTownHallLevel(p.id, 2);
  for (let i = 0; i < 6; i += 1) await give(p.id, 'wall', 1, i);
  const levels = async (): Promise<number[]> =>
    (await sql<{ level: number }>(`SELECT level FROM buildings WHERE player_id = $1 AND building_type = 'wall' ORDER BY level`, [p.id])).map((r) => Number(r.level));

  const [one] = await sql<{ id: string }>(`SELECT id FROM buildings WHERE player_id = $1 AND building_type = 'wall' LIMIT 1`, [p.id]);
  await grant(p.id, { stone: 100 });
  const single = await api('POST', `/api/village/buildings/${one!.id}/upgrade/start`, { token: p.token });
  assert.equal(single.status, 200);
  assert.equal(single.body.building.level, 2);
  assert.equal(single.body.building.is_upgrading, false);
  assert.equal(single.body.player.stone, 0);

  await grant(p.id, { stone: 350 }); // reicht für 3 der restlichen 5 (je 100)
  const some = await api('POST', '/api/village/walls/upgrade', { token: p.token, body: { level: 1 } });
  assert.equal(some.status, 200, JSON.stringify(some.body));
  assert.equal(some.body.upgraded, 3);
  assert.equal(some.body.player.stone, 50);
  assert.deepEqual(await levels(), [1, 1, 2, 2, 2, 2]);

  // zu wenig Stein, über der Rathausstufe, keine Mauer auf der Stufe → nichts ändert sich
  for (const [level, stone] of [[1, 50], [2, 5000], [5, 5000]] as const) {
    await grant(p.id, { stone });
    const res = await api('POST', '/api/village/walls/upgrade', { token: p.token, body: { level } });
    assert.equal(res.status, 400);
  }
  assert.deepEqual(await levels(), [1, 1, 2, 2, 2, 2]);
  assert.equal((await api('POST', '/api/village/walls/upgrade', { body: { level: 1 } })).status, 401);
});

test('Handelsposten: Tausch zum Kurs der Stufe, abgelehnt ohne Posten, ohne Vorrat und bei vollem Lager', async () => {
  const p = await registerPlayer();
  const trade = (from: string, amount: number) => api('POST', '/api/village/trade', { token: p.token, body: { from, amount } });
  await grant(p.id, { wood: 2000, stone: 0 });
  assert.equal((await trade('wood', 1000)).status, 400); // noch kein Handelsposten

  await give(p.id, 'trade_post', 1, 8);
  const ok = await trade('wood', 1000);
  assert.equal(ok.status, 200, JSON.stringify(ok.body));
  assert.equal(ok.body.received, 500);
  assert.equal(ok.body.player.wood, 1000);
  assert.equal(ok.body.player.stone, 500);

  assert.equal((await trade('wood', 1001)).status, 400); // mehr als vorhanden
  assert.equal((await trade('gold', 10)).status, 400); // Gold ist nicht handelbar
  assert.equal((await trade('wood', -5)).status, 400);
  await grant(p.id, { wood: 6000, stone: 4400 }); // Grundlager Stein fasst 4500
  assert.equal((await trade('wood', 1000)).status, 400);
  const [row] = await sql<{ wood: string; stone: string }>(`SELECT wood, stone FROM players WHERE id = $1`, [p.id]);
  assert.deepEqual([Number(row!.wood), Number(row!.stone)], [6000, 4400]);
});

test('Handelsposten wirkt nur bei Menschen', async () => {
  const p = await registerPlayer('orcs');
  await give(p.id, 'trade_post', 5, 8);
  await grant(p.id, { wood: 2000, stone: 0 });
  const res = await api('POST', '/api/village/trade', { token: p.token, body: { from: 'wood', amount: 1000 } });
  assert.equal(res.status, 400);
});
