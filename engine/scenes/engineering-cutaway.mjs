// engine/scenes/engineering-cutaway.mjs
// A labeled SCHEMATIC comparison of how tractive power reaches the wheel: steam reciprocating
// drive (real slider-crank kinematics, not a fake sinusoid) side-by-side with a diesel-electric
// drive (engine -> generator -> current -> traction motor -> wheel). Explicitly marked as
// illustrative/schematic throughout (on screen and in code), per the project's own rule: never
// present a generated diagram as if it were a measured drawing of one specific locomotive.
//
// params:
//   duration     seconds (required)
//   title        headline over both panels, e.g. "TRACTIVE POWER: TWO WAYS TO TURN A WHEEL"
//   leftLabel    caption under the steam panel (default provided)
//   rightLabel   caption under the diesel-electric panel (default provided)
import { pageTemplate, RUNTIME_HELPERS_SRC } from './_shared.mjs';

export function buildPage(params = {}) {
  const {
    duration = 10,
    title = 'TRACTIVE POWER: TWO WAYS TO TURN A WHEEL',
    leftLabel = 'STEAM — cylinder drives the wheel directly through a connecting rod and crank',
    rightLabel = 'DIESEL-ELECTRIC — the engine turns a generator; electric current turns a traction motor at the wheel',
  } = params;

  const bodyScript = `
${RUNTIME_HELPERS_SRC}
const canvas = document.getElementById('stage');
const ctx = canvas.getContext('2d');
window.DUR = ${JSON.stringify(duration)};
const TITLE = ${JSON.stringify(title)};
const LEFT_LABEL = ${JSON.stringify(leftLabel)};
const RIGHT_LABEL = ${JSON.stringify(rightLabel)};

const ROT_HZ = 0.35; // one wheel revolution per ~2.9s -- slow enough to read the linkage
const WHEEL_R = 150;
const CRANK_R = 62;   // crank-pin throw
const ROD_L = 260;    // connecting-rod length (> crank radius, as on a real engine)

function panelCenter(side) { return side === 'left' ? W * 0.27 : W * 0.73; }
const WHEEL_CY = 760;

// real slider-crank displacement (not a sinusoid stand-in): x = r*cos(theta) + sqrt(L^2 - (r*sin theta)^2)
function sliderCrankX(theta, r, L) {
  return r * Math.cos(theta) + Math.sqrt(Math.max(0, L * L - r * r * Math.sin(theta) * Math.sin(theta)));
}

function drawWheel(cx, cy, theta, driven) {
  ctx.save();
  ctx.lineWidth = 6;
  ctx.strokeStyle = COLORS.steelBlack;
  ctx.beginPath(); ctx.arc(cx, cy, WHEEL_R, 0, Math.PI * 2); ctx.stroke();
  ctx.lineWidth = 3;
  ctx.strokeStyle = COLORS.industrialGray;
  for (let i = 0; i < 5; i++) {
    const a = theta + i * (Math.PI * 2 / 5);
    ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(cx + Math.cos(a) * WHEEL_R * 0.92, cy + Math.sin(a) * WHEEL_R * 0.92); ctx.stroke();
  }
  ctx.fillStyle = driven ? COLORS.warmCopper : COLORS.industrialGray;
  ctx.beginPath(); ctx.arc(cx, cy, 10, 0, Math.PI * 2); ctx.fill();
  ctx.restore();
}

function drawSteamPanel(t) {
  const cx = panelCenter('left');
  const theta = t * ROT_HZ * Math.PI * 2;
  // crank pin position (offset below wheel centre, as on a real driver)
  const crankCx = cx, crankCy = WHEEL_CY;
  const pinX = crankCx + Math.cos(theta) * CRANK_R;
  const pinY = crankCy + Math.sin(theta) * CRANK_R * 0.0 + Math.sin(theta) * 0 ; // pin travels in the wheel's own plane (drawn as the crank circle below)
  // draw crank offset downward so the rod reads left-to-right like a real driver + main rod
  const crankYOff = 0;
  const pinPX = crankCx + Math.cos(theta) * CRANK_R;
  const pinPY = crankCy + Math.sin(theta) * CRANK_R;

  drawWheel(cx, WHEEL_CY, theta, true);

  // cylinder: horizontal, to the left of the wheel, at the crank's mean height
  const cylCy = WHEEL_CY;
  const cylRight = cx - WHEEL_R - 40;
  const cylLeft = cylRight - 230;
  const pistonTravel = sliderCrankX(theta, CRANK_R, ROD_L) - ROD_L; // 0 at theta=0, negative-ish range
  const pistonX = cylLeft + 40 + (pistonTravel + CRANK_R); // keep within cylinder bounds

  ctx.save();
  ctx.strokeStyle = COLORS.steelBlack; ctx.lineWidth = 5;
  ctx.strokeRect(cylLeft, cylCy - 46, cylRight - cylLeft, 92);
  // piston
  ctx.fillStyle = COLORS.warmCopper;
  ctx.fillRect(pistonX - 16, cylCy - 40, 32, 80);
  // piston rod to crosshead
  ctx.strokeStyle = COLORS.industrialGray; ctx.lineWidth = 6;
  ctx.beginPath(); ctx.moveTo(pistonX + 16, cylCy); ctx.lineTo(cylRight + 18, cylCy); ctx.stroke();
  // connecting rod: crosshead -> crank pin
  ctx.strokeStyle = COLORS.steelBlack; ctx.lineWidth = 8;
  ctx.beginPath(); ctx.moveTo(cylRight + 18, cylCy); ctx.lineTo(pinPX, pinPY); ctx.stroke();
  // crank pin
  ctx.fillStyle = COLORS.rustAccent;
  ctx.beginPath(); ctx.arc(pinPX, pinPY, 9, 0, Math.PI * 2); ctx.fill();
  ctx.restore();

  // exhaust puffs, timed to each stroke end (restrained: a handful of soft fading circles)
  for (let k = 0; k < 4; k++) {
    const puffT = (t - k * (1 / ROT_HZ) * 0.5) ;
    const cyc = puffT % (1 / ROT_HZ);
    if (cyc < 0 || cyc > 0.5) continue;
    const age = cyc / 0.5;
    ctx.save();
    ctx.globalAlpha = (1 - age) * 0.35;
    ctx.fillStyle = COLORS.industrialGray;
    const px = cylLeft - 10 - age * 50, py = cylCy - 60 - age * 90;
    ctx.beginPath(); ctx.arc(px, py, 18 + age * 40, 0, Math.PI * 2); ctx.fill();
    ctx.restore();
  }
}

function drawDieselPanel(t) {
  const cx = panelCenter('right');
  const theta = t * ROT_HZ * Math.PI * 2;
  drawWheel(cx, WHEEL_CY, theta, true);

  // traction motor at the axle
  ctx.save();
  ctx.fillStyle = COLORS.industrialGray;
  ctx.beginPath(); ctx.arc(cx, WHEEL_CY, 38, 0, Math.PI * 2); ctx.fill();
  ctx.strokeStyle = COLORS.warmCopper; ctx.lineWidth = 4;
  ctx.beginPath(); ctx.moveTo(cx, WHEEL_CY); ctx.lineTo(cx + Math.cos(theta) * 30, WHEEL_CY + Math.sin(theta) * 30); ctx.stroke();
  ctx.restore();
  ctx.font = '500 20px ' + FONTS.mono;
  ctx.fillStyle = COLORS.industrialGray;
  ctx.textAlign = 'center';
  ctx.fillText('TRACTION MOTOR', cx, WHEEL_CY + WHEEL_R + 46);

  // generator block, up and to the left
  const genCx = cx - 210, genCy = WHEEL_CY - 230;
  ctx.save();
  ctx.strokeStyle = COLORS.steelBlack; ctx.lineWidth = 5;
  ctx.strokeRect(genCx - 70, genCy - 50, 140, 100);
  ctx.restore();
  ctx.fillStyle = COLORS.steelBlack;
  ctx.font = '500 20px ' + FONTS.mono;
  ctx.fillText('GENERATOR', genCx, genCy + 80);

  // diesel engine block, above the generator
  const engCx = genCx, engCy = genCy - 190;
  ctx.save();
  ctx.strokeStyle = COLORS.steelBlack; ctx.lineWidth = 5;
  ctx.strokeRect(engCx - 90, engCy - 55, 180, 110);
  // cylinder bank ticks on top, lightly animated (firing order impression, not literal timing)
  for (let i = 0; i < 6; i++) {
    const fx = engCx - 75 + i * 30;
    const fire = (Math.sin(theta * 3 + i * 1.3) + 1) / 2;
    ctx.fillStyle = fire > 0.75 ? COLORS.rustAccent : COLORS.industrialGray;
    ctx.fillRect(fx, engCy - 70, 16, 16);
  }
  ctx.restore();
  ctx.fillStyle = COLORS.steelBlack;
  ctx.font = '500 20px ' + FONTS.mono;
  ctx.fillText('DIESEL ENGINE (PRIME MOVER)', engCx, engCy - 80);

  // mechanical link: engine shaft -> generator
  ctx.save();
  ctx.strokeStyle = COLORS.industrialGray; ctx.lineWidth = 8;
  ctx.beginPath(); ctx.moveTo(engCx, engCy + 55); ctx.lineTo(genCx, genCy - 50); ctx.stroke();
  ctx.restore();

  // electric current: generator -> traction motor, drawn as an animated dashed line ("marching ants")
  ctx.save();
  ctx.strokeStyle = COLORS.warmCopper;
  ctx.lineWidth = 5;
  ctx.setLineDash([14, 10]);
  ctx.lineDashOffset = -t * 90;
  ctx.beginPath();
  ctx.moveTo(genCx + 70, genCy + 10);
  ctx.lineTo(genCx + 70, WHEEL_CY - 120);
  ctx.lineTo(cx, WHEEL_CY - 120);
  ctx.lineTo(cx, WHEEL_CY - 40);
  ctx.stroke();
  ctx.restore();
  ctx.fillStyle = COLORS.warmCopper;
  ctx.font = '500 18px ' + FONTS.mono;
  ctx.fillText('ELECTRIC CURRENT', genCx + 150, genCy + 180);
}

function wrapText(text, maxWidth, font) {
  ctx.font = font;
  const words = String(text).split(' ');
  const lines = []; let line = '';
  for (const w of words) {
    const test = line ? line + ' ' + w : w;
    if (ctx.measureText(test).width > maxWidth && line) { lines.push(line); line = w; }
    else line = test;
  }
  if (line) lines.push(line);
  return lines;
}

window.render = function render(t) {
  ctx.fillStyle = COLORS.historicalIvory;
  ctx.fillRect(0, 0, W, H);

  // header
  ctx.textAlign = 'center';
  ctx.fillStyle = COLORS.steelBlack;
  fitFontSize(ctx, TITLE, W - 200, 44, FONTS.title, '600');
  ctx.fillText(TITLE, W / 2, 110);
  ctx.fillStyle = COLORS.industrialGray;
  ctx.font = '500 22px ' + FONTS.mono;
  ctx.fillText('SCHEMATIC — FOR ILLUSTRATION, NOT A MEASURED DRAWING OF ONE LOCOMOTIVE', W / 2, 150);

  // centre divider
  ctx.strokeStyle = COLORS.warmCopper; ctx.lineWidth = 3;
  ctx.beginPath(); ctx.moveTo(W / 2, 190); ctx.lineTo(W / 2, 950); ctx.stroke();

  // ground line under both panels
  ctx.strokeStyle = COLORS.industrialGray; ctx.lineWidth = 4;
  ctx.beginPath(); ctx.moveTo(60, WHEEL_CY + WHEEL_R); ctx.lineTo(W - 60, WHEEL_CY + WHEEL_R); ctx.stroke();

  const settle = easeOut(seg(t, 0, 1.2)); // panels fade/settle in on entry, then run continuously
  ctx.save(); ctx.globalAlpha = settle;
  drawSteamPanel(t);
  drawDieselPanel(t);
  ctx.restore();

  // bottom captions, wrapped, Inter (informational copy, not a technical label). Shrinks font
  // size (down to a floor) when either label wraps to more lines than fit between the caption
  // top and the frame's bottom edge -- found via real testing: a caption long enough to wrap to
  // 4+ lines ran its later lines off the bottom of the frame entirely, and this block's fixed
  // 24px/32px-line-height sizing had no check against the actual available vertical space.
  ctx.textAlign = 'left';
  ctx.fillStyle = COLORS.steelBlack;
  const CAPTION_TOP = 1000, CAPTION_BOTTOM = H - 24;
  let bodySize = 24, lineH = 32, leftLines, rightLines;
  while (true) {
    const bodyFont = '500 ' + bodySize + 'px ' + FONTS.body;
    leftLines = wrapText(LEFT_LABEL, W / 2 - 160, bodyFont);
    rightLines = wrapText(RIGHT_LABEL, W / 2 - 160, bodyFont);
    const maxLines = Math.max(leftLines.length, rightLines.length);
    if (CAPTION_TOP + (maxLines - 1) * lineH <= CAPTION_BOTTOM || bodySize <= 15) break;
    bodySize -= 1;
    lineH = Math.round(bodySize * 1.333);
  }
  ctx.font = '500 ' + bodySize + 'px ' + FONTS.body;
  leftLines.forEach((ln, i) => ctx.fillText(ln, 80, CAPTION_TOP + i * lineH));
  rightLines.forEach((ln, i) => ctx.fillText(ln, W / 2 + 80, CAPTION_TOP + i * lineH));

  drawGrain(ctx, t, 0.03);
};

window.TEXTS = function TEXTS(t) {
  return [
    { id: 'title', text: TITLE, x0: 0, y0: 80, x1: W, y1: 160 },
    { id: 'left', text: LEFT_LABEL, x0: 80, y0: 990, x1: W / 2 - 80, y1: H - 10 },
    { id: 'right', text: RIGHT_LABEL, x0: W / 2 + 80, y0: 990, x1: W - 80, y1: H - 10 },
  ];
};

window.READY = true;
`;

  return pageTemplate({ title: 'engineering-cutaway', bodyScript });
}
