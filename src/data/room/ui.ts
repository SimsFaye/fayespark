// All living-room UI text lives here so a Chinese version can be added later.
export const ui = {
    title: 'Fayespark',
    description: "Faye's little pixel living room. Come in, sit by the fire.",
    roomLabel:
        "Faye's living room: an armchair, a fire in the fireplace, a plant, a rug, a small side table, a wall of photos under warm string lights, a low bookshelf with a record player on top, a drinks cart, and a white bedroom door in a pink frame with a coat rack beside it.",
    hint: 'Try the notebook on the table, the window, the photos, the books, the record player, or the drinks cart. Scroll to zoom in, drag to look around.',
    close: 'Close',
    notebook: {
        label: "Notebook: open Faye's old blog",
        title: 'My old notebook',
        intro: 'Everything I wrote before the living room lives here.'
    },
    window: {
        label: (weather: string) => `Window: it is ${weather} outside. Click to change the weather.`,
        changed: (weather: string) => `It is ${weather} now.`
    },
    photo: {
        label: (caption: string) => (caption ? `Photo: ${caption}` : 'Photo on the wall'),
        original: 'See the original photo'
    },
    postcard: {
        label: (title: string) => `Postcard: ${title}`
    },
    album: {
        label: 'Locked photo album, for close friends. Opens photos.fayespark.com.'
    },
    books: {
        label: 'Bookshelf: see what I have been reading',
        title: 'On my shelf',
        intro: 'A few books I keep coming back to.',
        empty: 'The shelf is still being filled. Come back soon.'
    },
    turntable: {
        label: 'Record player: click to play or stop a record',
        playing: (title: string) => `Now playing: ${title}`,
        stopped: 'The record stops.'
    },
    drinks: {
        label: 'Drinks cart: make yourself something to drink',
        title: 'Something to drink?',
        intro: 'Pick one. It will wait for you on the side table.',
        brewing: (name: string) => `Making a ${name}...`,
        ready: (name: string) => `Your ${name} is on the side table.`
    },
    // Added to the room's description so screen readers know what Faye is up to.
    faye: {
        stand: 'Faye is standing by the armchair.',
        warm: 'Faye is warming her hands at the fire.',
        read: 'Faye is curled up in the armchair with a book.',
        sleep: 'Faye has fallen asleep in the armchair under the blanket.',
        away: 'Faye is out. Her scarf and bag are gone from the coat rack, and she left a note on the notebook.'
    } as Record<string, string>,
    note: {
        label: 'A note Faye left on the notebook',
        sign: 'Faye'
    },
    sound: {
        label: 'Room sounds',
        fire: 'Fire',
        rain: 'Rain',
        volume: 'Volume',
        rainOnly: 'Rain sounds only play when it is raining.'
    },
    weather: {
        clear: 'clear',
        rain: 'raining',
        snow: 'snowing'
    }
};
