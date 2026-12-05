// engine/scenes/mechanical-cutaway.mjs
// A single-mechanism cutaway view, same register as engineering-cutaway.mjs's steam-side panel:
// real slider-crank kinematics (not an arbitrary sinusoid stand-in) driving a wheel, cylinder,
// piston and connecting rod, with labeled component call-outs animating in one at a time.
// Same honest-schematic disclaimer discipline as engineering-cutaway.mjs.
//
// params:
//   duration        seconds (required)
//   title           headline, e.g. "STEAM CYLINDER DRIVE — CUTAWAY"
//   componentLabels [{label, x, y}] normalized 0-1 coords for each call-out's anchor point
//                   (optional; if omitted, sensible defaults are used for wheel/piston/rod/cylinder)
import { pageTemplate, RUNTIME_HELPERS_SRC } from './_shared.mjs';

export function buildPage(params = {}) {
  const {
    duration = 10,
    title = 'STEAM CYLINDER DRIVE — CUTAWAY',
    componentLabels = [],
  } = params;

  const bodyScript = `
${RUNTIME_HELPERS_SRC}
const canvas = document.getElementById('stage');
const ctx = canvas.getContext('2d');
window.DUR = ${JSON.stringify(duration)};
const TITLE = ${JSON.stringify(title)};
const LABELS_N = ${JSON.stringify(componentLabels)};

const ROT_HZ = 0.3; // one wheel revolution per ~3.3s -- slow enough to read the linkage
const WHEEL_R = 220;
const CRANK_R = 92;
const ROD_L = 380;
const CX = W / 2 + 140, CY = 640;

// real slider-crank displacement (not a sinusoid stand-in): x = r*cos(theta) + sqrt(L^2 - (r*sin theta)^2)
function sliderCrankX(theta, r, L) {
  return r * Math.cos(theta) + Math.sqrt(Math.max(0, L * L - r * r * Math.sin(theta) * Math.sin(theta)));
}

// default call-out anchors (normalized 0-1), used only if params gave none
const DEFAULT_LABELS = [
  { label: 'DRIVING WHEEL', x: (CX) / W, y: (CY - WHEEL_R * 0.55) / H },
  { label: 'CRANK PIN', x: (CX + CRANK_R) / W, y: (CY) / H },
  { label: 'CONNECTING ROD', x: (CX - ROD_L * 0.4) / W, y: (CY) / H },
  { label: 'PISTON', x: (CX - ROD_L - 60) / W, y: (CY) / H },
  { label: 'CYLINDER', x: (CX - ROD_L - 170) / W, y: (CY - 50) / H },
];
const LABELS = LABELS_N.length ? LABELS_N : DEFAULT_LABELS;

// Call-out labels are text-align 'center' on the anchor point by default, which runs a long
// label off the frame edge when its anchor sits near x=0 or x=W (found via real testing: a label
// anchored at x=0.95 ran its tail off the right edge of the frame with no clamping of any kind).
// Flips to left/right alignment, clamped to a margin, when centering would overflow either edge.
const LABEL_FONT = '500 22px ' + FONTS.body;
function labelPlacement(lab, ax) {
  ctx.font = LABEL_FONT;
  const textW = ctx.measureText(lab.label).width;
  const MARGIN = 16;
  if (ax - textW / 2 < MARGIN) return { align: 'left', x: MARGIN };
  if (ax + textW / 2 > W - MARGIN) return { align: 'right', x: W - MARGIN };
  return { align: 'center', x: ax };
}

function drawWheel(theta) {
  ctx.save();
  ctx.lineWidth = 8;
  ctx.strokeStyle = COLORS.steelBlack;
  ctx.beginPath(); ctx.arc(CX, CY, WHEEL_R, 0, Math.PI * 2); ctx.stroke();
  ctx.lineWidth = 4;
  ctx.strokeStyle = COLORS.industrialGray;
  for (let i = 0; i < 6; i++) {
    const a = theta + i * (Math.PI * 2 / 6);
    ctx.beginPath(); ctx.moveTo(CX, CY); ctx.lineTo(CX + Math.cos(a) * WHEEL_R * 0.92, CY + Math.sin(a) * WHEEL_R * 0.92); ctx.stroke();
  }
  ctx.fillStyle = COLORS.warmCopper;
  ctx.beginPath(); ctx.arc(CX, CY, 14, 0, Math.PI * 2); ctx.fill();
  ctx.restore();
}

function drawMechanism(t) {
  const theta = t * ROT_HZ * Math.PI * 2;
  drawWheel(theta);

  const pinX = CX + Math.cos(theta) * CRANK_R;
  const pinY = CY + Math.sin(theta) * CRANK_R;

  // cylinder: horizontal, to the left of the wheel
  const cylCy = CY;
  const cylRight = CX - WHEEL_R - 60;
  const cylLeft = cylRight - 300;
  const pistonTravel = sliderCrankX(theta, CRANK_R, ROD_L) - ROD_L;
  const pistonX = cylLeft + 60 + (pistonTravel + CRANK_R);

  ctx.save();
  ctx.strokeStyle = COLORS.steelBlack; ctx.lineWidth = 6;
  ctx.strokeRect(cylLeft, cylCy - 58, cylRight - cylLeft, 116);
  // piston
  ctx.fillStyle = COLORS.warmCopper;
  ctx.fillRect(pistonX - 20, cylCy - 50, 40, 100);
  // piston rod to crosshead
  ctx.strokeStyle = COLORS.industrialGray; ctx.lineWidth = 8;
  ctx.beginPath(); ctx.moveTo(pistonX + 20, cylCy); ctx.lineTo(cylRight + 24, cylCy); ctx.stroke();
  // connecting rod: crosshead -> crank pin
  ctx.strokeStyle = COLORS.steelBlack; ctx.lineWidth = 10;
  ctx.beginPath(); ctx.moveTo(cylRight + 24, cylCy); ctx.lineTo(pinX, pinY); ctx.stroke();
  // crank pin
  ctx.fillStyle = COLORS.rustAccent;
  ctx.beginPath(); ctx.arc(pinX, pinY, 11, 0, Math.PI * 2); ctx.fill();
  ctx.restore();

  // exhaust puffs timed to stroke ends (restrained)
  for (let k = 0; k < 4; k++) {
    const cyc = (t - k * (1 / ROT_HZ) * 0.5) % (1 / ROT_HZ);
    if (cyc < 0 || cyc > 0.5) continue;
    const age = cyc / 0.5;
    ctx.save();
    ctx.globalAlpha = (1 - age) * 0.3;
    ctx.fillStyle = COLORS.industrialGray;
    ctx.beginPath(); ctx.arc(cylLeft - 10 - age * 50, cylCy - 80 - age * 100, 20 + age * 44, 0, Math.PI * 2); ctx.fill();
    ctx.restore();
  }
}

const MECH_T0 = 0.0;
const LABEL_T0 = 1.0, LABEL_GAP = 0.6, LABEL_D = 0.5;

window.render = function render(t) {
  ctx.fillStyle = COLORS.historicalIvory;
  ctx.fillRect(0, 0, W, H);

  ctx.textAlign = 'center';
  ctx.fillStyle = COLORS.steelBlack;
  fitFontSize(ctx, TITLE, W - 200, 44, FONTS.title, '600');
  ctx.fillText(TITLE, W / 2, 110);
  ctx.fillStyle = COLORS.industrialGray;
  ctx.font = '500 22px ' + FONTS.mono;
  ctx.fillText('SCHEMATIC — FOR ILLUSTRATION, NOT A MEASURED DRAWING OF ONE LOCOMOTIVE', W / 2, 150);

  // ground line
  ctx.strokeStyle = COLORS.industrialGray; ctx.lineWidth = 4;
  ctx.beginPath(); ctx.moveTo(60, CY + WHEEL_R); ctx.lineTo(W - 60, CY + WHEEL_R); ctx.stroke();

  const settle = easeOut(seg(t, 0, 1.0));
  ctx.save(); ctx.globalAlpha = settle;
  drawMechanism(t);
  ctx.restore();

  // sequential component call-outs
  LABELS.forEach((lab, i) => {
    const t0 = LABEL_T0 + i * LABEL_GAP;
    const p = easeOut(seg(t, t0, t0 + LABEL_D));
    if (p <= 0) return;
    const ax = lab.x * W, ay = lab.y * H;
    const labelY = ay - 80 - (i % 2) * 36;
    const ly = lerp(ay, labelY, p);
    ctx.save();
    ctx.globalAlpha = p;
    ctx.strokeStyle = COLORS.rustAccent;
    ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(ax, ay); ctx.lineTo(ax, ly); ctx.stroke();
    ctx.fillStyle = COLORS.rustAccent;
    ctx.beginPath(); ctx.arc(ax, ay, 5, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = COLORS.steelBlack;
    ctx.font = LABEL_FONT;
    const placement = labelPlacement(lab, ax);
    ctx.textAlign = placement.align;
    ctx.fillText(lab.label, placement.x, ly - 10);
    ctx.restore();
  });

  drawGrain(ctx, t, 0.03);
};

window.TEXTS = function TEXTS(t) {
  const out = [{ id: 'title', text: TITLE, x0: 0, y0: 80, x1: W, y1: 160 }];
  LABELS.forEach((lab, i) => {
    const t0 = LABEL_T0 + i * LABEL_GAP;
    if (t >= t0 + LABEL_D) {
      const ax = lab.x * W, ay = lab.y * H;
      const labelY = ay - 80 - (i % 2) * 36;
      ctx.font = LABEL_FONT;
      const textW = ctx.measureText(lab.label).width;
      const placement = labelPlacement(lab, ax);
      const x0 = placement.align === 'left' ? placement.x : placement.align === 'right' ? placement.x - textW : placement.x - textW / 2;
      out.push({ id: 'lab' + i, text: lab.label, x0, y0: labelY - 30, x1: x0 + textW, y1: labelY + 10 });
    }
  });
  return out;
};

window.READY = true;
`;

  return pageTemplate({ title: 'mechanical-cutaway', bodyScript });
}
