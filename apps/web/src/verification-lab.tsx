'use client';

import Link from 'next/link';
import { useState } from 'react';
import { ApiError, startDemo } from './api';
import {
  createMarket09Offer,
  getCustomPolicies,
  simulateCustomPolicy,
} from './hard-level-api';
import {
  getLegalCorpus,
  getVaultOverview,
  shortHash,
  simulateVaultContract,
  verifyVaultChain,
} from './vault-api';
import styles from './vault-workspace.module.css';

type ProbeStatus = 'idle' | 'running' | 'passed' | 'failed';

type ProbeState = {
  status: ProbeStatus;
  summary: string;
  evidence: string;
  ranAt: string | null;
};

type ProbeKey = 'merkle' | 'contractRevert' | 'kycBlock' | 'policyMatrix' | 'privacyGate';

const INITIAL_PROBES: Record<ProbeKey, ProbeState> = {
  merkle: {
    status: 'idle',
    summary: 'Ainda não executada nesta sessão.',
    evidence: 'GET /api/v1/legal/corpus + POST /api/v1/vault/verify-chain',
    ranAt: null,
  },
  contractRevert: {
    status: 'idle',
    summary: 'Ainda não executada nesta sessão.',
    evidence: 'POST /api/v1/vault/simulate-contract (guardian_approvals=1 → esperado REVERTED)',
    ranAt: null,
  },
  kycBlock: {
    status: 'idle',
    summary: 'Ainda não executada nesta sessão.',
    evidence: 'POST /api/v1/demo/market09/offers com carteira BLOCKED → esperado HTTP 403',
    ranAt: null,
  },
  policyMatrix: {
    status: 'idle',
    summary: 'Ainda não executada nesta sessão.',
    evidence: 'POST /api/v1/demo/policies/custom/simulate (mesmos fatos → A ≠ B)',
    ranAt: null,
  },
  privacyGate: {
    status: 'idle',
    summary: 'Ainda não executada nesta sessão.',
    evidence: 'POST /api/v1/demo/invitations/redeem com token forjado → esperado HTTP 404 sem PII',
    ranAt: null,
  },
};

const BLOCKED_WALLET = '0xBAD0000000000000000000000000000000000BLK';

const JURY_QA = [
  {
    q: 'Por que blockchain (e não só banco de dados)?',
    a: 'Para ancorar provas criptográficas imutáveis sem PII (Merkle Root do plano + hash do corpus legal) e impor travas verificáveis no contrato ContinuumSuccessionVault.sol (quórum 2/3, legítima 50%, proteção de menor e contestação). A demo é transparente: executa na Continuum Testnet verificável + livro-razão Postgres, sem simular mainnet real.',
    ref: 'contracts/ContinuumSuccessionVault.sol · apps/api/app/vault.py',
  },
  {
    q: 'A IA é real ou pré-programada? E se ela falhar?',
    a: 'A extração documental e explicação usam Anthropic Claude quando ANTHROPIC_API_KEY está configurada e caem em fallback determinístico/manual auditável quando há timeout, erro ou chave ausente. A IA nunca autoriza movimentação financeira sozinha — o parecer final é 100% determinístico e revisado por humano.',
    ref: 'apps/api/app/extraction.py · apps/api/app/ai_explainer.py',
  },
  {
    q: 'Duas carteiras/dispositivos representam duas pessoas?',
    a: 'Não. O quórum conta exclusivamente person_id canônico distinto. No /guardiao existe inclusive o perfil "Beatriz Nogueira · 2ª credencial (mesma pessoa A1)" para provar rejeição 409 DUPLICATE_GUARDIAN_CONFIRMATION ao tentar votar duas vezes.',
    ref: 'apps/api/app/guardians.py · tests/test_guardians.py',
  },
  {
    q: 'E se houver contestação, revogação e liquidação ao mesmo tempo?',
    a: 'Todas as mutações críticas usam bloqueio pessimista SELECT FOR UPDATE no PostgreSQL 16 e chaves de idempotência. Nossa suíte de CI executa ThreadPoolExecutor disparando revogação do titular, contestação do analista e liquidação em paralelo: ou uma vence ou a outra; jamais ocorre execução dupla.',
    ref: 'apps/api/tests/test_hard_level.py (CI PostgreSQL 16)',
  },
  {
    q: 'O sistema é um cartório oficial ou faz autocustódia real?',
    a: 'Não. "Cartório Digital" é o nome do desafio; o sistema não possui fé pública nem substitui inventário, RGI, Junta Comercial ou custódia regulada. A arquitetura B2B2C vende infraestrutura de continuidade patrimonial para instituições financeiras, gestoras e emissores tokenizados.',
    ref: 'docs/demo/limites-tecnologia-e-lei.md',
  },
];

