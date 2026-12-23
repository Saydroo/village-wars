import { test } from 'node:test';
import assert from 'node:assert/strict';
import { DEPLOY_OUTSIDE_RADIUS, armyCapacity } from '@village-wars/shared';
import {
  registerPlayer,
  connectSocket,
  waitEvent,
  getGameConfig,
  giveUnits,
  setTownHallLevel,
  sql,
  type ClientSocket,
} from '../harness';
import { pool } from '../../src/db/pool';
import { prepareBattle, retreatBattle } from '../../src/services/battleService';

/**
 * Live-Kampf über Socket.io (Phase 3) — die einzige Schicht, die das REST-E2E nicht
 * abdeckt. Treibt den echten Socket-Server: Handshake-Auth, Matchmaking (Angreifer
 * gegen einen ONLINE-Verteidiger), server-autoritativer Tick-Loop, Deploy,
 * Zustands-Updates und Kampfende/Aufgabe. Es werden zwei echte Clients verbunden
 * (Angreifer + online Verteidiger), kein Bot-Warten (90 s).
 */

test('Socket-Handshake: ungültiges Token → Verbindung abgelehnt', async () => {
  await assert.rejects(connectSocket('kaputtes.token.hier'));
});

test('Matchmaking: join → searching → cancel → cancelled', async () => {
  const p = await registerPlayer();
  const s = await connectSocket(p.token);
  try {
    const searching = waitEvent(s, 'matchmaking:searching', 6000);
    s.emit('matchmaking:join');
    await searching; // Such-Bestätigung erhalten
    const cancelled = waitEvent(s, 'matchmaking:cancelled', 6000);
    s.emit('matchmaking:cancel');
    await cancelled;
  } finally {
    s.disconnect();
  }
});

test('Deploy ohne aktiven Kampf → battle:error', async () => {
  const p = await registerPlayer();
  const s = await connectSocket(p.token);
  try {
    const err = waitEvent(s, 'battle:error', 6000);
    s.emit('battle:deploy_unit', { unit_type: 'militia', x: 5, y: 5 });
    const payload = await err;
    assert.ok(payload.message);
    assert.equal(payload.code, 'no_active_battle', 'Code sagt dem Client: kein Kampf auf dem Server');
  } finally {
    s.disconnect();
  }
});

test('Aufgeben ohne eigenen Kampf → battle:error no_active_battle (statt stillem Nichtstun)', async () => {
  const p = await registerPlayer();
  const s = await connectSocket(p.token);
  try {
    const errP = waitEvent(s, 'battle:error', 6000);
    s.emit('battle:surrender');
    const err = await errP;
    assert.equal(err.code, 'no_active_battle');
    const startErrP = waitEvent(s, 'battle:error', 6000);
    s.emit('battle:start', { battle_id: '00000000-0000-0000-0000-000000000000' });
    assert.equal((await startErrP).code, 'no_active_battle');
  } finally {
    s.disconnect();
  }
});

test('Voller Live-Kampf: Match → Setup → Deploy → State-Updates → Sieg + Loot', async () => {
  const defender = await registerPlayer(); // frisch: nur ein Rathaus (Lvl 1)
  const attacker = await registerPlayer();
  await giveUnits(attacker.id, 'militia', 60);

  const sDef: ClientSocket = await connectSocket(defender.token); // online → matchbar
  const sAtk: ClientSocket = await connectSocket(attacker.token);
  try {
    let stateUpdates = 0;
    sAtk.on('battle:state_update', () => {
      stateUpdates += 1;
    });
    const matchedP = waitEvent(sAtk, 'matchmaking:matched', 15000);
    const setupP = waitEvent(sAtk, 'battle:setup', 15000);
    const endedP = waitEvent(sAtk, 'battle:ended', 25000);

    sAtk.emit('matchmaking:join');
    const matched = await matchedP;
    assert.ok(matched.battle_id);
    assert.equal(matched.is_bot, false); // echter Online-Verteidiger

    const setup = await setupP;
    const th = setup.buildings.find((b: any) => b.building_type === 'town_hall');
    assert.ok(th, 'Verteidiger hat ein Rathaus');

    sAtk.emit('battle:start', { battle_id: setup.battle_id });
    // Knapp AUSSERHALB der Deploy-Sperrzone deployen (die Zone reicht
    // DEPLOY_OUTSIDE_RADIUS Kacheln um den Rathaus-Footprint) — die Milizen laufen heran.
    for (let i = 0; i < 60; i++) {
      sAtk.emit('battle:deploy_unit', { unit_type: 'militia', x: th.gx - DEPLOY_OUTSIDE_RADIUS - 1, y: th.gy });
    }

    const ended = await endedP;
    assert.equal(ended.result, 'attacker_win');
    assert.ok(stateUpdates > 0, 'es sollten Zustands-Updates angekommen sein');
    assert.ok(ended.destruction_pct >= 50);
    assert.equal(ended.mode, 'solo');
    assert.ok(ended.loot.wood >= 0 && ended.loot.stone >= 0);
  } finally {
    sAtk.disconnect();
    sDef.disconnect();
  }
});

