import { footprintAim } from './footprints';

/**
 * ABSTAND DER FIGUREN IM KAMPF — reine Anzeige.
 *
 * Der Kampf rechnet Einheiten als Punkte, viele stehen dabei auf derselben Stelle. Damit
 * man jede Figur sieht, bekommt sie hier einen kleinen Versatz. Weg, Ziel und Schaden
 * bleiben davon unberührt. Der Versatz bleibt je Einheit bestehen, sonst zappeln sie.
 */

export interface SpacedUnit {
  id: string;
  /** Echter Ort. Die Einheit des Maßes ist frei, sie muss nur in beide Richtungen gleich sein. */
  x: number;
  y: number;
  /** Platz, den die Figur braucht (Durchmesser). */
  gap: number;
  /** Steht fest (schlägt zu, wartet): Neue weichen ihr aus, nicht umgekehrt. */
  settled: boolean;
  /** Gebäude, das sie gerade angreift: Sie bleibt nah dran und rückt lieber seitlich an der Wand entlang. */
  target?: SpacingBlock;
}
export interface SpacingBlock { building_type: string; gx: number; gy: number }
export type UnitShift = [number, number];

export interface SpacingOptions {
  /** So weit darf eine Figur höchstens von ihrem echten Ort weg. */
  maxShift?: number;
  /** So weit rutscht eine feststehende Figur höchstens je Aufruf. */
  settledStep?: number;
  /** Stehende Gebäude und Mauern (Maß: Kacheln), in die niemand hineingeschoben wird. */
  blocks?: readonly SpacingBlock[];
}

/** Abstand (Kacheln) zu den Kachelmitten eines Gebäudes, ab dem eine Figur davor und nicht darin steht. */
const CLEAR = 0.85;
/** So weit (Kacheln) steht eine Angreiferin höchstens hinter ihrem echten Ort: Platz für eine zweite Reihe. */
const SECOND_ROW = 0.75;
/** Rechenschritte je Aufruf; mehr, wenn jemand dazukommt und sich erst einen Platz suchen muss. */
const PASSES = 6;
const PASSES_NEW = 24;
/** Winkel zwischen Figuren auf exakt derselben Stelle (goldener Winkel: verteilt sie rundum). */
const TURN = 2.399963;
/** So schräg weicht eine laufende Figur einer stehenden aus, sonst bleibt sie genau zwischen zweien stecken. */
const SIDESTEP = 0.35;
/** Unterwegs kehrt eine Figur langsam auf ihren echten Weg zurück. */
const RETURN = 0.9;

export function spreadUnits(list: readonly SpacedUnit[], shifts: Map<string, UnitShift>, { maxShift = Infinity, settledStep = Infinity, blocks = [] }: SpacingOptions = {}): void {
  const at = list.map((u) => {
    const old = shifts.get(u.id);
    // Wer neu ist, sucht sich seinen Platz auch dann frei, wenn er sofort zuschlägt.
    const fixed = u.settled && old !== undefined;
    const back = u.settled ? 1 : RETURN;
    const sx = (old?.[0] ?? 0) * back;
    const sy = (old?.[1] ?? 0) * back;
    const from = (b: SpacingBlock) => {
      const p = footprintAim(b.building_type, b.gx, b.gy, u.x, u.y);
      return { b, own: Math.hypot(u.x - p.x, u.y - p.y) };
    };
    const target = u.settled && u.target ? from(u.target) : null;
    const near = blocks
      .map(from)
      .filter((n) => n.own < CLEAR + maxShift);
    // Im Gedränge reicht der erlaubte Versatz nicht für alle: Dann stehen alle gleichmäßig enger.
    const crowd = list.reduce((n, o) => (Math.hypot(o.x - u.x, o.y - u.y) < maxShift / 2 ? n + 1 : n), 0);
    const gap = Math.min(u.gap, (maxShift + u.gap / 2) * 1.8 / Math.sqrt(crowd));
    return { u, gap, fixed, x: u.x + sx, y: u.y + sy, x0: u.x + sx, y0: u.y + sy, near, target };
  });
  const passes = list.some((u) => !shifts.has(u.id)) ? PASSES_NEW : PASSES;
  for (let pass = 0; pass < passes; pass++) {
    for (let i = 0; i < at.length; i++) {
      const a = at[i]!;
      for (let j = i + 1; j < at.length; j++) {
        const b = at[j]!;
        const need = (a.gap + b.gap) / 2;
        let dx = b.x - a.x;
        let dy = b.y - a.y;
        if (Math.abs(dx) >= need || Math.abs(dy) >= need) continue;
        let far = Math.hypot(dx, dy);
        if (far >= need) continue;
        const push = need - far;
        if (far < need * 1e-3) {
          dx = Math.cos((i + j) * TURN);
          dy = Math.sin((i + j) * TURN);
          far = 1;
        }
        const share = a.fixed === b.fixed ? 0.5 : a.fixed ? 0 : 1;
        if (share !== 0.5) [dx, dy] = [dx - dy * SIDESTEP, dy + dx * SIDESTEP];
        a.x -= (dx / far) * push * share;
        a.y -= (dy / far) * push * share;
        b.x += (dx / far) * push * (1 - share);
        b.y += (dy / far) * push * (1 - share);
      }
    }
    for (const p of at) {
      const far = Math.hypot(p.x - p.u.x, p.y - p.u.y);
      if (far > maxShift) {
        p.x = p.u.x + ((p.x - p.u.x) / far) * maxShift;
        p.y = p.u.y + ((p.y - p.u.y) / far) * maxShift;
      }
      if (p.target) {
        const e = footprintAim(p.target.b.building_type, p.target.b.gx, p.target.b.gy, p.x, p.y);
        const d = Math.hypot(p.x - e.x, p.y - e.y);
        const most = p.target.own + SECOND_ROW;
        if (d > most) {
          p.x = e.x + ((p.x - e.x) / d) * most;
          p.y = e.y + ((p.y - e.y) / d) * most;
        }
      }
      for (const { b, own } of p.near) {
        const e = footprintAim(b.building_type, b.gx, b.gy, p.x, p.y);
        const d = Math.hypot(p.x - e.x, p.y - e.y);
        // In einer Mauerlücke steht die Einheit von sich aus näher dran; dann gilt ihr eigener Abstand.
        const keep = Math.min(CLEAR, own);
        if (d >= keep) continue;
        if (d < 1e-6) {
          p.x = p.u.x;
          p.y = p.u.y;
        } else {
          p.x = e.x + ((p.x - e.x) / d) * keep;
          p.y = e.y + ((p.y - e.y) / d) * keep;
        }
      }
    }
  }
  const alive = new Set<string>();
  for (const p of at) {
    alive.add(p.u.id);
    let mx = p.x - p.x0;
    let my = p.y - p.y0;
    const step = Math.hypot(mx, my);
    if (p.fixed && step > settledStep) {
      mx *= settledStep / step;
      my *= settledStep / step;
    }
    shifts.set(p.u.id, [p.x0 + mx - p.u.x, p.y0 + my - p.u.y]);
  }
  for (const id of shifts.keys()) if (!alive.has(id)) shifts.delete(id);
}
