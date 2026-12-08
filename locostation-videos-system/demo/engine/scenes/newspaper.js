// Newspaper reveal: the same paper engine as the document reveal, with the newspaper's own grammar —
// the page rises into frame, the camera travels down from the masthead to the story, and the page around the story is dimmed
// (spotlight) so a dense period page reads as one finding. Data as in document.js.
import DOC from './document.js';
const withDefaults = (sc) => { const p = sc.p; p.enter = { type: 'rise', dur: 1.3, ...(p.enter || {}) }; p.place = { w: 1080, rot: .01, ...(p.place || {}) }; return sc; };
export default {
  load(sc) { withDefaults(sc); },
  camera: DOC.camera, events: DOC.events, draw: DOC.draw,
};