test('Deploy-Sperrzone: Deploy auf dem Rathaus → battle:error (Server lehnt ab)', async () => {
  const defender = await registerPlayer(); // frisch: nur ein Rathaus, mittig
  const attacker = await registerPlayer();
  await giveUnits(attacker.id, 'militia', 10);

  const sDef: ClientSocket = await connectSocket(defender.token); // online → matchbar
  const sAtk: ClientSocket = await connectSocket(attacker.token);
  try {
    const setupP = waitEvent(sAtk, 'battle:setup', 15000);
    sAtk.emit('matchmaking:join');
    const setup = await setupP;
    const th = setup.buildings.find((b: any) => b.building_type === 'town_hall');
    assert.ok(th, 'Verteidiger hat ein Rathaus');
    sAtk.emit('battle:start', { battle_id: setup.battle_id });

    // Direkt auf dem Rathaus liegt in der Sperrzone → der Server lehnt AUTORITATIV
    // ab (die Zone wird VOR dem Reserve-Verbrauch geprüft, daher trotz Armee).
    const errP = waitEvent(sAtk, 'battle:error', 6000);
    sAtk.emit('battle:deploy_unit', { unit_type: 'militia', x: th.gx + 0.5, y: th.gy + 0.5 });
    const err = await errP;
    assert.match(err.message, /zu nah/i);
    assert.equal(err.code, undefined, 'gewöhnlicher Fehler: kein Code, der Kampf läuft weiter');

    // Gegenprobe: dieselbe Einheit klar im Vorfeld (außerhalb der Zone) wird NICHT
    // abgelehnt — kein weiteres battle:error innerhalb des Fensters.
    let rejected = false;
    sAtk.on('battle:error', () => {
      rejected = true;
    });
    sAtk.emit('battle:deploy_unit', { unit_type: 'militia', x: th.gx - DEPLOY_OUTSIDE_RADIUS - 1, y: th.gy });
    await new Promise((r) => setTimeout(r, 500));
    assert.equal(rejected, false, 'Deploy im Vorfeld darf nicht abgelehnt werden');
  } finally {
    sAtk.disconnect();
    sDef.disconnect();
  }
});

test('Held im Kampf (P6): Setup enthält Held → Deploy → Sieg → Regen gesetzt', async () => {
  const defender = await registerPlayer(); // frisch: nur ein Rathaus (Lvl 1)
  const attacker = await registerPlayer();
  await giveUnits(attacker.id, 'militia', 60);
  // Held des Angreifers freischalten — NUR Heldenhalle (keine heroes-Zeile):
  // der Held muss bereits ab Level 1 einsatzbereit sein, sobald die Halle steht.
  await sql(
    `INSERT INTO buildings (player_id, building_type, level, grid_x, grid_y)
       VALUES ($1, 'hero_hall', 1, 3, 3)`,
    [attacker.id],
  );

  const sDef: ClientSocket = await connectSocket(defender.token);
  const sAtk: ClientSocket = await connectSocket(attacker.token);
  try {
    const matchedP = waitEvent(sAtk, 'matchmaking:matched', 15000);
    const setupP = waitEvent(sAtk, 'battle:setup', 15000);
    const endedP = waitEvent(sAtk, 'battle:ended', 25000);

    sAtk.emit('matchmaking:join');
    await matchedP;
    const setup = await setupP;

    // Held muss im Setup auftauchen (deploybar + Anzeige-Info).
    assert.ok(setup.hero, 'setup.hero muss gesetzt sein');
    assert.equal(setup.hero.unit_type, 'hero');
    assert.ok(setup.hero.display_name, 'Held hat einen Anzeigenamen');
    assert.equal(setup.army['hero'], 1, 'Held ist als 1 in der deploybaren Armee');

    const th = setup.buildings.find((b: any) => b.building_type === 'town_hall');
    sAtk.emit('battle:start', { battle_id: setup.battle_id });
    // Held + Truppen knapp AUSSERHALB der Deploy-Sperrzone setzen — sie laufen heran.
    const hx = th.gx - DEPLOY_OUTSIDE_RADIUS - 1;
    sAtk.emit('battle:deploy_unit', { unit_type: 'hero', x: hx, y: th.gy });
    for (let i = 0; i < 60; i++) {
      sAtk.emit('battle:deploy_unit', { unit_type: 'militia', x: hx, y: th.gy });
    }

    const ended = await endedP;
    assert.equal(ended.result, 'attacker_win');

    // Held wurde eingesetzt → Regeneration muss gesetzt sein. setHeroRegenAfterBattle
    // läuft fire-and-forget NACH dem battle:ended-Event, daher kurz pollen.
    let regen: string | null = null;
    for (let i = 0; i < 20; i++) {
      const [hero] = await sql<{ regenerates_at: string | null }>(
        `SELECT regenerates_at FROM heroes WHERE player_id = $1`,
        [attacker.id],
      );
      regen = hero?.regenerates_at ?? null;
      if (regen) break;
      await new Promise((r) => setTimeout(r, 100));
    }
    assert.ok(regen, 'regenerates_at muss nach dem Einsatz gesetzt sein');
  } finally {
    sAtk.disconnect();
    sDef.disconnect();
  }
});

