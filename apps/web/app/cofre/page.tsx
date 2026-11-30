import type { Metadata } from 'next';
import VaultWorkspace from '../../src/vault-workspace';

export const metadata: Metadata = {
  title: 'Cofre Multi-Ativo & Blockchain',
  description:
    'Cadastro multi-ativo, motor da legítima brasileira (ctresb/leis) e validador interativo de contrato na Continuum Testnet.',
};

export default function VaultPage() {
  return <VaultWorkspace />;
}
