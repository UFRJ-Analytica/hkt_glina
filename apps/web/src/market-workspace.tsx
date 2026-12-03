'use client';

import Link from 'next/link';
import { useEffect, useState } from 'react';
import type { FormEvent } from 'react';
import { ErrorNotice } from './notice';
import {
  createCustomPolicy,
  createMarket09Offer,
  formatTokenAmount,
  getCustomPolicies,
  getMarket09Overview,
  openCustomPolicyCase,
  proposeMarket09Match,
  settleMarket09Order,
  simulateCustomPolicy,
} from './hard-level-api';
import type {
  CreateCustomPolicyInput,
  CustomPolicyCatalog,
  FxMarketOverview,
  OpenedCustomCase,
  PolicySimulationComparison,
} from './hard-level-api';
import { shortHash } from './vault-api';
import styles from './vault-workspace.module.css';

type Tab = 'policy-c' | 'market09';

const PEDRO_WALLET = '0xBEN000000000000000000000000000000000PEDR';
const GLINA_MAKER = '0xMKR000000000000000000000000000000000GLIN';
const ATLANTICO_MAKER = '0xMKR000000000000000000000000000000000ATLA';
const BLOCKED_WALLET = '0xBAD0000000000000000000000000000000000BLK';

export default function MarketWorkspace() {
  const [tab, setTab] = useState<Tab>('policy-c');
  const [catalog, setCatalog] = useState<CustomPolicyCatalog | null>(null);
  const [market, setMarket] = useState<FxMarketOverview | null>(null);
  const [comparison, setComparison] = useState<PolicySimulationComparison | null>(null);
  const [openedCase, setOpenedCase] = useState<OpenedCustomCase | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  // Country C Declarative Policy Form
  const [form, setForm] = useState<CreateCustomPolicyInput>({
    jurisdiction_code: 'C',
    policy_id: 'C-SUCCESSION',
    version: '1.0.0',
    display_name: 'Jurisdição fictícia C (Unanimidade 3/3) — v1.0.0',
    summary:
      'Nova jurisdição C carregada declarativamente sem reprogramar: exige 3/3 guardiões distintos, revisão de analista, janela de 90 s e penalidade de 3% (300 bps).',
    guardian_eligible_count: 3,
    guardian_threshold: 3,
    analyst_review_required: true,
    challenge_period_seconds: 90,
    minor_representative_required: true,
    minor_additional_review_required: true,
    portability_allowed: true,
    redemption_allowed: true,
    lockup_days: 120,
    early_redemption_penalty_bps: 300,
  });

  // Policy Comparison Simulator Controls
  const [simPolicyId, setSimPolicyId] = useState('C-SUCCESSION');
  const [simPolicyVer, setSimPolicyVer] = useState('1.0.0');
  const [simGuardians, setSimGuardians] = useState(2);
  const [simAnalyst, setSimAnalyst] = useState(false);
  const [simMinor, setSimMinor] = useState(false);
  const [simContest, setSimContest] = useState(false);

  // Challenge 09 FX Offer Controls
  const [sellUsd, setSellUsd] = useState('500');
  const [rateBrl, setRateBrl] = useState('5.48');
  const [selectedMaker, setSelectedMaker] = useState(GLINA_MAKER);

  async function reloadAll(signal?: AbortSignal) {
    const [pol, mkt] = await Promise.all([getCustomPolicies(signal), getMarket09Overview(signal)]);
    if (signal?.aborted) return;
    setCatalog(pol);
    setMarket(mkt);
    if (pol.custom_policies.length > 0) {
      setSimPolicyId(pol.custom_policies[0].policy.policy_id);
      setSimPolicyVer(pol.custom_policies[0].policy.version);
    }
  }

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    if (params.get('tab') === 'market09') {
      setTab('market09');
    }
    const controller = new AbortController();
    void reloadAll(controller.signal).catch(err => {
      if (!controller.signal.aborted) setError(err);
    });
    return () => controller.abort();
  }, []);

  async function handleOpenCustomCase(policyId: string, version: string) {
    setBusy(true);
    setError(null);
    setFeedback(null);
    try {
      const created = await openCustomPolicyCase(policyId, version);
      setOpenedCase(created);
      setFeedback(
        `Caso real aberto na fila do Analista sob ${created.policy_id}@${created.policy_version} (${created.outcome}). Clique no botão abaixo para inspecionar no Console Institucional.`,
      );
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  }

  async function handlePublishPolicy(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    setFeedback(null);
    try {
      const created = await createCustomPolicy(form);
      await reloadAll();
      setSimPolicyId(created.policy.policy_id);
      setSimPolicyVer(created.policy.version);
      setFeedback(
        `Jurisdição ${created.jurisdiction_code} (${created.policy.policy_id}@${created.policy.version}) publicada em runtime sem reprogramar! Digest SHA-256: ${shortHash(created.policy.digest, 12, 6)}.`,
      );
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  }

  async function handleSimulateComparison() {
    setBusy(true);
    setError(null);
    try {
      const res = await simulateCustomPolicy({
        policy_id: simPolicyId,
        version: simPolicyVer,
        evidences_accepted: 3,
        distinct_guardians_confirmed: simGuardians,
        analyst_review_approved: simAnalyst,
        has_minor: simMinor,
        minor_representative_approved: false,
        open_contestations: simContest ? 1 : 0,
        plan_revoked: false,
        challenge_window_elapsed: true,
      });
      setComparison(res);
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  }

  async function handleCreateOffer(makerWallet: string) {
    setBusy(true);
    setError(null);
    setFeedback(null);
    try {
      const order = await createMarket09Offer({
        maker_wallet: makerWallet,
        sell_amount_usd_t: Number(sellUsd),
        rate_brl_per_usd: Number(rateBrl),
      });
      await reloadAll();
      setFeedback(
        `Oferta criada no Mercado 09 (${formatTokenAmount(order.sell_amount_cents, 'USD-T')} → ${formatTokenAmount(order.buy_amount_cents, 'BRL-T')}). Envie a proposta da contraparte abaixo.`,
      );
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  }

  async function handlePropose(orderId: string, takerWallet: string) {
    setBusy(true);
    setError(null);
    setFeedback(null);
    try {
      await proposeMarket09Match(orderId, {
        taker_wallet: takerWallet,
        proposed_rate_brl_per_usd: Number(rateBrl),
      });
      await reloadAll();
      setFeedback('Proposta de contraparte aprovada registrada! Clique em "Aceitar e liquidar (DvP)" para concluir.');
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  }

  async function handleSettle(orderId: string) {
    setBusy(true);
    setError(null);
    setFeedback(null);
    try {
      const settled = await settleMarket09Order(orderId, crypto.randomUUID());
      await reloadAll();
      setFeedback(
        `Liquidação atômica DvP concluída! Tx ${shortHash(settled.atomic_tx_hash ?? '', 12, 8)} · 4 lançamentos contábeis gravados.`,
      );
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  }

  if (!catalog || !market) {
    return (
      <main className="site-width workspace" id="conteudo" tabIndex={-1}>
        <Link className="back" href="/">← Voltar à entrada</Link>
        <h1>Nível Difícil · Jurisdição C &amp; Mercado 09</h1>
        {error ? <ErrorNotice error={error} /> : <p role="status" className="muted">Carregando políticas declarativas e mercado de câmbio tokenizado…</p>}
      </main>
    );
  }

  const pedroWallet = market.wallets.find(w => w.wallet_address === PEDRO_WALLET);

  return (
    <main className="site-width workspace" id="conteudo" tabIndex={-1}>
      <div className="context-strip">
        <span>
          <strong>Visão Empresa &amp; Tecnologia · Regras &amp; Mercado 09:</strong> publique novas jurisdições (País C) sem deploy e opere o mercado de câmbio tokenizado (DvP + allowlist KYC + conta aberta).
        </span>
        <div className="analyst-session-bar">
          <Link className="button secondary compact-btn" href="/blockchain">Blockchain &amp; .sol</Link>
          <Link className="button secondary compact-btn" href="/analista">Fila de Casos</Link>
        </div>
      </div>

      <p className="eyebrow">Entrega Nível Difícil · Política Declarativa + Integração Desafio 09</p>
      <h1>Jurisdição C sem código &amp; Mercado FX 09</h1>
      <p className="lead">
        Publique novas jurisdições fictícias (como o <strong>País C</strong>) via regra declarativa imutável sem reprogramar o sistema e converta a saída do resgate sucessório (<code>USD-T</code>) em <code>BRL-T</code> no mercado de câmbio tokenizado entre carteiras aprovadas.
      </p>

      {/* Hero Summary */}
      <section className={styles.vaultHero} aria-label="Resumo do nível difícil">
        <div className={styles.heroMetrics}>
          <div className={styles.metricTile}>
            <span>Políticas publicadas no motor</span>
            <strong>{catalog.builtin_policies.length + catalog.custom_policies.length} regras ativas</strong>
            <small>A &amp; B nativas + {catalog.custom_policies.length} declarativa(s) em DB</small>
          </div>
          <div className={styles.metricTile}>
            <span>Posição Pedro (USD-T · DEMO-CC)</span>
            <strong>
              {pedroWallet ? formatTokenAmount(pedroWallet.usd_t_balance_cents, 'USD-T') : '—'}
            </strong>
            <small>
              Cotas portadas: {(pedroWallet?.demo_cc_units_balance ?? 0).toLocaleString('pt-BR')} DEMO-CC
            </small>
          </div>
          <div className={styles.metricTile}>
            <span>Saldo convertido Pedro (BRL-T)</span>
            <strong>{pedroWallet ? formatTokenAmount(pedroWallet.brl_t_balance_cents, 'BRL-T') : '—'}</strong>
            <small>Liquidação atômica DvP (Desafio 09)</small>
          </div>
          <div className={styles.metricTile}>
            <span>Proteção allowlist (KYC)</span>
            <strong>{market.wallets.filter(w => w.kyc_status === 'APPROVED').length} aprovadas · 1 bloqueada</strong>
            <small>Transferência indevida retorna 403</small>
          </div>
        </div>
      </section>

      {feedback && (
        <div className="notice success" role="status">
          <p>{feedback}</p>
          {openedCase && (
            <div className="actions" style={{ marginTop: '0.6rem' }}>
              <Link className="button primary compact-btn" href={`/analista?case=${openedCase.case_id}`}>
                Abrir Caso {openedCase.jurisdiction_code} real no Console Institucional →
              </Link>
              <Link className="button secondary compact-btn" href={`/guardiao?case=${openedCase.case_id}`}>
                Confirmar 3º guardião no Portal ↗
              </Link>
            </div>
          )}
        </div>
      )}
      <ErrorNotice error={error} />

      <div className={styles.tabBar} role="tablist" aria-label="Recursos do Nível Difícil">
        <button
          type="button"
          role="tab"
          aria-selected={tab === 'policy-c'}
          className={tab === 'policy-c' ? `${styles.tabBtn} ${styles.tabBtnActive}` : styles.tabBtn}
          onClick={() => setTab('policy-c')}
        >
          1. Nova Jurisdição C (Sem Reprogramar)
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={tab === 'market09'}
          className={tab === 'market09' ? `${styles.tabBtn} ${styles.tabBtnActive}` : styles.tabBtn}
          onClick={() => setTab('market09')}
        >
          2. Mercado Câmbio Tokenizado (Desafio 09)
        </button>
      </div>

      {/* TAB 1: DECLARATIVE JURISDICTION C */}
      {tab === 'policy-c' && (
        <div className={styles.splitGrid}>
          <section className="panel" aria-labelledby="policy-form-title">
            <p className="eyebrow">Motor Declarativo Versionado · Zero Deploy</p>
            <h2 id="policy-form-title">Cadastrar nova jurisdição (ex.: País C)</h2>
            <p className="muted small">
              Defina os parâmetros da nova regra fictícia. O backend valida o schema, calcula o digest SHA-256 imutável e persiste em PostgreSQL para uso imediato.
            </p>

            <div className={styles.presetRow}>
              <button
                type="button"
                className={styles.presetBtn}
                onClick={() => setForm(catalog.suggested_country_c_template)}
              >
                Carregar template Jurisdição C (3/3)
              </button>
              <button
                type="button"
                className={styles.presetBtn}
                onClick={() =>
                  setForm({
                    ...catalog.suggested_country_c_template,
                    jurisdiction_code: 'D',
                    policy_id: 'D-SUCCESSION',
                    version: '1.0.0',
                    display_name: 'Jurisdição fictícia D (Expressa 2/3 · 30s) — v1.0.0',
                    guardian_threshold: 2,
                    analyst_review_required: false,
                    challenge_period_seconds: 30,
                    early_redemption_penalty_bps: 100,
                  })
                }
              >
                Carregar template Jurisdição D (Expressa)
              </button>
            </div>

            <form className={styles.formGrid} onSubmit={handlePublishPolicy}>
              <div className={styles.twoCol}>
                <div className={styles.field}>
                  <label htmlFor="jur-code">Código da jurisdição</label>
                  <input
                    id="jur-code"
                    className="text-input"
                    required
                    value={form.jurisdiction_code}
                    onChange={e => setForm({ ...form, jurisdiction_code: e.target.value.toUpperCase() })}
                  />
                </div>
                <div className={styles.field}>
                  <label htmlFor="pol-id">Policy ID</label>
                  <input
                    id="pol-id"
                    className="text-input"
                    required
                    value={form.policy_id}
                    onChange={e => setForm({ ...form, policy_id: e.target.value.toUpperCase() })}
                  />
                </div>
                <div className={styles.field}>
                  <label htmlFor="pol-ver">Versão (SemVer)</label>
                  <input
                    id="pol-ver"
                    className="text-input"
                    required
                    value={form.version}
                    onChange={e => setForm({ ...form, version: e.target.value })}
                  />
                </div>
              </div>

              <div className={styles.field}>
                <label htmlFor="pol-name">Nome de exibição</label>
                <input
                  id="pol-name"
                  className="text-input"
                  required
                  value={form.display_name}
                  onChange={e => setForm({ ...form, display_name: e.target.value })}
                />
              </div>

              <div className={styles.twoCol}>
                <div className={styles.field}>
                  <label htmlFor="pol-threshold">Quórum exigido (guardiões)</label>
                  <select
                    id="pol-threshold"
                    value={form.guardian_threshold}
                    onChange={e => setForm({ ...form, guardian_threshold: Number(e.target.value) })}
                  >
                    <option value={2}>2 de 3</option>
                    <option value={3}>3 de 3 (Unanimidade)</option>
                  </select>
                </div>
                <div className={styles.field}>
                  <label htmlFor="pol-penalty">Penalidade resgate (bps)</label>
                  <input
                    id="pol-penalty"
                    className="text-input"
                    type="number"
                    min={0}
                    max={2500}
                    value={form.early_redemption_penalty_bps}
                    onChange={e => setForm({ ...form, early_redemption_penalty_bps: Number(e.target.value) })}
                  />
                </div>
                <div className={styles.field}>
                  <label htmlFor="pol-window">Janela contestação (s)</label>
                  <input
                    id="pol-window"
                    className="text-input"
                    type="number"
                    min={0}
                    max={86400}
                    value={form.challenge_period_seconds}
                    onChange={e => setForm({ ...form, challenge_period_seconds: Number(e.target.value) })}
                  />
                </div>
              </div>

              <label className={styles.toggleRow}>
                <span>Exigir revisão final obrigatória de analista</span>
                <input
                  type="checkbox"
                  checked={form.analyst_review_required}
                  onChange={e => setForm({ ...form, analyst_review_required: e.target.checked })}
                />
              </label>

              <div className="actions">
                <button type="submit" className="button primary" disabled={busy}>
                  {busy ? 'Publicando regra…' : 'Publicar jurisdição sem reprogramar'} →
                </button>
              </div>
            </form>
          </section>

          <div className="governance-stack">
            <section className="panel" aria-labelledby="sim-pol-title">
              <p className="eyebrow">Comparador ao vivo · Mesmos fatos, regras diferentes</p>
              <h2 id="sim-pol-title">Comparar A vs. B vs. Nova Jurisdição</h2>

              <div className={styles.twoCol} style={{ marginTop: '0.85rem' }}>
                <div className={styles.field}>
                  <label htmlFor="sim-target">Política alvo</label>
                  <select
                    id="sim-target"
                    value={`${simPolicyId}@${simPolicyVer}`}
                    onChange={e => {
                      const [pid, ver] = e.target.value.split('@');
                      setSimPolicyId(pid);
                      setSimPolicyVer(ver);
                    }}
                  >
                    {catalog.custom_policies.map(item => (
                      <option key={`${item.policy.policy_id}@${item.policy.version}`} value={`${item.policy.policy_id}@${item.policy.version}`}>
                        {item.jurisdiction_code}: {item.policy.policy_id}@{item.policy.version} (Declarativa)
                      </option>
                    ))}
                    <option value="A-SUCCESSION@1.0.0">A: A-SUCCESSION@1.0.0 (Nativa)</option>
                    <option value="B-SUCCESSION@1.0.0">B: B-SUCCESSION@1.0.0 (Nativa)</option>
                  </select>
                </div>
                <div className={styles.field}>
                  <label htmlFor="sim-g">Guardiões confirmados</label>
                  <select id="sim-g" value={simGuardians} onChange={e => setSimGuardians(Number(e.target.value))}>
                    <option value={1}>1 / 3</option>
                    <option value={2}>2 / 3</option>
                    <option value={3}>3 / 3</option>
                  </select>
                </div>
              </div>

              <div className={styles.toggleList}>
                <label className={styles.toggleRow}>
                  <span>Revisão final do analista aprovada</span>
                  <input type="checkbox" checked={simAnalyst} onChange={e => setSimAnalyst(e.target.checked)} />
                </label>
                <label className={styles.toggleRow}>
                  <span>Beneficiário menor (sem representante)</span>
                  <input type="checkbox" checked={simMinor} onChange={e => setSimMinor(e.target.checked)} />
                </label>
                <label className={styles.toggleRow}>
                  <span>Contestação aberta</span>
                  <input type="checkbox" checked={simContest} onChange={e => setSimContest(e.target.checked)} />
                </label>
              </div>

              <div className="actions">
                <button type="button" className="button primary" disabled={busy} onClick={handleSimulateComparison}>
                  {busy ? 'Avaliando…' : 'Executar comparativo determinístico'} →
                </button>
              </div>

              {comparison && (
                <div className={styles.assetList} style={{ marginTop: '1rem' }}>
                  {comparison.comparisons.map(row => (
                    <article key={`${row.policy_id}@${row.version}`} className={styles.assetCard}>
                      <div className="panel-top">
                        <div>
                          <span className={styles.classTag}>{row.policy_id}@{row.version}</span>{' '}
                          <span className={styles.regimeTagInventory}>{row.source}</span>
                        </div>
                        <span className={`badge ${row.execution_allowed ? styles.statusConfirmed : styles.statusReverted}`}>
                          {row.outcome}
                        </span>
                      </div>
                      <p className="small muted">
                        Penalidade: {row.penalty_bps / 100}% · Carência: {row.lockup_days}d · Janela: {row.challenge_period_seconds}s
                      </p>
                      {row.reasons.length > 0 ? (
                        <ul className="alert-list">
                          {row.reasons.map(r => (
                            <li key={r.code}>
                              <code>{r.code}</code> — {r.message}
                            </li>
                          ))}
                        </ul>
                      ) : (
                        <p className="small">✓ Todos os gates da política atendidos — execução autorizada.</p>
                      )}
                    </article>
                  ))}
                </div>
              )}
            </section>

            <section className="panel" aria-labelledby="published-pol-title">
              <p className="eyebrow">Registro imutável</p>
              <h2 id="published-pol-title">Políticas cadastradas ({catalog.custom_policies.length})</h2>
              {catalog.custom_policies.length === 0 ? (
                <p className="muted small" style={{ marginTop: '0.5rem' }}>
                  Nenhuma jurisdição customizada cadastrada ainda. Use o formulário ao lado para publicar a <strong>Jurisdição C</strong> em 1 clique!
                </p>
              ) : (
                <div className={styles.assetList} style={{ marginTop: '0.85rem' }}>
                  {catalog.custom_policies.map(item => (
                    <article key={item.id ?? item.policy.policy_id} className={styles.assetCard}>
                      <div className="panel-top">
                        <strong>{item.policy.display_name}</strong>
                        <span className={styles.classTag}>País {item.jurisdiction_code}</span>
                      </div>
                      <p className="small muted">{item.policy.summary}</p>
                      <div className={styles.assetFoot}>
                        <span className={styles.hashCode}>SHA-256: {shortHash(item.policy.digest, 12, 8)}</span>
                        <button
                          type="button"
                          className="button primary compact-btn"
                          disabled={busy}
                          onClick={() => handleOpenCustomCase(item.policy.policy_id, item.policy.version)}
                        >
                          Abrir caso real no Analista →
                        </button>
                      </div>
                    </article>
                  ))}
                </div>
              )}
            </section>
          </div>
        </div>
      )}

      {/* TAB 2: CHALLENGE 09 TOKENIZED FX MARKET INTEGRATION */}
      {tab === 'market09' && (
        <div className="governance-stack">
          <section className="panel" aria-labelledby="wallets-title">
            <div className="panel-top">
              <div>
                <p className="eyebrow">{market.integration_name}</p>
                <h2 id="wallets-title">Carteiras do mercado (Allowlist KYC)</h2>
              </div>
              <span className="badge badge-demo">{market.settlement_mode}</span>
            </div>
            <p className="muted small" style={{ marginTop: '0.4rem' }}>{market.disclaimer}</p>

            <div className="tableScroll" style={{ marginTop: '0.85rem' }}>
              <table className="comparison">
                <thead>
                  <tr>
                    <th>Carteira</th>
                    <th>Titular / Papel</th>
                    <th>KYC</th>
                    <th>Saldo USD-T</th>
                    <th>Saldo BRL-T</th>
                    <th>Cotas DEMO-CC</th>
                  </tr>
                </thead>
                <tbody>
                  {market.wallets.map(wallet => (
                    <tr key={wallet.wallet_address}>
                      <td><code>{shortHash(wallet.wallet_address, 8, 6)}</code></td>
                      <th>{wallet.owner_label}</th>
                      <td>
                        <span className={`badge ${wallet.kyc_status === 'APPROVED' ? styles.statusConfirmed : styles.statusReverted}`}>
                          {wallet.kyc_status}
                        </span>
                      </td>
                      <td>{formatTokenAmount(wallet.usd_t_balance_cents, 'USD-T')}</td>
                      <td>{formatTokenAmount(wallet.brl_t_balance_cents, 'BRL-T')}</td>
                      <td>{(wallet.demo_cc_units_balance ?? 0).toLocaleString('pt-BR')} cotas</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          {market.economic_comparison && (
            <section className="panel" aria-labelledby="econ-pricing-title">
              <div className="panel-top">
                <div>
                  <p className="eyebrow">Regra Econômica Aberta · Desafio 06 × Desafio 09</p>
                  <h2 id="econ-pricing-title">Portabilidade vs. Resgate + Mercado 09 (Conta Aberta)</h2>
                </div>
                <span className="badge active">
                  Economia Mercado 09 vs. varejo:{' '}
                  {formatTokenAmount(market.economic_comparison.savings_market09_vs_retail_brl_cents, 'BRL-T')}
                </span>
              </div>
              <p className="muted small" style={{ marginTop: '0.4rem' }}>
                {market.economic_comparison.methodology_note}
              </p>

              <div className="tableScroll" style={{ marginTop: '0.85rem' }}>
                <table className="comparison">
                  <thead>
                    <tr>
                      <th>Alternativa ({market.economic_comparison.reference_units} cotas · NAV {market.economic_comparison.nav_usd_t_per_unit} USD-T)</th>
                      <th>Penalidade carência</th>
                      <th>Spread vs. tela ({market.economic_comparison.screen_rate_brl_per_usd.toFixed(2)})</th>
                      <th>Taxa efetiva</th>
                      <th>Saída líquida</th>
                      <th>Equiv. BRL-T</th>
                    </tr>
                  </thead>
                  <tbody>
                    {market.economic_comparison.scenarios.map(scenario => (
                      <tr key={scenario.code}>
                        <th>
                          {scenario.label}
                          <div className="small muted" style={{ fontWeight: 400 }}>{scenario.rationale}</div>
                        </th>
                        <td>
                          {(scenario.early_redemption_penalty_bps / 100).toFixed(2)}%
                          {scenario.penalty_usd_t_cents > 0 ? ` (${formatTokenAmount(scenario.penalty_usd_t_cents, 'USD-T')})` : ''}
                        </td>
                        <td>{(scenario.fx_spread_bps / 100).toFixed(2)}%</td>
                        <td><code>{scenario.effective_rate_brl_per_usd.toFixed(2)}</code></td>
                        <td>{scenario.net_output_label}</td>
                        <td><strong>{formatTokenAmount(scenario.net_brl_t_equivalent_cents, 'BRL-T')}</strong></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          )}

          <div className={styles.splitGrid}>
            <section className="panel" aria-labelledby="fx-offer-title">
              <p className="eyebrow">Etapa 1 · Saída do Resgate → Oferta FX</p>
              <h2 id="fx-offer-title">Criar oferta USD-T → BRL-T</h2>
              <p className="muted small">
                Pedro converte o saldo em <code>USD-T</code> recebido do resgate Continuum para <code>BRL-T</code> em uma liquidação atômica DvP entre carteiras aprovadas.
              </p>

              <div className={styles.formGrid}>
                <div className={styles.twoCol}>
                  <div className={styles.field}>
                    <label htmlFor="fx-usd">Vender (USD-T fictício)</label>
                    <input
                      id="fx-usd"
                      className="text-input"
                      type="number"
                      min={1}
                      step="any"
                      value={sellUsd}
                      onChange={e => setSellUsd(e.target.value)}
                    />
                  </div>
                  <div className={styles.field}>
                    <label htmlFor="fx-rate">Taxa alvo (BRL-T / USD-T)</label>
                    <input
                      id="fx-rate"
                      className="text-input"
                      type="number"
                      min={0.5}
                      step="0.01"
                      value={rateBrl}
                      onChange={e => setRateBrl(e.target.value)}
                    />
                  </div>
                </div>

                <div className={styles.field}>
                  <label htmlFor="fx-maker">Contraparte para proposta (Etapa 2)</label>
                  <select id="fx-maker" value={selectedMaker} onChange={e => setSelectedMaker(e.target.value)}>
                    <option value={GLINA_MAKER}>Mesa Glina FX Liquidity (Aprovada)</option>
                    <option value={ATLANTICO_MAKER}>Mesa Atlântico Cambial (Aprovada)</option>
                    <option value={BLOCKED_WALLET}>Carteira Externa Sem KYC (Testar bloqueio 403)</option>
                  </select>
                </div>

                <div className="actions">
                  <button
                    type="button"
                    className="button primary"
                    disabled={busy}
                    onClick={() => handleCreateOffer(PEDRO_WALLET)}
                  >
                    1. Publicar oferta como Pedro (Aprovado) →
                  </button>
                  <button
                    type="button"
                    className="button secondary"
                    disabled={busy}
                    onClick={() => handleCreateOffer(BLOCKED_WALLET)}
                  >
                    ! Testar bloqueio: carteira não aprovada
                  </button>
                </div>
              </div>
            </section>

            <section className="panel" aria-labelledby="fx-book-title">
              <div className="panel-top">
                <div>
                  <p className="eyebrow">Etapas 2 e 3 · Proposta → Aceite &amp; Liquidação DvP</p>
                  <h2 id="fx-book-title">Livro de ordens ({market.orders.length})</h2>
                </div>
              </div>

              {market.orders.length === 0 ? (
                <p className="muted small" style={{ marginTop: '0.75rem' }}>
                  Nenhuma oferta criada ainda. Publique a primeira oferta de Pedro ao lado para testar o fluxo Oferta → Proposta → Liquidação Atômica!
                </p>
              ) : (
                <div className={styles.blockList}>
                  {market.orders.map(order => (
                    <article key={order.id} className={styles.blockCard}>
                      <div className={styles.blockTop}>
                        <strong>
                          {formatTokenAmount(order.sell_amount_cents, 'USD-T')} →{' '}
                          {formatTokenAmount(order.buy_amount_cents, 'BRL-T')}
                        </strong>
                        <span
                          className={`badge ${
                            order.status === 'SETTLED' ? styles.statusConfirmed : 'badge-demo'
                          }`}
                        >
                          {order.status}
                        </span>
                      </div>
                      <p className="small muted mono">
                        Taxa: {(order.rate_bps / 10000).toFixed(4)} · Maker: {shortHash(order.maker_wallet, 8, 5)}
                        {order.taker_wallet ? ` · Taker: ${shortHash(order.taker_wallet, 8, 5)}` : ''}
                      </p>
                      {order.atomic_tx_hash && (
                        <p className="small muted mono">
                          DvP Tx: {shortHash(order.atomic_tx_hash, 12, 8)} · {order.transfers.length} lançamentos atômicos
                        </p>
                      )}
                      {order.status === 'OPEN_OFFER' && (
                        <div className="actions">
                          <button
                            type="button"
                            className="button secondary compact-btn"
                            disabled={busy}
                            onClick={() => handlePropose(order.id, selectedMaker)}
                          >
                            2. Enviar proposta ({selectedMaker === BLOCKED_WALLET ? 'Carteira Bloqueada' : 'Mesa Aprovada'})
                          </button>
                        </div>
                      )}
                      {order.status === 'PROPOSED' && (
                        <div className="actions">
                          <button
                            type="button"
                            className="button primary compact-btn"
                            disabled={busy}
                            onClick={() => handleSettle(order.id)}
                          >
                            3. Aceitar e liquidar atomicamente (DvP) ✓
                          </button>
                        </div>
                      )}
                    </article>
                  ))}
                </div>
              )}
            </section>
          </div>
        </div>
      )}
    </main>
  );
}
