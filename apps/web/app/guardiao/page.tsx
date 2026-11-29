import type { Metadata } from 'next';
import GuardianWorkspace from '../../src/guardian-workspace';

export const metadata: Metadata = {
  title: 'Portal do guardião',
  description: 'Confirmações independentes de guardiões (2 de 3 pessoas distintas) na demonstração Continuum.',
};

export default function GuardianPage() {
  return <GuardianWorkspace />;
}
