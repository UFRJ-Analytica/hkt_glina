'use client';

import Link from 'next/link';
import { useEffect, useState } from 'react';
import type { FormEvent } from 'react';
import { ApiError, resetDemoSession, startDemo } from './api';
import { ErrorNotice } from './notice';
import {
  formatBrlFromCents,
  formatPercentBps,
  getLegalCorpus,
  getVaultOverview,
  registerVaultAsset,
  registerVaultHeir,
  removeVaultAsset,
  removeVaultHeir,
  shortHash,
  simulateVaultContract,
  verifyVaultChain,
} from './vault-api';
import type {
  AssetClassCode,
  ChainVerification,
  ContractSimulation,
  JurisdictionCode,
  LegalCorpus,
  SuccessionRegimeCode,
  VaultOverview,
} from './vault-api';
import styles from './vault-workspace.module.css';

type TabKey = 'portfolio' | 'legal' | 'testnet' | 'contract';

const REGIME_LABELS: Record<SuccessionRegimeCode, string> = {
  INVENTORY_LEGITIMA: 'Inventário · Legítima 50%',
  OUTSIDE_INVENTORY: 'Fora do inventário · CC art. 794',
  PROGRAMMABLE_ONCHAIN: 'Programável · Smart Contract',
};

export default function VaultWorkspace({ mode = 'titular' }: { mode?: 'titular' | 'empresa' }) {
  const isEnterprise = mode === 'empresa';
  const [vault, setVault] = useState<VaultOverview | null>(null);
  const [corpus, setCorpus] = useState<LegalCorpus | null>(null);
  const [tab, setTab] = useState<TabKey>(isEnterprise ? 'testnet' : 'portfolio');
  const [classFilter, setClassFilter] = useState<string>('ALL');
  const [legalQuery, setLegalQuery] = useState('');
  const [error, setError] = useState<unknown>(null);
  const [busy, setBusy] = useState(false);
  const [feedback, setFeedback] = useState<string | null>(null);

  // New Asset Form state
  const [assetClass, setAssetClass] = useState<AssetClassCode>('CRYPTO_WEB3');
  const [title, setTitle] = useState('');
  const [custodian, setCustodian] = useState('');
  const [jurisdiction, setJurisdiction] = useState<JurisdictionCode>('GLOBAL');
  const [regime, setRegime] = useState<SuccessionRegimeCode>('PROGRAMMABLE_ONCHAIN');
  const [valueBrl, setValueBrl] = useState('450000');
  const [reference, setReference] = useState('');
  const [notes, setNotes] = useState('');
  const [allocPcts, setAllocPcts] = useState<Record<string, string>>({
    pedro_almeida: '50',
    marina_almeida: '40',
    instituto_horizonte: '10',
  });

  // Dynamic Heir Registration state
  const [heirName, setHeirName] = useState('');
  const [heirRelation, setHeirRelation] = useState('Cônjuge · Herdeiro necessário');
  const [heirNecessary, setHeirNecessary] = useState(true);
  const [heirMinor, setHeirMinor] = useState(false);

  // Testnet Verification & Contract Simulator state
  const [verification, setVerification] = useState<ChainVerification | null>(null);
  const [simulation, setSimulation] = useState<ContractSimulation | null>(null);
  const [simEvidence, setSimEvidence] = useState(true);
  const [simGuardians, setSimGuardians] = useState(2);
  const [simDisputed, setSimDisputed] = useState(false);
  const [simMinorRepApproved, setSimMinorRepApproved] = useState(false);

  function syncSimulatorFromLiveCase(data: VaultOverview) {
    if (!data.live_case) return;
    setSimEvidence(data.live_case.evidences_sealed);
    setSimGuardians(Math.min(3, data.live_case.distinct_guardians_confirmed));
    setSimDisputed(data.live_case.disputed || data.live_case.revoked);
  }

  useEffect(() => {
    const controller = new AbortController();
    async function bootstrap() {
      try {
        try {
          const data = await getVaultOverview(controller.signal);
          if (!controller.signal.aborted) {
            setVault(data);
            syncSimulatorFromLiveCase(data);
          }
        } catch (err) {
          if (!(err instanceof ApiError) || err.status !== 401) throw err;
          await startDemo();
          const data = await getVaultOverview(controller.signal);
          if (!controller.signal.aborted) {
            setVault(data);
            syncSimulatorFromLiveCase(data);
          }
        }
        const legal = await getLegalCorpus(undefined, controller.signal);
        if (!controller.signal.aborted) setCorpus(legal);
      } catch (err) {
        if (!controller.signal.aborted) setError(err);
      }
    }
    void bootstrap();
    return () => controller.abort();
  }, []);

  function onSelectAssetClass(nextClass: AssetClassCode) {
    setAssetClass(nextClass);
    const meta = vault?.asset_classes.find(item => item.code === nextClass);
    if (meta) {
      setJurisdiction(meta.default_jurisdiction);
      setRegime(meta.default_regime);
    }
  }

  function setSplitByHeir(values: Record<string, string>) {
    const next: Record<string, string> = {};
    for (const heir of vault?.heirs ?? []) {
      next[heir.heir_id] = values[heir.heir_id] ?? '0';
    }
    setAllocPcts(next);
  }

  function applyPreset(kind: 'crypto' | 'vgbl' | 'violate') {
    setError(null);
    if (kind === 'crypto') {
      setAssetClass('CRYPTO_WEB3');
      setTitle('Reserva BTC & ETH — Tesouraria Familiar');
      setCustodian('Safe Multi-sig 2/3 · Autocustódia Assistida');
      setJurisdiction('GLOBAL');
      setRegime('PROGRAMMABLE_ONCHAIN');
      setValueBrl('800000');
      setReference('Safe 0x9F2A...4C1E · 0.85 BTC + 12 ETH (fictício)');
      setNotes('Liberação condicionada ao contrato ContinuumSuccessionVault.');
      setSplitByHeir({ pedro_almeida: '50', marina_almeida: '50' });
      return;
    }
    if (kind === 'vgbl') {
      setAssetClass('PENSION_INSURANCE');
      setTitle('Plano VGBL Sucessão Direta (Fora do Inventário)');
      setCustodian('Seguradora Atlântico SUSEP (Fictícia)');
      setJurisdiction('BR');
      setRegime('OUTSIDE_INVENTORY');
      setValueBrl('1500000');
      setReference('Apólice #VGBL-9921-BR (fictícia)');
      setNotes('Art. 794 do Código Civil: não entra no cálculo da legítima de 50%.');
      setSplitByHeir({ instituto_horizonte: '100' });
      return;
    }
    // Preset to demonstrate live legitima blocker + contract revert("LEGITIMA_VIOLATED")
    setAssetClass('REAL_ESTATE');
    setTitle('Cobertura Comercial — Destinação 100% a Terceiro (Teste Legítima)');
    setCustodian('9º Cartório RGI São Paulo (Fictício)');
    setJurisdiction('BR');
    setRegime('INVENTORY_LEGITIMA');
    setValueBrl('6000000');
    setReference('Matrícula RGI 77.501-SP (fictícia)');
    setNotes('Teste proposital para acionar a trava da legítima (<50% herdeiros necessários).');
    setSplitByHeir({ instituto_horizonte: '100' });
  }

  const activeHeirs = vault?.heirs ?? [];
  const parsedAllocations = activeHeirs.map(heir => ({
    heir_id: heir.heir_id,
    bps: Math.round((Number((allocPcts[heir.heir_id] ?? '0').replace(',', '.')) || 0) * 100),
  }));
  const allocTotalBps = parsedAllocations.reduce((sum, item) => sum + item.bps, 0);

  async function handleAddHeir(preset?: {
    name: string;
    relationship: string;
    is_necessary_heir: boolean;
    is_minor: boolean;
  }) {
    const payload = preset ?? {
      name: heirName.trim(),
      relationship: heirRelation.trim(),
      is_necessary_heir: heirNecessary,
      is_minor: heirMinor,
    };
    if (!payload.name || !payload.relationship) return;
    setBusy(true);
    setError(null);
    setFeedback(null);
    try {
      const updated = await registerVaultHeir(payload);
      setVault(updated);
      setHeirName('');
      setFeedback(
        payload.is_minor
          ? `Herdeiro menor "${payload.name}" adicionado! Trava legal CC art. 1.690 / CPC art. 610 ativada no cofre e no contrato Testnet.`
          : `Herdeiro "${payload.name}" adicionado ao cofre.`,
      );
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  }

  async function handleRemoveHeir(heirId: string) {
    setBusy(true);
    setError(null);
    setFeedback(null);
    try {
      const updated = await removeVaultHeir(heirId);
      setVault(updated);
      setFeedback('Herdeiro removido do cofre.');
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  }

  async function handleCreateAsset(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!vault || allocTotalBps !== 10000) return;
    setBusy(true);
    setError(null);
    setFeedback(null);
    try {
      const numericValue = Number(valueBrl.replace(/\./g, '').replace(',', '.'));
      const updated = await registerVaultAsset({
        asset_class: assetClass,
        title,
        custodian,
        jurisdiction,
        succession_regime: regime,
        estimated_value_brl: numericValue,
        identifier_reference: reference,
        notes,
        allocations: parsedAllocations,
      });
      setVault(updated);
      setVerification(null);
      setTitle('');
      setCustodian('');
      setReference('');
      setNotes('');
      setFeedback(
        updated.legitima.legitima_compliant
          ? `Ativo registrado e ancorado no bloco #${updated.blocks[0]?.block_number ?? 0} com nova Merkle Root.`
          : `Ativo registrado no bloco #${updated.blocks[0]?.block_number ?? 0}, mas a legítima caiu para ${formatPercentBps(updated.legitima.necessary_heirs_share_bps)} (< 50%). O contrato bloqueou a execução.`,
      );
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  }

  async function handleRemoveAsset(assetId: string) {
    setBusy(true);
    setError(null);
    setFeedback(null);
    try {
      const updated = await removeVaultAsset(assetId);
      setVault(updated);
      setVerification(null);
      setFeedback(`Ativo removido e novo estado selado no bloco #${updated.blocks[0]?.block_number ?? 0}.`);
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  }

  async function handleVerifyChain() {
    setBusy(true);
    setError(null);
    try {
      const result = await verifyVaultChain();
      setVerification(result);
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  }

  async function handleResetVaultDemo() {
    if (busy) return;
    setBusy(true);
    setError(null);
    setFeedback(null);
    try {
      await resetDemoSession();
      const fresh = await getVaultOverview();
      setVault(fresh);
      setVerification(null);
      setSimulation(null);
      setFeedback('Sessão isolada reiniciada com o portfólio sintético inicial (sem afetar outros avaliadores).');
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  }

  async function handleSimulateContract() {
    setBusy(true);
    setError(null);
    try {
      const result = await simulateVaultContract({
        evidence_sealed: simEvidence,
        guardian_approvals: simGuardians,
        disputed: simDisputed,
        enforce_legitima: true,
        minor_representative_approved: simMinorRepApproved,
      });
      setSimulation(result);
      const refreshed = await getVaultOverview();
      setVault(refreshed);
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  }

  if (!vault) {
    return (
      <main className="site-width workspace" id="conteudo" tabIndex={-1}>
        <Link className="back" href="/">← Voltar à entrada</Link>
        <h1>Cofre Multi-Ativo &amp; Blockchain</h1>
        {error ? <ErrorNotice error={error} /> : <p role="status" className="muted">Inicializando portfólio sintético e Continuum Testnet…</p>}
      </main>
    );
  }

  const filteredAssets =
    classFilter === 'ALL' ? vault.assets : vault.assets.filter(item => item.asset_class === classFilter);

  const allCorpusArticles = corpus?.articles ?? vault.ai_opinion.cited_articles;
  const filteredArticles = legalQuery.trim()
    ? allCorpusArticles.filter(art => {
        const q = legalQuery.trim().toLowerCase();
        return (
          art.code.toLowerCase().includes(q) ||
          art.law_name.toLowerCase().includes(q) ||
          art.article_ref.toLowerCase().includes(q) ||
          art.topic.toLowerCase().includes(q) ||
          art.verbatim_text.toLowerCase().includes(q)
        );
      })
    : allCorpusArticles;

  const meterWidth = Math.min(100, Math.max(0, vault.legitima.necessary_heirs_share_bps / 100));

  return (
    <main className="site-width workspace" id="conteudo" tabIndex={-1}>
      <div className="context-strip">
        {isEnterprise ? (
          <span>
            <strong>Visão Empresa &amp; Tecnologia · Blockchain &amp; Dados:</strong> auditoria criptográfica sem exposição de dados pessoais (LGPD), provas Merkle por ativo, simulador de travas e código Solidity.
          </span>
        ) : (
          <span>
            <strong>Visão Titular · Mapa do Patrimônio:</strong> organize seus bens e valide a Legítima (50%) + ITCMD. Para editar versões da posição internacional e comunicar evento, abra <strong>Plano &amp; Evento</strong>.
          </span>
        )}
        <div className="analyst-session-bar">
          {isEnterprise ? (
            <>
              <Link className="button secondary compact-btn" href="/analista">Fila de Casos</Link>
              <Link className="button secondary compact-btn" href="/evidencias">Provas ao Vivo</Link>
            </>
          ) : (
            <>
              <Link className="button primary compact-btn" href="/plano">Ir para Plano &amp; Evento →</Link>
              <button
                type="button"
                className="button secondary compact-btn"
                disabled={busy}
                onClick={handleResetVaultDemo}
              >
                Reiniciar minha demo
              </button>
            </>
          )}
        </div>
      </div>

      <p className="eyebrow">
        {isEnterprise
          ? 'Visão Empresa · Continuum Testnet · Contrato Solidity (.sol)'
          : `Visão Titular · ${vault.holder_name} · Patrimônio Multi-Ativo & Código Civil`}
      </p>
      <h1>{isEnterprise ? 'Blockchain, Provas Merkle & Smart Contract' : 'Meu patrimônio protegido'}</h1>
      <p className="lead">
        {isEnterprise
          ? 'Inspecione o contrato ContinuumSuccessionVault, valide a integridade bloco a bloco (zero PII on-chain) e simule as travas de execução sincronizadas com o caso real.'
          : 'Cadastre diferentes classes de ativos e herdeiros (incluindo menor de idade) para acompanhar a divisão do seu legado, o piso da legítima brasileira (50%) e a estimativa de ITCMD.'}
      </p>

      {/* Phantom Midnight Patrimonial Hero */}
      <section className={styles.vaultHero} aria-label="Resumo patrimonial e legítima">
        <div className={styles.heroTop}>
          <div>
            <span className={styles.heroEyebrow}>
              {isEnterprise
                ? `Contrato ${vault.contract.contract_name} · ${vault.assets.length} ativos ancorados (hash-only)`
                : `Patrimônio sintético acompanhado · ${vault.assets.length} ativos em ${new Set(vault.assets.map(a => a.asset_class)).size} classes`}
            </span>
            <p className={styles.heroTotal}>
              {isEnterprise
                ? `Bloco #${vault.contract.total_blocks - 1} (${vault.contract.total_blocks} blocos)`
                : formatBrlFromCents(vault.legitima.total_portfolio_cents)}
            </p>
            <p className={styles.heroSub}>
              {isEnterprise ? (
                <>
                  Contrato <code>{shortHash(vault.contract.contract_address, 8, 6)}</code> · Merkle Root{' '}
                  <code>{shortHash(vault.contract.plan_merkle_root, 10, 6)}</code>
                </>
              ) : (
                <>
                  Proteção criptográfica ativa sem expor dados pessoais ·{' '}
                  <Link href="/blockchain" style={{ color: '#d8d0ff', textDecoration: 'underline' }}>
                    Ver provas em blockchain (Visão Empresa) ↗
                  </Link>
                </>
              )}
            </p>
          </div>
          <span className={vault.legitima.legitima_compliant ? styles.heroPillOk : styles.heroPillBad}>
            {vault.legitima.legitima_compliant
              ? '✓ Legítima CC (50%) em conformidade'
              : '✕ Bloqueio: Legítima CC violada (< 50%)'}
          </span>
        </div>

        <div className={styles.heroMetrics}>
          <div className={styles.metricTile}>
            <span>Base de inventário (CC art. 1.846)</span>
            <strong>{formatBrlFromCents(vault.legitima.inventory_base_cents)}</strong>
            <small>Sujeito ao piso de 50% para herdeiros necessários</small>
          </div>
          <div className={styles.metricTile}>
            <span>Fora do inventário (CC art. 794)</span>
            <strong>{formatBrlFromCents(vault.legitima.outside_inventory_cents)}</strong>
            <small>VGBL / Seguro · Livre destinação</small>
          </div>
          <div className={styles.metricTile}>
            <span>Estimativa ITCMD (CF art. 155)</span>
            <strong>
              {formatBrlFromCents(vault.legitima.estimated_itcmd_cents ?? 0)}{' '}
              ({formatPercentBps(vault.legitima.estimated_itcmd_rate_bps ?? 0)})
            </strong>
            <small>
              Didático progressivo · Isento (VGBL art. 794):{' '}
              {formatBrlFromCents(vault.legitima.itcmd_exempt_cents ?? 0)}
            </small>
          </div>
          <div className={styles.metricTile}>
            <span>{isEnterprise ? 'Corpus Legal (Merkle Root)' : 'Herdeiros cadastrados'}</span>
            <strong>
              {isEnterprise
                ? shortHash(vault.contract.legal_corpus_root, 10, 6)
                : `${vault.heirs.length} pessoa(s)`}
            </strong>
            <small>
              {isEnterprise
                ? 'Hash-chain verificável · Zero PII'
                : vault.legitima.has_minor_heir
                  ? 'Inclui menor (trava CC art. 1.690 ativa)'
                  : 'Todos maiores de idade'}
            </small>
          </div>
        </div>

        <div className={styles.legitimaBox}>
          <div className={styles.legitimaHead}>
            <span>
              Herdeiros necessários ({vault.heirs.filter(h => h.is_necessary_heir).map(h => h.name.split(' ')[0]).join(' + ')}) na base inventariável:{' '}
              <strong>{formatPercentBps(vault.legitima.necessary_heirs_share_bps)}</strong>
              {vault.legitima.has_minor_heir ? ' · ⚠ Menor detectado (CC art. 1.690)' : ''}
            </span>
            <span>Piso legal: 50% (CC arts. 1.845–1.846)</span>
          </div>
          <div className={styles.meterTrack} role="img" aria-label={`Herdeiros necessários recebem ${formatPercentBps(vault.legitima.necessary_heirs_share_bps)} da base inventariável`}>
            <div
              className={vault.legitima.legitima_compliant ? styles.meterFillOk : styles.meterFillBad}
              style={{ width: `${meterWidth}%` }}
            />
            <span className={styles.meterFloor} title="Piso legal de 50%" />
          </div>
        </div>
      </section>

      {feedback && (
        <p className={`notice ${vault.legitima.legitima_compliant ? 'success' : 'warning-notice'}`} role="status">
          {feedback}
        </p>
      )}
      <ErrorNotice error={error} />

      {/* Phantom Pill Tab Bar — Scoped to Active Vision */}
      <div className={styles.tabBar} role="tablist" aria-label={isEnterprise ? 'Visões técnicas blockchain' : 'Visões do patrimônio'}>
        {!isEnterprise ? (
          <>
            <button
              type="button"
              role="tab"
              aria-selected={tab === 'portfolio'}
              className={tab === 'portfolio' ? `${styles.tabBtn} ${styles.tabBtnActive}` : styles.tabBtn}
              onClick={() => setTab('portfolio')}
            >
              1. Meu Patrimônio &amp; Herdeiros ({vault.assets.length} ativos)
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={tab === 'legal'}
              className={tab === 'legal' ? `${styles.tabBtn} ${styles.tabBtnActive}` : styles.tabBtn}
              onClick={() => setTab('legal')}
            >
              2. Regras Brasileiras &amp; Parecer IA ({allCorpusArticles.length} artigos)
            </button>
          </>
        ) : (
          <>
            <button
              type="button"
              role="tab"
              aria-selected={tab === 'testnet'}
              className={tab === 'testnet' ? `${styles.tabBtn} ${styles.tabBtnActive}` : styles.tabBtn}
              onClick={() => setTab('testnet')}
            >
              1. Continuum Testnet &amp; Provas Merkle ({vault.blocks.length} blocos)
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={tab === 'contract'}
              className={tab === 'contract' ? `${styles.tabBtn} ${styles.tabBtnActive}` : styles.tabBtn}
              onClick={() => setTab('contract')}
            >
              2. Contrato Solidity (.sol)
            </button>
          </>
        )}
      </div>

      {/* TAB 1: MULTI-ASSET PORTFOLIO & REGISTRATION */}
      {tab === 'portfolio' && (
        <div className={styles.splitGrid}>
          <section className="panel" aria-labelledby="portfolio-heading">
            <div className="panel-top">
              <div>
                <p className="eyebrow">Armazenamento Off-Chain (PostgreSQL) + Hash Merkle</p>
                <h2 id="portfolio-heading">Ativos cadastrados do titular</h2>
              </div>
              <span className="badge active">7 classes suportadas</span>
            </div>

            <div className={styles.filterRow} role="group" aria-label="Filtrar por classe de ativo">
              <button
                type="button"
                className={classFilter === 'ALL' ? `${styles.filterChip} ${styles.filterChipActive}` : styles.filterChip}
                onClick={() => setClassFilter('ALL')}
              >
                Todos ({vault.assets.length})
              </button>
              {vault.asset_classes.map(cls => {
                const count = vault.assets.filter(a => a.asset_class === cls.code).length;
                return (
                  <button
                    key={cls.code}
                    type="button"
                    className={
                      classFilter === cls.code ? `${styles.filterChip} ${styles.filterChipActive}` : styles.filterChip
                    }
                    onClick={() => setClassFilter(cls.code)}
                  >
                    {cls.short_label} ({count})
                  </button>
                );
              })}
            </div>

            <div className={styles.assetList}>
              {filteredAssets.map(asset => (
                <article key={asset.id} className={styles.assetCard}>
                  <div className={styles.assetHeader}>
                    <div>
                      <div className={styles.assetBadges}>
                        <span className={styles.classTag}>{asset.asset_class_label}</span>
                        <span
                          className={
                            asset.succession_regime === 'OUTSIDE_INVENTORY'
                              ? styles.regimeTagOutside
                              : asset.succession_regime === 'PROGRAMMABLE_ONCHAIN'
                                ? styles.regimeTagOnchain
                                : styles.regimeTagInventory
                          }
                        >
                          {REGIME_LABELS[asset.succession_regime]}
                        </span>
                        <span className={styles.regimeTagInventory}>{asset.jurisdiction}</span>
                      </div>
                      <h3 className={styles.assetTitle}>{asset.title}</h3>
                      <p className={styles.assetCustodian}>{asset.custodian}</p>
                    </div>
                    <strong className={styles.assetAmount}>{formatBrlFromCents(asset.estimated_value_cents)}</strong>
                  </div>

                  {asset.metadata.referencia && (
                    <p className="small muted">
                      <strong>Referência:</strong> {asset.metadata.referencia}
                      {asset.metadata.observacao ? ` · ${asset.metadata.observacao}` : ''}
                    </p>
                  )}

                  <div className={styles.allocPills}>
                    {asset.allocations.map(alloc => (
                      <span key={alloc.heir_id} className={styles.allocPill}>
                        {alloc.heir_name}: <strong>{formatPercentBps(alloc.bps)}</strong>
                      </span>
                    ))}
                  </div>

                  <div className={styles.assetFoot}>
                    <span className={styles.hashCode} title={asset.leaf_hash}>
                      Leaf SHA-256: {shortHash(asset.leaf_hash, 12, 6)}
                    </span>
                    <div className="analyst-session-bar">
                      <span className="small muted mono">{asset.legal_article_codes.join(' · ')}</span>
                      {vault.assets.length > 1 && (
                        <button
                          type="button"
                          className={styles.deleteBtn}
                          disabled={busy}
                          onClick={() => handleRemoveAsset(asset.id)}
                        >
                          Remover
                        </button>
                      )}
                    </div>
                  </div>
                </article>
              ))}
            </div>
          </section>

          {/* Right Panel: Register New Asset + Heir Summary */}
          <div className="governance-stack">
            <section className="panel" aria-labelledby="add-asset-heading">
              <p className="eyebrow">Novo registro patrimonial</p>
              <h2 id="add-asset-heading">Cadastrar ativo no cofre</h2>
              <p className="muted small">
                Ao salvar, o sistema recalcula a legítima (Código Civil) e ancora uma nova Merkle Root na Continuum Testnet.
              </p>

              <div className={styles.presetRow}>
                <button type="button" className={styles.presetBtn} onClick={() => applyPreset('crypto')}>
                  + Exemplo Cripto Web3
                </button>
                <button type="button" className={styles.presetBtn} onClick={() => applyPreset('vgbl')}>
                  + Exemplo VGBL (Art. 794)
                </button>
                <button
                  type="button"
                  className={`${styles.presetBtn} ${styles.presetDanger}`}
                  onClick={() => applyPreset('violate')}
                >
                  ! Testar bloqueio da legítima
                </button>
              </div>

              <form className={styles.formGrid} onSubmit={handleCreateAsset}>
                <div className={styles.field}>
                  <label htmlFor="asset-class">Classe do ativo</label>
                  <select
                    id="asset-class"
                    value={assetClass}
                    onChange={e => onSelectAssetClass(e.target.value as AssetClassCode)}
                  >
                    {vault.asset_classes.map(cls => (
                      <option key={cls.code} value={cls.code}>
                        {cls.label}
                      </option>
                    ))}
                  </select>
                </div>

                <div className={styles.field}>
                  <label htmlFor="asset-title">Nome / descrição sintética do ativo</label>
                  <input
                    id="asset-title"
                    className="text-input"
                    required
                    minLength={3}
                    placeholder="Ex.: Apartamento Leblon, Carteira BTC, Cotas Holding…"
                    value={title}
                    onChange={e => setTitle(e.target.value)}
                  />
                </div>

                <div className={styles.twoCol}>
                  <div className={styles.field}>
                    <label htmlFor="asset-custodian">Custodiante / Registro</label>
                    <input
                      id="asset-custodian"
                      className="text-input"
                      required
                      minLength={2}
                      placeholder="Ex.: RGI, B3, Corretora US, Safe"
                      value={custodian}
                      onChange={e => setCustodian(e.target.value)}
                    />
                  </div>
                  <div className={styles.field}>
                    <label htmlFor="asset-value">Valor estimado fictício (R$)</label>
                    <input
                      id="asset-value"
                      className="text-input"
                      type="number"
                      min={1}
                      step="any"
                      required
                      value={valueBrl}
                      onChange={e => setValueBrl(e.target.value)}
                    />
                  </div>
                </div>

                <div className={styles.twoCol}>
                  <div className={styles.field}>
                    <label htmlFor="asset-jurisdiction">Jurisdição</label>
                    <select
                      id="asset-jurisdiction"
                      value={jurisdiction}
                      onChange={e => setJurisdiction(e.target.value as JurisdictionCode)}
                    >
                      <option value="BR">Brasil (BR)</option>
                      <option value="US">Estados Unidos (US)</option>
                      <option value="OFFSHORE">Offshore / Exterior</option>
                      <option value="GLOBAL">Global / On-chain</option>
                    </select>
                  </div>
                  <div className={styles.field}>
                    <label htmlFor="asset-regime">Regime sucessório</label>
                    <select
                      id="asset-regime"
                      value={regime}
                      onChange={e => setRegime(e.target.value as SuccessionRegimeCode)}
                    >
                      <option value="INVENTORY_LEGITIMA">Inventário (Legítima 50%)</option>
                      <option value="OUTSIDE_INVENTORY">Fora do inventário (VGBL/Seguro)</option>
                      <option value="PROGRAMMABLE_ONCHAIN">Programável On-Chain (Web3)</option>
                    </select>
                  </div>
                </div>

                <div className={styles.field}>
                  <label htmlFor="asset-ref">Matrícula / Wallet / Conta / CNPJ fictício</label>
                  <input
                    id="asset-ref"
                    className="text-input"
                    required
                    minLength={2}
                    placeholder={
                      vault.asset_classes.find(c => c.code === assetClass)?.metadata_hint ||
                      'Identificador sintético'
                    }
                    value={reference}
                    onChange={e => setReference(e.target.value)}
                  />
                </div>

                <div className={styles.field}>
                  <label>Divisão entre herdeiros (soma deve ser 100%)</label>
                  <div className={styles.twoCol}>
                    {vault.heirs.map(heir => (
                      <div key={heir.heir_id}>
                        <span className="small muted">
                          {heir.name} {heir.is_minor ? '· Menor' : heir.is_necessary_heir ? '· Necessário' : '· Terceiro'}
                        </span>
                        <div className="input-wrap">
                          <input
                            aria-label={`Percentual de ${heir.name}`}
                            value={allocPcts[heir.heir_id] ?? '0'}
                            onChange={e =>
                              setAllocPcts(prev => ({ ...prev, [heir.heir_id]: e.target.value }))
                            }
                          />
                          <span>%</span>
                        </div>
                      </div>
                    ))}
                  </div>
                  <p className="small muted" role="status">
                    Soma atual: <strong>{formatPercentBps(allocTotalBps)}</strong>{' '}
                    {allocTotalBps !== 10000 ? '(ajuste para somar 100%)' : '✓'}
                  </p>
                </div>

                <div className="actions">
                  <button
                    type="submit"
                    className="button primary"
                    disabled={busy || allocTotalBps !== 10000 || !title.trim() || !custodian.trim() || !reference.trim()}
                  >
                    {busy ? 'Selando na Testnet…' : 'Registrar ativo & selar bloco'} →
                  </button>
                </div>
              </form>
            </section>

            <section className="panel" aria-labelledby="heir-summary-heading">
              <div className="panel-top">
                <div>
                  <p className="eyebrow">Herdeiros dinâmicos &amp; proteção de menor (CC art. 1.690)</p>
                  <h2 id="heir-summary-heading">Repasse projetado ({vault.heirs.length})</h2>
                </div>
                {!vault.legitima.has_minor_heir && (
                  <button
                    type="button"
                    className={styles.presetBtn}
                    disabled={busy}
                    onClick={() =>
                      handleAddHeir({
                        name: 'Lucas Almeida (Menor)',
                        relationship: 'Filho menor · Herdeiro necessário',
                        is_necessary_heir: true,
                        is_minor: true,
                      })
                    }
                  >
                    + Adicionar herdeiro menor (testar trava CC 1.690)
                  </button>
                )}
              </div>
              <table className="comparison">
                <thead>
                  <tr>
                    <th>Herdeiro</th>
                    <th>Inventário</th>
                    <th>Fora inv.</th>
                    <th>Total</th>
                    <th aria-label="Ações" />
                  </tr>
                </thead>
                <tbody>
                  {vault.legitima.heir_summaries.map(heir => (
                    <tr key={heir.heir_id}>
                      <th>
                        {heir.heir_name}{' '}
                        {heir.is_minor && <span className="badge badge-demo">Menor</span>}
                        <div className="small muted">{heir.relationship}</div>
                      </th>
                      <td>
                        {formatBrlFromCents(heir.inventory_cents)} ({formatPercentBps(heir.inventory_share_bps)})
                      </td>
                      <td>{formatBrlFromCents(heir.outside_inventory_cents)}</td>
                      <td>{formatBrlFromCents(heir.total_cents)}</td>
                      <td>
                        {heir.total_cents === 0 && vault.heirs.length > 1 && (
                          <button
                            type="button"
                            className={styles.deleteBtn}
                            disabled={busy}
                            onClick={() => handleRemoveHeir(heir.heir_id)}
                          >
                            Remover
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>

              <details style={{ marginTop: '0.85rem' }}>
                <summary className="small" style={{ cursor: 'pointer', fontWeight: 700 }}>
                  + Cadastrar outro herdeiro (cônjuge, filho menor ou terceiro)
                </summary>
                <div className={styles.formGrid} style={{ marginTop: '0.65rem' }}>
                  <div className={styles.twoCol}>
                    <div className={styles.field}>
                      <label htmlFor="new-heir-name">Nome fictício</label>
                      <input
                        id="new-heir-name"
                        className="text-input"
                        placeholder="Ex.: Cláudia Almeida"
                        value={heirName}
                        onChange={e => setHeirName(e.target.value)}
                      />
                    </div>
                    <div className={styles.field}>
                      <label htmlFor="new-heir-rel">Vínculo</label>
                      <input
                        id="new-heir-rel"
                        className="text-input"
                        value={heirRelation}
                        onChange={e => setHeirRelation(e.target.value)}
                      />
                    </div>
                  </div>
                  <div className={styles.twoCol}>
                    <label className={styles.toggleRow}>
                      <span>Herdeiro necessário (CC art. 1.845)</span>
                      <input
                        type="checkbox"
                        checked={heirNecessary}
                        onChange={e => setHeirNecessary(e.target.checked)}
                      />
                    </label>
                    <label className={styles.toggleRow}>
                      <span>Menor de idade (CC art. 1.690)</span>
                      <input
                        type="checkbox"
                        checked={heirMinor}
                        onChange={e => setHeirMinor(e.target.checked)}
                      />
                    </label>
                  </div>
                  <div className="actions">
                    <button
                      type="button"
                      className="button secondary compact-btn"
                      disabled={busy || heirName.trim().length < 2}
                      onClick={() => handleAddHeir()}
                    >
                      Adicionar herdeiro ao cofre
                    </button>
                  </div>
                </div>
              </details>
            </section>
          </div>
        </div>
      )}

      {/* TAB 2: AI LEGAL OPINION & BRAZILIAN LAW CORPUS (ctresb/leis) */}
      {tab === 'legal' && (
        <div className={styles.splitGrid}>
          <div className="governance-stack">
            <section className={styles.opinionCard} aria-labelledby="ai-opinion-heading">
              <div className="panel-top">
                <div>
                  <p className="eyebrow">IA Jurídica Fundamentada · {vault.ai_opinion.provider_mode}</p>
                  <h2 id="ai-opinion-heading">{vault.ai_opinion.headline}</h2>
                </div>
                <span className="badge badge-demo">{vault.ai_opinion.model_id}</span>
              </div>
              <p>{vault.ai_opinion.summary}</p>
              <div>
                <p className="subheading">Recomendações acionáveis</p>
                <ul className={styles.opinionList}>
                  {vault.ai_opinion.recommendations.map((rec, idx) => (
                    <li key={idx}>{rec}</li>
                  ))}
                </ul>
              </div>
              <p className="small muted">{vault.ai_opinion.disclaimer}</p>
            </section>

            <section className="panel" aria-labelledby="alerts-heading">
              <p className="eyebrow">Motor determinístico de conformidade</p>
              <h2 id="alerts-heading">Verificações sobre o portfólio atual</h2>
              <div className="governance-stack" style={{ marginTop: '0.9rem' }}>
                {vault.legitima.alerts.map(alert => (
                  <div
                    key={alert.code}
                    className={`notice ${
                      alert.severity === 'BLOCKER'
                        ? 'error'
                        : alert.severity === 'WARNING'
                          ? 'warning-notice'
                          : 'success'
                    }`}
                  >
                    <strong>{alert.title}</strong>
                    <p className="small" style={{ marginTop: '0.25rem' }}>{alert.detail}</p>
                    <small className="mono">Base legal: {alert.article_codes.join(' · ')}</small>
                  </div>
                ))}
              </div>
            </section>
          </div>

          <section className="panel" aria-labelledby="corpus-heading">
            <p className="eyebrow">Base curada · ctresb/leis (MIT) &amp; Domínio Público</p>
            <h2 id="corpus-heading">Corpus jurídico brasileiro verificável</h2>
            <p className="muted small">
              Merkle Root do corpus legal:{' '}
              <code className={styles.hashCode}>{shortHash(vault.contract.legal_corpus_root, 12, 8)}</code>
            </p>
            <div className={styles.field} style={{ marginTop: '0.9rem' }}>
              <label htmlFor="legal-search">Pesquisar artigo, tema ou lei</label>
              <input
                id="legal-search"
                className="text-input"
                placeholder="Ex.: legítima, VGBL, cripto, 1.846, cotas, ITCMD…"
                value={legalQuery}
                onChange={e => setLegalQuery(e.target.value)}
              />
            </div>

            <div className={styles.assetList} style={{ marginTop: '1rem' }}>
              {filteredArticles.map(art => (
                <article key={art.code} className={styles.articleCard}>
                  <div className="panel-top">
                    <span className={styles.classTag}>{art.code} · {art.article_ref}</span>
                    <span className="small muted">{art.law_number}</span>
                  </div>
                  <h3 className={styles.assetTitle}>{art.topic}</h3>
                  <blockquote className={styles.articleQuote}>{art.verbatim_text}</blockquote>
                  <p className="small muted">{art.summary}</p>
                  <div className={styles.assetFoot}>
                    <span className={styles.hashCode} title={art.content_sha256}>
                      SHA-256: {shortHash(art.content_sha256, 10, 6)}
                    </span>
                    <span className="small muted">{art.source_repo}</span>
                  </div>
                </article>
              ))}
            </div>
          </section>
        </div>
      )}

      {/* TAB 3: CONTINUUM TESTNET & CONTRACT VALIDATOR */}
      {tab === 'testnet' && (
        <div className="governance-stack">
          <section className="panel" aria-labelledby="testnet-heading">
            <div className="panel-top">
              <div>
                <p className="eyebrow">{vault.contract.network_name}</p>
                <h2 id="testnet-heading">Estado do contrato {vault.contract.contract_name}</h2>
              </div>
              <button type="button" className="button primary" disabled={busy} onClick={handleVerifyChain}>
                {busy ? 'Verificando…' : 'Verificar cadeia & provas Merkle'} ✓
              </button>
            </div>
            <p className="muted small">{vault.contract.privacy_guarantee}</p>

            <div className={styles.chainHeader}>
              <div className={styles.chainKv}>
                <span>Contract Address</span>
                <code>{vault.contract.contract_address}</code>
              </div>
              <div className={styles.chainKv}>
                <span>planMerkleRoot</span>
                <code>{vault.contract.plan_merkle_root}</code>
              </div>
              <div className={styles.chainKv}>
                <span>legalCorpusRoot</span>
                <code>{vault.contract.legal_corpus_root}</code>
              </div>
              <div className={styles.chainKv}>
                <span>legitimaCompliant (On-Chain Flag)</span>
                <code>{vault.contract.legitima_compliant ? 'true (PASS)' : 'false (REVERT)'}</code>
              </div>
            </div>

            {verification && (
              <div
                className={`notice ${verification.chain_valid && verification.merkle_valid ? 'success' : 'error'}`}
                style={{ marginTop: '1rem' }}
                role="status"
              >
                <strong>
                  {verification.chain_valid && verification.merkle_valid
                    ? `✓ Integridade criptográfica confirmada: ${verification.verified_blocks} blocos encadeados válidos e ${verification.asset_proofs.length}/${verification.asset_proofs.length} provas Merkle verificadas!`
                    : '✕ Divergência detectada na cadeia criptográfica.'}
                </strong>
                <div className="tableScroll" style={{ marginTop: '0.75rem' }}>
                  <table className="comparison">
                    <thead>
                      <tr>
                        <th>Ativo</th>
                        <th>Leaf Hash</th>
                        <th>Passos Merkle</th>
                        <th>Prova</th>
                      </tr>
                    </thead>
                    <tbody>
                      {verification.asset_proofs.map(proof => (
                        <tr key={proof.asset_id}>
                          <th>{proof.title}</th>
                          <td><code>{shortHash(proof.leaf_hash, 10, 6)}</code></td>
                          <td><code>{proof.proof_steps.length} hashes</code></td>
                          <td>{proof.verified_against_root ? '✓ VÁLIDA' : '✕ INVÁLIDA'}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </section>

          <div className={styles.splitGrid}>
            {/* Interactive Testnet Contract Simulator */}
            <section className="panel" aria-labelledby="sim-heading">
              <p className="eyebrow">Validador interativo · Testnet Call</p>
              <h2 id="sim-heading">Simular executeSuccession() no contrato</h2>
              <p className="muted small">
                Configure as condições da rede abaixo e dispare uma chamada real à máquina de estados do contrato <code>ContinuumSuccessionVault</code> para testar quais travas passam ou revertem.
              </p>

              {vault.live_case && (
                <div className="notice info-notice" style={{ marginTop: '0.85rem' }}>
                  <strong>Caso real conectado ({vault.live_case.case_status} · {vault.live_case.policy_id})</strong>
                  <p className="small" style={{ marginTop: '0.2rem' }}>
                    Evidências aceitas: {vault.live_case.evidences_accepted}/{vault.live_case.evidences_required} · Guardiões confirmados: {vault.live_case.distinct_guardians_confirmed}/3 · Contestação/Revogação: {vault.live_case.disputed || vault.live_case.revoked ? 'SIM' : 'NÃO'}
                  </p>
                  <div className="actions" style={{ marginTop: '0.55rem' }}>
                    <button
                      type="button"
                      className="button secondary compact-btn"
                      onClick={() => syncSimulatorFromLiveCase(vault)}
                    >
                      Sincronizar com estado real do caso
                    </button>
                    <Link className="button secondary compact-btn" href={`/analista?case=${vault.live_case.case_id}`}>
                      Abrir caso no Analista ↗
                    </Link>
                  </div>
                </div>
              )}

              <div className={styles.toggleList}>
                <label className={styles.toggleRow}>
                  <span>Atestado institucional (documentos PT-BR/EN selados)</span>
                  <input
                    type="checkbox"
                    checked={simEvidence}
                    onChange={e => setSimEvidence(e.target.checked)}
                  />
                </label>

                <div className={styles.toggleRow}>
                  <label htmlFor="sim-guardians">Guardiões distintos confirmados (mínimo 2/3)</label>
                  <select
                    id="sim-guardians"
                    style={{ width: 'auto', minWidth: '7rem' }}
                    value={simGuardians}
                    onChange={e => setSimGuardians(Number(e.target.value))}
                  >
                    <option value={0}>0 / 3</option>
                    <option value={1}>1 / 3</option>
                    <option value={2}>2 / 3 (Quórum)</option>
                    <option value={3}>3 / 3</option>
                  </select>
                </div>

                <label className={styles.toggleRow}>
                  <span>Simular contestação / disputa aberta</span>
                  <input
                    type="checkbox"
                    checked={simDisputed}
                    onChange={e => setSimDisputed(e.target.checked)}
                  />
                </label>

                {vault.legitima.has_minor_heir && (
                  <label className={styles.toggleRow}>
                    <span>Representante legal do menor aprovado (CC art. 1.690)</span>
                    <input
                      type="checkbox"
                      checked={simMinorRepApproved}
                      onChange={e => setSimMinorRepApproved(e.target.checked)}
                    />
                  </label>
                )}
              </div>

              <div className="actions">
                <button
                  type="button"
                  className="button primary"
                  disabled={busy}
                  onClick={handleSimulateContract}
                >
                  {busy ? 'Executando na Testnet…' : 'Executar executeSuccession() na Testnet'} →
                </button>
              </div>

              {simulation && (
                <div style={{ marginTop: '1rem' }}>
                  <div className={`notice ${simulation.status === 'CONFIRMED' ? 'success' : 'error'}`} role="status">
                    <strong>
                      {simulation.status === 'CONFIRMED'
                        ? `✓ TRANSAÇÃO CONFIRMADA no bloco #${simulation.block_number}`
                        : `✕ TRANSAÇÃO REVERTIDA no bloco #${simulation.block_number} — revert("${simulation.revert_reason}")`}
                    </strong>
                    <small className="mono">
                      tx: {shortHash(simulation.tx_hash, 14, 8)} · gas: {simulation.gas_used.toLocaleString('pt-BR')}
                      {simulation.emitted_event ? ` · event: ${simulation.emitted_event}` : ''}
                    </small>
                  </div>

                  <ul className={styles.checkTrace}>
                    {simulation.checks.map(check => (
                      <li key={check.revert_code} className={check.passed ? styles.checkPass : styles.checkFail}>
                        <code>{check.passed ? '✓ PASS ' : '✕ REVERT '} {check.expression}</code>
                        <span className="small">{check.detail}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </section>

            {/* Live Block Explorer */}
            <section className="panel" aria-labelledby="explorer-heading">
              <div className="panel-top">
                <div>
                  <p className="eyebrow">Block Explorer · Hash-Chain Imutável</p>
                  <h2 id="explorer-heading">Últimos blocos ancorados</h2>
                </div>
                <span className="badge badge-demo">{vault.blocks.length} blocos</span>
              </div>

              <div className={styles.blockList}>
                {vault.blocks.map(block => (
                  <article key={block.id} className={styles.blockCard}>
                    <div className={styles.blockTop}>
                      <div className="analyst-session-bar">
                        <span className={styles.blockNum}>Bloco #{block.block_number}</span>
                        <code className="small">{block.contract_method}</code>
                      </div>
                      <span
                        className={`badge ${
                          block.status === 'CONFIRMED' ? styles.statusConfirmed : styles.statusReverted
                        }`}
                      >
                        {block.status}
                      </span>
                    </div>
                    <p className="small muted mono">
                      tx: {shortHash(block.tx_hash, 12, 8)} · prev: {shortHash(block.prev_hash, 10, 6)} · gas:{' '}
                      {block.gas_used.toLocaleString('pt-BR')}
                    </p>
                    <p className="small muted mono">
                      merkleRoot: {shortHash(block.merkle_root, 12, 8)} · evento: {block.event_type}
                    </p>
                  </article>
                ))}
              </div>
            </section>
          </div>
        </div>
      )}

      {/* TAB 4: SOLIDITY SMART CONTRACT SOURCE */}
      {tab === 'contract' && (
        <section className="panel" aria-labelledby="solidity-heading">
          <div className="panel-top">
            <div>
              <p className="eyebrow">Referência Auditável · SPDX-License-Identifier: MIT</p>
              <h2 id="solidity-heading">{vault.contract.contract_name}.sol (Solidity {vault.contract.solidity_version})</h2>
            </div>
            <span className={styles.hashCode} title={vault.contract.source_sha256}>
              Source SHA-256: {shortHash(vault.contract.source_sha256, 12, 8)}
            </span>
          </div>
          <p className="muted small" style={{ marginTop: '0.5rem' }}>
            Contrato de ancoragem sucessória multi-ativo com privacidade LGPD (apenas Merkle Root e hashes), verificação on-chain de folha Merkle (<code>verifyAssetLeaf</code>), quórum 2/3 de guardiões e trava de legítima. Executado nesta demo na Continuum Testnet (sem custódia real).
          </p>
          <pre className={styles.codeBox}>
            <code>{vault.contract.source_code}</code>
          </pre>
        </section>
      )}
    </main>
  );
}
