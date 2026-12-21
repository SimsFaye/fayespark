// Which sprites in public/room/manifest.json can be clicked, and what they do.

export const notebookLinks = [
    { href: '/life', text: 'Life', note: 'Everyday notes' },
    { href: '/build', text: 'Build', note: 'Things I make' },
    { href: '/gallery', text: 'Gallery', note: 'Photos' },
    { href: '/tags', text: 'Tags', note: 'Browse by topic' },
    { href: '/about', text: 'About', note: 'Who I am' },
    { href: '/contact', text: 'Contact', note: 'Say hello' }
];

export const interactive: Record<string, 'notebook' | 'window'> = {
    notebook: 'notebook',
    window: 'window'
};

// Mobile: when the room is wider than the screen, start scrolled to this light.
export const focusLight = 'fireplace';
