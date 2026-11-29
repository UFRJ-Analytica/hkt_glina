import type { Metadata } from 'next';
import AnalystWorkspace from '../../src/analyst-workspace';

export const metadata: Metadata = {
  title: 'Console do analista',
  description: 'Conferência documental lado a lado de evidências sintéticas em português e inglês.',
};

export default function AnalystPage() {
  return <AnalystWorkspace />;
}
