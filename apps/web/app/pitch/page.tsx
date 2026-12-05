import type { Metadata } from 'next';
import PitchDeck from './pitch-deck';

export const metadata: Metadata = {
  title: 'Apresentação — Continuum Succession',
  description: 'Roteiro visual e diagrama completo de arquitetura do Continuum Succession.',
  robots: {
    index: false,
    follow: false,
  },
};

export default function PitchPage() {
  return <PitchDeck />;
}
