// The drinks cart menu, in this order. Ids match DRINKS in pixel/sprites/cart.py, which draws the cups
// and the brewing frames (and decides which drinks are hot). A drink missing there is left off the menu.
import type { SeasonId } from './seasons';

export type Drink = { id: string; name: string; note: string; season?: SeasonId };

export const drinks: Drink[] = [
    { id: 'coffee', name: 'Black Coffee', note: 'Strong, no sugar.' },
    { id: 'latte', name: 'Latte', note: 'Espresso and warm milk.' },
    { id: 'tea', name: 'Green Tea', note: 'Light and grassy.' },
    { id: 'lemonade', name: 'Lemonade', note: 'Cold, with a straw.' },
    { id: 'mulled_wine', name: 'Mulled Wine', note: 'Warm, spiced red wine.', season: 'winter' }
];

// The cup stays on the side table for this visit only.
export const drinkKey = 'fayespark.room.drink';

// Hot drinks stop steaming after this long.
export const coolMinutes = 10;
