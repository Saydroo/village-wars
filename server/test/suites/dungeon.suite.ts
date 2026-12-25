import { test } from 'node:test';
import assert from 'node:assert/strict';
import { api, registerPlayer, sql, getGameConfig } from '../harness';
import { generateDungeonWave, resolveDifficulty, simulateDungeonWave } from '@village-wars/shared';
import { isDungeonOpen } from '../../src/services/dungeonService';

/** Schaltet das Dev-Zeitfenster (dev_always_open) im laufenden Config-Objekt um. */
function setDungeonOpen(open: boolean): void {
  getGameConfig().dungeon.dev_always_open = open;
}

async function giveArmy(playerId: string, unitType: string, qty: number): Promise<void> {
  await sql(
    `INSERT INTO units (player_id, unit_type, level, quantity) VALUES ($1, $2, 1, $3)
     ON CONFLICT (player_id, unit_type) DO UPDATE SET quantity = units.quantity + EXCLUDED.quantity`,
    [playerId, unitType, qty],
  );
}

test('Status spiegelt den echten Zeitplan (dev_always_open=false); Start bei geschlossen → 400', async () => {
  // Datum-unabhängig: ohne dev_always_open MUSS der Endpunkt exakt isDungeonOpen()
  // entsprechen (am Wochenende ist der Dungeon laut Zeitplan geöffnet — das ist korrekt).
  setDungeonOpen(false);
  const expectedOpen = isDungeonOpen(getGameConfig());
  const p = await registerPlayer();
  const status = await api('GET', '/api/dungeon/status', { token: p.token });
  assert.equal(status.status, 200);
  assert.equal(status.body.open, expectedOpen);

  // Den 400-Pfad nur prüfen, wenn aktuell tatsächlich geschlossen.
  if (!expectedOpen) {
    const start = await api('POST', '/api/dungeon/start', { token: p.token, body: {} });
    assert.equal(start.status, 400);
  }
});

test('Status bei offenem Dungeon → open=true', async () => {
  setDungeonOpen(true);
  const p = await registerPlayer();
  const status = await api('GET', '/api/dungeon/status', { token: p.token });
  assert.equal(status.body.open, true);
  assert.equal(status.body.total_waves, getGameConfig().dungeon.structure.waves);
});

test('Start ohne Armee → 400', async () => {
  setDungeonOpen(true);
  const p = await registerPlayer();
  const res = await api('POST', '/api/dungeon/start', { token: p.token, body: {} });
  assert.equal(res.status, 400);
});

test('Start: Wellen sind vor dem Kampf VERBORGEN (kein enemies-Feld)', async () => {
  setDungeonOpen(true);
  const p = await registerPlayer();
  await giveArmy(p.id, 'knight', 300);
  const res = await api('POST', '/api/dungeon/start', { token: p.token, body: { difficulty: 'easy' } });
  assert.equal(res.status, 201);
  assert.equal(res.body.run.status, 'in_progress');
  assert.ok(Array.isArray(res.body.waves) && res.body.waves.length > 0);
  for (const w of res.body.waves) {
    assert.equal('enemies' in w, false, 'Wellen-Vorschau darf keine Gegner verraten');
    assert.equal(typeof w.wave, 'number');
  }
});

test('Trupp: höchstens so groß wie erlaubt, nur eigene Einheiten; der Rest der Armee bleibt zu Hause', async () => {
  setDungeonOpen(true);
  const normal = resolveDifficulty(getGameConfig(), 'normal');
  const vorher = normal.army_housing;
  normal.army_housing = 12;
  try {
    const p = await registerPlayer();
    await giveArmy(p.id, 'archer', 14);
    await giveArmy(p.id, 'knight', 2);
    const start = (army?: Record<string, number>) => api('POST', '/api/dungeon/start', { token: p.token, body: { difficulty: 'normal', army } });
    assert.equal((await start({ archer: 13 })).status, 400, 'zu viele Plätze');
    assert.equal((await start({ knight: 3 })).status, 400, 'mehr als vorhanden');
    assert.equal((await start({ militia: 1 })).status, 400, 'nicht vorhanden');
    assert.equal((await start({ archer: 0 })).status, 400, 'leer');
    const ok = await start({ archer: 5, knight: 1 });
    assert.equal(ok.status, 201);
    assert.deepEqual(ok.body.army, { archer: 5, knight: 1 });
    assert.deepEqual((await api('GET', '/api/dungeon/status', { token: p.token })).body.army, { archer: 5, knight: 1 });
    let fertig = false;
    for (let i = 0; i < 10 && !fertig; i++) fertig = (await api('POST', '/api/dungeon/wave/complete', { token: p.token })).body.finished;
    const rest = await sql(`SELECT quantity FROM units WHERE player_id = $1 AND unit_type = 'archer'`, [p.id]);
    assert.ok(Number(rest[0]!.quantity) >= 9, 'wer nicht dabei war, kann nicht fallen');

    // Ohne Auswahl füllt der Server passend auf.
    const q = await registerPlayer();
    await giveArmy(q.id, 'archer', 14);
    assert.deepEqual((await api('POST', '/api/dungeon/start', { token: q.token, body: {} })).body.army, { archer: 12 });
  } finally {
    normal.army_housing = vorher;
  }
});

