// 2D Engineering HUD: 58px mobile hero metrics, <=1110px dimension bars, 35% safe-zone word-for-word karaoke
import * as THREE from 'three';
import { clamp, seg, eo } from '/core/lib.js';
import { CALLOUTS, DIMENSION_CUES } from './timeline.js';
import { KARAOKE_CHUNKS } from './karaoke.js';

const FONT_SANS = '"Inter", "Segoe UI", "DejaVu Sans", Arial, sans-serif';
const FONT_MONO = '"JetBrains Mono", "Consolas", "DejaVu Sans Mono", monospace';

export function projectToScreen(obj, camera, w, h) {
  const v = new THREE.Vector3();
  obj.getWorldPosition(v);
  v.project(camera);
  return {
    x: (v.x * 0.5 + 0.5) * w,
    y: (-v.y * 0.5 + 0.5) * h,
    visible: v.z < 1.0,
  };
}

function drawRoundedRect(ctx, x, y, w, h, r) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.lineTo(x + w - r, y);
  ctx.quadraticCurveTo(x + w, y, x + w, y + r);
  ctx.lineTo(x + w, y + h - r);
  ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
  ctx.lineTo(x + r, y + h);
  ctx.quadraticCurveTo(x, y + h, x, y + h - r);
  ctx.lineTo(x, y + r);
  ctx.quadraticCurveTo(x, y, x + r, y);
  ctx.closePath();
}

