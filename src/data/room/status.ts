// Is Faye home? 'auto' follows the daily schedule below (and is out for the day now and then).
// Set 'away' for a real trip: the room stays empty with a note on the table until the `until` date
// (in Faye's time zone), then it goes back to 'auto'. 'home' means she never goes out.
export const status: { mode: 'auto' | 'home' | 'away'; until?: string; note: string } = {
    mode: 'auto',
    until: '', // YYYY-MM-DD, only read when mode is 'away'
    note: 'Out for a while~' // the note on the table
};

// The schedule runs on Faye's clock, not the visitor's, so everyone sees her doing the same thing at the
// same moment (she sleeps when it is night where she is).
export const timeZone = 'Asia/Tokyo';

// The day is cut into slots; each slot picks one action from the weights for its hour, seeded by the date
// and the slot number, so no server is needed. Actions are drawn by pixel/sprites/faye.py (ACTIONS).
export const schedule = {
    slotMinutes: 20,
    awayChance: 0.15, // chance she is out all day (auto mode)
    // Faye's local hours, [from, to)
    hours: [
        { from: 0, to: 7, weights: { sleep: 1 } },
        { from: 7, to: 12, weights: { stand: 2, warm: 3, read: 3 } },
        { from: 12, to: 18, weights: { stand: 2, warm: 2, read: 4, sleep: 1 } },
        { from: 18, to: 23, weights: { stand: 1, warm: 3, read: 4 } },
        { from: 23, to: 24, weights: { read: 1, sleep: 2 } }
    ] as { from: number; to: number; weights: Record<string, number> }[]
};
