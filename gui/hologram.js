/**
 * NEURA Hologram
 * Canvas 2D holográfico: cérebro + buraco negro (hybrid).
 * Sem dependências externas.
 *
 * API:
 *   window.Holo.init(canvasOrId)
 *   window.Holo.setMode('brain' | 'blackhole' | 'hybrid')
 *   window.Holo.pulse(strength = 1)
 *   window.Holo.setSpeaking(on)
 */
(function () {
  'use strict';

  var PALETTE = {
    cyan: '#43f3ff',
    blue: '#2d7dff',
    violet: '#8a5cff',
    white: '#eefaff'
  };

  var RGB = {
    cyan: { r: 67, g: 243, b: 255 },
    blue: { r: 45, g: 125, b: 255 },
    violet: { r: 138, g: 92, b: 255 },
    white: { r: 238, g: 250, b: 255 }
  };

  var state = {
    canvas: null,
    ctx: null,
    w: 0,
    h: 0,
    dpr: 1,
    cx: 0,
    cy: 0,
    R: 0,
    displayW: 0,
    displayH: 0,
    mode: 'hybrid',
    speaking: false,
    pulseEnergy: 0,
    lastT: 0,
    animId: null,
    ro: null,
    onResize: null,
    frameCount: 0,
    brainNodes: null,
    brainEdges: null,
    brainOutline: null,
    particles: null,
    stars: null
  };

  function clamp(v, min, max) {
    return v < min ? min : (v > max ? max : v);
  }

  function lerp(a, b, t) {
    return a + (b - a) * t;
  }

  function rgba(c, a) {
    return 'rgba(' + c.r + ',' + c.g + ',' + c.b + ',' + clamp(a, 0, 1).toFixed(3) + ')';
  }

  function hexToRgba(hex, a) {
    var r = parseInt(hex.slice(1, 3), 16);
    var g = parseInt(hex.slice(3, 5), 16);
    var b = parseInt(hex.slice(5, 7), 16);
    return 'rgba(' + r + ',' + g + ',' + b + ',' + clamp(a, 0, 1).toFixed(3) + ')';
  }

  function mixColor(a, b, t) {
    return {
      r: Math.round(lerp(a.r, b.r, t)),
      g: Math.round(lerp(a.g, b.g, t)),
      b: Math.round(lerp(a.b, b.b, t))
    };
  }

  function easeInOut(t) {
    return t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
  }

  // -----------------------------
  // Brain shape (normalized -1..1)
  // -----------------------------
  function brainMask(nx, ny) {
    var x = Math.abs(nx);
    var y = ny + 0.02;

    // Main cerebrum ellipse
    var main = (x * x) / (0.82 * 0.82) + (y * y) / (0.72 * 0.72);

    // Top fissure dip (makes two lobes)
    var fissure = Math.exp(-x * x * 30) * Math.exp(-Math.pow(y + 0.25, 2) * 14) * 0.18;

    // Bottom/brainstem cut (allow a bit below)
    var bottomCut = 0;
    if (y > 0.45) {
      bottomCut = (y - 0.45) * 0.55;
    }

    // Lateral squeeze near middle-bottom (temporal lobes)
    var temporal = Math.exp(-Math.pow(y - 0.18, 2) * 8) * (x * x) * 0.12;

    var v = main + fissure + bottomCut + temporal;
    return v <= 1.0;
  }

  function brainOutlinePoint(angle) {
    // Ray-march from center to find boundary for a given angle
    var dirX = Math.cos(angle);
    var dirY = Math.sin(angle);
    var lo = 0;
    var hi = 1.2;
    for (var i = 0; i < 22; i++) {
      var mid = (lo + hi) / 2;
      var nx = dirX * mid;
      var ny = dirY * mid;
      // squash to brain proportions
      var inside = brainMask(nx * 0.95, ny);
      if (inside) {
        lo = mid;
      } else {
        hi = mid;
      }
    }
    return { x: dirX * lo * 0.95, y: dirY * lo };
  }

  function buildBrainOutline() {
    var pts = [];
    var total = 180;
    for (var i = 0; i < total; i++) {
      var a = (i / total) * Math.PI * 2 - Math.PI / 2;
      pts.push(brainOutlinePoint(a));
    }
    state.brainOutline = pts;
  }

  function buildBrainNetwork() {
    var nodes = [];
    var maxNodes = 90;
    var attempts = 0;
    while (nodes.length < maxNodes && attempts < 1200) {
      attempts++;
      var nx = (Math.random() * 2 - 1) * 0.92;
      var ny = (Math.random() * 2 - 1) * 0.85;
      if (!brainMask(nx, ny)) continue;

      // avoid nodes too close to each other
      var ok = true;
      for (var j = 0; j < nodes.length; j++) {
        var dx = nodes[j].nx - nx;
        var dy = nodes[j].ny - ny;
        if (dx * dx + dy * dy < 0.018) {
          ok = false;
          break;
        }
      }
      if (!ok) continue;

      // avoid the black-hole core area in hybrid mode (keep a pocket)
      var dc = Math.sqrt(nx * nx + ny * ny);
      var isCorePocket = dc < 0.18;

      nodes.push({
        nx: nx,
        ny: ny,
        baseR: 1.2 + Math.random() * 1.8,
        phase: Math.random() * Math.PI * 2,
        speed: 0.4 + Math.random() * 1.1,
        tint: Math.random(),
        corePocket: isCorePocket,
        pulse: Math.random() * Math.PI * 2
      });
    }

    // Build edges by proximity
    var edges = [];
    for (var a = 0; a < nodes.length; a++) {
      var candidates = [];
      for (var b = a + 1; b < nodes.length; b++) {
        var dx = nodes[a].nx - nodes[b].nx;
        var dy = nodes[a].ny - nodes[b].ny;
        var d = Math.sqrt(dx * dx + dy * dy);
        if (d < 0.32) {
          candidates.push({ b: b, d: d });
        }
      }
      candidates.sort(function (p, q) { return p.d - q.d; });
      var maxE = 3;
      for (var k = 0; k < candidates.length && k < maxE; k++) {
        edges.push({
          a: a,
          b: candidates[k].b,
          d: candidates[k].d,
          phase: Math.random() * Math.PI * 2,
          speed: 0.3 + Math.random() * 0.8
        });
      }
    }

    state.brainNodes = nodes;
    state.brainEdges = edges;
  }

  function buildParticles() {
    var particles = [];
    var count = 120;
    for (var i = 0; i < count; i++) {
      particles.push({
        angle: Math.random() * Math.PI * 2,
        dist: 0.28 + Math.random() * 0.85,
        speed: (0.08 + Math.random() * 0.22) * (Math.random() < 0.5 ? -1 : 1),
        size: 0.5 + Math.random() * 1.8,
        alpha: 0.15 + Math.random() * 0.55,
        wobble: Math.random() * Math.PI * 2,
        wobbleSpeed: 0.2 + Math.random() * 0.8,
        color: Math.random() < 0.6 ? 'cyan' : (Math.random() < 0.5 ? 'blue' : 'violet')
      });
    }
    state.particles = particles;
  }

  function buildStars() {
    var stars = [];
    for (var i = 0; i < 80; i++) {
      stars.push({
        x: Math.random(),
        y: Math.random(),
        r: 0.2 + Math.random() * 1.2,
        a: 0.1 + Math.random() * 0.5,
        tw: Math.random() * Math.PI * 2,
        twSpeed: 0.3 + Math.random() * 1.2
      });
    }
    state.stars = stars;
  }

  function ensureScene() {
    if (!state.brainOutline) buildBrainOutline();
    if (!state.brainNodes) buildBrainNetwork();
    if (!state.particles) buildParticles();
    if (!state.stars) buildStars();
  }

  // -----------------------------
  // Canvas / sizing
  // -----------------------------
  function resolveCanvas(canvasOrId) {
    if (!canvasOrId) return null;
    if (typeof canvasOrId === 'string') {
      return document.getElementById(canvasOrId);
    }
    if (canvasOrId.nodeType === 1) return canvasOrId;
    return null;
  }

  function resize() {
    if (!state.canvas) return;
    var canvas = state.canvas;
    var dpr = window.devicePixelRatio || 1;
    var rect = canvas.getBoundingClientRect();
    var cssW = rect.width || canvas.clientWidth || canvas.width || 520;
    var cssH = rect.height || canvas.clientHeight || canvas.height || 520;

    // Fallback when canvas is not laid out yet
    if (cssW < 10) cssW = parseFloat(canvas.getAttribute('width')) || 520;
    if (cssH < 10) cssH = parseFloat(canvas.getAttribute('height')) || 520;

    var w = Math.max(100, Math.floor(cssW * dpr));
    var h = Math.max(100, Math.floor(cssH * dpr));

    if (canvas.width !== w || canvas.height !== h) {
      canvas.width = w;
      canvas.height = h;
    }

    state.w = w;
    state.h = h;
    state.dpr = dpr;
    state.displayW = cssW;
    state.displayH = cssH;
    state.cx = w * 0.5;
    state.cy = h * 0.52;
    state.R = Math.min(w, h) * 0.46;
  }

  // -----------------------------
  // Drawing helpers
  // -----------------------------
  function clear() {
    var ctx = state.ctx;
    ctx.save();
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, state.canvas.width, state.canvas.height);
    ctx.restore();
  }

  function drawBackgroundStars(t) {
    var ctx = state.ctx;
    var stars = state.stars;
    for (var i = 0; i < stars.length; i++) {
      var s = stars[i];
      var tw = 0.65 + 0.35 * Math.sin(t * s.twSpeed + s.tw);
      var a = s.a * tw;
      var x = s.x * state.w;
      var y = s.y * state.h;
      ctx.fillStyle = rgba(RGB.white, a * 0.5);
      ctx.fillRect(x, y, s.r * state.dpr, s.r * state.dpr);
      if (s.r > 0.9 && tw > 0.85) {
        ctx.fillStyle = rgba(RGB.cyan, a * 0.35);
        ctx.fillRect(x - s.r * state.dpr, y, s.r * state.dpr * 3, s.r * state.dpr * 0.4);
      }
    }
  }

  function drawGrid(t, alphaScale) {
    var ctx = state.ctx;
    var w = state.w;
    var h = state.h;
    var cx = state.cx;
    var cy = state.cy;
    var R = state.R;
    var step = Math.max(18, Math.floor(R * 0.14));
    var alpha = 0.045 * alphaScale;

    ctx.save();
    ctx.strokeStyle = rgba(RGB.cyan, alpha);
    ctx.lineWidth = Math.max(0.5, state.dpr * 0.5);

    // Radial grid (perspective-ish ellipses)
    for (var i = 1; i <= 5; i++) {
      var ry = R * (0.18 + i * 0.14);
      var rx = ry * 1.25;
      ctx.beginPath();
      ctx.ellipse(cx, cy + R * 0.05, rx, ry * 0.34, 0, 0, Math.PI * 2);
      ctx.stroke();
    }

    // Horizontal scan grid lines
    var offset = (t * 12) % step;
    ctx.strokeStyle = rgba(RGB.blue, alpha * 0.7);
    for (var y = (cy - R) + offset; y < cy + R; y += step) {
      var dy = (y - cy) / R;
      if (Math.abs(dy) > 1) continue;
      var span = Math.sqrt(1 - dy * dy) * R * 1.05;
      ctx.beginPath();
      ctx.moveTo(cx - span, y);
      ctx.lineTo(cx + span, y);
      ctx.stroke();
    }

    // Vertical perspective lines
    ctx.strokeStyle = rgba(RGB.violet, alpha * 0.55);
    for (var k = -4; k <= 4; k++) {
      var xTop = cx + k * step * 0.45;
      var xBot = cx + k * step * 1.4;
      ctx.beginPath();
      ctx.moveTo(xTop, cy - R * 0.7);
      ctx.lineTo(xBot, cy + R * 0.65);
      ctx.stroke();
    }

    ctx.restore();
  }

  function drawScanlines(t, alphaScale) {
    var ctx = state.ctx;
    var w = state.w;
    var h = state.h;
    var spacing = Math.max(3, Math.floor(4 * state.dpr));
    var drift = (t * 18 * state.dpr) % spacing;

    ctx.save();
    ctx.globalAlpha = 0.08 * alphaScale;
    ctx.fillStyle = '#000000';
    for (var y = -spacing; y < h + spacing; y += spacing) {
      ctx.fillRect(0, y + drift, w, 1);
    }

    // Moving scan band
    var bandY = ((t * 60 * state.dpr) % (h + h * 0.3)) - h * 0.15;
    var grad = ctx.createLinearGradient(0, bandY - 60 * state.dpr, 0, bandY + 60 * state.dpr);
    grad.addColorStop(0, 'rgba(67,243,255,0)');
    grad.addColorStop(0.5, 'rgba(67,243,255,' + (0.05 * alphaScale).toFixed(3) + ')');
    grad.addColorStop(1, 'rgba(67,243,255,0)');
    ctx.globalAlpha = 1;
    ctx.fillStyle = grad;
    ctx.fillRect(0, bandY - 60 * state.dpr, w, 120 * state.dpr);
    ctx.restore();
  }

  function drawOuterRing(t, energy) {
    var ctx = state.ctx;
    var cx = state.cx;
    var cy = state.cy;
    var R = state.R;
    var pulse = 1 + energy * 0.04;

    ctx.save();
    ctx.translate(cx, cy);

    // Outer glow ring
    ctx.beginPath();
    ctx.arc(0, 0, R * 0.98 * pulse, 0, Math.PI * 2);
    ctx.strokeStyle = rgba(RGB.cyan, 0.18 + energy * 0.08);
    ctx.lineWidth = 1.5 * state.dpr;
    ctx.shadowColor = PALETTE.cyan;
    ctx.shadowBlur = 18 * state.dpr;
    ctx.stroke();

    // Segmented ring
    var segs = 72;
    for (var i = 0; i < segs; i++) {
      var a = (i / segs) * Math.PI * 2 + t * 0.12;
      var span = (Math.PI * 2 / segs) * 0.55;
      var mod = 0.25 + 0.75 * (0.5 + 0.5 * Math.sin(i * 0.7 + t * 1.2));
      ctx.beginPath();
      ctx.arc(0, 0, R * 1.02, a, a + span);
      ctx.strokeStyle = rgba(RGB.blue, (0.06 + mod * 0.12) * (0.8 + energy * 0.4));
      ctx.lineWidth = 1.2 * state.dpr;
      ctx.shadowBlur = 0;
      ctx.stroke();
    }

    // Inner dashed ring
    ctx.setLineDash([6 * state.dpr, 10 * state.dpr]);
    ctx.lineDashOffset = -t * 20 * state.dpr;
    ctx.beginPath();
    ctx.arc(0, 0, R * 0.84, 0, Math.PI * 2);
    ctx.strokeStyle = rgba(RGB.violet, 0.16 + energy * 0.05);
    ctx.lineWidth = 1 * state.dpr;
    ctx.stroke();
    ctx.setLineDash([]);

    // Corner ticks
    for (var k = 0; k < 4; k++) {
      var ang = k * Math.PI / 2 + Math.PI / 4;
      var r1 = R * 0.95;
      var r2 = R * 1.06;
      ctx.beginPath();
      ctx.moveTo(Math.cos(ang) * r1, Math.sin(ang) * r1);
      ctx.lineTo(Math.cos(ang) * r2, Math.sin(ang) * r2);
      ctx.strokeStyle = rgba(RGB.cyan, 0.35);
      ctx.lineWidth = 2 * state.dpr;
      ctx.shadowColor = PALETTE.cyan;
      ctx.shadowBlur = 10 * state.dpr;
      ctx.stroke();
    }

    ctx.restore();
  }


  function drawBlackHole(t, energy, alphaScale) {
    var ctx = state.ctx;
    var cx = state.cx;
    var cy = state.cy + state.R * 0.02;
    var R = state.R;
    var coreR = R * (0.20 + energy * 0.015);
    var pulse = 1 + Math.sin(t * 2.2) * 0.015 + energy * 0.03;

    ctx.save();
    ctx.translate(cx, cy);

    // Gravitational lens glow
    var lensR = coreR * 3.2 * pulse;
    var lens = ctx.createRadialGradient(0, 0, coreR * 0.4, 0, 0, lensR);
    lens.addColorStop(0, 'rgba(0,0,0,0)');
    lens.addColorStop(0.35, rgba(RGB.violet, 0.06 * alphaScale));
    lens.addColorStop(0.6, rgba(RGB.blue, 0.12 * alphaScale));
    lens.addColorStop(0.8, rgba(RGB.cyan, 0.08 * alphaScale));
    lens.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = lens;
    ctx.fillRect(-lensR, -lensR, lensR * 2, lensR * 2);

    // Accretion disk (back layer)
    function drawDiskRing(radiusX, radiusY, rot, lineW, colorA, colorB, alpha, dash, speedMul) {
      ctx.save();
      ctx.rotate(rot);
      if (dash) ctx.setLineDash(dash);
      ctx.lineDashOffset = -t * 40 * speedMul * state.dpr;
      ctx.beginPath();
      ctx.ellipse(0, 0, radiusX, radiusY, 0, 0, Math.PI * 2);
      var grad = ctx.createLinearGradient(-radiusX, 0, radiusX, 0);
      grad.addColorStop(0, rgba(colorA, alpha * 0.15));
      grad.addColorStop(0.25, rgba(colorB, alpha));
      grad.addColorStop(0.5, rgba(RGB.white, alpha * 0.95));
      grad.addColorStop(0.75, rgba(colorA, alpha));
      grad.addColorStop(1, rgba(colorB, alpha * 0.15));
      ctx.strokeStyle = grad;
      ctx.lineWidth = lineW;
      ctx.shadowColor = PALETTE.cyan;
      ctx.shadowBlur = 14 * state.dpr * (0.5 + energy * 0.5);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.restore();
    }

    // Far back rings (tilted)
    var tilt = -0.22;
    drawDiskRing(coreR * 2.8 * pulse, coreR * 0.72 * pulse, tilt + t * 0.08, 2.2 * state.dpr, RGB.cyan, RGB.blue, 0.45 * alphaScale, null, 0.6);
    drawDiskRing(coreR * 2.35 * pulse, coreR * 0.60 * pulse, tilt - t * 0.12, 1.8 * state.dpr, RGB.violet, RGB.cyan, 0.35 * alphaScale, [8 * state.dpr, 8 * state.dpr], 1.0);
    drawDiskRing(coreR * 1.95 * pulse, coreR * 0.50 * pulse, tilt + t * 0.18, 2.8 * state.dpr, RGB.blue, RGB.violet, 0.50 * alphaScale, null, 0.8);

    // Hot inner accretion arc (back half)
    function drawAccretionHot() {
      var rx = coreR * 1.55 * pulse;
      var ry = coreR * 0.42 * pulse;
      ctx.save();
      ctx.rotate(tilt + t * 0.25);
      ctx.beginPath();
      ctx.ellipse(0, 0, rx, ry, 0, Math.PI, Math.PI * 2);
      var gBack = ctx.createLinearGradient(-rx, 0, rx, 0);
      gBack.addColorStop(0, rgba(RGB.blue, 0.05 * alphaScale));
      gBack.addColorStop(0.3, rgba(RGB.cyan, 0.35 * alphaScale));
      gBack.addColorStop(0.5, rgba(RGB.white, 0.55 * alphaScale));
      gBack.addColorStop(0.7, rgba(RGB.violet, 0.35 * alphaScale));
      gBack.addColorStop(1, rgba(RGB.blue, 0.05 * alphaScale));
      ctx.strokeStyle = gBack;
      ctx.lineWidth = 3.5 * state.dpr;
      ctx.shadowColor = PALETTE.cyan;
      ctx.shadowBlur = 20 * state.dpr;
      ctx.stroke();
      ctx.restore();
    }
    drawAccretionHot();

    // Event horizon (dark core)
    var coreGrad = ctx.createRadialGradient(0, 0, coreR * 0.1, 0, 0, coreR * 1.15);
    coreGrad.addColorStop(0, 'rgba(0,0,0,1)');
    coreGrad.addColorStop(0.72, 'rgba(2,4,10,1)');
    coreGrad.addColorStop(0.88, rgba(RGB.violet, 0.25 * alphaScale));
    coreGrad.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.beginPath();
    ctx.arc(0, 0, coreR * 1.15, 0, Math.PI * 2);
    ctx.fillStyle = coreGrad;
    ctx.fill();

    // Photon ring
    ctx.beginPath();
    ctx.arc(0, 0, coreR * 0.98, 0, Math.PI * 2);
    ctx.strokeStyle = rgba(RGB.white, 0.55 * alphaScale);
    ctx.lineWidth = 1.2 * state.dpr;
    ctx.shadowColor = PALETTE.cyan;
    ctx.shadowBlur = 18 * state.dpr;
    ctx.stroke();

    // Inner rim glow
    ctx.beginPath();
    ctx.arc(0, 0, coreR * 1.05, 0, Math.PI * 2);
    ctx.strokeStyle = rgba(RGB.cyan, 0.35 * alphaScale);
    ctx.lineWidth = 2 * state.dpr;
    ctx.shadowColor = PALETTE.blue;
    ctx.shadowBlur = 22 * state.dpr;
    ctx.stroke();

    // Front accretion arc (over the core for depth)
    function drawFrontArc() {
      var rx = coreR * 1.55 * pulse;
      var ry = coreR * 0.42 * pulse;
      ctx.save();
      ctx.rotate(tilt + t * 0.25);
      ctx.beginPath();
      ctx.ellipse(0, 0, rx, ry, 0, 0, Math.PI);
      var gFront = ctx.createLinearGradient(-rx, 0, rx, 0);
      gFront.addColorStop(0, rgba(RGB.violet, 0.05 * alphaScale));
      gFront.addColorStop(0.25, rgba(RGB.cyan, 0.75 * alphaScale));
      gFront.addColorStop(0.5, rgba(RGB.white, 0.95 * alphaScale));
      gFront.addColorStop(0.75, rgba(RGB.blue, 0.75 * alphaScale));
      gFront.addColorStop(1, rgba(RGB.violet, 0.05 * alphaScale));
      ctx.strokeStyle = gFront;
      ctx.lineWidth = 3.8 * state.dpr;
      ctx.shadowColor = PALETTE.white;
      ctx.shadowBlur = 24 * state.dpr;
      ctx.stroke();
      ctx.restore();
    }
    drawFrontArc();

    // Spiral particles being sucked in
    var spiralCount = 26;
    for (var i = 0; i < spiralCount; i++) {
      var a = (i / spiralCount) * Math.PI * 2 + t * (0.6 + (i % 3) * 0.1);
      var dist = coreR * (1.15 + ((i * 0.37 + t * 0.25) % 1.0) * 1.8);
      var px = Math.cos(a) * dist * 1.4;
      var py = Math.sin(a) * dist * 0.45;
      // rotate by tilt
      var cosT = Math.cos(tilt);
      var sinT = Math.sin(tilt);
      var rxp = px * cosT - py * sinT;
      var ryp = px * sinT + py * cosT;
      var pAlpha = (1 - (dist - coreR * 1.15) / (coreR * 1.8)) * 0.55 * alphaScale;
      ctx.fillStyle = rgba(i % 2 === 0 ? RGB.cyan : RGB.violet, pAlpha);
      ctx.beginPath();
      ctx.arc(rxp, ryp, (1.1 + (i % 3) * 0.4) * state.dpr, 0, Math.PI * 2);
      ctx.fill();
    }

    // Hawking-like tiny sparks
    for (var j = 0; j < 10; j++) {
      var sa = t * 1.5 + j * 0.628;
      var sr = coreR * (1.02 + 0.06 * Math.sin(t * 3 + j));
      var sx = Math.cos(sa) * sr;
      var sy = Math.sin(sa) * sr;
      ctx.fillStyle = rgba(RGB.white, 0.35 * alphaScale);
      ctx.fillRect(sx, sy, 1.5 * state.dpr, 1.5 * state.dpr);
    }

    ctx.restore();
  }


  function drawBrain(t, energy, alphaScale) {
    var ctx = state.ctx;
    var cx = state.cx;
    var cy = state.cy;
    var R = state.R;
    var outline = state.brainOutline;
    var nodes = state.brainNodes;
    var edges = state.brainEdges;
    var pulse = 1 + energy * 0.03;

    ctx.save();
    ctx.translate(cx, cy);

    // Subtle brain halo
    var haloR = R * 0.82 * pulse;
    var halo = ctx.createRadialGradient(0, -R * 0.05, haloR * 0.1, 0, -R * 0.05, haloR);
    halo.addColorStop(0, rgba(RGB.violet, 0.06 * alphaScale));
    halo.addColorStop(0.5, rgba(RGB.blue, 0.04 * alphaScale));
    halo.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = halo;
    ctx.beginPath();
    ctx.arc(0, 0, haloR, 0, Math.PI * 2);
    ctx.fill();

    // Outline glow (double pass)
    function strokeOutline(width, color, alpha, blur) {
      ctx.save();
      ctx.beginPath();
      for (var i = 0; i < outline.length; i++) {
        var p = outline[i];
        var wobble = 1 + 0.008 * Math.sin(t * 1.5 + i * 0.12) + energy * 0.005;
        var x = p.x * R * 0.78 * wobble;
        var y = p.y * R * 0.78 * wobble;
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.closePath();
      ctx.strokeStyle = rgba(color, alpha * alphaScale);
      ctx.lineWidth = width;
      ctx.shadowColor = 'rgb(' + color.r + ',' + color.g + ',' + color.b + ')';
      ctx.shadowBlur = blur;
      ctx.stroke();
      ctx.restore();
    }

    strokeOutline(2.5 * state.dpr, RGB.cyan, 0.10, 18 * state.dpr);
    strokeOutline(1.2 * state.dpr, RGB.cyan, 0.45, 8 * state.dpr);
    strokeOutline(0.8 * state.dpr, RGB.white, 0.12, 0);

    // Brain hemisphere divider (central fissure line)
    ctx.save();
    ctx.beginPath();
    for (var fy = -0.72; fy <= 0.35; fy += 0.02) {
      var fx = Math.sin(fy * 6 + t * 0.4) * 0.015 + Math.sin(fy * 14) * 0.008;
      var px = fx * R * 0.78;
      var py = fy * R * 0.78;
      if (fy === -0.72) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    }
    ctx.strokeStyle = rgba(RGB.violet, 0.25 * alphaScale);
    ctx.lineWidth = 1 * state.dpr;
    ctx.shadowColor = PALETTE.violet;
    ctx.shadowBlur = 8 * state.dpr;
    ctx.stroke();
    ctx.restore();

    // Sulci/gyri curves inside the brain (stylized)
    var curves = [
      { side: -1, y0: -0.45, y1: 0.25, amp: 0.18, freq: 2.4, phase: 0.0, xBase: 0.28 },
      { side: -1, y0: -0.30, y1: 0.40, amp: 0.14, freq: 2.8, phase: 1.2, xBase: 0.48 },
      { side: -1, y0: -0.10, y1: 0.50, amp: 0.10, freq: 3.2, phase: 2.1, xBase: 0.62 },
      { side:  1, y0: -0.45, y1: 0.25, amp: 0.18, freq: 2.4, phase: 0.4, xBase: 0.28 },
      { side:  1, y0: -0.30, y1: 0.40, amp: 0.14, freq: 2.8, phase: 1.6, xBase: 0.48 },
      { side:  1, y0: -0.10, y1: 0.50, amp: 0.10, freq: 3.2, phase: 2.5, xBase: 0.62 },
      { side:  0, y0: -0.55, y1: -0.05, amp: 0.22, freq: 1.8, phase: 0.8, xBase: 0.0 }
    ];

    for (var c = 0; c < curves.length; c++) {
      var cv = curves[c];
      ctx.save();
      ctx.beginPath();
      var steps = 28;
      for (var s = 0; s <= steps; s++) {
        var tt = s / steps;
        var yy = lerp(cv.y0, cv.y1, tt);
        var wave = Math.sin(tt * Math.PI * cv.freq + cv.phase + t * 0.35) * cv.amp;
        var xx = cv.side === 0 ? wave * 0.35 : cv.side * (cv.xBase + wave * 0.25);
        // keep inside brain
        if (!brainMask(xx, yy)) continue;
        var px2 = xx * R * 0.78;
        var py2 = yy * R * 0.78;
        if (s === 0) ctx.moveTo(px2, py2);
        else ctx.lineTo(px2, py2);
      }
      ctx.strokeStyle = rgba(RGB.blue, (0.12 + 0.04 * Math.sin(t + c)) * alphaScale);
      ctx.lineWidth = 1 * state.dpr;
      ctx.shadowColor = PALETTE.blue;
      ctx.shadowBlur = 6 * state.dpr;
      ctx.stroke();
      ctx.restore();
    }

    // Synapse edges
    for (var e = 0; e < edges.length; e++) {
      var edge = edges[e];
      var na = nodes[edge.a];
      var nb = nodes[edge.b];
      if (!na || !nb) continue;

      // In hybrid mode, fade edges that cross the core pocket too strongly
      var midDist = Math.sqrt(Math.pow((na.nx + nb.nx) / 2, 2) + Math.pow((na.ny + nb.ny) / 2, 2));
      var coreFade = 1;
      if (state.mode === 'hybrid' && midDist < 0.22) coreFade = 0.15;
      if (state.mode === 'blackhole') coreFade = 0.25;

      var pulseWave = 0.5 + 0.5 * Math.sin(t * edge.speed + edge.phase);
      var alpha = (0.04 + pulseWave * 0.11) * coreFade * alphaScale;

      var ax = na.nx * R * 0.78;
      var ay = na.ny * R * 0.78;
      var bx = nb.nx * R * 0.78;
      var by = nb.ny * R * 0.78;

      ctx.beginPath();
      ctx.moveTo(ax, ay);
      ctx.lineTo(bx, by);
      var col = edge.d < 0.18 ? RGB.cyan : (edge.d < 0.25 ? RGB.blue : RGB.violet);
      ctx.strokeStyle = rgba(col, alpha);
      ctx.lineWidth = (0.6 + pulseWave * 0.6) * state.dpr;
      ctx.stroke();

      // Traveling spark along some edges
      if (pulseWave > 0.92 && coreFade > 0.3) {
        var travel = (t * (0.25 + edge.speed * 0.15) + edge.phase) % 1;
        var sxp = lerp(ax, bx, travel);
        var syp = lerp(ay, by, travel);
        ctx.fillStyle = rgba(RGB.white, 0.6 * alphaScale);
        ctx.shadowColor = PALETTE.cyan;
        ctx.shadowBlur = 10 * state.dpr;
        ctx.beginPath();
        ctx.arc(sxp, syp, 1.5 * state.dpr, 0, Math.PI * 2);
        ctx.fill();
        ctx.shadowBlur = 0;
      }
    }

    // Nodes
    for (var n = 0; n < nodes.length; n++) {
      var node = nodes[n];
      var nxp = node.nx * R * 0.78;
      var nyp = node.ny * R * 0.78;
      var centerDist = Math.sqrt(node.nx * node.nx + node.ny * node.ny);
      var coreFadeN = 1;
      if (state.mode === 'hybrid' && centerDist < 0.22) coreFadeN = 0.15;
      if (state.mode === 'blackhole') coreFadeN = 0.3;

      var tw = 0.55 + 0.45 * Math.sin(t * node.speed + node.phase);
      var pr = node.baseR * (0.8 + tw * 0.6 + energy * 0.3) * state.dpr;
      var ncol = node.tint < 0.45 ? RGB.cyan : (node.tint < 0.75 ? RGB.blue : RGB.violet);

      // glow
      ctx.fillStyle = rgba(ncol, (0.12 + tw * 0.18) * coreFadeN * alphaScale);
      ctx.beginPath();
      ctx.arc(nxp, nyp, pr * 2.2, 0, Math.PI * 2);
      ctx.fill();

      // core dot
      ctx.fillStyle = rgba(RGB.white, (0.35 + tw * 0.45) * coreFadeN * alphaScale);
      ctx.beginPath();
      ctx.arc(nxp, nyp, pr * 0.7, 0, Math.PI * 2);
      ctx.fill();
    }

    ctx.restore();
  }


  function drawOrbitingParticles(t, energy, alphaScale) {
    var ctx = state.ctx;
    var cx = state.cx;
    var cy = state.cy;
    var R = state.R;
    var particles = state.particles;

    ctx.save();
    ctx.translate(cx, cy);

    for (var i = 0; i < particles.length; i++) {
      var p = particles[i];
      var speed = p.speed * (1 + energy * 0.8);
      var a = p.angle + t * speed;
      var wobble = Math.sin(t * p.wobbleSpeed + p.wobble) * 0.04;
      var dist = (p.dist + wobble) * R;
      // Elliptical orbit (tilted space)
      var tilt = 0.38 + (i % 5) * 0.03;
      var rot = (i % 7) * 0.2;
      var cosR = Math.cos(rot);
      var sinR = Math.sin(rot);
      var ox = Math.cos(a) * dist;
      var oy = Math.sin(a) * dist * tilt;
      var x = ox * cosR - oy * sinR;
      var y = ox * sinR + oy * cosR;

      // Depth cue: fade when "behind"
      var depth = Math.sin(a);
      var depthAlpha = 0.45 + 0.55 * ((depth + 1) / 2);
      var alpha = p.alpha * depthAlpha * alphaScale;

      var col = RGB[p.color] || RGB.cyan;
      var size = p.size * state.dpr * (0.8 + 0.2 * depthAlpha);

      // tiny trail
      if (i % 3 === 0) {
        var ta = a - speed * 0.18;
        var tox = Math.cos(ta) * dist;
        var toy = Math.sin(ta) * dist * tilt;
        var tx = tox * cosR - toy * sinR;
        var ty = tox * sinR + toy * cosR;
        ctx.beginPath();
        ctx.moveTo(tx, ty);
        ctx.lineTo(x, y);
        ctx.strokeStyle = rgba(col, alpha * 0.25);
        ctx.lineWidth = size * 0.6;
        ctx.stroke();
      }

      ctx.fillStyle = rgba(col, alpha);
      ctx.beginPath();
      ctx.arc(x, y, size, 0, Math.PI * 2);
      ctx.fill();

      // occasional sparkle
      if (i % 9 === 0 && Math.sin(t * 2 + p.wobble) > 0.97) {
        ctx.fillStyle = rgba(RGB.white, alpha * 0.8);
        ctx.fillRect(x - size * 2, y - size * 0.2, size * 4, size * 0.4);
        ctx.fillRect(x - size * 0.2, y - size * 2, size * 0.4, size * 4);
      }
    }

    ctx.restore();
  }

  function drawOrbitRings(t, energy, alphaScale) {
    var ctx = state.ctx;
    var cx = state.cx;
    var cy = state.cy;
    var R = state.R;

    ctx.save();
    ctx.translate(cx, cy);

    var rings = [
      { rx: R * 0.98, ry: R * 0.36, rot: 0.18, speed: 0.07, color: RGB.cyan, a: 0.10 },
      { rx: R * 0.90, ry: R * 0.30, rot: -0.35, speed: -0.05, color: RGB.violet, a: 0.07 },
      { rx: R * 1.05, ry: R * 0.42, rot: 0.05, speed: 0.03, color: RGB.blue, a: 0.05 }
    ];

    for (var i = 0; i < rings.length; i++) {
      var ring = rings[i];
      ctx.save();
      ctx.rotate(ring.rot);
      ctx.beginPath();
      ctx.ellipse(0, R * 0.02, ring.rx, ring.ry, 0, 0, Math.PI * 2);
      ctx.strokeStyle = rgba(ring.color, ring.a * alphaScale);
      ctx.lineWidth = 0.8 * state.dpr;
      ctx.stroke();

      // moving highlight on ring
      var ha = t * ring.speed * 2;
      var hx = Math.cos(ha) * ring.rx;
      var hy = Math.sin(ha) * ring.ry + R * 0.02;
      ctx.fillStyle = rgba(RGB.white, 0.35 * alphaScale);
      ctx.shadowColor = PALETTE.cyan;
      ctx.shadowBlur = 10 * state.dpr;
      ctx.beginPath();
      ctx.arc(hx, hy, 1.8 * state.dpr, 0, Math.PI * 2);
      ctx.fill();
      ctx.shadowBlur = 0;
      ctx.restore();
    }

    ctx.restore();
  }

  function drawHudAccents(t, energy, alphaScale) {
    var ctx = state.ctx;
    var w = state.w;
    var h = state.h;
    var R = state.R;
    var cx = state.cx;
    var cy = state.cy;
    var a = 0.18 * alphaScale;

    ctx.save();
    ctx.strokeStyle = rgba(RGB.cyan, a);
    ctx.lineWidth = 1 * state.dpr;

    // Corner brackets
    var pad = Math.max(10 * state.dpr, w * 0.04);
    var len = Math.max(14 * state.dpr, w * 0.05);
    var corners = [
      [pad, pad, 1, 1],
      [w - pad, pad, -1, 1],
      [pad, h - pad, 1, -1],
      [w - pad, h - pad, -1, -1]
    ];
    for (var i = 0; i < corners.length; i++) {
      var c = corners[i];
      ctx.beginPath();
      ctx.moveTo(c[0], c[1] + c[3] * len);
      ctx.lineTo(c[0], c[1]);
      ctx.lineTo(c[0] + c[2] * len, c[1]);
      ctx.stroke();
    }

    // Small telemetry ticks
    ctx.fillStyle = rgba(RGB.blue, a * 0.8);
    var tickCount = 12;
    for (var k = 0; k < tickCount; k++) {
      var yy = h * 0.2 + (k / (tickCount - 1)) * h * 0.6;
      var tw = (k % 3 === 0 ? 10 : 5) * state.dpr;
      ctx.fillRect(pad + 4 * state.dpr, yy, tw, 1 * state.dpr);
      ctx.fillRect(w - pad - 4 * state.dpr - tw, yy, tw, 1 * state.dpr);
    }

    // Status label
    var label = state.mode.toUpperCase();
    ctx.font = (9 * state.dpr) + 'px monospace';
    ctx.fillStyle = rgba(RGB.cyan, 0.28 * alphaScale);
    ctx.textAlign = 'left';
    ctx.textBaseline = 'top';
    ctx.fillText('NEURA//HOLO.' + label, pad + 6 * state.dpr, pad + 6 * state.dpr);

    // Pulse indicator
    var pulseAlpha = 0.15 + energy * 0.5;
    ctx.fillStyle = rgba(RGB.cyan, pulseAlpha * alphaScale);
    ctx.beginPath();
    ctx.arc(w - pad - 10 * state.dpr, pad + 10 * state.dpr, 2.5 * state.dpr, 0, Math.PI * 2);
    ctx.fill();

    ctx.textAlign = 'right';
    ctx.fillStyle = rgba(RGB.violet, 0.22 * alphaScale);
    ctx.fillText(state.speaking ? 'SIGNAL:ACTIVE' : 'SIGNAL:IDLE', w - pad - 18 * state.dpr, pad + 6 * state.dpr);

    // Bottom waveform
    var baseY = h - pad - 10 * state.dpr;
    var waveW = Math.min(w * 0.28, 140 * state.dpr);
    var startX = cx - waveW / 2;
    ctx.beginPath();
    for (var x = 0; x <= waveW; x += 2 * state.dpr) {
      var n = x / waveW;
      var amp = (4 + energy * 10) * state.dpr;
      var yv = baseY + Math.sin(n * Math.PI * 6 + t * 3.5) * amp * Math.sin(n * Math.PI);
      if (x === 0) ctx.moveTo(startX + x, yv);
      else ctx.lineTo(startX + x, yv);
    }
    ctx.strokeStyle = rgba(RGB.cyan, (0.18 + energy * 0.25) * alphaScale);
    ctx.lineWidth = 1 * state.dpr;
    ctx.shadowColor = PALETTE.cyan;
    ctx.shadowBlur = 6 * state.dpr;
    ctx.stroke();
    ctx.shadowBlur = 0;

    ctx.restore();
  }

  function applyFlicker(t, energy) {
    // Occasional holographic flicker. We do it by drawing a translucent overlay
    // and sometimes a slight horizontal slice shift effect.
    var ctx = state.ctx;
    var w = state.w;
    var h = state.h;

    // Rare big flicker
    var big = 0;
    var flickSeed = Math.sin(t * 13.7) * Math.sin(t * 7.3 + 1.2);
    if (flickSeed > 0.985) {
      big = (flickSeed - 0.985) / 0.015;
    }

    // Small continuous micro-flicker
    var micro = 0.02 + 0.015 * Math.sin(t * 40) * Math.sin(t * 17.3);
    if (state.speaking) micro += 0.015;
    micro += energy * 0.01;

    var alpha = clamp(micro + big * 0.12, 0, 0.18);

    if (alpha > 0.001) {
      ctx.save();
      ctx.globalCompositeOperation = 'source-over';
      ctx.fillStyle = 'rgba(67,243,255,' + alpha.toFixed(3) + ')';
      ctx.fillRect(0, 0, w, h);
      ctx.restore();
    }

    // Horizontal glitch slices on big flicker
    if (big > 0.2) {
      var slices = 3 + Math.floor(big * 5);
      for (var i = 0; i < slices; i++) {
        var sy = Math.floor(((Math.sin(t * 90 + i * 2.1) + 1) / 2) * h);
        var sh = Math.floor(2 * state.dpr + ((Math.sin(t * 50 + i) + 1) / 2) * 10 * state.dpr);
        var shift = Math.floor((Math.sin(t * 120 + i * 1.7) * (6 + big * 10)) * state.dpr);
        if (shift === 0) continue;
        try {
          var img = ctx.getImageData(0, sy, w, Math.min(sh, h - sy));
          ctx.putImageData(img, shift, sy);
          // fill gap
          ctx.fillStyle = rgba(RGB.cyan, 0.06 * big);
          ctx.fillRect(shift > 0 ? 0 : w + shift, sy, Math.abs(shift), sh);
        } catch (e) {
          // ignore if canvas is tainted or too small
        }
      }
    }

    // Vignette
    var grad = ctx.createRadialGradient(state.cx, state.cy, state.R * 0.2, state.cx, state.cy, state.R * 1.25);
    grad.addColorStop(0, 'rgba(0,0,0,0)');
    grad.addColorStop(0.7, 'rgba(0,0,0,0)');
    grad.addColorStop(1, 'rgba(0,0,0,0.35)');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, w, h);
  }


  function computeEnergy(t) {
    var base = 0.35 + 0.08 * (0.5 + 0.5 * Math.sin(t * 0.9));
    if (state.speaking) base += 0.28 + 0.08 * (0.5 + 0.5 * Math.sin(t * 4.2));
    base += state.pulseEnergy * 0.55;
    return clamp(base, 0, 1.2);
  }

  function drawFrame(ts) {
    if (!state.ctx || !state.canvas) return;

    // Resize if layout changed
    var rect = state.canvas.getBoundingClientRect();
    var dw = rect.width || state.displayW;
    var dh = rect.height || state.displayH;
    if (Math.abs(dw - state.displayW) > 1 || Math.abs(dh - state.displayH) > 1) {
      resize();
    }

    var t = ts * 0.001;
    var dt = state.lastT ? Math.min(0.05, (ts - state.lastT) / 1000) : 0.016;
    state.lastT = ts;
    state.frameCount++;

    // decay pulse energy
    if (state.pulseEnergy > 0) {
      state.pulseEnergy *= Math.pow(0.12, dt); // fast decay
      if (state.pulseEnergy < 0.005) state.pulseEnergy = 0;
    }

    var energy = computeEnergy(t);
    var mode = state.mode;

    clear();
    drawBackgroundStars(t);
    drawGrid(t, 0.9 + energy * 0.2);

    // Back orbit rings
    drawOrbitRings(t, energy, 0.9);

    // Main composition
    if (mode === 'hybrid' || mode === 'blackhole') {
      drawBlackHole(t, energy, 1);
    }

    if (mode === 'hybrid' || mode === 'brain') {
      drawBrain(t, energy, mode === 'brain' ? 1.0 : 0.95);
    }

    // If brain-only mode, add a small core glow instead of black hole
    if (mode === 'brain') {
      var ctx = state.ctx;
      var g = ctx.createRadialGradient(state.cx, state.cy, 0, state.cx, state.cy, state.R * 0.22);
      g.addColorStop(0, rgba(RGB.cyan, 0.10 + energy * 0.08));
      g.addColorStop(0.5, rgba(RGB.violet, 0.06));
      g.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.fillStyle = g;
      ctx.fillRect(state.cx - state.R * 0.3, state.cy - state.R * 0.3, state.R * 0.6, state.R * 0.6);
    }

    drawOrbitingParticles(t, energy, 0.95);
    drawOuterRing(t, energy);
    drawHudAccents(t, energy, 0.9);
    drawScanlines(t, 0.9);
    applyFlicker(t, energy);

    state.animId = window.requestAnimationFrame(drawFrame);
  }

  function start() {
    if (state.animId) return;
    state.lastT = 0;
    state.animId = window.requestAnimationFrame(drawFrame);
  }

  function stop() {
    if (state.animId) {
      window.cancelAnimationFrame(state.animId);
      state.animId = null;
    }
  }

  function bindResize() {
    if (window.ResizeObserver && state.canvas && !state.ro) {
      try {
        state.ro = new ResizeObserver(function () {
          resize();
        });
        state.ro.observe(state.canvas);
      } catch (e) {
        state.ro = null;
      }
    }
    if (!state.onResize) {
      state.onResize = function () { resize(); };
      window.addEventListener('resize', state.onResize);
    }
  }

  function normalizeMode(mode) {
    if (mode === 'brain' || mode === 'blackhole' || mode === 'hybrid') return mode;
    return 'hybrid';
  }

  // -----------------------------
  // Public API
  // -----------------------------
  var Holo = {
    init: function (canvasOrId) {
      var canvas = resolveCanvas(canvasOrId);
      if (!canvas) {
        console.warn('[Holo] Canvas não encontrado:', canvasOrId);
        return null;
      }

      // If re-initializing on a different canvas, stop old loop
      if (state.canvas && state.canvas !== canvas) {
        stop();
      }

      state.canvas = canvas;
      state.ctx = canvas.getContext('2d');
      if (!state.ctx) {
        console.warn('[Holo] Contexto 2D indisponível.');
        return null;
      }

      ensureScene();
      resize();
      bindResize();
      start();

      return Holo;
    },

    setMode: function (mode) {
      state.mode = normalizeMode(mode);
      return state.mode;
    },

    pulse: function (strength) {
      var s = typeof strength === 'number' && isFinite(strength) ? strength : 1;
      s = clamp(s, 0.1, 4);
      // Additive pulse with cap
      state.pulseEnergy = clamp(state.pulseEnergy + s * 0.45, 0, 2.2);
      return state.pulseEnergy;
    },

    setSpeaking: function (on) {
      state.speaking = !!on;
      if (state.speaking) {
        // small kick when speaking starts
        state.pulseEnergy = Math.max(state.pulseEnergy, 0.35);
      }
      return state.speaking;
    },

    // Convenience helpers (non-breaking extras)
    destroy: function () {
      stop();
      if (state.ro && state.canvas) {
        try { state.ro.unobserve(state.canvas); } catch (e) {}
        try { state.ro.disconnect(); } catch (e2) {}
      }
      state.ro = null;
      if (state.onResize) {
        window.removeEventListener('resize', state.onResize);
        state.onResize = null;
      }
      state.ctx = null;
      state.canvas = null;
    },

    getState: function () {
      return {
        mode: state.mode,
        speaking: state.speaking,
        pulseEnergy: state.pulseEnergy,
        width: state.w,
        height: state.h
      };
    }
  };

  window.Holo = Holo;

  // Auto-init on DOM ready if #holoCanvas exists
  function autoInit() {
    var el = document.getElementById('holoCanvas');
    if (el) {
      Holo.init(el);
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', autoInit, { once: true });
  } else {
    // DOM already ready
    autoInit();
  }

})();
