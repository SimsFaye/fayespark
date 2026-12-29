// Which sprites in public/room/manifest.json can be clicked, and what they do.

export const notebookLinks = [
    { href: '/life', text: 'Life', note: 'Everyday notes' },
    { href: '/build', text: 'Build', note: 'Things I make' },
    { href: '/gallery', text: 'Gallery', note: 'Photos' },
    { href: '/tags', text: 'Tags', note: 'Browse by topic' },
    { href: '/about', text: 'About', note: 'Who I am' },
    { href: '/contact', text: 'Contact', note: 'Say hello' }
];

export const interactive: Record<string, 'notebook' | 'window' | 'album' | 'bookshelf' | 'cart'> = {
    notebook: 'notebook',
    kotatsu_notebook: 'notebook', // the same notebook on the kotatsu in winter
    window: 'window',
    album: 'album',
    bookshelf: 'bookshelf',
    cart: 'cart'
};

// The locked album on the photo wall. photo_album stays private (Cloudflare Access asks friends to sign in);
// the homepage never calls its API.
export const albumHref = 'https://photos.fayespark.com/';

// Mobile: when the room is wider than the screen, start scrolled to this light.
export const focusLight = 'fireplace';
