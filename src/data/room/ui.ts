// All living-room UI text lives here so a Chinese version can be added later.
export const ui = {
    title: 'Fayespark',
    description: "Faye's little pixel living room. Come in, sit by the fire.",
    roomLabel: "Faye's living room: an armchair by the window, a fire in the fireplace, a plant, a rug and a small side table.",
    hint: 'Try the notebook on the table, or the window.',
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
    weather: {
        clear: 'clear',
        rain: 'raining',
        snow: 'snowing'
    }
};
