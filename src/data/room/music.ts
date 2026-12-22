// What the record player plays. Nothing plays until a visitor clicks it.
//
// tracks: audio files under public/room/audio/ that you have the right to use (your own or royalty free),
//         played in order, then from the top again. While the list is empty, the record player plays
//         the music box tune below, which the browser synthesises (no audio file at all).
//
// The fire and rain sounds are synthesised in the browser too (src/components/room/ambience.ts).

export type Track = { title: string; src: string };

export const tracks: Track[] = [];

// A short waltz for the music box, written for this room. Each bar is three beats.
// melody: [MIDI note, beats]; bass: one MIDI note on the first beat of each bar.
export const musicBox = {
    title: 'A little waltz for the living room',
    bpm: 92,
    melody: [
        [72, 2], [69, 1],
        [77, 2], [76, 1],
        [74, 1], [72, 1], [69, 1],
        [72, 3],
        [69, 2], [67, 1],
        [69, 1], [72, 1], [77, 1],
        [76, 2], [74, 1],
        [72, 3],
        [74, 2], [72, 1],
        [70, 1], [69, 1], [67, 1],
        [69, 2], [72, 1],
        [77, 3],
        [76, 1], [74, 1], [72, 1],
        [69, 2], [70, 1],
        [67, 2], [64, 1],
        [65, 3]
    ] as [number, number][],
    bass: [53, 50, 46, 48, 53, 50, 46, 48, 46, 48, 45, 50, 46, 48, 48, 53]
};

export const music = { tracks, musicBox, volumeKey: 'fayespark.room.volume', defaultVolume: 0.6 };
