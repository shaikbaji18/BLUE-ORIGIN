import { motion } from 'motion/react';
import { ArrowRight, Compass, Layers, ShieldCheck } from 'lucide-react';

interface FeatureCardsProps {
  onLearnMore: () => void;
  onExploreTracks: () => void;
  onOpenStories: () => void;
}

export function FeatureCards({
  onLearnMore,
  onExploreTracks,
  onOpenStories,
}: FeatureCardsProps) {
  return (
    <section className="mx-auto max-w-[1440px] px-4 sm:px-6 lg:px-8 pt-20 pb-12">
      <div className="grid grid-cols-1 gap-6 md:grid-cols-3">
        <motion.article
          initial={{ opacity: 0, y: 18 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, amount: 0.25 }}
          transition={{ duration: 0.45 }}
          className="lp-card rounded-3xl p-7 flex flex-col justify-between transition-colors"
        >
          <div>
            <div className="inline-flex h-11 w-11 items-center justify-center rounded-2xl bg-cyan-500/10 border border-cyan-400/20 text-cyan-300 mb-5">
              <Layers className="h-5 w-5" />
            </div>
            <span className="block font-accent text-[11px] font-bold uppercase tracking-[0.16em] text-cyan-300 mb-2">
              Project First
            </span>
            <h2 className="font-heading text-2xl font-extrabold text-white leading-tight">
              Learn by building real projects
            </h2>
            <p className="mt-3 text-sm leading-relaxed text-slate-400">
              Move beyond passive slides. Work through practical deliverables modeled on real
              engineering, design, analytics, and business workflows.
            </p>
          </div>
          <button
            type="button"
            onClick={onLearnMore}
            className="mt-6 inline-flex items-center gap-2 text-sm font-semibold text-white hover:text-cyan-300 transition-colors cursor-pointer self-start"
          >
            <span>Learn more</span>
            <ArrowRight className="h-4 w-4" />
          </button>
        </motion.article>

        <motion.article
          initial={{ opacity: 0, y: 18 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, amount: 0.25 }}
          transition={{ duration: 0.45, delay: 0.08 }}
          className="lp-card rounded-3xl p-7 flex flex-col justify-between transition-colors"
        >
          <div>
            <div className="inline-flex h-11 w-11 items-center justify-center rounded-2xl bg-cyan-500/10 border border-cyan-400/20 text-cyan-300 mb-5">
              <Compass className="h-5 w-5" />
            </div>
            <span className="block font-accent text-[11px] font-bold uppercase tracking-[0.16em] text-cyan-300 mb-2">
              23 Career Domains
            </span>
            <h2 className="font-heading text-2xl font-extrabold text-white leading-tight">
              Discover domains that fit you
            </h2>
            <p className="mt-3 text-sm leading-relaxed text-slate-400">
              Explore all 23 domains across Software &amp; AI, Core Engineering, Business &amp;
              Growth, and Emerging Tech.
            </p>
          </div>
          <button
            type="button"
            onClick={onExploreTracks}
            className="mt-6 inline-flex items-center gap-2 text-sm font-semibold text-white hover:text-cyan-300 transition-colors cursor-pointer self-start"
          >
            <span>Browse all domains</span>
            <ArrowRight className="h-4 w-4" />
          </button>
        </motion.article>

        <motion.article
          initial={{ opacity: 0, y: 18 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, amount: 0.25 }}
          transition={{ duration: 0.45, delay: 0.16 }}
          className="lp-card rounded-3xl p-7 flex flex-col justify-between transition-colors"
        >
          <div>
            <div className="inline-flex h-11 w-11 items-center justify-center rounded-2xl bg-amber-400/10 border border-amber-400/20 text-amber-300 mb-5">
              <ShieldCheck className="h-5 w-5" />
            </div>
            <span className="block font-accent text-[11px] font-bold uppercase tracking-[0.16em] text-amber-300 mb-2">
              Auto-Moderated
            </span>
            <h2 className="font-heading text-2xl font-extrabold text-white leading-tight">
              Live student reviews
            </h2>
            <p className="mt-3 text-sm leading-relaxed text-slate-400">
              Write your honest review anytime. Automated moderation blocks profanity, spam links,
              and misleading claims in real time.
            </p>
          </div>
          <button
            type="button"
            onClick={onOpenStories}
            className="mt-6 inline-flex items-center gap-2 text-sm font-semibold text-white hover:text-cyan-300 transition-colors cursor-pointer self-start"
          >
            <span>Write or read reviews</span>
            <ArrowRight className="h-4 w-4" />
          </button>
        </motion.article>
      </div>
    </section>
  );
}
