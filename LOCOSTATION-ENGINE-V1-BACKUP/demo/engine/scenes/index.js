// Scene registry — the type names used in edit.json / film.json map here. See STYLE.md §11 for the full twelve-family
// plan; this milestone ships the six families needed for the style frames plus chapter cards for the demo's bookends.
import chapter from './chapter.js';
import footage from './footage.js';
import photograph from './photograph.js';
import locomotive from './locomotive.js';
import document from './document.js';
import map from './map.js';
import mechanism from './mechanism.js';

export const SCENES = { chapter, footage, photograph, locomotive, document, map, mechanism };