test('Aufgeben: battle:surrender → Kampfende als defender_win', async () => {
  const defender = await registerPlayer();
  const attacker = await registerPlayer();

  const sDef = await connectSocket(defender.token);
  const sAtk = await connectSocket(attacker.token);
  try {
    const setupP = waitEvent(sAtk, 'battle:setup', 15000);
    const endedP = waitEvent(sAtk, 'battle:ended', 15000);

    sAtk.emit('matchmaking:join');
    const setup = await setupP;
    sAtk.emit('battle:start', { battle_id: setup.battle_id });
    sAtk.emit('battle:surrender');

    const ended = await endedP;
    assert.equal(ended.result, 'defender_win');
  } finally {
    sAtk.disconnect();
    sDef.disconnect();
  }
});

test('Doppel-Angriff: matchmaking:join während eines aktiven Kampfes → battle:error', async () => {
  const defender = await registerPlayer();
  const attacker = await registerPlayer();
  const sDef = await connectSocket(defender.token);
  const sAtk = await connectSocket(attacker.token);
  try {
    const setupP = waitEvent(sAtk, 'battle:setup', 15000);
    sAtk.emit('matchmaking:join');
    await setupP; // Kampf läuft jetzt
    const errP = waitEvent(sAtk, 'battle:error', 6000);
    sAtk.emit('matchmaking:join'); // erneut → bereits im Kampf
    const err = await errP;
    assert.ok(err.message);
  } finally {
    sAtk.disconnect();
    sDef.disconnect();
  }
});

// --- Vorkampf-Rückzug ("Zurückziehen", Kampf nie gestartet) -------------------

/** Trophäen eines Spielers direkt aus der DB. */
async function trophiesOf(playerId: string): Promise<number> {
  const [row] = await sql<{ trophies: number }>(`SELECT trophies FROM players WHERE id = $1`, [playerId]);
  return Number(row?.trophies);
}

/** Fortschritt der Tagesquest „Angriffe" (attack_3); 0, wenn noch keine Zeile existiert. */
async function attackQuestProgress(playerId: string): Promise<number> {
  const [row] = await sql<{ progress: number }>(
    `SELECT progress FROM daily_quest_progress WHERE player_id = $1 AND quest_id = 'attack_3'`,
    [playerId],
  );
  return Number(row?.progress ?? 0);
}

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

