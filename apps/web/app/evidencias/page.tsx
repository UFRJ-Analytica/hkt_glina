import type { Metadata } from 'next';
import VerificationLab from '../../src/verification-lab';

export const metadata: Metadata = {
  title: 'Verification Lab · Evidências Verificáveis — Continuum',
  description:
    'Laboratório de provas ao vivo da banca: executa chamadas reais contra a API, contrato Solidity Testnet, allowlist KYC (403) e motor determinístico A/B/C.',
};

export default function EvidenciasPage() {
  return <VerificationLab />;
}
