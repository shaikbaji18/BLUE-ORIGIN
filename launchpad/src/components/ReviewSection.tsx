import { useMemo, useState, type FormEvent } from 'react';
import { motion, AnimatePresence } from 'motion/react';
import { AlertTriangle, CheckCircle2, ShieldCheck, Star, Trash2 } from 'lucide-react';
import { ALL_DOMAINS, STUDENT_STORIES } from '../data/content';
import { moderateReview } from '../utils/reviewModeration';

interface StoredReview {
  id: string;
  name: string;
  role: string;
  track: string;
  quote: string;
  rating: number;
  createdAt: string;
  verified?: boolean;
}

interface ModerationEvent {
  id: string;
  author: string;
  reason: string;
  timestamp: string;
}

const STORAGE_KEY = 'blue_origin_dynamic_reviews_v1';
const LOG_KEY = 'blue_origin_moderation_log_v1';

function loadInitialReviews(): StoredReview[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw) as StoredReview[];
      // Re-run moderation on load so any tampered local review is auto-removed
      return parsed.filter((r) => moderateReview(r.name, r.quote).allowed);
    }
  } catch {
    // Fallback to seed placeholders
  }
  return STUDENT_STORIES.map((s) => ({
    ...s,
    createdAt: 'Sample',
    verified: false,
  }));
}

function loadModerationLog(): ModerationEvent[] {
  try {
    const raw = localStorage.getItem(LOG_KEY);
    return raw ? (JSON.parse(raw) as ModerationEvent[]) : [];
  } catch {
    return [];
  }
}

