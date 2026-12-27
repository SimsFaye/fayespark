// Seasonal date windows for living-room decorations and menu items.
// Ranges are inclusive MM-DD and support crossing the year boundary (e.g. 12-24 to 01-03).
// Preview any season anytime with ?season=winter, ?season=newyear, ?season=all, or ?season=none.

export type SeasonId = 'winter' | 'newyear';

export const seasons: Record<SeasonId, { from: string; to: string }> = {
    winter: { from: '12-01', to: '02-28' },
    newyear: { from: '12-24', to: '01-03' }
};

export function inSeasonRange(mmdd: string, from: string, to: string): boolean {
    return from <= to ? mmdd >= from && mmdd <= to : mmdd >= from || mmdd <= to;
}

export function activeSeasons(override: string | null, now = new Date()): Set<SeasonId> {
    const all = Object.keys(seasons) as SeasonId[];
    if (override !== null) {
        const raw = override.trim().toLowerCase();
        if (raw === 'none' || raw === 'off') return new Set();
        if (raw === 'all') return new Set(all);
        const picked = raw
            .split(',')
            .map((s) => s.trim())
            .filter((s): s is SeasonId => s in seasons);
        if (picked.length > 0) return new Set(picked);
    }
    const mmdd = `${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`;
    const active = new Set<SeasonId>();
    for (const id of all) {
        const { from, to } = seasons[id];
        if (inSeasonRange(mmdd, from, to)) active.add(id);
    }
    return active;
}
