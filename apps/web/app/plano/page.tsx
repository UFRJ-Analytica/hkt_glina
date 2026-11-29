import type { Metadata } from 'next';
import PlanWorkspace from '../../src/plan-workspace';

export const metadata: Metadata = { title: 'Meu plano' };

export default function PlanPage() {
  return <PlanWorkspace />;
}