test('Vorkampf-Rückzug: battle:retreat → sofort neues matchmaking:join klappt, nichts verbucht', async () => {
  const defender = await registerPlayer();
  const attacker = await registerPlayer();
  // Trophäen > 0, damit ein Verlust NICHT von GREATEST(0, …) verschluckt würde.
  // Vor dem Connect setzen: der Socket lädt die Trophäen beim Verbindungsaufbau.
  await sql(`UPDATE players SET trophies = 1000 WHERE id = ANY($1::uuid[])`, [[defender.id, attacker.id]]);
  await giveUnits(attacker.id, 'militia', 10);

  const sDef = await connectSocket(defender.token);
  const sAtk = await connectSocket(attacker.token);
  const errors: string[] = [];
  sAtk.on('battle:error', (e: { message: string }) => errors.push(e.message));
  try {
    // 1) Match → Vorkampf (Gegnerdorf sichtbar, kein battle:start).
    const setup1P = waitEvent(sAtk, 'battle:setup', 15000);
    sAtk.emit('matchmaking:join');
    const setup1 = await setup1P;

    // 2) Zurückziehen → Server verwirft die Session ersatzlos.
    const retreatedP = waitEvent(sAtk, 'battle:retreated', 6000);
    sAtk.emit('battle:retreat');
    const retreated = await retreatedP;
    assert.equal(retreated.outcome, 'discarded');
    assert.equal(retreated.battle_id, setup1.battle_id);

    // 3) SOFORT erneut angreifen → Suche + neues Match, KEIN „Es läuft bereits ein Kampf".
    const searchingP = waitEvent(sAtk, 'matchmaking:searching', 6000);
    const setup2P = waitEvent(sAtk, 'battle:setup', 15000);
    sAtk.emit('matchmaking:join');
    await searchingP;
    const setup2 = await setup2P;
    assert.notEqual(setup2.battle_id, setup1.battle_id, 'neuer Kampf, nicht der alte');
    assert.deepEqual(errors, [], 'kein battle:error nach dem Rückzug');

    // 4) Nichts verbucht: Trophäen beider Seiten, kein battles-Eintrag, Truppen
    //    unverbraucht, kein Angriff für die Tagesquest gezählt.
    await sleep(300); // fire-and-forget-Pfade (Quest) hätten Zeit gehabt
    assert.equal(await trophiesOf(attacker.id), 1000);
    assert.equal(await trophiesOf(defender.id), 1000);
    const battles = await sql(`SELECT id FROM battles WHERE attacker_id = $1`, [attacker.id]);
    assert.equal(battles.length, 0, 'Vorkampf-Rückzug schreibt keinen battles-Eintrag');
    const [units] = await sql<{ quantity: number }>(
      `SELECT quantity FROM units WHERE player_id = $1 AND unit_type = 'militia'`,
      [attacker.id],
    );
    assert.equal(Number(units?.quantity), 10);
    assert.equal(await attackQuestProgress(attacker.id), 0, 'Rückzug zählt nicht als Angriff');

    // 5) Zweiten Vorkampf ebenfalls verlassen, dann trennen: KEIN verzögerter
    //    Trophäenverlust mehr (früher wurde die hängende Session beim Disconnect
    //    als Aufgabe gewertet).
    const retreated2P = waitEvent(sAtk, 'battle:retreated', 6000);
    sAtk.emit('battle:retreat');
    assert.equal((await retreated2P).outcome, 'discarded');
    sAtk.disconnect();
    await sleep(300);
    assert.equal(await trophiesOf(attacker.id), 1000);
    assert.equal((await sql(`SELECT id FROM battles WHERE attacker_id = $1`, [attacker.id])).length, 0);
  } finally {
    sAtk.disconnect();
    sDef.disconnect();
  }
});

test('Rückzug nach Kampfstart zählt als Aufgabe (defender_win, Trophäen weg)', async () => {
  const defender = await registerPlayer();
  const attacker = await registerPlayer();
  await sql(`UPDATE players SET trophies = 1000 WHERE id = ANY($1::uuid[])`, [[defender.id, attacker.id]]);

  const sDef = await connectSocket(defender.token);
  const sAtk = await connectSocket(attacker.token);
  try {
    const setupP = waitEvent(sAtk, 'battle:setup', 15000);
    sAtk.emit('matchmaking:join');
    const setup = await setupP;

    const endedP = waitEvent(sAtk, 'battle:ended', 15000);
    const retreatedP = waitEvent(sAtk, 'battle:retreated', 6000);
    sAtk.emit('battle:start', { battle_id: setup.battle_id });
    sAtk.emit('battle:retreat');
    assert.equal((await retreatedP).outcome, 'surrendered');
    const ended = await endedP;
    assert.equal(ended.result, 'defender_win');
    assert.ok(ended.trophies_change < 0, 'begonnener Kampf kostet Trophäen');
    assert.equal(await trophiesOf(attacker.id), 1000 + ended.trophies_change);

    // Der Angriff wurde gestartet → zählt für die Tagesquest (fire-and-forget, kurz pollen).
    let progress = 0;
    for (let i = 0; i < 20 && progress === 0; i++) {
      progress = await attackQuestProgress(attacker.id);
      if (progress === 0) await sleep(100);
    }
    assert.equal(progress, 1);
  } finally {
    sAtk.disconnect();
    sDef.disconnect();
  }
});

test('battle:retreat ohne Kampf (auch während der Suche) → outcome none, Suche beendet', async () => {
  const defender = await registerPlayer();
  const attacker = await registerPlayer();
  // Eigene Trophäen-Spanne (weit weg von allen anderen Test-Spielern), damit der
  // Angreifer während der Suche garantiert niemanden findet, solange der
  // Verteidiger offline ist — kein Wettlauf mit dem Matchmaking-Tick.
  await sql(`UPDATE players SET trophies = 5000 WHERE id = ANY($1::uuid[])`, [[defender.id, attacker.id]]);
  const sAtk = await connectSocket(attacker.token);
  let sDef: ClientSocket | null = null;
  try {
    // Ohne alles: idempotent, kein Fehler.
    const r1P = waitEvent(sAtk, 'battle:retreated', 6000);
    sAtk.emit('battle:retreat');
    const r1 = await r1P;
    assert.equal(r1.outcome, 'none');
    assert.equal(r1.battle_id, null);

    // Während der Suche: Rückzug nimmt den Spieler aus der Warteschlange.
    let matched = false;
    sAtk.on('battle:setup', () => {
      matched = true;
    });
    const searchingP = waitEvent(sAtk, 'matchmaking:searching', 6000);
    sAtk.emit('matchmaking:join');
    await searchingP;
    const r2P = waitEvent(sAtk, 'battle:retreated', 6000);
    sAtk.emit('battle:retreat');
    assert.equal((await r2P).outcome, 'none');

    // Jetzt kommt ein passender Gegner online: stünde der Angreifer noch in der
    // Warteschlange, würde er binnen eines Ticks (1 s) gematcht.
    sDef = await connectSocket(defender.token);
    await sleep(2500);
    assert.equal(matched, false, 'nach dem Rückzug darf kein Match mehr kommen');

    // Und eine neue Suche klappt sofort (und findet jetzt den Verteidiger).
    const searching2P = waitEvent(sAtk, 'matchmaking:searching', 6000);
    const setupP = waitEvent(sAtk, 'battle:setup', 15000);
    sAtk.emit('matchmaking:join');
    await searching2P;
    await setupP;
    const r3P = waitEvent(sAtk, 'battle:retreated', 6000);
    sAtk.emit('battle:retreat');
    assert.equal((await r3P).outcome, 'discarded');
  } finally {
    sAtk.disconnect();
    sDef?.disconnect();
  }
});

