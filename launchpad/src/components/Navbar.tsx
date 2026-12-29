import { useState } from 'react';
import { motion, AnimatePresence } from 'motion/react';
import { Menu, X } from 'lucide-react';
import { ParticleLogo } from './ParticleLogo';
import type { NavSection } from '../types';

interface NavbarProps {
  activeSection: NavSection;
  onNavigate: (section: NavSection, href: string) => void;
  onGetStarted: () => void;
  onLogoClick: () => void;
}

const NAV_LINKS: { id: NavSection; label: string; href: string }[] = [
  { id: 'explore', label: 'Explore', href: '#explore' },
  { id: 'internships', label: 'Internships', href: '#internships' },
  { id: 'how-it-works', label: 'How It Works', href: '#how-it-works' },
  { id: 'about', label: 'About Us', href: '#about' },
];

/**
 * Transparent floating navbar overlaid cleanly on top of the full-screen video hero.
 */
export function Navbar({
  activeSection,
  onNavigate,
  onGetStarted,
  onLogoClick,
}: NavbarProps) {
  const [mobileOpen, setMobileOpen] = useState(false);

  const handleLinkClick = (section: NavSection, href: string) => {
    setMobileOpen(false);
    onNavigate(section, href);
  };

  return (
    <header className="fixed inset-x-0 top-0 z-50 w-full bg-gradient-to-b from-black/65 via-black/25 to-transparent">
      <div className="mx-auto flex max-w-[1440px] items-center justify-between px-4 py-4 sm:px-6 lg:px-8">
        {/* Left: Crisp Light BLUE ORIGIN Logo */}
        <ParticleLogo variant="light" onClick={onLogoClick} />

        {/* Center: Translucent Nav Links with Sliding Cyan Underline */}
        <nav
          aria-label="Primary navigation"
          className="hidden md:flex items-center gap-1 rounded-full bg-black/35 px-2 py-1.5 border border-white/15 backdrop-blur-md"
        >
          {NAV_LINKS.map((link) => {
            const isActive = activeSection === link.id;
            return (
              <a
                key={link.id}
                href={link.href}
                onClick={(e) => {
                  e.preventDefault();
                  handleLinkClick(link.id, link.href);
                }}
                className={`relative px-4 py-2 text-sm font-semibold transition-colors ${
                  isActive ? 'text-white' : 'text-white/75 hover:text-white'
                }`}
              >
                <span>{link.label}</span>
                {isActive && (
                  <motion.span
                    layoutId="nav-active-underline"
                    transition={{ type: 'spring', stiffness: 420, damping: 32 }}
                    className="absolute inset-x-4 bottom-1 h-[2px] rounded-full bg-cyan-400"
                  />
                )}
              </a>
            );
          })}
        </nav>

        {/* Right: Clean Get Started Pill + Mobile Hamburger */}
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={onGetStarted}
            className="hidden md:inline-flex rounded-full bg-white hover:bg-cyan-400 px-5 py-2.5 text-sm font-bold text-slate-950 transition-colors cursor-pointer shadow-[0_8px_24px_rgba(0,0,0,0.35)]"
          >
            Get Started
          </button>

          <button
            type="button"
            onClick={() => setMobileOpen((prev) => !prev)}
            className="inline-flex md:hidden h-10 w-10 items-center justify-center rounded-full bg-black/45 border border-white/20 text-white backdrop-blur-md cursor-pointer"
            aria-label={mobileOpen ? 'Close navigation menu' : 'Open navigation menu'}
            aria-expanded={mobileOpen}
          >
            {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
      </div>

      {/* Mobile Dropdown Menu */}
      <AnimatePresence>
        {mobileOpen && (
          <motion.div
            initial={{ opacity: 0, y: -8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -8 }}
            transition={{ duration: 0.2 }}
            className="md:hidden px-4 pb-4"
          >
            <div className="rounded-2xl bg-slate-950/90 border border-white/15 p-4 space-y-1 backdrop-blur-xl">
              {NAV_LINKS.map((link) => {
                const isActive = activeSection === link.id;
                return (
                  <a
                    key={link.id}
                    href={link.href}
                    onClick={(e) => {
                      e.preventDefault();
                      handleLinkClick(link.id, link.href);
                    }}
                    className={`flex items-center justify-between rounded-xl px-4 py-3 text-sm font-semibold transition-colors ${
                      isActive
                        ? 'bg-cyan-500/20 text-cyan-300'
                        : 'text-white/85 hover:bg-white/10'
                    }`}
                  >
                    <span>{link.label}</span>
                    {isActive && (
                      <span className="h-2 w-2 rounded-full bg-cyan-400" />
                    )}
                  </a>
                );
              })}
              <div className="pt-2">
                <button
                  type="button"
                  onClick={() => {
                    setMobileOpen(false);
                    onGetStarted();
                  }}
                  className="w-full rounded-full bg-white hover:bg-cyan-400 py-3 text-sm font-bold text-slate-950 transition-colors cursor-pointer"
                >
                  Get Started
                </button>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </header>
  );
}
