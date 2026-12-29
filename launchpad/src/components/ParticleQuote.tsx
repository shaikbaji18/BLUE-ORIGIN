import { useEffect, useRef } from 'react';
import { useReducedMotion } from '../hooks/useReducedMotion';

interface DustParticle {
  tx: number;
  ty: number;
  x: number;
  y: number;
  vx: number;
  vy: number;
  color: string;
  size: number;
  scatteredAt: number;
}

const QUOTE_TEXT = 'From campus to career, one real project at a time.';

interface ParticleQuoteProps {
  className?: string;
}

/**
 * Draws the company quote with cyan (#22d3ee) and white (#ffffff) particles.
 * On mouse hover or finger touch, letters near the pointer break into dust,
 * then reform back into crisp text in ~1 second.
 * Keeps real screen-reader text via sr-only.
 */
export function ParticleQuote({ className = '' }: ParticleQuoteProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const reducedMotion = useReducedMotion();

  useEffect(() => {
    const container = containerRef.current;
    const canvas = canvasRef.current;
    if (!container || !canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    let rafId = 0;
    let width = 760;
    let height = 64;
    let particles: DustParticle[] = [];

    const buildParticles = () => {
      const rect = container.getBoundingClientRect();
      width = Math.max(280, Math.min(820, Math.floor(rect.width || 760)));
      const isNarrow = width < 520;
      const fontSize = isNarrow ? 14 : 18;
      height = isNarrow ? 64 : 44;

      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = width * dpr;
      canvas.height = height * dpr;
      canvas.style.width = `${width}px`;
      canvas.style.height = `${height}px`;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

      const off = document.createElement('canvas');
      off.width = width;
      off.height = height;
      const offCtx = off.getContext('2d');
      if (!offCtx) return;

      offCtx.clearRect(0, 0, width, height);
      offCtx.fillStyle = '#ffffff';
      offCtx.font = `600 ${fontSize}px "Plus Jakarta Sans", "Outfit", sans-serif`;
      offCtx.textAlign = 'center';
      offCtx.textBaseline = 'middle';

      if (isNarrow) {
        offCtx.fillText('From campus to career,', width / 2, height * 0.32);
        offCtx.fillText('one real project at a time.', width / 2, height * 0.72);
      } else {
        offCtx.fillText(QUOTE_TEXT, width / 2, height / 2);
      }

      const data = offCtx.getImageData(0, 0, width, height).data;
      const next: DustParticle[] = [];
      const step = isNarrow ? 2 : 2;

      for (let y = 0; y < height; y += step) {
        for (let x = 0; x < width; x += step) {
          const alpha = data[(y * width + x) * 4 + 3];
          if (alpha > 95) {
            const isCyan = (x + y * 2) % 5 === 0 || (x > width * 0.62 && x < width * 0.78);
            next.push({
              tx: x,
              ty: y,
              x,
              y,
              vx: 0,
              vy: 0,
              color: isCyan ? '#22d3ee' : '#f8fafc',
              size: isNarrow ? 1.5 : 1.75,
              scatteredAt: 0,
            });
          }
        }
      }
      particles = next;
    };

    const scatterAtPoint = (clientX: number, clientY: number) => {
      if (reducedMotion) return;
      const rect = canvas.getBoundingClientRect();
      const px = ((clientX - rect.left) / rect.width) * width;
      const py = ((clientY - rect.top) / rect.height) * height;
      const radius = 44;
      const radiusSq = radius * radius;
      const now = performance.now();

      for (let i = 0; i < particles.length; i++) {
        const p = particles[i];
        const dx = p.x - px;
        const dy = p.y - py;
        const distSq = dx * dx + dy * dy;
        if (distSq < radiusSq) {
          const dist = Math.sqrt(distSq) || 1;
          const force = (radius - dist) / radius;
          const angle = Math.atan2(dy, dx) + (Math.random() - 0.5) * 0.9;
          p.vx += Math.cos(angle) * (2.6 + force * 5.8);
          p.vy += Math.sin(angle) * (2.6 + force * 5.8) - Math.random() * 1.6;
          p.scatteredAt = now;
        }
      }
    };

    const onMouseMove = (e: MouseEvent) => scatterAtPoint(e.clientX, e.clientY);
    const onTouchMove = (e: TouchEvent) => {
      const t = e.touches[0];
      if (t) scatterAtPoint(t.clientX, t.clientY);
    };
    const onTouchStart = (e: TouchEvent) => {
      const t = e.touches[0];
      if (t) scatterAtPoint(t.clientX, t.clientY);
    };

    buildParticles();
    if (document.fonts && document.fonts.ready) {
      document.fonts.ready.then(buildParticles);
    }

    const resizeObserver = new ResizeObserver(buildParticles);
    resizeObserver.observe(container);

    canvas.addEventListener('mousemove', onMouseMove);
    canvas.addEventListener('touchstart', onTouchStart, { passive: true });
    canvas.addEventListener('touchmove', onTouchMove, { passive: true });

    const render = () => {
      ctx.clearRect(0, 0, width, height);
      const now = performance.now();

      for (let i = 0; i < particles.length; i++) {
        const p = particles[i];
        if (!reducedMotion) {
          // Reform back smoothly in ~1 second after scatter
          const elapsed = p.scatteredAt ? now - p.scatteredAt : 9999;
          const reformFactor = elapsed < 120 ? 0.015 : elapsed < 950 ? 0.11 : 0.22;

          p.vx += (p.tx - p.x) * reformFactor;
          p.vy += (p.ty - p.y) * reformFactor;
          p.vx *= 0.8;
          p.vy *= 0.8;
          p.x += p.vx;
          p.y += p.vy;
        }

        ctx.fillStyle = p.color;
        ctx.fillRect(p.x, p.y, p.size, p.size);
      }

      if (!reducedMotion) {
        rafId = requestAnimationFrame(render);
      }
    };

    render();

    return () => {
      cancelAnimationFrame(rafId);
      resizeObserver.disconnect();
      canvas.removeEventListener('mousemove', onMouseMove);
      canvas.removeEventListener('touchstart', onTouchStart);
      canvas.removeEventListener('touchmove', onTouchMove);
    };
  }, [reducedMotion]);

  return (
    <div
      ref={containerRef}
      className={`relative mx-auto flex w-full max-w-[820px] items-center justify-center ${className}`}
    >
      <canvas
        ref={canvasRef}
        aria-hidden="true"
        className="cursor-crosshair select-none touch-none"
      />
      <span className="sr-only">{QUOTE_TEXT}</span>
    </div>
  );
}
