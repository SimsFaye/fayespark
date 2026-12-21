// Words for the photos on the photo wall, keyed by photo id.
// The id is the file name in pixel/photos/ (written by pixel/photos.py), without .png.
// Until real photos are added, the wall shows the generated sample-* scenes.
//
// caption:  handwritten note under the photo (optional)
// date:     shown under the caption, free text like 'Autumn 2026' (optional)
// original: path under public/ to a full photo, only for photos you are happy to show in full.
//           Leave it out to show only the pixel version (the default).

export type Photo = { caption?: string; date?: string; original?: string };

export const photos: Record<string, Photo> = {
    'sample-sea': { caption: 'The sea, just after sunset.' },
    'sample-mountains': { caption: 'Snow on the far peaks.' },
    'sample-forest': { caption: 'A walk in the woods.' },
    'sample-town': { caption: 'Lights coming on in town.' },
    'sample-field': { caption: 'Fields on the way home.' },
    'sample-snow': { caption: 'First snow.' },
    'sample-beach': { caption: 'Sand, sea and nobody else.' },
    'sample-flowers': { caption: 'Pink flowers by the road.' }
};
