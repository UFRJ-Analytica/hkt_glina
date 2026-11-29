import type { Metadata } from 'next';
import OpsWorkspace from '../../src/ops-workspace';

export const metadata: Metadata = {
  title: 'Operação Continuum',
  description: 'Console interno sanitizado para rastrear exceções e telemetria real sem acesso a documentos da família.',
};

export default function OpsPage() {
  return <OpsWorkspace />;
}
