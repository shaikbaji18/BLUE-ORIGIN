interface ParticleLogoProps {
  onClick?: () => void;
  variant?: 'dark' | 'light';
}

/**
 * Clean studio brand logo for BLUE ORIGIN:
 * Minimal 3-diamond geometric mark (inspired by the reference image) + crisp Montserrat wordmark.
 */
export function ParticleLogo({ onClick, variant = 'dark' }: ParticleLogoProps) {
  const isLight = variant === 'light';

  return (
    <a
      href="#top"
      onClick={(e) => {
        if (onClick) {
          e.preventDefault();
          onClick();
        }
      }}
      className="group inline-flex items-center gap-2.5 focus:outline-none focus-visible:ring-2 focus-visible:ring-cyan-400 rounded-lg px-1 py-0.5"
      aria-label="BLUE ORIGIN home"
    >
      {/* 3-diamond geometric mark */}
      <span className="relative inline-flex h-8 w-8 shrink-0 items-center justify-center" aria-hidden="true">
        <span
          className={`absolute top-[2px] left-1/2 h-[10px] w-[10px] -translate-x-1/2 rotate-45 rounded-[2px] transition-transform duration-300 group-hover:-translate-y-0.5 ${
            isLight ? 'bg-white' : 'bg-slate-900'
          }`}
        />
        <span className="absolute bottom-[4px] left-[4px] h-[10px] w-[10px] rotate-45 rounded-[2px] bg-cyan-400 transition-transform duration-300 group-hover:-translate-x-0.5" />
        <span className="absolute bottom-[4px] right-[4px] h-[10px] w-[10px] rotate-45 rounded-[2px] bg-amber-400 transition-transform duration-300 group-hover:translate-x-0.5" />
      </span>

      {/* Crisp wordmark */}
      <span
        className={`font-display text-lg sm:text-[20px] font-black tracking-[0.04em] leading-none select-none ${
          isLight ? 'text-white' : 'text-slate-900'
        }`}
      >
        BLUE <span className="text-cyan-400">ORIGIN</span>
      </span>
    </a>
  );
}
