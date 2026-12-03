import type { Metadata } from 'next';
import VaultWorkspace from '../../src/vault-workspace';

export const metadata: Metadata = {
  title: 'Meu Patrimônio & Regras Brasileiras · Visão Titular',
  description:
    'Organize 7 classes de ativos e herdeiros com validação automática da Legítima 50% (Código Civil) e estimativa didática de ITCMD.',
};

export default function VaultPage() {
  return <VaultWorkspace mode="titular" />;
}
