import { useState } from 'react';
import { Navbar } from './components/Navbar';
import { HeroStory } from './components/HeroStory';
import { FeatureCards } from './components/FeatureCards';
import { LowerPage } from './components/LowerPage';
import { Modals } from './components/Modals';
import type { ModalType, NavSection } from './types';

export default function App() {
  const [activeSection, setActiveSection] = useState<NavSection>('explore');
  const [activeModal, setActiveModal] = useState<ModalType>(null);
  const [selectedTrackId, setSelectedTrackId] = useState<string>('web');

  const handleNavigate = (section: NavSection, href: string) => {
    setActiveSection(section);
    const target = document.querySelector(href);
    if (target) {
      target.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  };

  const handleApply = (trackId?: string) => {
    if (trackId) setSelectedTrackId(trackId);
    setActiveModal('apply');
  };

  const handleSkipStory = () => {
    const target = document.querySelector('#how-it-works');
    if (target) {
      setActiveSection('how-it-works');
      target.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  };

  return (
    <div id="top" className="min-h-screen bg-[#050608] text-slate-100">
      {/* Row 1: Navbar in its own row, never over the 3D frame */}
      <Navbar
        activeSection={activeSection}
        onNavigate={handleNavigate}
        onGetStarted={() => setActiveModal('get-started')}
        onLogoClick={() => {
          setActiveSection('explore');
          window.scrollTo({ top: 0, behavior: 'smooth' });
        }}
      />

      <main>
        {/* Row 2 & 3: Rounded 16:9 3D Story Frame + overlapping "Apply for Internship" pill */}
        <HeroStory
          onApply={() => handleApply()}
          onSkipStory={handleSkipStory}
        />

        {/* Row 4: Three Cards */}
        <FeatureCards
          onLearnMore={() => setActiveModal('learn-more')}
          onExploreTracks={() => handleNavigate('internships', '#internships')}
          onOpenStories={() => handleNavigate('about', '#reviews')}
        />

        {/* Lower Page: How It Works, Tracks, Stories, FAQ, Closing CTA, Footer */}
        <LowerPage
          onApply={handleApply}
          onGetStarted={() => setActiveModal('get-started')}
          onOpenStories={() => handleNavigate('about', '#reviews')}
        />
      </main>

      {/* Row 5: Four Accessible Modals */}
      <Modals
        activeModal={activeModal}
        selectedTrackId={selectedTrackId}
        onClose={() => setActiveModal(null)}
        onSwitchModal={(next) => setActiveModal(next)}
      />
    </div>
  );
}
