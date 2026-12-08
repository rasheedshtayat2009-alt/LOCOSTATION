// Scene registry: type name in film.json → module. Every module exports {draw(u, sc, cam)} and optionally load, camera, events.
// The fifteen components of the style + the montage used once at a turning point. "resolution" is the connections board with its end card.
import character from './character.js';
import footage from './footage.js';
import document from './document.js';
import newspaper from './newspaper.js';
import map from './map.js';
import timeline from './timeline.js';
import connections from './connections.js';
import verdict from './verdict.js';
import parallax from './parallax.js';
import reconstruction from './reconstruction.js';
import compare from './compare.js';
import typography from './typography.js';
import chapter from './chapter.js';
import montage from './montage.js';
import illustration from './illustration.js';
export const SCENES = { character, footage, document, newspaper, map, timeline, connections, verdict, parallax, reconstruction, compare, typography, chapter, montage, illustration, resolution: connections };