export function drawOverlay(ctx, t, camera, anchors, w, h, clampLbf, cableLbs) {
  ctx.clearRect(0, 0, w, h);
  const texts = [];

  // Subtle top disclosure + live clamp/cable load readout
  ctx.save();
  ctx.font = `600 18px ${FONT_MONO}`;
  ctx.fillStyle = 'rgba(241, 239, 233, 0.54)';
  ctx.textAlign = 'left';
  ctx.textBaseline = 'top';
  ctx.fillText('EXPLODED TEARDOWN · PARAMETRIC MODEL', 64, 140);
  texts.push({
    id: 'hdr_model',
    text: 'EXPLODED TEARDOWN · PARAMETRIC MODEL',
    x0: 64, y0: 140, x1: 540, y1: 166, pass: true,
  });

  const statStr = clampLbf > 100
    ? `CLAMP ${Math.round(clampLbf).toLocaleString()} LBS`
    : `CABLE ${Math.round(cableLbs).toLocaleString()} LBS`;
  ctx.font = `700 22px ${FONT_MONO}`;
  ctx.textAlign = 'right';
  ctx.fillStyle = clampLbf > 100 ? '#ff6b3d' : (cableLbs < 100 ? '#f6be45' : '#6ee7b7');
  ctx.fillText(statStr, w - 64, 138);
  texts.push({
    id: 'live_stat',
    text: statStr,
    x0: w - 340, y0: 138, x1: w - 64, y1: 168, pass: true,
  });
  ctx.restore();

  // 1. World-anchored callouts with strict 58px bold numeric metrics
  for (const c of CALLOUTS) {
    if (t < c.t0 || t > c.t1) continue;
    const fadeIn = eo(seg(t, c.t0, c.t0 + 0.28));
    const fadeOut = 1 - seg(t, c.t1 - 0.20, c.t1);
    const alpha = clamp(Math.min(fadeIn, fadeOut), 0, 1);

    const pt = projectToScreen(anchors[c.anchor], camera, w, h);
    const cardW = 680;
    const cardH = 148;
    const cardX = c.colX;
    const cardY = c.colY;

    ctx.save();
    ctx.globalAlpha = alpha;

    if (pt.visible) {
      const targetX = clamp(pt.x, 70, w - 70);
      const targetY = clamp(pt.y, 380, 1110);
      const elbowX = cardX + cardW * 0.45;
      const elbowY = cardY + cardH + 20;

      ctx.strokeStyle = '#ff6b3d';
      ctx.lineWidth = 2.8;
      ctx.beginPath();
      ctx.moveTo(cardX + 42, cardY + cardH);
      ctx.lineTo(elbowX, elbowY);
      ctx.lineTo(targetX, targetY);
      ctx.stroke();

      ctx.fillStyle = '#ff6b3d';
      ctx.beginPath();
      ctx.arc(targetX, targetY, 7, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = '#f1efe9';
      ctx.lineWidth = 2;
      ctx.stroke();
    }

    const slideOffset = (1 - fadeIn) * 14;
    ctx.fillStyle = 'rgba(13, 14, 16, 0.90)';
    drawRoundedRect(ctx, cardX - slideOffset, cardY, cardW, cardH, 12);
    ctx.fill();
    ctx.strokeStyle = 'rgba(241, 239, 233, 0.20)';
    ctx.lineWidth = 1.6;
    ctx.stroke();

    ctx.fillStyle = '#ff6b3d';
    ctx.font = `700 22px ${FONT_MONO}`;
    ctx.textAlign = 'left';
    ctx.textBaseline = 'top';
    ctx.fillText(c.index, cardX + 22 - slideOffset, cardY + 16);

    ctx.fillStyle = 'rgba(241, 239, 233, 0.88)';
    ctx.font = `700 24px ${FONT_SANS}`;
    ctx.fillText(c.title, cardX + 68 - slideOffset, cardY + 14);

    // Mandatory 58px bold numeric hero metric for mobile phone legibility
    ctx.fillStyle = c.id === 'c5' ? '#6ee7b7' : '#ff6b3d';
    ctx.font = `800 58px ${FONT_SANS}`;
    ctx.fillText(c.metric, cardX + 22 - slideOffset, cardY + 46);

    ctx.fillStyle = 'rgba(241, 239, 233, 0.72)';
    ctx.font = `600 20px ${FONT_MONO}`;
    ctx.fillText(c.spec, cardX + 24 - slideOffset, cardY + 114);

    ctx.restore();

    texts.push({
      id: `callout_${c.id}`,
      text: `${c.index} ${c.metric} ${c.title}`,
      x0: cardX, y0: cardY, x1: cardX + cardW, y1: cardY + cardH,
    });
  }

  // 2. Perspective dimension bar clamped strictly <= 1110px (safe above y=1248 karaoke)
  for (const d of DIMENSION_CUES) {
    if (t < d.t0 || t > d.t1) continue;
    const grow = eo(seg(t, d.t0, d.t0 + 0.38));
    const fadeOut = 1 - seg(t, d.t1 - 0.20, d.t1);
    const alpha = clamp(Math.min(grow, fadeOut), 0, 1);

    const pL = projectToScreen(anchors.plugLeft, camera, w, h);
    const pR = projectToScreen(anchors.plugRight, camera, w, h);
    if (!pL.visible || !pR.visible) continue;

    const x1 = clamp(pL.x, 86, w - 86);
    const y1 = clamp(pL.y + 10, 420, 1085);
    const x2 = clamp(lerp(x1, pR.x, grow), 86, w - 86);
    const y2 = clamp(lerp(y1, pR.y + 10, grow), 420, 1085);

    ctx.save();
    ctx.globalAlpha = alpha;
    ctx.strokeStyle = '#ff6b3d';
    ctx.lineWidth = 2.8;
    ctx.beginPath();
    ctx.moveTo(x1, y1 - 12);
    ctx.lineTo(x1, y1 + 12);
    ctx.moveTo(x1, y1);
    ctx.lineTo(x2, y2);
    ctx.moveTo(x2, y2 - 12);
    ctx.lineTo(x2, y2 + 12);
    ctx.stroke();

    const midX = (x1 + x2) / 2;
    const midY = (y1 + y2) / 2;
    ctx.font = `700 21px ${FONT_MONO}`;
    const tw = ctx.measureText(d.label).width + 28;
    ctx.fillStyle = 'rgba(13, 14, 16, 0.92)';
    drawRoundedRect(ctx, midX - tw / 2, midY - 20, tw, 40, 8);
    ctx.fill();
    ctx.strokeStyle = 'rgba(255, 107, 61, 0.55)';
    ctx.lineWidth = 1.4;
    ctx.stroke();
    ctx.fillStyle = '#f1efe9';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(d.label, midX, midY);
    ctx.restore();

    texts.push({
      id: `dim_${d.id}`,
      text: d.label,
      x0: midX - tw / 2, y0: midY - 20, x1: midX + tw / 2, y1: midY + 20,
    });
  }

  // 3. Mandatory 35%-from-bottom (y = 1248 px) 2-4 word dynamic karaoke captions (#ff6b3d active highlight)
  const chunk = KARAOKE_CHUNKS.find(c => t >= c.t0 && t <= c.t1);
  if (chunk && chunk.words.length) {
    ctx.save();
    const capY = 1248; // Strictly anchored at 35% from bottom of 1920px frame
    const baseFont = `800 54px ${FONT_SANS}`;
    const activeFont = `900 58px ${FONT_SANS}`;

    let activeIdx = chunk.words.findIndex(wd => t >= wd.t0 && t <= wd.t1);
    if (activeIdx === -1) {
      let bestDist = Infinity;
      chunk.words.forEach((wd, idx) => {
        const d = Math.abs(t - (wd.t0 + wd.t1) * 0.5);
        if (d < bestDist) {
          bestDist = d;
          activeIdx = idx;
        }
      });
    }

    let gap = 16;
    let widths = chunk.words.map((wd, idx) => {
      ctx.font = idx === activeIdx ? activeFont : baseFont;
      return ctx.measureText(wd.text).width;
    });
    let totalW = widths.reduce((a, b) => a + b, 0) + gap * (chunk.words.length - 1);
    const maxChunkW = w - 140;
    const fitScale = totalW > maxChunkW ? maxChunkW / totalW : 1.0;
    const fittedBaseFont = `800 ${Math.round(54 * fitScale)}px ${FONT_SANS}`;
    const fittedActiveFont = `900 ${Math.round(58 * fitScale)}px ${FONT_SANS}`;
    if (fitScale < 1.0) {
      gap = Math.round(gap * fitScale);
      widths = chunk.words.map((wd, idx) => {
        ctx.font = idx === activeIdx ? fittedActiveFont : fittedBaseFont;
        return ctx.measureText(wd.text).width;
      });
      totalW = widths.reduce((a, b) => a + b, 0) + gap * (chunk.words.length - 1);
    }

    const pillPadX = 28;
    const pillH = 84;
    ctx.fillStyle = 'rgba(10, 12, 16, 0.74)';
    drawRoundedRect(ctx, w / 2 - totalW / 2 - pillPadX, capY - pillH / 2, totalW + pillPadX * 2, pillH, 16);
    ctx.fill();

    ctx.textAlign = 'left';
    ctx.textBaseline = 'middle';
    ctx.shadowColor = 'rgba(0, 0, 0, 0.90)';
    ctx.shadowBlur = 10;
    ctx.shadowOffsetY = 3;

    let curX = w / 2 - totalW / 2;
    chunk.words.forEach((wd, idx) => {
      const isActive = idx === activeIdx;
      ctx.font = isActive ? fittedActiveFont : fittedBaseFont;
      ctx.lineWidth = isActive ? 8 : 7;
      ctx.strokeStyle = 'rgba(8, 10, 14, 0.96)';
      ctx.strokeText(wd.text, curX, capY);
      ctx.fillStyle = isActive ? '#ff6b3d' : '#f1efe9';
      ctx.fillText(wd.text, curX, capY);
      curX += widths[idx] + gap;
    });
    ctx.restore();
  }

  return texts;
}

function lerp(a, b, t) {
  return a + (b - a) * t;
}