// --- Session-Lebenszyklus: Disconnect, mehrere Verbindungen, Abbruch-Races -----

/** Anzahl battles-Zeilen des Angreifers (optional mit bestimmtem Ergebnis). */
async function battleRows(attackerId: string): Promise<Array<{ result: string }>> {
  return sql<{ result: string }>(`SELECT result FROM battles WHERE attacker_id = $1`, [attackerId]);
}

/** Pollt, bis der Angreifer genau `n` battles-Zeilen hat (Persistenz läuft asynchron). */
async function waitForBattleRows(attackerId: string, n: number): Promise<Array<{ result: string }>> {
  let rows: Array<{ result: string }> = [];
  for (let i = 0; i < 50; i++) {
    rows = await battleRows(attackerId);
    if (rows.length >= n) return rows;
    await sleep(100);
  }
  return rows;
}

test('Disconnect im Vorkampf (App gekillt) → kostenlos verworfen, neue Verbindung greift sofort an', async () => {
  const defender = await registerPlayer();
  const attacker = await registerPlayer();
  await sql(`UPDATE players SET trophies = 1000 WHERE id = ANY($1::uuid[])`, [[defender.id, attacker.id]]);
  await giveUnits(attacker.id, 'militia', 10);

  const sDef = await connectSocket(defender.token);
  const sAtk1 = await connectSocket(attacker.token);
  let sAtk2: ClientSocket | null = null;
  try {
    // Vorkampf: gematcht, Gegnerdorf sichtbar, kein battle:start.
    const setup1P = waitEvent(sAtk1, 'battle:setup', 15000);
    sAtk1.emit('matchmaking:join');
    const setup1 = await setup1P;

    // App wird gekillt: Verbindung weg, ohne battle:retreat.
    sAtk1.disconnect();
    await sleep(400);

    // Nichts verbucht: früher wurde das als Aufgabe gewertet (Trophäen weg,
    // battles-Zeile defender_win).
    assert.equal(await trophiesOf(attacker.id), 1000, 'Angreifer-Trophäen unverändert');
    assert.equal(await trophiesOf(defender.id), 1000, 'Verteidiger-Trophäen unverändert');
    assert.equal((await battleRows(attacker.id)).length, 0, 'keine battles-Zeile');
    const [units] = await sql<{ quantity: number }>(
      `SELECT quantity FROM units WHERE player_id = $1 AND unit_type = 'militia'`,
      [attacker.id],
    );
    assert.equal(Number(units?.quantity), 10, 'Truppen unverbraucht');
    assert.equal(await attackQuestProgress(attacker.id), 0, 'kein Angriff für die Tagesquest');

    // Neue Verbindung (App neu gestartet): Suche klappt sofort.
    sAtk2 = await connectSocket(attacker.token);
    const errors: string[] = [];
    sAtk2.on('battle:error', (e: { message: string }) => errors.push(e.message));
    const searchingP = waitEvent(sAtk2, 'matchmaking:searching', 6000);
    const setup2P = waitEvent(sAtk2, 'battle:setup', 15000);
    sAtk2.emit('matchmaking:join');
    await searchingP;
    const setup2 = await setup2P;
    assert.notEqual(setup2.battle_id, setup1.battle_id);
    assert.deepEqual(errors, [], 'kein „Es läuft bereits ein Kampf"');

    const retreatedP = waitEvent(sAtk2, 'battle:retreated', 6000);
    sAtk2.emit('battle:retreat');
    assert.equal((await retreatedP).outcome, 'discarded');
  } finally {
    sAtk1.disconnect();
    sAtk2?.disconnect();
    sDef.disconnect();
  }
});

