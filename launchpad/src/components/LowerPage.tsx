import { useMemo, useState } from 'react';
import { motion, AnimatePresence } from 'motion/react';
import { ArrowUpRight, ChevronDown, Search } from 'lucide-react';
import {
  ALL_DOMAINS,
  FAQ_ITEMS,
  HOW_IT_WORKS,
  PLACEHOLDER_STATS,
  type DomainItem,
} from '../data/content';
import { ReviewSection } from './ReviewSection';

interface LowerPageProps {
  onApply: (trackId?: string) => void;
  onGetStarted: () => void;
  onOpenStories: () => void;
}

const CATEGORIES: ('All' | DomainItem['category'])[] = [
  'All',
  'Software & AI',
  'Core Engineering',
  'Business & Growth',
  'Emerging Tech',
];

export function LowerPage({ onApply, onGetStarted }: LowerPageProps) {
  const [openFaq, setOpenFaq] = useState<number | null>(0);
  const [activeCategory, setActiveCategory] = useState<'All' | DomainItem['category']>('All');
  const [searchQuery, setSearchQuery] = useState('');

  const filteredDomains = useMemo(() => {
    return ALL_DOMAINS.filter((d) => {
      const matchCat = activeCategory === 'All' || d.category === activeCategory;
      const q = searchQuery.trim().toLowerCase();
      const matchQuery =
        !q ||
        d.title.toLowerCase().includes(q) ||
        d.description.toLowerCase().includes(q) ||
        d.category.toLowerCase().includes(q);
      return matchCat && matchQuery;
    });
  }, [activeCategory, searchQuery]);

  return (
    <div className="bg-[#050608] text-slate-100">
      {/* How It Works */}
      <section
        id="how-it-works"
        className="mx-auto max-w-[1440px] px-4 sm:px-6 lg:px-8 py-20 scroll-mt-20"
      >
        <div className="max-w-2xl">
          <span className="inline-block rounded-full bg-cyan-500/10 border border-cyan-400/25 px-3 py-1 text-[11px] font-bold uppercase tracking-[0.16em] text-cyan-300 font-accent">
            How It Works
          </span>
          <h2 className="mt-4 font-heading text-3xl sm:text-5xl font-extrabold tracking-tight text-white">
            Four clear steps from campus to career readiness
          </h2>
          <p className="mt-4 text-base text-slate-400 leading-relaxed">
            Every sprint turns classroom fundamentals into visible project work you can explain
            confidently in interviews.
          </p>
        </div>

        <div className="mt-12 grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {HOW_IT_WORKS.map((item, idx) => (
            <motion.div
              key={item.step}
              initial={{ opacity: 0, y: 18 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.25 }}
              transition={{ duration: 0.4, delay: idx * 0.06 }}
              className="lp-card rounded-3xl p-6 flex flex-col transition-colors"
            >
              <div className="flex items-center justify-between mb-6">
                <span className="font-display text-3xl font-black text-cyan-400">
                  {item.step}
                </span>
                <span className="rounded-full bg-white/[0.06] border border-white/10 px-2.5 py-1 text-[11px] font-semibold text-slate-300">
                  {item.badge}
                </span>
              </div>
              <h3 className="font-heading text-xl font-bold text-white">{item.title}</h3>
              <p className="mt-2.5 text-sm text-slate-400 leading-relaxed">
                {item.description}
              </p>
            </motion.div>
          ))}
        </div>
      </section>

      {/* All 23 Internship Domains (matching Korlance / BLUE ORIGIN recruitment platform) */}
      <section
        id="internships"
        className="mx-auto max-w-[1440px] px-4 sm:px-6 lg:px-8 py-20 scroll-mt-20"
      >
        <div className="flex flex-col lg:flex-row lg:items-end lg:justify-between gap-6">
          <div className="max-w-2xl">
            <span className="inline-block rounded-full bg-cyan-500/10 border border-cyan-400/25 px-3 py-1 text-[11px] font-bold uppercase tracking-[0.16em] text-cyan-300 font-accent">
              All 23 Internship Domains
            </span>
            <h2 className="mt-4 font-heading text-3xl sm:text-5xl font-extrabold tracking-tight text-white">
              Choose the domain that matches your future
            </h2>
          </div>

          <div className="relative w-full lg:w-80">
            <Search className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-500" />
            <input
              type="search"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search domains (e.g. AI, VLSI, IoT)..."
              className="w-full rounded-full border border-white/15 bg-white/[0.04] pl-10 pr-4 py-2.5 text-sm text-white placeholder:text-slate-500 focus:border-cyan-400 focus:outline-none"
            />
          </div>
        </div>

        {/* Category Filter Pills */}
        <div className="mt-8 flex flex-wrap gap-2">
          {CATEGORIES.map((cat) => {
            const active = activeCategory === cat;
            return (
              <button
                key={cat}
                type="button"
                onClick={() => setActiveCategory(cat)}
                className={`rounded-full px-4 py-1.5 text-xs font-semibold transition-colors cursor-pointer border ${
                  active
                    ? 'bg-cyan-400 border-cyan-400 text-slate-950'
                    : 'bg-white/[0.03] border-white/10 text-slate-300 hover:bg-white/[0.08]'
                }`}
              >
                {cat}
              </button>
            );
          })}
        </div>

        <div className="mt-8 grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {filteredDomains.map((domain) => (
            <article
              key={domain.id}
              className="lp-card rounded-3xl p-6 flex flex-col justify-between transition-colors group"
            >
              <div>
                <div className="flex items-center justify-between gap-2 mb-4">
                  <span className="rounded-full bg-cyan-500/10 border border-cyan-400/20 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-cyan-300">
                    {domain.category}
                  </span>
                </div>
                <h3 className="font-heading text-lg font-bold text-white leading-snug">
                  {domain.title}
                </h3>
                <p className="mt-2 text-xs leading-relaxed text-slate-400">
                  {domain.description}
                </p>
              </div>

              <div className="mt-5 pt-4 border-t border-white/10 flex items-center justify-between">
                <span className="text-[11px] font-medium text-slate-500">Project-based sprint</span>
                <button
                  type="button"
                  onClick={() => onApply(domain.id)}
                  className="inline-flex items-center gap-1 rounded-full bg-white hover:bg-cyan-400 px-3.5 py-1.5 text-xs font-bold text-slate-950 transition-colors cursor-pointer"
                >
                  <span>Apply</span>
                  <ArrowUpRight className="h-3.5 w-3.5" />
                </button>
              </div>
            </article>
          ))}
        </div>

        {filteredDomains.length === 0 && (
          <p className="mt-8 text-sm text-slate-400 text-center">
            No domains matched &ldquo;{searchQuery}&rdquo;. Try another keyword.
          </p>
        )}
      </section>

      {/* Platform Snapshot (About) */}
      <section
        id="about"
        className="mx-auto max-w-[1440px] px-4 sm:px-6 lg:px-8 py-12 scroll-mt-20"
      >
        <div className="lp-card rounded-3xl p-8 sm:p-10">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-8">
            <div>
              <span className="inline-block rounded-full bg-cyan-500/10 border border-cyan-400/25 px-3 py-1 text-[11px] font-bold uppercase tracking-[0.16em] text-cyan-300 font-accent">
                Platform Snapshot
              </span>
              <h2 className="mt-2 font-heading text-2xl sm:text-3xl font-extrabold text-white">
                Built around transparent, measurable learning
              </h2>
            </div>
            <p className="text-xs text-slate-500 max-w-xs">
              Replace bracketed tokens with live figures from your Django backend API.
            </p>
          </div>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            {PLACEHOLDER_STATS.map((stat) => (
              <div
                key={stat.label}
                className="rounded-2xl bg-black/45 border border-white/10 p-5"
              >
                <p className="font-heading text-base sm:text-lg font-bold text-white break-words">
                  {stat.value}
                </p>
                <p className="mt-1 text-xs font-medium text-slate-400">{stat.label}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Dynamic Moderated Review Section */}
      <ReviewSection />

      {/* FAQ */}
      <section className="mx-auto max-w-[920px] px-4 sm:px-6 lg:px-8 py-16">
        <div className="text-center mb-10">
          <span className="inline-block rounded-full bg-cyan-500/10 border border-cyan-400/25 px-3 py-1 text-[11px] font-bold uppercase tracking-[0.16em] text-cyan-300 font-accent">
            FAQ
          </span>
          <h2 className="mt-3 font-heading text-3xl sm:text-4xl font-extrabold text-white">
            Common questions
          </h2>
        </div>

        <div className="space-y-3">
          {FAQ_ITEMS.map((item, idx) => {
            const isOpen = openFaq === idx;
            return (
              <div key={item.question} className="lp-card rounded-2xl overflow-hidden">
                <button
                  type="button"
                  onClick={() => setOpenFaq(isOpen ? null : idx)}
                  aria-expanded={isOpen}
                  className="flex w-full items-center justify-between gap-4 px-6 py-5 text-left cursor-pointer"
                >
                  <span className="font-heading text-base sm:text-lg font-bold text-white">
                    {item.question}
                  </span>
                  <ChevronDown
                    className={`h-5 w-5 shrink-0 text-slate-400 transition-transform duration-200 ${
                      isOpen ? 'rotate-180 text-cyan-300' : ''
                    }`}
                  />
                </button>
                <AnimatePresence initial={false}>
                  {isOpen && (
                    <motion.div
                      initial={{ height: 0, opacity: 0 }}
                      animate={{ height: 'auto', opacity: 1 }}
                      exit={{ height: 0, opacity: 0 }}
                      transition={{ duration: 0.22 }}
                      className="overflow-hidden"
                    >
                      <p className="px-6 pb-5 text-sm leading-relaxed text-slate-400">
                        {item.answer}
                      </p>
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>
            );
          })}
        </div>
      </section>

      {/* Closing CTA */}
      <section className="mx-auto max-w-[1440px] px-4 sm:px-6 lg:px-8 pt-8 pb-20">
        <div className="relative overflow-hidden rounded-[32px] border border-white/10 bg-gradient-to-br from-[#0b1018] via-[#070a0f] to-[#050608] px-6 py-16 sm:px-12 sm:py-20 text-center">
          <div className="relative z-10 mx-auto max-w-2xl">
            <span className="inline-block rounded-full bg-cyan-500/10 border border-cyan-400/25 px-3.5 py-1 text-[11px] font-bold uppercase tracking-[0.16em] text-cyan-300 font-accent">
              Ready to Start
            </span>
            <h2 className="mt-5 font-display text-3xl sm:text-5xl font-black tracking-tight text-white">
              From campus to your first real desk
            </h2>
            <p className="mt-4 text-sm sm:text-base text-slate-400 leading-relaxed">
              Apply to any of the 23 domains, learn by shipping projects, and graduate with
              documented proof of work.
            </p>
            <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
              <button
                type="button"
                onClick={() => onApply()}
                className="lp-btn-primary rounded-full px-8 py-3.5 text-sm font-bold cursor-pointer"
              >
                Apply for Internship
              </button>
              <button
                type="button"
                onClick={onGetStarted}
                className="rounded-full border border-white/20 bg-white/[0.05] hover:bg-white/[0.12] px-7 py-3.5 text-sm font-semibold text-white transition-colors cursor-pointer"
              >
                Get Started
              </button>
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-white/10 bg-[#030406]">
        <div className="mx-auto max-w-[1440px] px-4 sm:px-6 lg:px-8 py-9 flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2.5">
            <span className="relative inline-flex h-6 w-6 items-center justify-center" aria-hidden="true">
              <span className="absolute top-[1px] left-1/2 h-[7px] w-[7px] -translate-x-1/2 rotate-45 rounded-[1.5px] bg-white" />
              <span className="absolute bottom-[3px] left-[3px] h-[7px] w-[7px] rotate-45 rounded-[1.5px] bg-cyan-400" />
              <span className="absolute bottom-[3px] right-[3px] h-[7px] w-[7px] rotate-45 rounded-[1.5px] bg-amber-400" />
            </span>
            <span className="font-display text-sm font-black tracking-[0.04em] text-white">
              BLUE <span className="text-cyan-400">ORIGIN</span>
            </span>
          </div>

          <p className="text-xs text-slate-500 text-center">
            © {new Date().getFullYear()} BLUE ORIGIN. Built for student growth. No job placement
            guarantees are implied.
          </p>

          <div className="flex items-center gap-5 text-xs font-semibold text-slate-400">
            <a href="#explore" className="hover:text-cyan-300 transition-colors">
              Explore
            </a>
            <a href="#internships" className="hover:text-cyan-300 transition-colors">
              Domains
            </a>
            <a href="#reviews" className="hover:text-cyan-300 transition-colors">
              Reviews
            </a>
          </div>
        </div>
      </footer>
    </div>
  );
}
