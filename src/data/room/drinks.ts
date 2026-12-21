// The drinks cart menu, in this order. Ids match DRINKS in pixel/sprites/cart.py, which draws the cups
// and the brewing frames (and decides which drinks are hot). A drink missing there is left off the menu.
export const drinks = [
    { id: 'coffee', name: 'Black Coffee', note: 'Strong, no sugar.' },
    { id: 'latte', name: 'Latte', note: 'Espresso and warm milk.' },
    { id: 'tea', name: 'Green Tea', note: 'Light and grassy.' },
    { id: 'lemonade', name: 'Lemonade', note: 'Cold, with a straw.' }
];

// The cup stays on the side table for this visit only.
export const drinkKey = 'fayespark.room.drink';

// Hot drinks stop steaming after this long.
export const coolMinutes = 10;
