// engine/scenes/mechanical-operating-cycle.mjs
// Visualizes one repeating mechanical cycle as a circular/radial diagram: the cycle's steps are
// laid out as equal arcs around a ring, a position indicator sweeps continuously around it in
// real time, and whichever step it is currently inside is highlighted with its label promoted to
// a large readout. Loops convincingly within `duration` (the sweep period divides evenly into the
// step count, so it reads as one clean repeating cycle, not an arbitrary spin).
// Same honest-schematic disclaimer discipline as engineering-cutaway.mjs / mechanical-cutaway.mjs.
//
// params:
//   duration    seconds (required)
//   title       headline, e.g. "STEAM CYLINDER OPERATING CYCLE"
//   cycleLabel  smaller label under the title, e.g. "ONE FULL REVOLUTION, SCHEMATIC"
//   stepLabels  [string] ordered step names around the cycle (required, >=2), e.g.
//               ["INTAKE", "EXPANSION", "EXHAUST", "COMPRESSION"]
import { pageTemplate, RUNTIME_HELPERS_SRC } from './_shared.mjs';

export function buildPage(params = {}) {
  const {
    duration = 8,
    title = 'OPERATING CYCLE',
    cycleLabel = 'ONE FULL CYCLE, SCHEMATIC',
    stepLabels = [],
  } = params;
  if (!stepLabels.length) throw new Error('mechanical-operating-cycle: params.stepLabels must have at least one entry');

  const bodyScript = `
${RUNTIME_HELPERS_SRC}
const canvas = document.getElementById('stage');
const ctx = canvas.getContext('2d');
window.DUR = ${JSON.stringify(duration)};
const TITLE = ${JSON.stringify(title)};
const CYCLE_LABEL = ${JSON.stringify(cycleLabel)};
const STEPS = ${JSON.stringify(stepLabels)};

const CX = W / 2, CY = H / 2 + 40;
const RING_R = 300;
const N = STEPS.length;
const STEP_ARC = (Math.PI * 2) / N;

// One full lap over the available play time (minus a short settle-in at the start), so the ring
// completes a whole number of laps and loops cleanly rather than stopping mid-sweep.
const SETTLE_D = 0.6;
const LAP_PERIOD = Math.max(1.5, (window.DUR - SETTLE_D) / Math.max(1, Math.round((window.DUR - SETTLE_D) / 3.0)));

function currentStepIndex(theta) {
  // Step 0's wedge is drawn starting at -PI/2 (12 o'clock), not 0 (3 o'clock) -- apply the same
  // offset here so the highlighted wedge and readout always match where the indicator points.
  const shifted = theta + Math.PI / 2;
  const norm = ((shifted % (Math.PI * 2)) + Math.PI * 2) % (Math.PI * 2);
  return Math.floor(norm / STEP_ARC) % N;
}

function drawRing(theta, settle) {
  // base ring
  ctx.save();
  ctx.globalAlpha = settle;
  ctx.strokeStyle = COLORS.industrialGray;
  ctx.lineWidth = 3;
  ctx.beginPath(); ctx.arc(CX, CY, RING_R, 0, Math.PI * 2); ctx.stroke();

  const activeIdx = currentStepIndex(theta);

  // step wedges + dividers + labels
  for (let i = 0; i < N; i++) {
    const a0 = -Math.PI / 2 + i * STEP_ARC;
    const a1 = a0 + STEP_ARC;
    const isActive = i === activeIdx;

    ctx.save();
    ctx.beginPath();
    ctx.moveTo(CX, CY);
    ctx.arc(CX, CY, RING_R, a0, a1);
    ctx.closePath();
    ctx.fillStyle = isActive ? COLORS.warmCopper : COLORS.historicalIvory;
    ctx.globalAlpha = (isActive ? 0.85 : 0.0);
    ctx.fill();
    ctx.restore();

    // divider line
    ctx.save();
    ctx.strokeStyle = COLORS.industrialGray;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(CX, CY);
    ctx.lineTo(CX + Math.cos(a0) * RING_R, CY + Math.sin(a0) * RING_R);
    ctx.stroke();
    ctx.restore();

    // step label, around the outside of the ring
    const mid = (a0 + a1) / 2;
    const lx = CX + Math.cos(mid) * (RING_R + 60);
    const ly = CY + Math.sin(mid) * (RING_R + 60);
    ctx.save();
    ctx.globalAlpha = isActive ? 1.0 : 0.55;
    ctx.fillStyle = COLORS.steelBlack;
    ctx.font = (isActive ? '600 24px ' : '500 20px ') + FONTS.mono;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(STEPS[i].toUpperCase(), lx, ly);
    ctx.restore();
  }
  ctx.restore();

  // position indicator (sweeping marker)
  ctx.save();
  ctx.globalAlpha = settle;
  const px = CX + Math.cos(theta) * RING_R;
  const py = CY + Math.sin(theta) * RING_R;
  ctx.strokeStyle = COLORS.rustAccent;
  ctx.lineWidth = 4;
  ctx.beginPath(); ctx.moveTo(CX, CY); ctx.lineTo(px, py); ctx.stroke();
  ctx.fillStyle = COLORS.rustAccent;
  ctx.beginPath(); ctx.arc(px, py, 12, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = COLORS.steelBlack;
  ctx.beginPath(); ctx.arc(CX, CY, 8, 0, Math.PI * 2); ctx.fill();
  ctx.restore();

  return activeIdx;
}

window.render = function render(t) {
  ctx.fillStyle = COLORS.historicalIvory;
  ctx.fillRect(0, 0, W, H);

  ctx.textAlign = 'center';
  ctx.fillStyle = COLORS.steelBlack;
  ctx.font = '600 44px ' + FONTS.title;
  ctx.fillText(TITLE, W / 2, 100);
  ctx.fillStyle = COLORS.industrialGray;
  ctx.font = '500 22px ' + FONTS.mono;
  ctx.fillText('SCHEMATIC — ' + CYCLE_LABEL.toUpperCase(), W / 2, 136);

  const settle = easeOut(seg(t, 0, SETTLE_D));
  const sweepT = Math.max(0, t - SETTLE_D);
  const theta = -Math.PI / 2 + (sweepT / LAP_PERIOD) * Math.PI * 2;

  const activeIdx = drawRing(theta, settle);

  // large current-step readout, bottom of frame
  ctx.save();
  ctx.globalAlpha = settle;
  ctx.textAlign = 'center';
  ctx.fillStyle = COLORS.industrialGray;
  ctx.font = '500 20px ' + FONTS.mono;
  ctx.fillText('CURRENT STEP', W / 2, H - 100);
  ctx.fillStyle = COLORS.steelBlack;
  ctx.font = '600 40px ' + FONTS.title;
  ctx.fillText(STEPS[activeIdx].toUpperCase(), W / 2, H - 56);
  ctx.restore();

  drawGrain(ctx, t, 0.03);
};

window.TEXTS = function TEXTS(t) {
  const out = [
    { id: 'title', text: TITLE, x0: 0, y0: 70, x1: W, y1: 150 },
    { id: 'readout', text: 'step readout', x0: W / 2 - 300, y0: H - 130, x1: W / 2 + 300, y1: H - 30 },
  ];
  STEPS.forEach((label, i) => {
    // approximate outer-label boxes for QC purposes (step labels orbit the ring)
    const mid = -Math.PI / 2 + i * STEP_ARC + STEP_ARC / 2;
    const lx = CX + Math.cos(mid) * (RING_R + 60);
    const ly = CY + Math.sin(mid) * (RING_R + 60);
    out.push({ id: 'step' + i, text: label, x0: lx - 110, y0: ly - 20, x1: lx + 110, y1: ly + 20 });
  });
  return out;
};

window.READY = true;
`;

  return pageTemplate({ title: 'mechanical-operating-cycle', bodyScript });
}
