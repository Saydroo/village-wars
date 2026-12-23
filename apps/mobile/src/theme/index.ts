import type { TextStyle } from 'react-native';

/**
 * EINZIGE Quelle fuer Farben, Abstaende, Schrift, Rundungen und Zeiten der Oberflaeche.
 * Stil: Koenigsblau und Gold wie das Dorf, Inhalte auf warmem Pergament, Knoepfe mit dicker Unterkante.
 */
export const colors = {
  // Blau: Hintergruende, Kopfzeilen, Leisten
  night: '#0D1D40',
  navy: '#16305F',
  royal: '#2A5AA0',
  sky: '#5B93E6',
  glass: 'rgba(13,29,64,0.82)',
  scrim: 'rgba(8,18,42,0.62)',
  // Pergament: Inhalt
  paper: '#F6E8C9',
  card: '#FFF8E8',
  cardDim: '#EADBB9',
  line: '#DCC592',
  // Schrift
  ink: '#3A2817',
  inkSoft: '#7A624A',
  white: '#FFFFFF',
  onBlueSoft: '#C3D6F7',
  // Akzente
  gold: '#F7BE3B',
  goldDark: '#A9690F',
  good: '#2F8A2B',
  bad: '#C4302F',
  warn: '#B9630A',
  orange: '#FF9330',
  purple: '#7A4BD6',
  badge: '#E63B3B',
  shadow: 'rgba(20,12,4,0.55)',
} as const;

/** Rohstoff-Farben (Fuellung der Leisten). */
export const resourceColors = { wood: '#B8733A', stone: '#8493A9', gold: '#E9AC27' } as const;

/** Knopf-Farben: oben, unten, Unterkante. */
export const buttonTones = {
  green: ['#7ED957', '#45A833', '#2A7420'],
  orange: ['#FFB43F', '#F2711C', '#A8410B'],
  red: ['#F47A6B', '#CF3B36', '#84201F'],
  blue: ['#6EA8F5', '#2F68BE', '#1B3F7C'],
  gold: ['#FFD766', '#EFA51F', '#A9690F'],
  purple: ['#A98AF2', '#7446CF', '#472589'],
  paper: ['#FFFDF5', '#EBDCB8', '#BFA36C'],
} as const;
export type ButtonTone = keyof typeof buttonTones;

/** Abstaende im 4er-Raster. */
export const space = { xs: 4, sm: 8, md: 12, lg: 16, xl: 24, xxl: 32 } as const;

export const radius = { sm: 8, md: 12, lg: 16, xl: 22, full: 999 } as const;

/** Spielschrift fuer Titel, Knoepfe und Zahlen; Fliesstext bleibt in der Systemschrift. Lizenz: assets/fonts/LilitaOne-OFL.txt */
export const fonts = { display: 'LilitaOne' } as const;
export const fontSources = { [fonts.display]: require('../assets/fonts/LilitaOne-Regular.ttf') as number };
/** Die Spielschrift hat nur einen Schnitt: Mit `fontWeight` wuerde Android sie kuenstlich verdicken. */
const game = { fontFamily: fonts.display, fontWeight: 'normal' } as const;

export const text = {
  display: { ...game, fontSize: 34, lineHeight: 41 },
  title: { ...game, fontSize: 22, lineHeight: 27 },
  heading: { ...game, fontSize: 17, lineHeight: 22 },
  body: { fontSize: 14, lineHeight: 19, fontWeight: '500' },
  label: { ...game, fontSize: 14, lineHeight: 18 },
  small: { fontSize: 12, lineHeight: 16, fontWeight: '600' },
  tiny: { fontSize: 10.5, lineHeight: 13, fontWeight: '800' },
} as const satisfies Record<string, TextStyle>;
export type TextVariant = keyof typeof text;

/** Dunkler Rand unter heller Schrift auf Bildern und bunten Knoepfen. */
export const textEdge: TextStyle = { textShadowColor: colors.shadow, textShadowOffset: { width: 0, height: 1.5 }, textShadowRadius: 1.5 };

export const shadows = {
  card: 'inset 0 2px 0 rgba(255,255,255,0.9), inset 0 -3px 0 rgba(168,122,48,0.20), 0 3px 0 rgba(8,20,48,0.30)',
  float: '0 3px 8px rgba(5,12,30,0.38)',
} as const;

/** Uebergaenge in ms. */
export const motion = { fast: 140, base: 220 } as const;

export const gradient = (top: string, bottom: string): string => `linear-gradient(180deg, ${top} 0%, ${bottom} 100%)`;
