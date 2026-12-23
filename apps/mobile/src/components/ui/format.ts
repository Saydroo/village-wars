/** 12345 → „12.345"; ab einer Million kurz: „1,2 Mio". */
export function fmt(n: number): string {
  const v = Math.floor(n);
  return v >= 1_000_000 ? `${(v / 1_000_000).toLocaleString('de-DE', { maximumFractionDigits: 1 })} Mio` : v.toLocaleString('de-DE');
}

/** 90 → „1 Std 30 Min", 2520 → „1 Tag 18 Std". */
export function formatMinutes(min: number): string {
  const d = Math.floor(min / 1440);
  const h = Math.floor((min % 1440) / 60);
  const m = Math.floor(min % 60);
  return [d ? `${d} ${d === 1 ? 'Tag' : 'Tage'}` : '', h ? `${h} Std` : '', m && !d ? `${m} Min` : ''].filter(Boolean).join(' ');
}
