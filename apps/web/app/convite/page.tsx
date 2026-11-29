import type { Metadata } from 'next';
import InvitationPortal from '../../src/invitation-portal';

export const metadata: Metadata = {
  title: 'Convite privado',
  description: 'Acesse seu convite privado na demonstração Continuum.',
  robots: { index: false, follow: false },
  referrer: 'no-referrer',
};

export default function InvitationPage() {
  return <InvitationPortal />;
}