test('Disconnect nach Kampfstart zählt weiter als Aufgabe (defender_win, Trophäen weg)', async () => {
  const defender = await registerPlayer();
  const attacker = await registerPlayer();
  await sql(`UPDATE players SET trophies = 1000 WHERE id = ANY($1::uuid[])`, [[defender.id, attacker.id]]);

  const sDef = await connectSocket(defender.token);
  const sAtk = await connectSocket(attacker.token);
  try {
    const setupP = waitEvent(sAtk, 'battle:setup', 15000);
    sAtk.emit('matchmaking:join');
    const setup = await setupP;
    const updateP = waitEvent(sAtk, 'battle:state_update', 6000);
    sAtk.emit('battle:start', { battle_id: setup.battle_id });
    await updateP; // Tick-Loop läuft → Kampf hat begonnen

    sAtk.disconnect();
    const rows = await waitForBattleRows(attacker.id, 1);
    assert.equal(rows.length, 1);
    assert.equal(rows[0]?.result, 'defender_win');
    assert.ok((await trophiesOf(attacker.id)) < 1000, 'begonnener Kampf kostet Trophäen');
  } finally {
    sAtk.disconnect();
    sDef.disconnect();
  }
});

test('Zwei Verbindungen: neue ersetzt den Vorkampf der alten, späte Trennung der alten lässt den neuen Kampf stehen', async () => {
  const defender = await registerPlayer();
  const attacker = await registerPlayer();
  await sql(`UPDATE players SET trophies = 1000 WHERE id = ANY($1::uuid[])`, [[defender.id, attacker.id]]);

  const sDef = await connectSocket(defender.token);
  const sOld = await connectSocket(attacker.token);
  let sNew: ClientSocket | null = null;
  try {
    // Alte Verbindung steht im Vorkampf.
    const setupOldP = waitEvent(sOld, 'battle:setup', 15000);
    sOld.emit('matchmaking:join');
    const setupOld = await setupOldP;

    // App-Neustart: neue Verbindung, der alte Socket ist serverseitig noch "da"
    // (Ping-Timeout erst nach ~45 s). Die Suche darf NICHT blockiert sein.
    sNew = await connectSocket(attacker.token);
    const newErrors: string[] = [];
    sNew.on('battle:error', (e: { message: string }) => newErrors.push(e.message));
    const replacedP = waitEvent(sOld, 'battle:error', 6000);
    const searchingP = waitEvent(sNew, 'matchmaking:searching', 6000);
    const setupNewP = waitEvent(sNew, 'battle:setup', 15000);
    sNew.emit('matchmaking:join');
    await searchingP;
    const setupNew = await setupNewP;
    assert.notEqual(setupNew.battle_id, setupOld.battle_id);
    assert.deepEqual(newErrors, [], 'neue Verbindung bekommt kein „Es läuft bereits ein Kampf"');
    // Die alte Verbindung erfährt, dass ihr Vorkampf ersetzt wurde (kostenlos).
    const replaced = await replacedP;
    assert.match(replaced.message, /ersetzt/);
    assert.equal(replaced.code, 'battle_replaced');

    // Die alte Verbindung kann den neuen Kampf nicht steuern.
    const oldStartErrP = waitEvent(sOld, 'battle:error', 6000);
    sOld.emit('battle:start', { battle_id: setupNew.battle_id });
    const oldStartErr = await oldStartErrP;
    assert.match(oldStartErr.message, /Kein aktiver Kampf/);
    assert.equal(oldStartErr.code, 'no_active_battle');
    const oldSurrenderErrP = waitEvent(sOld, 'battle:error', 6000);
    sOld.emit('battle:surrender');
    assert.equal((await oldSurrenderErrP).code, 'no_active_battle', 'Aufgeben der alten trifft den neuen Kampf nicht');
    const oldRetreatP = waitEvent(sOld, 'battle:retreated', 6000);
    sOld.emit('battle:retreat');
    assert.equal((await oldRetreatP).outcome, 'none', 'Rückzug der alten Verbindung trifft den neuen Kampf nicht');

    // Jetzt wird der alte Socket (spät) als getrennt erkannt.
    let newEnded = false;
    sNew.on('battle:ended', () => {
      newEnded = true;
    });
    sOld.disconnect();
    await sleep(400);
    assert.equal(newEnded, false, 'Trennung der alten Verbindung beendet den neuen Kampf nicht');
    assert.equal((await battleRows(attacker.id)).length, 0, 'nichts verbucht');
    assert.equal(await trophiesOf(attacker.id), 1000);

    // Der neue Kampf lebt: Start → Zustands-Updates kommen bei der neuen Verbindung an.
    const updateP = waitEvent(sNew, 'battle:state_update', 6000);
    sNew.emit('battle:start', { battle_id: setupNew.battle_id });
    await updateP;
    assert.deepEqual(newErrors, []);

    // Aufräumen: Aufgabe → genau EIN battles-Eintrag (der neue Kampf).
    const endedP = waitEvent(sNew, 'battle:ended', 6000);
    sNew.emit('battle:surrender');
    assert.equal((await endedP).result, 'defender_win');
    assert.equal((await waitForBattleRows(attacker.id, 1)).length, 1);
  } finally {
    sOld.disconnect();
    sNew?.disconnect();
    sDef.disconnect();
  }
});

