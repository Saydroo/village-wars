/**
 * Abspielreihenfolge eines Sprite-Clips als Indizes in seine eindeutigen Frames
 * (Halten = denselben Index wiederholen, ohne das Bild doppelt zu laden).
 *
 * Ohne (gültige) Angabe: jeder Frame einmal, in Reihenfolge — exakt das
 * Verhalten vor Einführung der Reihenfolge. Enthält die Angabe auch nur einen
 * ungültigen Index, wird sie GANZ verworfen, statt einzelne Frames still zu
 * überspringen (ein halber Zyklus wäre ein schwer zu findender Fehler).
 *
 * Eigenes Modul ohne React-Native-Abhängigkeiten, damit es isoliert prüfbar ist.
 */
export function clipSequence(raw: unknown, uniqueCount: number): number[] {
  const identity = Array.from({ length: uniqueCount }, (_, i) => i);
  if (!Array.isArray(raw) || raw.length === 0) return identity;
  const ok = raw.every((i) => Number.isInteger(i) && i >= 0 && i < uniqueCount);
  return ok ? (raw as number[]) : identity;
}
