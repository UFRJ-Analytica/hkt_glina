import type { Metadata } from 'next';
import VaultWorkspace from '../../src/vault-workspace';

export const metadata: Metadata = {
  title: 'Blockchain, Testnet & Contrato Solidity · Visão Empresa',
  description:
    'Auditoria criptográfica sem PII na Continuum Testnet: provas Merkle por ativo, simulador de travas executeSuccession() e contrato ContinuumSuccessionVault.sol.',
};

export default function BlockchainPage() {
  return <VaultWorkspace mode="empresa" />;
}