test('Voller Durchlauf: starke Armee räumt alle Wellen + Boss → Belohnung + Gold gutgeschrieben', async () => {
  setDungeonOpen(true);
  const p = await registerPlayer();
  await giveArmy(p.id, 'knight', 400);
  const goldBefore = (await api('GET', '/api/player/me', { token: p.token })).body.player.gold;

  const start = await api('POST', '/api/dungeon/start', { token: p.token, body: { difficulty: 'easy' } });
  assert.equal(start.status, 201);

  let finished = false;
  let lastRewards: any = null;
  for (let i = 0; i < 10 && !finished; i++) {
    const wave = await api('POST', '/api/dungeon/wave/complete', { token: p.token });
    assert.equal(wave.status, 200);
    // Gegner werden ERST nach dem Kampf enthüllt (als Map unit_type -> Anzahl).
    assert.equal(typeof wave.body.enemies_faced, 'object');
    assert.notEqual(wave.body.enemies_faced, null);
    finished = wave.body.finished;
    if (wave.body.rewards) lastRewards = wave.body.rewards;
  }
  assert.equal(finished, true);
  assert.ok(lastRewards, 'am Ende sollte es eine Belohnung geben');
  assert.ok(lastRewards.gold > 0);

  const goldAfter = (await api('GET', '/api/player/me', { token: p.token })).body.player.gold;
  assert.ok(goldAfter >= goldBefore, 'Gold sollte gutgeschrieben sein (auf Cap geklemmt)');
});

test('Erforschte Truppen kämpfen auch im Dungeon mit ihrem Level', async () => {
  setDungeonOpen(true);
  const cfg = getGameConfig();
  const seed = 7919;
  const army = { militia: 12 };
  const welle = (level: number) =>
    simulateDungeonWave(cfg, {
      playerArmy: army, playerFaction: 'humans', playerUnitLevels: { militia: level },
      enemyGroups: generateDungeonWave(cfg, seed, 1, resolveDifficulty(cfg, 'hard')), enemyFaction: 'humans',
    });
  assert.notDeepEqual(welle(1).survivors, welle(10).survivors, 'der Seed muss einen Unterschied zeigen');

  for (const level of [1, 10]) {
    const p = await registerPlayer();
    await giveArmy(p.id, 'militia', army.militia);
    if (level > 1) await sql(`INSERT INTO unit_research (player_id, unit_type, level) VALUES ($1, 'militia', $2)`, [p.id, level]);
    assert.equal((await api('POST', '/api/dungeon/start', { token: p.token, body: { difficulty: 'hard' } })).status, 201);
    await sql(`UPDATE dungeon_runs SET seed = $2 WHERE player_id = $1`, [p.id, seed]);
    const res = await api('POST', '/api/dungeon/wave/complete', { token: p.token });
    assert.equal(res.status, 200);
    const erwartet = welle(level);
    assert.equal(res.body.cleared, erwartet.cleared);
    assert.deepEqual(res.body.enemies_remaining, erwartet.enemiesRemaining);
    if (erwartet.cleared) assert.deepEqual(res.body.army_remaining, erwartet.survivors);
  }
});

test('one_run_per_week: erneuter Start nach Abschluss → 409', async () => {
  setDungeonOpen(true);
  const p = await registerPlayer();
  await giveArmy(p.id, 'knight', 400);
  await api('POST', '/api/dungeon/start', { token: p.token, body: { difficulty: 'easy' } });
  let finished = false;
  for (let i = 0; i < 10 && !finished; i++) {
    const wave = await api('POST', '/api/dungeon/wave/complete', { token: p.token });
    finished = wave.body.finished;
  }
  assert.equal(finished, true);
  const restart = await api('POST', '/api/dungeon/start', { token: p.token, body: {} });
  assert.equal(restart.status, 409);
});

test('Historie listet abgeschlossene Läufe', async () => {
  setDungeonOpen(true);
  const p = await registerPlayer();
  await giveArmy(p.id, 'knight', 400);
  await api('POST', '/api/dungeon/start', { token: p.token, body: {} });
  let finished = false;
  for (let i = 0; i < 10 && !finished; i++) {
    const wave = await api('POST', '/api/dungeon/wave/complete', { token: p.token });
    finished = wave.body.finished;
  }
  const hist = await api('GET', '/api/dungeon/history', { token: p.token });
  assert.equal(hist.status, 200);
  assert.ok(Array.isArray(hist.body.runs) && hist.body.runs.length >= 1);
  setDungeonOpen(false); // Dev-Flag wieder zurücksetzen
});