test('Zwei Verbindungen: begonnener Kampf der alten blockiert die neue, bis die alte trennt (dann Aufgabe)', async () => {
  const defender = await registerPlayer();
  const attacker = await registerPlayer();
  await sql(`UPDATE players SET trophies = 1000 WHERE id = ANY($1::uuid[])`, [[defender.id, attacker.id]]);

  const sDef = await connectSocket(defender.token);
  const sOld = await connectSocket(attacker.token);
  let sNew: ClientSocket | null = null;
  try {
    const setupP = waitEvent(sOld, 'battle:setup', 15000);
    sOld.emit('matchmaking:join');
    const setup = await setupP;
    const updateP = waitEvent(sOld, 'battle:state_update', 6000);
    sOld.emit('battle:start', { battle_id: setup.battle_id });
    await updateP; // begonnen

    // Ein laufender Kampf lässt sich NICHT per Neuverbindung folgenlos abbrechen.
    sNew = await connectSocket(attacker.token);
    const errP = waitEvent(sNew, 'battle:error', 6000);
    sNew.emit('matchmaking:join');
    assert.match((await errP).message, /bereits ein Kampf/);

    // Alte Verbindung trennt → Aufgabe wie bisher; danach ist die neue frei.
    sOld.disconnect();
    const rows = await waitForBattleRows(attacker.id, 1);
    assert.equal(rows[0]?.result, 'defender_win');
    const searchingP = waitEvent(sNew, 'matchmaking:searching', 6000);
    const setupNewP = waitEvent(sNew, 'battle:setup', 15000);
    sNew.emit('matchmaking:join');
    await searchingP;
    await setupNewP;
    const retreatedP = waitEvent(sNew, 'battle:retreated', 6000);
    sNew.emit('battle:retreat');
    assert.equal((await retreatedP).outcome, 'discarded');
  } finally {
    sOld.disconnect();
    sNew?.disconnect();
    sDef.disconnect();
  }
});

test('Zwei Verbindungen: späte Trennung der alten beendet die Suche der neuen nicht', async () => {
  const defender = await registerPlayer();
  const attacker = await registerPlayer();
  // Eigene Trophäen-Spanne: solange der Verteidiger offline ist, findet niemand jemanden.
  await sql(`UPDATE players SET trophies = 7000 WHERE id = ANY($1::uuid[])`, [[defender.id, attacker.id]]);

  const sOld = await connectSocket(attacker.token);
  let sNew: ClientSocket | null = null;
  let sDef: ClientSocket | null = null;
  try {
    const searchingOldP = waitEvent(sOld, 'matchmaking:searching', 6000);
    sOld.emit('matchmaking:join');
    await searchingOldP;

    sNew = await connectSocket(attacker.token);
    const searchingNewP = waitEvent(sNew, 'matchmaking:searching', 6000);
    sNew.emit('matchmaking:join');
    await searchingNewP;

    // Alter Socket wird spät als getrennt erkannt — die Suche der neuen bleibt.
    sOld.disconnect();
    await sleep(300);

    // Passender Gegner kommt online → die neue Verbindung wird gematcht.
    const setupP = waitEvent(sNew, 'battle:setup', 6000);
    sDef = await connectSocket(defender.token);
    const setup = await setupP;
    assert.ok(setup.battle_id);
    const retreatedP = waitEvent(sNew, 'battle:retreated', 6000);
    sNew.emit('battle:retreat');
    assert.equal((await retreatedP).outcome, 'discarded');
  } finally {
    sOld.disconnect();
    sNew?.disconnect();
    sDef?.disconnect();
  }
});

/**
 * Hält prepareBattle deterministisch an: settlePlayerResources nimmt
 * `SELECT … FOR UPDATE` auf die Spielerzeile des Angreifers und wartet, solange
 * der Test die Zeile in einer offenen Transaktion sperrt.
 */
async function lockPlayerRow(playerId: string): Promise<() => Promise<void>> {
  const client = await pool.connect();
  await client.query('BEGIN');
  await client.query(`SELECT id FROM players WHERE id = $1 FOR UPDATE`, [playerId]);
  return async () => {
    await client.query('COMMIT');
    client.release();
  };
}

