/**
 * Effekt-Schicht (Phase 6 — Game Juice). Reine, wiederverwendbare Bausteine für
 * Partikel, aufsteigende Zahlen, Screenshake, Squash & Stretch (Easing) und
 * Sound-Cues. Alle Effekte sind kosmetisch und beeinflussen KEINE Balance.
 * Zahlenwerte stammen aus game-config.json (`effects`).
 */
export { buildPreset } from './particles';
export type { Particle, ParticleType } from './particles';
export type { FloatingKind } from './floatingText';
export { playCue, setSoundEnabled, isSoundEnabled, setSoundPlayer } from './sound';
export type { SoundCue, SoundPlayer } from './sound';
