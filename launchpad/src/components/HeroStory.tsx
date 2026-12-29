import { useEffect, useRef, useState } from 'react';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { motion, AnimatePresence } from 'motion/react';
import { ArrowRight } from 'lucide-react';
import { ParticleQuote } from './ParticleQuote';

gsap.registerPlugin(ScrollTrigger);

interface HeroStoryProps {
  onApply: () => void;
  onSkipStory?: () => void;
}

/**
 * Framer-grade full-screen (100vw x 100dvh) 1080p video hero for BLUE ORIGIN.
 * The celebration/portal-ring segment has been cleanly trimmed out of `/hero-story.mp4`
 * with a smooth baked-in crossfade straight from Certificate -> Desk.
 */
export function HeroStory({ onApply, onSkipStory }: HeroStoryProps) {
  const sectionRef = useRef<HTMLElement | null>(null);
  const videoRef = useRef<HTMLVideoElement | null>(null);

  const [isReady, setIsReady] = useState(false);
  const [scrollPortal, setScrollPortal] = useState(0);

  useEffect(() => {
    const video = videoRef.current;
    if (!video) return;
    video.muted = true;
    video.loop = true;
    video.play().catch(() => {});
  }, []);

  useEffect(() => {
    const el = sectionRef.current;
    if (!el) return;

    const ctx = gsap.context(() => {
      ScrollTrigger.create({
        trigger: el,
        start: 'top top',
        end: 'bottom top',
        scrub: true,
        onUpdate: (self) => {
          setScrollPortal(self.progress);
        },
      });
    }, el);

    return () => ctx.revert();
  }, []);

  const scrollOverlayOpacity = scrollPortal > 0.4 ? Math.min(1, (scrollPortal - 0.4) / 0.5) : 0;

  return (
    <section
      id="explore"
      ref={sectionRef}
      className="relative w-screen h-[100dvh] min-h-[600px] bg-[#050608] overflow-hidden"
    >
      {/* Minimal loading state */}
      <AnimatePresence>
        {!isReady && (
          <motion.div
            initial={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.45, ease: 'easeOut' }}
            className="absolute inset-0 z-40 flex flex-col items-center justify-center bg-[#050608]"
          >
            <span className="font-display text-lg font-black tracking-[0.16em] text-white/90">
              BLUE <span className="text-cyan-400">ORIGIN</span>
            </span>
            <div className="mt-4 h-[2px] w-40 overflow-hidden rounded-full bg-white/10">
              <div className="h-full w-1/2 animate-pulse rounded-full bg-cyan-400" />
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Full-bleed 1080p edge-to-edge video */}
      <div
        className="absolute inset-0 z-10 overflow-hidden bg-[#050608]"
        style={{
          transform: `scale(${1 + scrollPortal * 0.08})`,
          transition: 'transform 0.12s linear',
        }}
      >
        <video
          ref={videoRef}
          src="/hero-story.mp4"
          autoPlay
          muted
          loop
          playsInline
          preload="auto"
          onCanPlay={() => setIsReady(true)}
          onLoadedData={() => setIsReady(true)}
          className="h-full w-full object-cover object-center select-none pointer-events-none"
        />

        {/* Subtle bottom scrim */}
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-x-0 bottom-0 h-56"
          style={{
            background:
              'linear-gradient(180deg, rgba(5,6,8,0) 0%, rgba(5,6,8,0.52) 55%, rgba(5,6,8,0.92) 100%)',
          }}
        />
        {/* Clean corner blend */}
        <div
          aria-hidden="true"
          className="pointer-events-none absolute bottom-0 right-0 h-28 w-28"
          style={{
            background: 'radial-gradient(circle at 82% 82%, rgba(5,6,8,0.96) 0%, rgba(5,6,8,0) 70%)',
          }}
        />
      </div>

      {/* Minimal Framer-grade bottom editorial overlay */}
      <div className="absolute inset-x-0 bottom-7 sm:bottom-10 z-30 mx-auto max-w-[1440px] px-5 sm:px-8 lg:px-10">
        <div className="flex flex-col items-center text-center gap-3">
          <p className="font-accent text-[11px] font-bold uppercase tracking-[0.22em] text-cyan-300/90">
            Student to Industry · Built Through Real Work
          </p>

          <ParticleQuote />

          <div className="mt-1 flex flex-wrap items-center justify-center gap-3">
            <button
              type="button"
              onClick={onApply}
              className="group inline-flex items-center gap-2 rounded-full bg-white hover:bg-cyan-400 px-6 py-2.5 text-sm font-semibold text-slate-950 transition-all duration-200 shadow-[0_10px_28px_rgba(0,0,0,0.4)] cursor-pointer"
            >
              <span>Apply for Internship</span>
              <ArrowRight className="h-4 w-4 transition-transform duration-200 group-hover:translate-x-0.5" />
            </button>

            {onSkipStory && (
              <button
                type="button"
                onClick={onSkipStory}
                className="inline-flex items-center rounded-full border border-white/20 bg-white/[0.06] hover:bg-white/[0.14] px-5 py-2.5 text-sm font-medium text-white/90 backdrop-blur-md transition-colors cursor-pointer"
              >
                Explore 23 domains
              </button>
            )}
          </div>
        </div>
      </div>

      {/* Smooth scroll fade into dark obsidian lower page */}
      {scrollOverlayOpacity > 0.01 && (
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-0 z-40"
          style={{
            background: `linear-gradient(180deg, rgba(5,6,8,${scrollOverlayOpacity * 0.2}) 0%, rgba(5,6,8,${scrollOverlayOpacity}) 100%)`,
          }}
        />
      )}
    </section>
  );
}
