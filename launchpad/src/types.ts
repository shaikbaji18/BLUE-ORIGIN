export type ModalType = 'apply' | 'get-started' | 'learn-more' | 'stories' | null;

export type NavSection = 'explore' | 'internships' | 'how-it-works' | 'about';

export interface StoryScene {
  id: number;
  title: string;
  subtitle: string;
  description: string;
  image: string;
  range: [number, number];
}

export interface InternshipTrack {
  id: string;
  title: string;
  badge: string;
  description: string;
  skills: string[];
  duration: string;
  iconName: 'code' | 'database' | 'sparkles' | 'palette' | 'megaphone';
}

export interface StudentStory {
  id: string;
  name: string;
  role: string;
  track: string;
  quote: string;
  rating: number;
}

export interface FaqItem {
  question: string;
  answer: string;
}
