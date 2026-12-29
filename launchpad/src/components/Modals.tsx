import { useState, type FormEvent } from 'react';
import { AlertCircle, CheckCircle2, Info, Star } from 'lucide-react';
import { INTERNSHIP_TRACKS, STUDENT_STORIES } from '../data/content';
import type { ModalType } from '../types';
import { Modal } from './Modal';

interface ModalsProps {
  activeModal: ModalType;
  selectedTrackId: string;
  onClose: () => void;
  onSwitchModal: (type: ModalType) => void;
}

export function Modals({
  activeModal,
  selectedTrackId,
  onClose,
  onSwitchModal,
}: ModalsProps) {
  const [applyNotice, setApplyNotice] = useState(false);
  const [startedNotice, setStartedNotice] = useState(false);

  const [applyForm, setApplyForm] = useState({
    name: '',
    email: '',
    college: '',
    track: selectedTrackId || 'web',
  });

  const [startForm, setStartForm] = useState({
    email: '',
    goal: 'Build my first portfolio project',
  });

  const handleClose = () => {
    setApplyNotice(false);
    setStartedNotice(false);
    onClose();
  };

  /**
   * TODO (BACKEND INTEGRATION):
   * Replace this handler with a real API request (for example:
   *   const res = await fetch('/api/leads/apply/', {
   *     method: 'POST',
   *     headers: { 'Content-Type': 'application/json' },
   *     body: JSON.stringify(applyForm),
   *   });
   * )
   * Forms intentionally do NOT pretend to submit until connected.
   */
  const handleApplySubmit = (e: FormEvent) => {
    e.preventDefault();
    setApplyNotice(true);
  };

  /**
   * TODO (BACKEND INTEGRATION):
   * Connect to your onboarding / newsletter / account creation endpoint.
   */
  const handleGetStartedSubmit = (e: FormEvent) => {
    e.preventDefault();
    setStartedNotice(true);
  };

  return (
    <>
      {/* 1. Apply Modal */}
      <Modal
        isOpen={activeModal === 'apply'}
        onClose={handleClose}
        badge="Internship Application"
        title="Apply for Internship"
      >
        <form onSubmit={handleApplySubmit} className="space-y-4">
          <div className="rounded-2xl bg-cyan-50 border border-cyan-100 p-3.5 flex gap-2.5 text-xs text-cyan-800">
            <Info className="h-4 w-4 shrink-0 mt-0.5 text-cyan-600" />
            <span>
              <strong>Backend not connected yet:</strong> wire <code>handleApplySubmit</code> in{' '}
              <code>src/components/Modals.tsx</code> to your backend endpoint (e.g.{' '}
              <code>POST /api/leads/apply/</code>).
            </span>
          </div>

          <div>
            <label htmlFor="apply-name" className="block text-xs font-bold text-slate-700 mb-1.5">
              Full Name
            </label>
            <input
              id="apply-name"
              type="text"
              required
              value={applyForm.name}
              onChange={(e) => setApplyForm({ ...applyForm, name: e.target.value })}
              placeholder="Your full name"
              className="w-full rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm text-slate-900 placeholder:text-slate-400 focus:border-cyan-500 focus:outline-none focus:ring-2 focus:ring-cyan-500/20"
            />
          </div>

          <div>
            <label htmlFor="apply-email" className="block text-xs font-bold text-slate-700 mb-1.5">
              Email Address
            </label>
            <input
              id="apply-email"
              type="email"
              required
              value={applyForm.email}
              onChange={(e) => setApplyForm({ ...applyForm, email: e.target.value })}
              placeholder="you@college.edu"
              className="w-full rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm text-slate-900 placeholder:text-slate-400 focus:border-cyan-500 focus:outline-none focus:ring-2 focus:ring-cyan-500/20"
            />
          </div>

          <div>
            <label htmlFor="apply-college" className="block text-xs font-bold text-slate-700 mb-1.5">
              College / University
            </label>
            <input
              id="apply-college"
              type="text"
              required
              value={applyForm.college}
              onChange={(e) => setApplyForm({ ...applyForm, college: e.target.value })}
              placeholder="Your institution"
              className="w-full rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm text-slate-900 placeholder:text-slate-400 focus:border-cyan-500 focus:outline-none focus:ring-2 focus:ring-cyan-500/20"
            />
          </div>

          <div>
            <label htmlFor="apply-track" className="block text-xs font-bold text-slate-700 mb-1.5">
              Preferred Track
            </label>
            <select
              id="apply-track"
              value={selectedTrackId || applyForm.track}
              onChange={(e) => setApplyForm({ ...applyForm, track: e.target.value })}
              className="w-full rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm text-slate-900 focus:border-cyan-500 focus:outline-none focus:ring-2 focus:ring-cyan-500/20"
            >
              {INTERNSHIP_TRACKS.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.title}
                </option>
              ))}
            </select>
          </div>

          {applyNotice && (
            <div
              role="status"
              className="rounded-2xl bg-amber-50 border border-amber-200 p-3.5 flex gap-2.5 text-xs text-amber-900"
            >
              <AlertCircle className="h-4 w-4 shrink-0 mt-0.5 text-amber-500" />
              <span>
                Demo mode: your application was <strong>not sent</strong> because no backend API is
                connected yet. Connect <code>POST /api/leads/apply/</code> to enable live
                submissions.
              </span>
            </div>
          )}

          <div className="pt-2 flex flex-wrap items-center justify-end gap-3">
            <button
              type="button"
              onClick={handleClose}
              className="rounded-full px-5 py-2.5 text-sm font-semibold text-slate-600 hover:bg-slate-100 transition-colors cursor-pointer"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="lp-btn-primary rounded-full px-6 py-2.5 text-sm font-bold cursor-pointer"
            >
              Continue (Connect Backend)
            </button>
          </div>
        </form>
      </Modal>

      {/* 2. Get Started Modal */}
      <Modal
        isOpen={activeModal === 'get-started'}
        onClose={handleClose}
        badge="Onboarding"
        title="Get Started with BLUE ORIGIN"
      >
        <form onSubmit={handleGetStartedSubmit} className="space-y-4">
          <p className="text-sm text-slate-600 leading-relaxed">
            Tell us your learning goal and we will outline which track matches your current level.
          </p>

          <div className="rounded-2xl bg-cyan-50 border border-cyan-100 p-3.5 flex gap-2.5 text-xs text-cyan-800">
            <Info className="h-4 w-4 shrink-0 mt-0.5 text-cyan-600" />
            <span>
              <strong>Backend integration point:</strong> connect{' '}
              <code>handleGetStartedSubmit</code> in <code>src/components/Modals.tsx</code> to your
              onboarding API.
            </span>
          </div>

          <div>
            <label htmlFor="gs-email" className="block text-xs font-bold text-slate-700 mb-1.5">
              Student Email
            </label>
            <input
              id="gs-email"
              type="email"
              required
              value={startForm.email}
              onChange={(e) => setStartForm({ ...startForm, email: e.target.value })}
              placeholder="you@college.edu"
              className="w-full rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm text-slate-900 placeholder:text-slate-400 focus:border-cyan-500 focus:outline-none focus:ring-2 focus:ring-cyan-500/20"
            />
          </div>

          <div>
            <label htmlFor="gs-goal" className="block text-xs font-bold text-slate-700 mb-1.5">
              Primary Goal
            </label>
            <select
              id="gs-goal"
              value={startForm.goal}
              onChange={(e) => setStartForm({ ...startForm, goal: e.target.value })}
              className="w-full rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm text-slate-900 focus:border-cyan-500 focus:outline-none focus:ring-2 focus:ring-cyan-500/20"
            >
              <option>Build my first portfolio project</option>
              <option>Explore a new tech or design track</option>
              <option>Complete a guided internship sprint</option>
              <option>Prepare technical proof of work</option>
            </select>
          </div>

          {startedNotice && (
            <div
              role="status"
              className="rounded-2xl bg-amber-50 border border-amber-200 p-3.5 flex gap-2.5 text-xs text-amber-900"
            >
              <AlertCircle className="h-4 w-4 shrink-0 mt-0.5 text-amber-500" />
              <span>
                Demo mode: no data was saved because no backend endpoint is connected yet.
              </span>
            </div>
          )}

          <div className="pt-2 flex flex-wrap items-center justify-end gap-3">
            <button
              type="button"
              onClick={handleClose}
              className="rounded-full px-5 py-2.5 text-sm font-semibold text-slate-600 hover:bg-slate-100 transition-colors cursor-pointer"
            >
              Close
            </button>
            <button
              type="submit"
              className="lp-btn-primary rounded-full px-6 py-2.5 text-sm font-bold cursor-pointer"
            >
              Start Onboarding (Demo)
            </button>
          </div>
        </form>
      </Modal>

      {/* 3. Learn More Modal */}
      <Modal
        isOpen={activeModal === 'learn-more'}
        onClose={handleClose}
        badge="Program Overview"
        title="Learn by building real projects"
      >
        <div className="space-y-5 text-sm text-slate-600 leading-relaxed">
          <p>
            Every BLUE ORIGIN internship track centers on structured project milestones instead of
            passive video watching. You finish with tangible artifacts you can explain clearly.
          </p>

          <ul className="space-y-3">
            {[
              'Scoped project briefs modeled on real product and engineering tasks',
              'Milestone reviews covering code quality, UX clarity, or data accuracy',
              'Clear documentation habits that help you present work in interviews',
              'Completion certificate issued after finishing required deliverables',
            ].map((point) => (
              <li key={point} className="flex items-start gap-2.5">
                <CheckCircle2 className="h-4 w-4 shrink-0 text-cyan-600 mt-0.5" />
                <span>{point}</span>
              </li>
            ))}
          </ul>

          <p className="text-xs text-slate-500 border-t border-slate-100 pt-4">
            Note: BLUE ORIGIN provides learning experiences and project internships. It does not
            promise or guarantee employment.
          </p>

          <div className="flex justify-end gap-3">
            <button
              type="button"
              onClick={handleClose}
              className="rounded-full px-5 py-2.5 text-sm font-semibold text-slate-600 hover:bg-slate-100 transition-colors cursor-pointer"
            >
              Close
            </button>
            <button
              type="button"
              onClick={() => onSwitchModal('apply')}
              className="lp-btn-primary rounded-full px-6 py-2.5 text-sm font-bold cursor-pointer"
            >
              Apply for Internship
            </button>
          </div>
        </div>
      </Modal>

      {/* 4. Student Stories Modal */}
      <Modal
        isOpen={activeModal === 'stories'}
        onClose={handleClose}
        badge="Community"
        title="Student Stories (Placeholders)"
        maxWidthClass="max-w-2xl"
      >
        <div className="space-y-4">
          <p className="text-xs text-slate-500">
            All names, colleges, ratings, and quotes below are explicit placeholders. Replace them
            with verified reviews from your backend database before publishing.
          </p>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            {STUDENT_STORIES.map((story) => (
              <article
                key={story.id}
                className="rounded-2xl bg-[#eaf1f7]/70 border border-slate-200/80 p-5"
              >
                <div className="flex items-center justify-between mb-3">
                  <div className="inline-flex items-center gap-0.5 text-amber-400">
                    {Array.from({ length: story.rating }).map((_, i) => (
                      <Star key={i} className="h-3.5 w-3.5 fill-amber-400 text-amber-400" />
                    ))}
                  </div>
                  <span className="rounded-full bg-cyan-50 px-2.5 py-0.5 text-[11px] font-bold text-cyan-700">
                    {story.track}
                  </span>
                </div>
                <p className="text-xs leading-relaxed text-slate-600">&ldquo;{story.quote}&rdquo;</p>
                <p className="mt-3 text-xs font-extrabold text-slate-900">{story.name}</p>
                <p className="text-[11px] text-slate-500">{story.role}</p>
              </article>
            ))}
          </div>

          <div className="pt-2 flex justify-end">
            <button
              type="button"
              onClick={handleClose}
              className="lp-btn-primary rounded-full px-6 py-2.5 text-sm font-bold cursor-pointer"
            >
              Close
            </button>
          </div>
        </div>
      </Modal>
    </>
  );
}
