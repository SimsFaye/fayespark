// Time of day and weather. Colours are multiplied over the pixel layers (CSS mix-blend-mode),
// the fire and window glows are screened on top. The pixel art itself is never regenerated.

export type TimeOfDay = 'day' | 'dusk' | 'night';
export type Weather = 'clear' | 'rain' | 'snow';

export const weathers: Weather[] = ['clear', 'rain', 'snow'];

// Local hour -> time of day. Hours are [from, to).
export const hours: { time: TimeOfDay; from: number; to: number }[] = [
    { time: 'day', from: 7, to: 17 },
    { time: 'dusk', from: 17, to: 19 },
    { time: 'night', from: 19, to: 31 } // 19:00 - 06:59
];

export const times: Record<TimeOfDay, { tint: string; tintOpacity: number; fire: number; window: number }> = {
    day: { tint: '#ffffff', tintOpacity: 0, fire: 0.35, window: 0.35 },
    dusk: { tint: '#e9b892', tintOpacity: 0.6, fire: 0.6, window: 0.25 },
    night: { tint: '#3a3558', tintOpacity: 0.82, fire: 1, window: 0.08 }
};

// Extra darkening when it rains or snows, on top of the time tint.
export const overcast = { tint: '#9aa3b4', opacity: { day: 0.45, dusk: 0.35, night: 0.25 } };

export const fireGlow = { color: '255, 158, 72', inner: 22, outer: 210 };
// Warm light around each paper lantern of the string lights over the photo wall.
export const lanternGlow = {
    color: '255, 186, 104',
    radius: 36,
    opacity: { day: 0.3, dusk: 0.7, night: 1 } as Record<TimeOfDay, number>
};
// Steady warm electric reading light cast by the kerosene-style lamp across the armchair.
export const lampGlow = {
    color: '255, 194, 110',
    haloRadius: 20,
    poolRx: 108,
    poolRy: 80,
    poolOffset: [34, 14] as [number, number],
    opacity: { day: 0.12, dusk: 0.55, night: 0.95 } as Record<TimeOfDay, number>
};
// Soft warm pool around the winter mantelpiece candles.
export const candleGlow = {
    color: '255, 196, 112',
    radius: 18,
    opacity: { day: 0.2, dusk: 0.55, night: 0.85 } as Record<TimeOfDay, number>
};
// [tip, mid, tail] palettes for blooming pixel fireworks (bright white-tinted tip -> vibrant mid -> deep tail).
export const fireworksPalettes: [string, string, string][] = [
    ['#fff8e6', '#fdd77a', '#d14f1a'], // gold & crimson chrysanthemum
    ['#fff4f2', '#f4b8b6', '#b45a63'], // rose-pink blossom
    ['#f4fbff', '#9bbdd3', '#4e73a8'], // ice-blue & silver
    ['#f4fff6', '#86b56e', '#2f6b58'], // mint-emerald burst
    ['#fff6e6', '#f9ae3e', '#9a2e12'], // warm amber-red
    ['#fdf2ff', '#d8a6e8', '#7d4f9c']  // lilac-violet spark
];
export const windowGlow = { color: '214, 232, 245', outer: 120 };

export const storageKey = 'fayespark.room.weather';