export function ReviewSection() {
  const [reviews, setReviews] = useState<StoredReview[]>(loadInitialReviews);
  const [modLog, setModLog] = useState<ModerationEvent[]>(loadModerationLog);
  const [showMonitor, setShowMonitor] = useState(false);

  const [name, setName] = useState('');
  const [role, setRole] = useState('');
  const [track, setTrack] = useState(ALL_DOMAINS[2]?.title || 'Full Stack Web Development');
  const [rating, setRating] = useState(5);
  const [quote, setQuote] = useState('');
  const [feedback, setFeedback] = useState<{ type: 'ok' | 'blocked'; message: string } | null>(null);

  const avgRating = useMemo(() => {
    if (reviews.length === 0) return '0.0';
    const sum = reviews.reduce((acc, r) => acc + r.rating, 0);
    return (sum / reviews.length).toFixed(1);
  }, [reviews]);

  const persistReviews = (next: StoredReview[]) => {
    setReviews(next);
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
    } catch {
      // Ignore quota issues
    }
  };

  const pushModEvent = (author: string, reason: string) => {
    const evt: ModerationEvent = {
      id: `mod-${Date.now()}`,
      author: author || 'Anonymous',
      reason,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    };
    const next = [evt, ...modLog].slice(0, 10);
    setModLog(next);
    try {
      localStorage.setItem(LOG_KEY, JSON.stringify(next));
    } catch {
      // Ignore quota issues
    }
  };

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    const check = moderateReview(name, quote);

    if (!check.allowed) {
      const reason = check.reason || 'Review rejected by automatic moderation.';
      pushModEvent(name.trim() || 'Anonymous', reason);
      setFeedback({ type: 'blocked', message: reason });
      return;
    }

    const newReview: StoredReview = {
      id: `rev-${Date.now()}`,
      name: name.trim(),
      role: role.trim() || 'Student Learner',
      track,
      quote: quote.trim(),
      rating,
      createdAt: 'Just now',
      verified: true,
    };

    persistReviews([newReview, ...reviews]);
    setName('');
    setRole('');
    setQuote('');
    setRating(5);
    setFeedback({
      type: 'ok',
      message: 'Review passed automatic moderation and is now live below.',
    });
  };

  const handleRemove = (id: string) => {
    persistReviews(reviews.filter((r) => r.id !== id));
  };

  return (
    <section
      id="reviews"
      className="mx-auto max-w-[1440px] px-4 sm:px-6 lg:px-8 py-20 scroll-mt-20"
    >
      <div className="flex flex-col md:flex-row md:items-end md:justify-between gap-6 mb-10">
        <div>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-cyan-500/10 border border-cyan-400/25 px-3 py-1 text-[11px] font-bold uppercase tracking-[0.16em] text-cyan-300 font-accent">
            <ShieldCheck className="h-3.5 w-3.5" />
            Live Moderated Reviews
          </span>
          <h2 className="mt-4 font-heading text-3xl sm:text-5xl font-extrabold tracking-tight text-white">
            Student feedback, monitored in real time
          </h2>
          <p className="mt-3 text-sm sm:text-base text-slate-400 max-w-2xl">
            Write a review directly below. Our automatic moderation filter blocks profanity, spam
            links, gibberish, and misleading claims before they ever appear on the page.
          </p>
        </div>

        <div className="flex items-center gap-4">
          <div className="rounded-2xl bg-white/[0.04] border border-white/10 px-4 py-3 text-center">
            <div className="flex items-center justify-center gap-1 text-amber-400 font-heading text-xl font-extrabold">
              <Star className="h-4 w-4 fill-amber-400" />
              <span>{avgRating}</span>
            </div>
            <p className="text-[11px] text-slate-400">{reviews.length} active</p>
          </div>
          <button
            type="button"
            onClick={() => setShowMonitor((v) => !v)}
            className="rounded-full border border-white/15 bg-white/[0.04] hover:bg-white/[0.09] px-4 py-2.5 text-xs font-semibold text-slate-200 transition-colors cursor-pointer"
          >
            Moderation Log ({modLog.length})
          </button>
        </div>
      </div>

      {/* Collapsible Auto-Moderation Monitor Log */}
      <AnimatePresence>
        {showMonitor && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
            className="overflow-hidden mb-8"
          >
            <div className="rounded-2xl border border-amber-400/25 bg-amber-500/[0.06] p-5">
              <div className="flex items-center gap-2 text-amber-300 text-xs font-bold uppercase tracking-wider mb-3">
                <AlertTriangle className="h-4 w-4" />
                <span>Auto-Removal Monitor (Client-Side Demo · Mirror on Django API)</span>
              </div>
              {modLog.length === 0 ? (
                <p className="text-xs text-slate-400">
                  No flagged or abusive reviews intercepted yet. Try submitting a test word to see
                  the automatic filter block it.
                </p>
              ) : (
                <ul className="space-y-2 text-xs">
                  {modLog.map((evt) => (
                    <li
                      key={evt.id}
                      className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-black/40 border border-white/10 px-3.5 py-2.5"
                    >
                      <span className="text-slate-200">
                        <strong className="text-amber-300">{evt.author}</strong> — {evt.reason}
                      </span>
                      <span className="text-slate-500">{evt.timestamp}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
        {/* Write a Review Form */}
        <form onSubmit={handleSubmit} className="lg:col-span-5 lp-card rounded-3xl p-6 sm:p-7 space-y-4 self-start">
          <h3 className="font-heading text-xl font-bold text-white">Write a review</h3>

          <div>
            <label htmlFor="rev-name" className="block text-xs font-semibold text-slate-300 mb-1.5">
              Your name
            </label>
            <input
              id="rev-name"
              type="text"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. Rohan K."
              className="w-full rounded-xl border border-white/15 bg-black/50 px-4 py-2.5 text-sm text-white placeholder:text-slate-500 focus:border-cyan-400 focus:outline-none"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label htmlFor="rev-role" className="block text-xs font-semibold text-slate-300 mb-1.5">
                Year / College
              </label>
              <input
                id="rev-role"
                type="text"
                value={role}
                onChange={(e) => setRole(e.target.value)}
                placeholder="3rd Year, CSE"
                className="w-full rounded-xl border border-white/15 bg-black/50 px-4 py-2.5 text-sm text-white placeholder:text-slate-500 focus:border-cyan-400 focus:outline-none"
              />
            </div>

            <div>
              <label htmlFor="rev-track" className="block text-xs font-semibold text-slate-300 mb-1.5">
                Domain
              </label>
              <select
                id="rev-track"
                value={track}
                onChange={(e) => setTrack(e.target.value)}
                className="w-full rounded-xl border border-white/15 bg-[#0a0d12] px-3 py-2.5 text-sm text-white focus:border-cyan-400 focus:outline-none"
              >
                {ALL_DOMAINS.map((d) => (
                  <option key={d.id} value={d.title}>
                    {d.title}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <span className="block text-xs font-semibold text-slate-300 mb-1.5">Rating</span>
            <div className="flex items-center gap-1.5">
              {[1, 2, 3, 4, 5].map((star) => (
                <button
                  key={star}
                  type="button"
                  onClick={() => setRating(star)}
                  aria-label={`Rate ${star} star${star > 1 ? 's' : ''}`}
                  className="p-1 cursor-pointer transition-transform hover:scale-110"
                >
                  <Star
                    className={`h-5 w-5 ${
                      star <= rating
                        ? 'fill-amber-400 text-amber-400'
                        : 'text-slate-600'
                    }`}
                  />
                </button>
              ))}
            </div>
          </div>

          <div>
            <label htmlFor="rev-quote" className="block text-xs font-semibold text-slate-300 mb-1.5">
              Your honest experience
            </label>
            <textarea
              id="rev-quote"
              rows={4}
              required
              value={quote}
              onChange={(e) => setQuote(e.target.value)}
              placeholder="Share what you built, learned, or liked about your domain..."
              className="w-full rounded-xl border border-white/15 bg-black/50 px-4 py-2.5 text-sm text-white placeholder:text-slate-500 focus:border-cyan-400 focus:outline-none resize-none"
            />
          </div>

          {feedback && (
            <div
              role="status"
              className={`rounded-xl p-3 text-xs flex gap-2 border ${
                feedback.type === 'ok'
                  ? 'bg-cyan-500/10 border-cyan-400/30 text-cyan-200'
                  : 'bg-amber-500/10 border-amber-400/35 text-amber-200'
              }`}
            >
              {feedback.type === 'ok' ? (
                <CheckCircle2 className="h-4 w-4 shrink-0 mt-0.5 text-cyan-300" />
              ) : (
                <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5 text-amber-300" />
              )}
              <span>{feedback.message}</span>
            </div>
          )}

          <button
            type="submit"
            className="lp-btn-primary w-full rounded-full py-3 text-sm font-bold cursor-pointer"
          >
            Post review (auto-moderated)
          </button>

          <p className="text-[11px] text-slate-500">
            Stored locally in your browser for preview. Connect to your Django backend API for
            shared multi-user reviews and server-side moderation.
          </p>
        </form>

        {/* Live Review Feed */}
        <div className="lg:col-span-7 grid grid-cols-1 sm:grid-cols-2 gap-5 content-start">
          <AnimatePresence initial={false}>
            {reviews.map((story) => (
              <motion.article
                key={story.id}
                layout
                initial={{ opacity: 0, y: 12 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, scale: 0.96 }}
                className="lp-card rounded-3xl p-6 flex flex-col justify-between"
              >
                <div>
                  <div className="flex items-center justify-between gap-2 mb-3.5">
                    <div className="inline-flex items-center gap-0.5 text-amber-400">
                      {Array.from({ length: story.rating }).map((_, i) => (
                        <Star key={i} className="h-3.5 w-3.5 fill-amber-400 text-amber-400" />
                      ))}
                    </div>
                    <span className="rounded-full bg-cyan-500/10 border border-cyan-400/20 px-2.5 py-0.5 text-[10px] font-bold text-cyan-300">
                      {story.track.length > 20 ? `${story.track.slice(0, 18)}…` : story.track}
                    </span>
                  </div>
                  <p className="text-sm leading-relaxed text-slate-300">
                    &ldquo;{story.quote}&rdquo;
                  </p>
                </div>

                <div className="mt-5 pt-3.5 border-t border-white/10 flex items-center justify-between gap-2">
                  <div>
                    <p className="font-heading text-sm font-bold text-white">{story.name}</p>
                    <p className="text-xs text-slate-500">
                      {story.role} · {story.createdAt}
                    </p>
                  </div>
                  {story.verified && (
                    <button
                      type="button"
                      onClick={() => handleRemove(story.id)}
                      aria-label="Remove review"
                      className="rounded-full p-1.5 text-slate-500 hover:bg-white/10 hover:text-amber-300 transition-colors cursor-pointer"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  )}
                </div>
              </motion.article>
            ))}
          </AnimatePresence>
        </div>
      </div>
    </section>
  );
}
