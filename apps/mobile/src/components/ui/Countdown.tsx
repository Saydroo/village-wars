import React, { useEffect, useState } from 'react';
import { Text, type StyleProp, type TextStyle } from 'react-native';

/** Dauer kurz: „45s", „2m 5s", „1h 20m". */
export function formatSeconds(seconds: number): string {
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  const s = seconds % 60;
  if (h > 0) return `${h}h ${m}m`;
  if (m > 0) return `${m}m ${s}s`;
  return `${s}s`;
}

interface Props {
  /** Zeitpunkte (ISO); gezählt wird bis zum spätesten. */
  until: readonly string[];
  prefix?: string;
  style?: StyleProp<TextStyle>;
}

/** Laufende Restzeit. Tickt für sich allein, der Bildschirm drumherum wird nicht neu gezeichnet. */
export function Countdown({ until, prefix = '', style }: Props): React.ReactElement {
  const [now, setNow] = useState(Date.now);
  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(id);
  }, []);
  const left = Math.ceil((Math.max(...until.map((t) => Date.parse(t))) - now) / 1000);
  return (
    <Text style={style}>
      {prefix}
      {left > 0 ? formatSeconds(left) : 'gleich fertig'}
    </Text>
  );
}
