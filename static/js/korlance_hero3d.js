/* ==========================================================================
   KORLANCE FULLSCREEN ALWAYS-PLAYING 3D WORLD + SMOOTH SCROLL PHYSICS
   - Always plays on every load (with single dedicated Pause/Play button #bgMotionToggleBtn).
   - Native crisp pointer cursor (zero trailing dot lag).
   - Renders full WebGL Three.js sculpted crystal + wireframe TorusKnot + Gaussian splats,
     with an automatic Canvas 2D 3D-projected fallback if WebGL or Three.js CDN is unavailable.
   ========================================================================== */
(function () {
  if (window.__korlanceWorldInit) return;
  window.__korlanceWorldInit = true;

  // Always run smooth transitions, inertial scroll, and 3D motion on both desktop laptops and phones
  window.__korlanceBgPaused = false;

  // 1. Preloader Logo Reveal -> Instant Dive Into 3D World
  function dismissPreloader() {
    const pre = document.getElementById('korlancePreloader');
    if (pre) {
      requestAnimationFrame(() => pre.classList.add('is-diving'));
    }
  }
  if (document.readyState === 'loading') {
    window.addEventListener('DOMContentLoaded', dismissPreloader);
  } else {
    dismissPreloader();
  }

  // 2. Lenis Butter-Smooth iOS Spring Momentum Scrolling (for both Laptop wheel/trackpad and Mobile)
  let lenisBooted = false;
  function initSmoothScroll() {
    if (lenisBooted || typeof Lenis === 'undefined') return false;
    lenisBooted = true;
    const lenisInstance = new Lenis({
      duration: 1.25,
      smoothWheel: true,
      wheelMultiplier: 0.95,
      lerp: 0.08,
      easing: (t) => Math.min(1, 1.001 - Math.pow(2, -10 * t)),
    });
    if (typeof ScrollTrigger !== 'undefined') {
      lenisInstance.on('scroll', ScrollTrigger.update);
    }
    function raf(time) {
      lenisInstance.raf(time);
      requestAnimationFrame(raf);
    }
    requestAnimationFrame(raf);

    document.querySelectorAll('a[href^="#"]').forEach(a => {
      a.addEventListener('click', function (e) {
        const id = this.getAttribute('href');
        if (!id || id === '#') return;
        const target = document.querySelector(id);
        if (target) {
          e.preventDefault();
          lenisInstance.scrollTo(target, { offset: -68 });
        }
      });
    });
    return true;
  }

  // 3. Subtle 3D Depth Tilt on Course Cards Only
  document.querySelectorAll('[data-tilt-card]').forEach(card => {
    card.addEventListener('mousemove', function (e) {
      const rect = card.getBoundingClientRect();
      const px = (e.clientX - rect.left) / rect.width - 0.5;
      const py = (e.clientY - rect.top) / rect.height - 0.5;
      card.style.transform = `perspective(1000px) rotateX(${(-py * 7).toFixed(2)}deg) rotateY(${(px * 8).toFixed(2)}deg) translateY(-5px)`;
    });
    card.addEventListener('mouseleave', () => { card.style.transform = ''; });
  });

  // 4. Always-Playing Continuous 3D Canvas (WebGL Three.js + Built-in 3D Canvas2D Fallback)
  let worldStarted = false;

  function setupSinglePauseControl(titleEl, subEl, acts) {
    const bgVideo = document.getElementById('worldBgVideo');
    const toggleBtn = document.getElementById('bgMotionToggleBtn');

    function syncPauseUi() {
      const paused = !!window.__korlanceBgPaused;
      if (toggleBtn) {
        toggleBtn.innerHTML = paused
          ? '<i class="fa-solid fa-play"></i>'
          : '<i class="fa-solid fa-pause"></i>';
        toggleBtn.setAttribute('aria-label', paused ? 'Play 3D motion' : 'Pause 3D motion');
        toggleBtn.setAttribute('title', paused ? 'Play 3D animation' : 'Pause 3D animation');
      }
      if (bgVideo) {
        if (paused) {
          bgVideo.pause();
        } else {
          bgVideo.muted = true;
          bgVideo.loop = true;
          bgVideo.play().catch(() => {});
        }
      }
    }

    if (toggleBtn && !toggleBtn.dataset.bound) {
      toggleBtn.dataset.bound = '1';
      toggleBtn.addEventListener('click', () => {
        window.__korlanceBgPaused = !window.__korlanceBgPaused;
        syncPauseUi();
      });
    }

    syncPauseUi();
    return function updateActHud(actIdx) {
      const act = acts[actIdx];
      if (act && titleEl && titleEl.dataset.actIdx !== String(actIdx)) {
        titleEl.dataset.actIdx = String(actIdx);
        titleEl.textContent = act.title;
        if (subEl) subEl.textContent = act.sub;
      }
    };
  }

  // Guaranteed Canvas2D 3D-Projected fallback engine if Three.js CDN or WebGL is unavailable
  function startCanvas2DFallback(canvas, updateActHud) {
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    function resize2d() {
      canvas.width = window.innerWidth;
      canvas.height = window.innerHeight;
    }
    resize2d();
    window.addEventListener('resize', resize2d);

    const nodes = Array.from({ length: 160 }, (_, i) => ({
      a: (i / 160) * Math.PI * 2,
      r: 80 + (i % 7) * 52,
      y: ((i % 19) - 9) * 34,
      s: 1.4 + (i % 4) * 0.9,
      c: ['#18B0F8', '#0070F8', '#DCE7F5', '#FFFFFF'][i % 4],
    }));

    // Offscreen Particle-Text coordinates for BLUE ORIGIN (Canvas2D fallback)
    const ptCanvas = document.createElement('canvas');
    ptCanvas.width = 460;
    ptCanvas.height = 96;
    const ptCtx = ptCanvas.getContext('2d');
    const pt2d = [];
    if (ptCtx) {
      ptCtx.fillStyle = '#FFFFFF';
      ptCtx.font = '800 56px "Space Grotesk", Arial, sans-serif';
      ptCtx.textAlign = 'center';
      ptCtx.textBaseline = 'middle';
      ptCtx.fillText('BLUE ORIGIN', 230, 48);
      const data = ptCtx.getImageData(0, 0, 460, 96).data;
      for (let py = 0; py < 96; py += 4) {
        for (let px = 0; px < 460; px += 4) {
          if (data[(py * 460 + px) * 4 + 3] > 140) {
            pt2d.push({ ox: px - 230, oy: py - 48, ph: (px + py) * 0.05 });
          }
        }
      }
    }

    let t = 0;
    let pointerX = 0, pointerY = 0;
    window.addEventListener('mousemove', (e) => {
      pointerX = (e.clientX / Math.max(1, window.innerWidth) - 0.5) * 40;
      pointerY = (e.clientY / Math.max(1, window.innerHeight) - 0.5) * 28;
    }, { passive: true });

    function frame() {
      if (!window.__korlanceBgPaused) {
        t += 0.016;
      }
      const w = canvas.width;
      const h = canvas.height;
      ctx.clearRect(0, 0, w, h);

      const cx = (w >= 992 ? w * 0.68 : w * 0.5) + pointerX * 0.45;
      const cy = h * 0.5 + pointerY * 0.45 - Math.min(window.scrollY * 0.08, 120);

      // Ambient radial Electric-Blue & Sky-Blue portal glow
      const grad = ctx.createRadialGradient(cx, cy, 10, cx, cy, Math.min(w, h) * 0.55);
      grad.addColorStop(0, 'rgba(24, 176, 248, 0.34)');
      grad.addColorStop(0.45, 'rgba(0, 112, 248, 0.24)');
      grad.addColorStop(1, 'rgba(0, 22, 80, 0)');
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, w, h);

      // Concentric Portal Zoom rings + Orbital rings
      [0.7, 1, 1.38, 1.72].forEach((mult, idx) => {
        const portalPulse = 1 + ((t * 0.28 + idx * 0.25) % 0.45) * 0.12;
        ctx.save();
        ctx.translate(cx, cy);
        ctx.rotate(t * (idx % 2 === 0 ? 0.38 : -0.26) + idx);
        ctx.scale(portalPulse, (0.48 + Math.sin(t * 0.7 + idx) * 0.14) * portalPulse);
        ctx.beginPath();
        ctx.arc(0, 0, Math.min(w, h) * 0.18 * mult, 0, Math.PI * 2);
        ctx.strokeStyle = idx % 2 === 0 ? 'rgba(24, 176, 248, 0.52)' : 'rgba(220, 231, 245, 0.44)';
        ctx.lineWidth = 1.6;
        ctx.stroke();
        ctx.restore();
      });

      // Projected 3D crystal vertices & edges
      const verts = [
        [0, -1, 0], [0.85, -0.2, 0.5], [-0.85, -0.2, 0.5], [0, -0.2, -0.95],
        [0.85, 0.35, -0.5], [-0.85, 0.35, -0.5], [0, 0.35, 0.95], [0, 1, 0]
      ];
      const scaleR = Math.min(w, h) * 0.17;
      const cosY = Math.cos(t * 0.75), sinY = Math.sin(t * 0.75);
      const cosX = Math.cos(t * 0.45), sinX = Math.sin(t * 0.45);
      const proj = verts.map(([x, y, z]) => {
        const x1 = x * cosY - z * sinY;
        const z1 = x * sinY + z * cosY;
        const y2 = y * cosX - z1 * sinX;
        const z2 = y * sinX + z1 * cosX;
        const p = 3.2 / (3.2 - z2 * 0.65);
        return [cx + x1 * scaleR * p, cy + y2 * scaleR * p];
      });
      ctx.strokeStyle = 'rgba(24, 176, 248, 0.68)';
      ctx.lineWidth = 1.4;
      for (let i = 0; i < proj.length; i++) {
        for (let j = i + 1; j < proj.length; j++) {
          ctx.beginPath();
          ctx.moveTo(proj[i][0], proj[i][1]);
          ctx.lineTo(proj[j][0], proj[j][1]);
          ctx.stroke();
        }
      }

      // Glowing 2D Particle Text "BLUE ORIGIN" hovering above orbital core
      if (pt2d.length) {
        const ptScale = Math.min(1, w / 980);
        const ptCy = cy - scaleR * 1.15;
        ctx.fillStyle = '#18B0F8';
        ctx.globalAlpha = 0.78;
        for (let i = 0; i < pt2d.length; i++) {
          const p = pt2d[i];
          const px = cx + p.ox * ptScale + Math.sin(t * 1.8 + p.ph) * 1.4;
          const py = ptCy + p.oy * ptScale + Math.cos(t * 1.4 + p.ph) * 1.4;
          ctx.fillRect(px, py, 2, 2);
        }
        ctx.globalAlpha = 1;
      }

      // Orbiting star particles
      nodes.forEach((n, idx) => {
        const ang = n.a + t * (0.14 + (idx % 3) * 0.04);
        const px = w * 0.5 + Math.cos(ang) * (n.r * 1.6);
        const py = h * 0.5 + Math.sin(ang * 1.2) * (n.r * 0.85) + Math.sin(t + idx) * 14;
        ctx.fillStyle = n.c;
        ctx.globalAlpha = 0.55;
        ctx.beginPath();
        ctx.arc(px, py, n.s, 0, Math.PI * 2);
        ctx.fill();
      });
      ctx.globalAlpha = 1;

      const actIdx = Math.min(2, Math.floor((t % 12) / 4));
      updateActHud(actIdx);
      requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
  }

  function initContinuousWorld() {
    if (worldStarted) return;
    const canvas = document.getElementById('worldCanvas');
    if (!canvas) return;

    const titleEl = document.getElementById('reelActTitle');
    const subEl = document.getElementById('reelActSub');

    const acts = [
      {
        title: '01 · Transforming Classroom Theory Into Production Systems',
        sub: 'Students architect, test, and ship real deliverables with senior mentors.',
      },
      {
        title: '02 · Live Industry Sprints Across All 23 Engineering & Growth Domains',
        sub: 'Learn -> Intern -> Get Placed across structured hands-on cohorts.',
      },
      {
        title: '03 · Direct Readiness Across 32+ Tied-Up Startup Partners',
        sub: 'Verified skill portfolios connecting talent directly to hiring teams.',
      },
    ];

    const updateActHud = setupSinglePauseControl(titleEl, subEl, acts);

    if (typeof THREE === 'undefined') {
      return false;
    }

    let renderer;
    try {
      renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true, powerPreference: 'high-performance' });
    } catch (_) {
      worldStarted = true;
      startCanvas2DFallback(canvas, updateActHud);
      return true;
    }

    worldStarted = true;
    const scene = new THREE.Scene();
    scene.fog = new THREE.FogExp2(0x001650, 0.020);

    const camera = new THREE.PerspectiveCamera(50, window.innerWidth / Math.max(1, window.innerHeight), 0.1, 140);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
    renderer.setSize(window.innerWidth, window.innerHeight, false);

    scene.add(new THREE.AmbientLight(0xDCE7F5, 0.95));
    const keyLight = new THREE.PointLight(0x18B0F8, 4.6, 48);
    keyLight.position.set(6, 5, 10);
    scene.add(keyLight);
    const rimLight = new THREE.PointLight(0x0070F8, 4.4, 48);
    rimLight.position.set(-7, -4, 6);
    scene.add(rimLight);
    const deepLight = new THREE.PointLight(0x002080, 3.8, 48);
    deepLight.position.set(0, 6, -4);
    scene.add(deepLight);

    const focalRig = new THREE.Group();
    focalRig.position.set(window.innerWidth >= 992 ? 2.4 : 0, 0.1, 7.5);
    scene.add(focalRig);

    const coreMesh = new THREE.Mesh(
      new THREE.IcosahedronGeometry(1.78, 1),
      new THREE.MeshStandardMaterial({
        color: 0x0070F8,
        emissive: 0x002080,
        emissiveIntensity: 0.82,
        roughness: 0.18,
        metalness: 0.82,
        flatShading: true,
      })
    );
    focalRig.add(coreMesh);

    const knotMesh = new THREE.Mesh(
      new THREE.TorusKnotGeometry(2.42, 0.24, 110, 18),
      new THREE.MeshBasicMaterial({
        color: 0x18B0F8,
        wireframe: true,
        transparent: true,
        opacity: 0.38,
      })
    );
    focalRig.add(knotMesh);

    const ring1 = new THREE.Mesh(
      new THREE.TorusGeometry(3.25, 0.028, 12, 96),
      new THREE.MeshBasicMaterial({ color: 0x18B0F8, transparent: true, opacity: 0.68 })
    );
    ring1.rotation.x = Math.PI / 2.6;
    ring1.rotation.y = 0.45;
    focalRig.add(ring1);

    const ring2 = new THREE.Mesh(
      new THREE.TorusGeometry(3.85, 0.022, 12, 96),
      new THREE.MeshBasicMaterial({ color: 0x0070F8, transparent: true, opacity: 0.52 })
    );
    ring2.rotation.x = Math.PI / 3.5;
    ring2.rotation.y = -0.65;
    focalRig.add(ring2);

    const diamondGroup = new THREE.Group();
    const diamondGeo = new THREE.OctahedronGeometry(0.18, 0);
    const diamondMat = new THREE.MeshStandardMaterial({
      color: 0xDCE7F5,
      emissive: 0x18B0F8,
      emissiveIntensity: 0.88,
      roughness: 0.14,
    });
    for (let i = 0; i < 28; i++) {
      const shard = new THREE.Mesh(diamondGeo, diamondMat);
      const ang = (i / 28) * Math.PI * 2;
      const rad = 2.9 + (i % 5) * 0.95;
      shard.position.set(Math.cos(ang) * rad, Math.sin(ang * 2) * 1.4, Math.sin(ang) * rad);
      shard.scale.setScalar(0.65 + (i % 3) * 0.35);
      diamondGroup.add(shard);
    }
    focalRig.add(diamondGroup);

    // 3D Particle Text ("BLUE ORIGIN") rendered in WebGL particle space above orbital core
    const ptCanvas = document.createElement('canvas');
    ptCanvas.width = 560;
    ptCanvas.height = 112;
    const ptCtx = ptCanvas.getContext('2d');
    const particleTextPts = [];
    if (ptCtx) {
      ptCtx.fillStyle = '#FFFFFF';
      ptCtx.font = '800 64px "Space Grotesk", Arial, sans-serif';
      ptCtx.textAlign = 'center';
      ptCtx.textBaseline = 'middle';
      ptCtx.fillText('BLUE ORIGIN', 280, 56);
      const imgData = ptCtx.getImageData(0, 0, 560, 112).data;
      for (let py = 0; py < 112; py += 3) {
        for (let px = 0; px < 560; px += 3) {
          if (imgData[(py * 560 + px) * 4 + 3] > 140) {
            particleTextPts.push({
              x: (px - 280) * 0.0155,
              y: (56 - py) * 0.0155,
              z: (Math.random() - 0.5) * 0.28,
            });
          }
        }
      }
    }
    let particleTextPoints = null;
    if (particleTextPts.length) {
      const ptPos = new Float32Array(particleTextPts.length * 3);
      const ptCol = new Float32Array(particleTextPts.length * 3);
      const cSky = new THREE.Color(0x18B0F8);
      const cElec = new THREE.Color(0x0070F8);
      const cWhite = new THREE.Color(0xFFFFFF);
      particleTextPts.forEach((p, idx) => {
        ptPos[idx * 3] = p.x;
        ptPos[idx * 3 + 1] = p.y;
        ptPos[idx * 3 + 2] = p.z;
        const mixC = idx % 3 === 0 ? cWhite : (p.x < 0 ? cElec : cSky);
        ptCol[idx * 3] = mixC.r;
        ptCol[idx * 3 + 1] = mixC.g;
        ptCol[idx * 3 + 2] = mixC.b;
      });
      const ptGeo = new THREE.BufferGeometry();
      ptGeo.setAttribute('position', new THREE.BufferAttribute(ptPos, 3));
      ptGeo.setAttribute('color', new THREE.BufferAttribute(ptCol, 3));
      const ptMat = new THREE.PointsMaterial({
        size: 0.095,
        vertexColors: true,
        transparent: true,
        opacity: 0.92,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
      });
      particleTextPoints = new THREE.Points(ptGeo, ptMat);
      particleTextPoints.position.set(0, 2.75, 0.4);
      focalRig.add(particleTextPoints);
    }

    const cameraPath = new THREE.CatmullRomCurve3([
      new THREE.Vector3(0, 0.25, 16.5),
      new THREE.Vector3(1.6, 0.7, 9.5),
      new THREE.Vector3(-1.4, -0.35, 3.0),
      new THREE.Vector3(1.2, 0.45, -4.5),
      new THREE.Vector3(0, 0.1, -11.5),
    ]);

    // Concentric 3D Portal Zoom Rings distributed along the camera flight tunnel
    const portalTunnelGroup = new THREE.Group();
    const portalColors = [0x002080, 0x0070F8, 0x18B0F8];
    const portalRings = [];
    for (let i = 0; i < 10; i++) {
      const pt = cameraPath.getPointAt(0.08 + i * 0.095);
      const pMesh = new THREE.Mesh(
        new THREE.TorusGeometry(4.6 + (i % 3) * 0.65, 0.032, 12, 96),
        new THREE.MeshBasicMaterial({
          color: portalColors[i % portalColors.length],
          transparent: true,
          opacity: 0.42,
        })
      );
      pMesh.position.copy(pt);
      pMesh.lookAt(pt.x * 0.35, pt.y * 0.35, pt.z - 6);
      portalTunnelGroup.add(pMesh);
      portalRings.push(pMesh);
    }
    scene.add(portalTunnelGroup);

    const splatCount = 950;
    const positions = new Float32Array(splatCount * 3);
    const colors = new Float32Array(splatCount * 3);
    const sizes = new Float32Array(splatCount);
    const palette = [
      new THREE.Color(0x001650),
      new THREE.Color(0x002080),
      new THREE.Color(0x0070F8),
      new THREE.Color(0x18B0F8),
    ];

    for (let i = 0; i < splatCount; i++) {
      const t = i / splatCount;
      const anchor = cameraPath.getPointAt(t);
      const radius = 2.8 + Math.random() * 14.0;
      const angle = Math.random() * Math.PI * 2;
      positions[i * 3] = anchor.x + Math.cos(angle) * radius;
      positions[i * 3 + 1] = anchor.y + Math.sin(angle) * (radius * 0.65);
      positions[i * 3 + 2] = anchor.z + (Math.random() - 0.5) * 10;

      const c = palette[i % palette.length];
      colors[i * 3] = c.r;
      colors[i * 3 + 1] = c.g;
      colors[i * 3 + 2] = c.b;
      sizes[i] = 16.0 + Math.random() * 40.0;
    }

    const splatGeo = new THREE.BufferGeometry();
    splatGeo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
    splatGeo.setAttribute('color', new THREE.BufferAttribute(colors, 3));
    splatGeo.setAttribute('aSize', new THREE.BufferAttribute(sizes, 1));

    const splatMat = new THREE.ShaderMaterial({
      uniforms: {
        uTime: { value: 0 },
        uPixelRatio: { value: Math.min(window.devicePixelRatio || 1, 1.75) },
      },
      vertexShader: `
        attribute float aSize;
        varying vec3 vColor;
        varying float vAlpha;
        uniform float uTime;
        uniform float uPixelRatio;
        void main() {
          vColor = color;
          vec3 pos = position;
          pos.y += sin(uTime * 0.45 + position.z * 0.14) * 0.28;
          vec4 mvPos = modelViewMatrix * vec4(pos, 1.0);
          float dist = max(1.0, -mvPos.z);
          gl_PointSize = aSize * uPixelRatio * (11.5 / dist);
          vAlpha = clamp(1.0 - (dist / 52.0), 0.16, 0.76);
          gl_Position = projectionMatrix * mvPos;
        }
      `,
      fragmentShader: `
        varying vec3 vColor;
        varying float vAlpha;
        void main() {
          vec2 uv = gl_PointCoord - vec2(0.5);
          float r2 = dot(uv, uv);
          float gaussian = exp(-r2 * 11.5);
          if (gaussian < 0.02) discard;
          gl_FragColor = vec4(vColor, gaussian * vAlpha);
        }
      `,
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
      vertexColors: true,
    });

    scene.add(new THREE.Points(splatGeo, splatMat));

    let timeSec = 0;
    const totalCycle = 12.0;
    let scrollT = 0, targetT = 0;
    let pointerX = 0, pointerY = 0;
    let lastTs = performance.now();

    function updateTargetScroll() {
      const maxScroll = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
      targetT = Math.min(0.98, Math.max(0.0, window.scrollY / maxScroll));
    }
    window.addEventListener('scroll', updateTargetScroll, { passive: true });
    window.addEventListener('mousemove', (e) => {
      pointerX = (e.clientX / window.innerWidth - 0.5) * 1.4;
      pointerY = (e.clientY / window.innerHeight - 0.5) * 0.9;
    }, { passive: true });

    window.addEventListener('resize', () => {
      camera.aspect = window.innerWidth / Math.max(1, window.innerHeight);
      camera.updateProjectionMatrix();
      renderer.setSize(window.innerWidth, window.innerHeight, false);
      focalRig.position.x = window.innerWidth >= 992 ? 2.4 : 0;
    });

    let introZoom = 5.5;
    function animate(now) {
      const dt = Math.min(0.05, Math.max(0.008, (now - lastTs) / 1000));
      lastTs = now;
      introZoom *= Math.pow(0.04, dt);

      if (!window.__korlanceBgPaused) {
        timeSec = (timeSec + dt) % totalCycle;
        splatMat.uniforms.uTime.value += dt;

        coreMesh.rotation.y += 0.0085;
        coreMesh.rotation.x += 0.0042;
        knotMesh.rotation.y -= 0.0058;
        knotMesh.rotation.z += 0.0036;
        diamondGroup.rotation.y += 0.0052;
        ring1.rotation.z += 0.006;
        ring2.rotation.z -= 0.0046;
        if (particleTextPoints) {
          particleTextPoints.rotation.y = Math.sin(timeSec * 0.75) * 0.14 + pointerX * 0.08;
          particleTextPoints.position.y = 2.72 + Math.sin(timeSec * 1.3) * 0.09;
        }
        portalRings.forEach((pr, idx) => {
          pr.rotation.z += (idx % 2 === 0 ? 0.004 : -0.0035);
          const sc = 1 + Math.sin(timeSec * 1.2 + idx * 0.6) * 0.05;
          pr.scale.set(sc, sc, 1);
        });
      }

      const actIdx = Math.min(2, Math.floor(timeSec / 4.0));
      updateActHud(actIdx);

      scrollT += (targetT - scrollT) * 0.05;
      const camPos = cameraPath.getPointAt(scrollT);
      camera.position.set(
        camPos.x + pointerX * 0.65,
        camPos.y - pointerY * 0.45,
        camPos.z + introZoom
      );

      const targetRigZ = camPos.z - 8.5;
      focalRig.position.z += (targetRigZ - focalRig.position.z) * 0.06;
      const shiftX = (window.innerWidth >= 992 ? (actIdx === 1 ? -1.2 : 2.3) : 0);
      focalRig.position.x += (shiftX - focalRig.position.x) * 0.02;

      camera.lookAt(camPos.x * 0.35, camPos.y * 0.35, camPos.z - 9);
      renderer.render(scene, camera);
      requestAnimationFrame(animate);
    }

    requestAnimationFrame(animate);
    return true;
  }

  // Boot 3D scene + smooth scroll + GSAP reveals consistently on laptop & mobile
  let gsapBooted = false;
  function initScrollReveals() {
    if (gsapBooted || typeof gsap === 'undefined' || typeof ScrollTrigger === 'undefined') return false;
    gsapBooted = true;
    gsap.registerPlugin(ScrollTrigger);

    document.querySelectorAll('.k-word-reveal').forEach(el => {
      gsap.from(el.querySelectorAll('.k-word-inner'), {
        yPercent: 112,
        opacity: 0,
        duration: 1.0,
        stagger: 0.04,
        ease: 'power3.out',
        scrollTrigger: { trigger: el, start: 'top 88%', once: true },
      });
    });

    gsap.utils.toArray('[data-reveal]').forEach(el => {
      gsap.from(el, {
        y: 30,
        opacity: 0,
        duration: 0.95,
        ease: 'power3.out',
        scrollTrigger: { trigger: el, start: 'top 88%', once: true },
      });
    });

    gsap.utils.toArray('[data-verified-seal]').forEach(seal => {
      gsap.from(seal, {
        scale: 0.88,
        opacity: 0,
        duration: 0.95,
        ease: 'power3.out',
        scrollTrigger: { trigger: seal, start: 'top 86%', once: true },
      });
    });

    gsap.utils.toArray('.k-ios-section').forEach(section => {
      gsap.fromTo(
        section,
        { scale: 0.97, borderRadius: '28px' },
        {
          scale: 1,
          borderRadius: '0px',
          ease: 'power2.out',
          scrollTrigger: {
            trigger: section,
            start: 'top 95%',
            end: 'top 25%',
            scrub: 0.55,
          },
        }
      );
    });

    const journeyStroke = document.getElementById('journeyPathStroke');
    if (journeyStroke) {
      const len = journeyStroke.getTotalLength();
      journeyStroke.style.strokeDasharray = len;
      journeyStroke.style.strokeDashoffset = len;
      gsap.to(journeyStroke, {
        strokeDashoffset: 0,
        ease: 'none',
        scrollTrigger: {
          trigger: '#journey',
          start: 'top 75%',
          end: 'bottom 70%',
          scrub: 0.9,
        },
      });
    }
    return true;
  }

  function bootWorld() {
    initSmoothScroll();
    initScrollReveals();
    const worldOk = initContinuousWorld();
    if (worldOk && lenisBooted && gsapBooted) return;

    let attempts = 0;
    const retryTimer = setInterval(() => {
      attempts += 1;
      initSmoothScroll();
      initScrollReveals();
      initContinuousWorld();
      if ((worldStarted && lenisBooted && gsapBooted) || attempts >= 15) {
        clearInterval(retryTimer);
        const canvas = document.getElementById('worldCanvas');
        if (canvas && !worldStarted) {
          worldStarted = true;
          const titleEl = document.getElementById('reelActTitle');
          const subEl = document.getElementById('reelActSub');
          const updateActHud = setupSinglePauseControl(titleEl, subEl, [
            { title: '01 · Transforming Classroom Theory Into Production Systems', sub: 'Students architect, test, and ship real deliverables with senior mentors.' },
            { title: '02 · Live Industry Sprints Across All 23 Engineering & Growth Domains', sub: 'Learn -> Intern -> Get Placed across structured hands-on cohorts.' },
            { title: '03 · Direct Readiness Across 32+ Tied-Up Startup Partners', sub: 'Verified skill portfolios connecting talent directly to hiring teams.' },
          ]);
          startCanvas2DFallback(canvas, updateActHud);
        }
      }
    }, 100);
  }

  // 5. GSAP Word Reveals, iOS Spatial Section Cards, Depth Telemetry & Filters
  function setupWorldDom() {
    document.querySelectorAll('.k-word-reveal').forEach(el => {
      if (el.dataset.wordsWrapped) return;
      el.dataset.wordsWrapped = '1';
      const words = el.textContent.trim().split(/\s+/);
      el.innerHTML = words.map(w => `<span class="k-word-wrap"><span class="k-word-inner">${w}</span></span>`).join(' ');
    });

    bootWorld();

    const depthDots = document.querySelectorAll('.k-depth-dot[data-section-target]');
    const depthLabel = document.getElementById('depthRailSceneName');
    if (depthDots.length) {
      const syncDepthRail = () => {
        let activeIdx = 0;
        const mid = window.scrollY + window.innerHeight * 0.42;
        depthDots.forEach((dot, idx) => {
          const sec = document.querySelector(dot.getAttribute('data-section-target'));
          if (sec && sec.offsetTop <= mid) activeIdx = idx;
        });
        depthDots.forEach((dot, idx) => dot.classList.toggle('is-active', idx === activeIdx));
        if (depthLabel && depthDots[activeIdx]) {
          depthLabel.textContent = depthDots[activeIdx].getAttribute('data-scene-label') || 'WORLD';
        }
      };
      window.addEventListener('scroll', syncDepthRail, { passive: true });
      syncDepthRail();
    }

    document.querySelectorAll('[data-domain-filter]').forEach(btn => {
      btn.addEventListener('click', function () {
        const filter = this.getAttribute('data-domain-filter');
        document.querySelectorAll('[data-domain-filter]').forEach(b => b.classList.remove('is-active'));
        this.classList.add('is-active');
        document.querySelectorAll('.k-domain-grid-item').forEach(card => {
          const cat = card.getAttribute('data-domain-kind');
          card.style.display = (filter === 'all' || cat === filter) ? '' : 'none';
        });
        if (typeof ScrollTrigger !== 'undefined') ScrollTrigger.refresh();
      });
    });
  }

  if (document.readyState === 'loading') {
    window.addEventListener('DOMContentLoaded', setupWorldDom);
  } else {
    setupWorldDom();
  }
})();