/** Wartet, bis eine Server-Query auf eine Zeilensperre wartet (= prepareBattle hängt). */
async function waitForLockWaiter(): Promise<void> {
  for (let i = 0; i < 80; i++) {
    const [row] = await sql<{ n: number }>(
      `SELECT count(*)::int AS n FROM pg_stat_activity
        WHERE datname = current_database() AND wait_event_type = 'Lock'`,
    );
    if (Number(row?.n) > 0) return;
    await sleep(100);
  }
  throw new Error('prepareBattle hat die gesperrte Spielerzeile nie erreicht');
}

for (const abort of ['battle:retreat', 'matchmaking:cancel'] as const) {
  test(`Abbruch (${abort}) während prepareBattle → Session wird verworfen statt liegenzubleiben`, async () => {
    const defender = await registerPlayer();
    const attacker = await registerPlayer();
    await sql(`UPDATE players SET trophies = 6000 WHERE id = ANY($1::uuid[])`, [[defender.id, attacker.id]]);

    const sDef = await connectSocket(defender.token);
    const sAtk = await connectSocket(attacker.token);
    let setups = 0;
    sAtk.on('battle:setup', () => {
      setups += 1;
    });
    const errors: string[] = [];
    sAtk.on('battle:error', (e: { message: string }) => errors.push(e.message));
    try {
      const unlock = await lockPlayerRow(attacker.id);
      try {
        const searchingP = waitEvent(sAtk, 'matchmaking:searching', 6000);
        sAtk.emit('matchmaking:join');
        await searchingP;
        await waitForLockWaiter(); // gematcht, prepareBattle wartet auf die Sperre

        const ackP = waitEvent(sAtk, abort === 'battle:retreat' ? 'battle:retreated' : 'matchmaking:cancelled', 6000);
        sAtk.emit(abort);
        const ack = await ackP;
        if (abort === 'battle:retreat') assert.equal(ack.outcome, 'none', 'Session existiert noch nicht');
      } finally {
        await unlock(); // prepareBattle läuft jetzt zu Ende
      }
      await sleep(600);
      assert.equal(setups, 0, 'nach dem Abbruch darf kein battle:setup mehr kommen');

      // Keine liegengebliebene Session: neue Suche klappt sofort.
      const searching2P = waitEvent(sAtk, 'matchmaking:searching', 6000);
      const setup2P = waitEvent(sAtk, 'battle:setup', 15000);
      sAtk.emit('matchmaking:join');
      await searching2P;
      await setup2P;
      assert.deepEqual(errors, [], 'kein „Es läuft bereits ein Kampf"');
      const retreatedP = waitEvent(sAtk, 'battle:retreated', 6000);
      sAtk.emit('battle:retreat');
      assert.equal((await retreatedP).outcome, 'discarded');
      assert.equal((await battleRows(attacker.id)).length, 0);
      assert.equal(await trophiesOf(attacker.id), 6000);
    } finally {
      sAtk.disconnect();
      sDef.disconnect();
    }
  });
}

test('Gegnersuche: ähnliche Rathausstufe geht vor, viel höhere Dörfer kommen nicht infrage', async () => {
  const strong = await registerPlayer();
  await setTownHallLevel(strong.id, 4);
  const near = await registerPlayer();
  await setTownHallLevel(near.id, 2);
  const attacker = await registerPlayer(); // Rathaus 1, alle mit gleich vielen Trophäen
  const sockets = [await connectSocket(strong.token), await connectSocket(near.token)];
  const sAtk = await connectSocket(attacker.token);
  try {
    const setupP = waitEvent(sAtk, 'battle:setup', 15000);
    sAtk.emit('matchmaking:join');
    assert.equal((await setupP).defender_username, near.username);
  } finally {
    for (const s of [sAtk, ...sockets]) s.disconnect();
  }
});

test('Bot-Dorf: Layout eines ähnlich hohen Dorfs, sonst Übungsdorf auf der eigenen Stufe', async () => {
  const attacker = await registerPlayer();
  await setTownHallLevel(attacker.id, 10);
  await sql(`UPDATE players SET village_level = 1 WHERE id <> $1`, [attacker.id]);
  const armySize = armyCapacity(getGameConfig(), 10);
  await giveUnits(attacker.id, 'militia', armySize + 30);
  const bot = async () => {
    const { battleId, setup } = await prepareBattle(attacker.id, { defenderId: null, isBot: true }, () => undefined);
    retreatBattle(battleId);
    return setup;
  };
  const training = await bot();
  assert.ok(training.buildings.every((b) => b.level === 10));
  for (const type of ['town_hall', 'cannon', 'watchtower', 'wall']) {
    assert.ok(training.buildings.some((b) => b.building_type === type), type);
  }
  assert.equal(training.army.militia, armySize, 'nur so viele Einheiten, wie Platz haben');

  const peer = await registerPlayer();
  await setTownHallLevel(peer.id, 9);
  assert.equal((await bot()).defender_username, peer.username);
});
