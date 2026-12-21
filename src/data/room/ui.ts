// All living-room UI text lives here so a Chinese version can be added later.
export const ui = {
    title: 'Fayespark',
    description: "Faye's little pixel living room. Come in, sit by the fire.",
    roomLabel:
        "Faye's living room: an armchair by the window, a fire in the fireplace, a plant, a rug, a small side table, a wall of photos under warm string lights, and a low bookshelf with a record player on top.",
    hint: 'Try the notebook on the table, the window, the photos, the books, or the record player.',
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