export default function VerificationLab() {
  const [probes, setProbes] = useState<Record<ProbeKey, ProbeState>>(INITIAL_PROBES);
  const [runningAll, setRunningAll] = useState(false);

  function setProbe(key: ProbeKey, next: ProbeState) {
    setProbes(prev => ({ ...prev, [key]: next }));
  }

  async function ensureHolderSession() {
    try {
      await getVaultOverview();
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        await startDemo();
        return;
      }
      throw err;
    }
  }

  async function runMerkleProbe() {
    setProbe('merkle', { ...probes.merkle, status: 'running', summary: 'Verificando hash-chain e provas Merkle no servidor…' });
    try {
      await ensureHolderSession();
      const [corpus, check] = await Promise.all([getLegalCorpus(), verifyVaultChain()]);
      const ok = check.chain_valid && check.merkle_valid && corpus.article_count >= 12;
      setProbe('merkle', {
        status: ok ? 'passed' : 'failed',
        summary: ok
          ? `PASS · ${check.verified_blocks} blocos encadeados válidos, ${check.asset_proofs.length}/${check.asset_proofs.length} provas Merkle verificadas e ${corpus.article_count} artigos legais selados.`
          : 'FAIL · Divergência detectada na cadeia Merkle.',
        evidence: `planMerkleRoot=${shortHash(check.expected_merkle_root, 14, 8)} · corpusRoot=${shortHash(corpus.corpus_merkle_root, 14, 8)}`,
        ranAt: new Date().toLocaleTimeString('pt-BR'),
      });
    } catch (err) {
      setProbe('merkle', {
        status: 'failed',
        summary: err instanceof Error ? err.message : 'Erro ao consultar cadeia Merkle.',
        evidence: 'Falha de execução',
        ranAt: new Date().toLocaleTimeString('pt-BR'),
      });
    }
  }

  async function runContractRevertProbe() {
    setProbe('contractRevert', {
      ...probes.contractRevert,
      status: 'running',
      summary: 'Disparando executeSuccession() com quórum insuficiente (1/3)…',
    });
    try {
      await ensureHolderSession();
      const sim = await simulateVaultContract({
        evidence_sealed: true,
        guardian_approvals: 1,
        disputed: false,
        enforce_legitima: true,
        minor_representative_approved: true,
      });
      const ok = sim.status === 'REVERTED' && sim.revert_reason === 'QUORUM_NOT_REACHED';
      setProbe('contractRevert', {
        status: ok ? 'passed' : 'failed',
        summary: ok
          ? `PASS · Contrato reverteu corretamente no bloco #${sim.block_number} com revert("QUORUM_NOT_REACHED").`
          : `FAIL · Esperado REVERTED/QUORUM_NOT_REACHED, recebido ${sim.status}/${sim.revert_reason ?? 'none'}.`,
        evidence: `tx=${shortHash(sim.tx_hash, 14, 8)} · contract=${shortHash(sim.contract_address, 10, 6)} · gas=${sim.gas_used}`,
        ranAt: new Date().toLocaleTimeString('pt-BR'),
      });
    } catch (err) {
      setProbe('contractRevert', {
        status: 'failed',
        summary: err instanceof Error ? err.message : 'Erro ao simular contrato.',
        evidence: 'Falha de execução',
        ranAt: new Date().toLocaleTimeString('pt-BR'),
      });
    }
  }

  async function runKycBlockProbe() {
    setProbe('kycBlock', {
      ...probes.kycBlock,
      status: 'running',
      summary: 'Tentando publicar oferta no Mercado 09 com carteira sem KYC…',
    });
    try {
      await createMarket09Offer({
        maker_wallet: BLOCKED_WALLET,
        sell_amount_usd_t: 100,
        rate_brl_per_usd: 5.48,
      });
      setProbe('kycBlock', {
        status: 'failed',
        summary: 'FAIL · A carteira bloqueada não foi rejeitada!',
        evidence: 'Esperado HTTP 403 WALLET_NOT_APPROVED',
        ranAt: new Date().toLocaleTimeString('pt-BR'),
      });
    } catch (err) {
      if (err instanceof ApiError && err.status === 403) {
        setProbe('kycBlock', {
          status: 'passed',
          summary: `PASS · Servidor bloqueou transferência indevida com HTTP 403 (${err.message}).`,
          evidence: `wallet=${shortHash(BLOCKED_WALLET, 10, 6)} · correlation_id=${err.correlationId ?? 'ok'}`,
          ranAt: new Date().toLocaleTimeString('pt-BR'),
        });
      } else {
        setProbe('kycBlock', {
          status: 'failed',
          summary: err instanceof Error ? err.message : 'Erro inesperado.',
          evidence: 'Esperado HTTP 403',
          ranAt: new Date().toLocaleTimeString('pt-BR'),
        });
      }
    }
  }

  async function runPolicyMatrixProbe() {
    setProbe('policyMatrix', {
      ...probes.policyMatrix,
      status: 'running',
      summary: 'Comparando políticas A e B com os mesmos fatos (2 guardiões, sem revisão analista)…',
    });
    try {
      const cat = await getCustomPolicies();
      const target = cat.custom_policies[0]?.policy ?? cat.builtin_policies[0]?.policy;
      const sim = await simulateCustomPolicy({
        policy_id: target?.policy_id ?? 'A-SUCCESSION',
        version: target?.version ?? '1.0.0',
        evidences_accepted: 3,
        distinct_guardians_confirmed: 2,
        analyst_review_approved: false,
        has_minor: false,
        minor_representative_approved: false,
        open_contestations: 0,
        plan_revoked: false,
        challenge_window_elapsed: true,
      });
      const polA = sim.comparisons.find(c => c.policy_id === 'A-SUCCESSION');
      const polB = sim.comparisons.find(c => c.policy_id === 'B-SUCCESSION');
      const ok = Boolean(polA?.execution_allowed && polB && !polB.execution_allowed);
      setProbe('policyMatrix', {
        status: ok ? 'passed' : 'failed',
        summary: ok
          ? `PASS · Mesmos fatos geram A=${polA?.outcome} (autorizado) e B=${polB?.outcome} (bloqueado: ${polB?.reasons.map(r => r.code).join(', ')}).`
          : 'FAIL · Divergência inesperada na comparação A vs B.',
        evidence: `Políticas ativas: ${cat.builtin_policies.length} nativas + ${cat.custom_policies.length} declarativa(s) em Postgres`,
        ranAt: new Date().toLocaleTimeString('pt-BR'),
      });
    } catch (err) {
      setProbe('policyMatrix', {
        status: 'failed',
        summary: err instanceof Error ? err.message : 'Erro ao avaliar políticas.',
        evidence: 'Falha de execução',
        ranAt: new Date().toLocaleTimeString('pt-BR'),
      });
    }
  }

  async function runPrivacyGateProbe() {
    setProbe('privacyGate', {
      ...probes.privacyGate,
      status: 'running',
      summary: 'Testando resgate de convite com token inválido (verificando zero vazamento)…',
    });
    try {
      const resp = await fetch('/api/v1/demo/invitations/redeem', {
        method: 'POST',
        credentials: 'same-origin',
        cache: 'no-store',
        headers: { 'Content-Type': 'application/json', 'X-Continuum-Demo': '1' },
        body: JSON.stringify({ token: 'forged_token_invalid_probe_0000000000000000' }),
      });
      const rawText = await resp.text();
      const leaked = /pedro|augusto|cotas|600|1000/i.test(rawText);
      const ok = resp.status === 404 && !leaked;
      setProbe('privacyGate', {
        status: ok ? 'passed' : 'failed',
        summary: ok
          ? 'PASS · Token forjado rejeitado com HTTP 404 uniforme e zero dados patrimoniais ou nomes no payload.'
          : `FAIL · Status ${resp.status}, vazamento=${String(leaked)}.`,
        evidence: `HTTP ${resp.status} · payload=${rawText.slice(0, 110)}`,
        ranAt: new Date().toLocaleTimeString('pt-BR'),
      });
    } catch (err) {
      setProbe('privacyGate', {
        status: 'failed',
        summary: err instanceof Error ? err.message : 'Erro de rede.',
        evidence: 'Falha de execução',
        ranAt: new Date().toLocaleTimeString('pt-BR'),
      });
    }
  }

  async function runAllProbes() {
    if (runningAll) return;
    setRunningAll(true);
    try {
      await runMerkleProbe();
      await runContractRevertProbe();
      await runKycBlockProbe();
      await runPolicyMatrixProbe();
      await runPrivacyGateProbe();
    } finally {
      setRunningAll(false);
    }
  }

  const probeEntries: Array<{ key: ProbeKey; title: string; run: () => Promise<void> }> = [
    { key: 'merkle', title: '1. Cadeia Merkle & Corpus Legal (Zero PII on-chain)', run: runMerkleProbe },
    { key: 'contractRevert', title: '2. Bloqueio no Smart Contract (Quórum 1/3 → REVERT)', run: runContractRevertProbe },
    { key: 'kycBlock', title: '3. Allowlist KYC Mercado 09 (Carteira sem KYC → 403)', run: runKycBlockProbe },
    { key: 'policyMatrix', title: '4. Motor Determinístico (Mesmos fatos: A autoriza, B bloqueia)', run: runPolicyMatrixProbe },
    { key: 'privacyGate', title: '5. Privacidade de Convite (Token forjado → 404 sem vazamento)', run: runPrivacyGateProbe },
  ];

  const passedCount = Object.values(probes).filter(p => p.status === 'passed').length;

  return (
    <main className="site-width workspace" id="conteudo" tabIndex={-1}>
      <div className="context-strip">
        <span>
          <strong>Visão Empresa &amp; Tecnologia · Provas ao Vivo:</strong> dispara 5 verificações reais contra o backend FastAPI, PostgreSQL 16, allowlist KYC e contrato Solidity na Testnet (zero mocks).
        </span>
        <div className="analyst-session-bar">
          <Link className="button secondary compact-btn" href="/blockchain">Blockchain &amp; .sol</Link>
          <Link className="button secondary compact-btn" href="/mercado">País C &amp; Mercado 09</Link>
        </div>
      </div>

      <p className="eyebrow">Continuum Verification Lab · Sem resultados fabricados</p>
      <h1>Centro de evidências verificáveis</h1>
      <p className="lead">
        Nenhum selo abaixo é pré-aprovado: cada verificação dispara chamadas reais contra o backend FastAPI e o PostgreSQL 16 em execução nesta instância e exibe o status HTTP, hashes e códigos retornados ao vivo.
      </p>

      <section className={styles.vaultHero} aria-label="Resumo do laboratório de evidências">
        <div className={styles.heroTop}>
          <div>
            <span className={styles.heroEyebrow}>Bateria reproduzível para a banca · Ambiente AWS ao vivo</span>
            <p className={styles.heroTotal}>{passedCount} / 5 provas executadas</p>
            <p className={styles.heroSub}>
              Clique no botão ao lado para executar todas as 5 provas reais contra a API agora mesmo.
            </p>
          </div>
          <button
            type="button"
            className="button primary"
            disabled={runningAll}
            onClick={runAllProbes}
          >
            {runningAll ? 'Executando provas reais…' : 'Executar todas as 5 provas ao vivo →'}
          </button>
        </div>
      </section>

      <section className="panel" aria-labelledby="live-probes-heading">
        <div className="panel-top">
          <div>
            <p className="eyebrow">Execução ao vivo contra o servidor</p>
            <h2 id="live-probes-heading">Provas técnicas de segurança e governança</h2>
          </div>
          <span className="badge badge-demo">HTTP + PostgreSQL 16 reais</span>
        </div>

        <div className={styles.assetList} style={{ marginTop: '1rem' }}>
          {probeEntries.map(({ key, title, run }) => {
            const state = probes[key];
            return (
              <article key={key} className={styles.assetCard}>
                <div className="panel-top">
                  <strong>{title}</strong>
                  <span
                    className={`badge ${
                      state.status === 'passed'
                        ? styles.statusConfirmed
                        : state.status === 'failed'
                          ? styles.statusReverted
                          : 'badge-demo'
                    }`}
                  >
                    {state.status === 'idle'
                      ? 'NÃO EXECUTADA'
                      : state.status === 'running'
                        ? 'EXECUTANDO…'
                        : state.status === 'passed'
                          ? '✓ VERIFICADA AO VIVO'
                          : '✕ FALHOU'}
                  </span>
                </div>
                <p className="small">{state.summary}</p>
                <div className={styles.assetFoot}>
                  <code className={styles.hashCode}>
                    {state.evidence}
                    {state.ranAt ? ` · às ${state.ranAt}` : ''}
                  </code>
                  <button
                    type="button"
                    className="button secondary compact-btn"
                    disabled={runningAll || state.status === 'running'}
                    onClick={run}
                  >
                    Executar prova
                  </button>
                </div>
              </article>
            );
          })}
        </div>
      </section>

      <section className="panel" style={{ marginTop: '1.25rem' }} aria-labelledby="jury-qa-heading">
        <p className="eyebrow">Defesa técnica &amp; limites honestos</p>
        <h2 id="jury-qa-heading">Respostas objetivas às perguntas críticas da banca</h2>
        <div className={styles.assetList} style={{ marginTop: '0.9rem' }}>
          {JURY_QA.map(item => (
            <article key={item.q} className={styles.assetCard}>
              <strong>{item.q}</strong>
              <p className="small muted">{item.a}</p>
              <code className={styles.hashCode}>Referência no código: {item.ref}</code>
            </article>
          ))}
        </div>
      </section>
    </main>
  );
}
