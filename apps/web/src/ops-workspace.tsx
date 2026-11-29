'use client';

import Link from 'next/link';
import { useEffect, useRef, useState } from 'react';
import { CASE_STATUS_LABELS, caseStatusEnum } from './decision-api';
import { ErrorNotice } from './notice';
import styles from './console-workspace.module.css';
import {
  getOpsCorrelatedEvent,
  getOpsMe,
  getOpsOverview,
  logoutOps,
  startOpsSession,
} from './ops-api';
import type { OpsCorrelatedEvent, OpsOverview, OpsProfile } from './ops-api';

const dependencyStatusLabel: Record<'ACTIVE' | 'FIXTURE_MODE' | 'NOT_CONFIGURED', string> = {
  ACTIVE: 'Configurada',
  FIXTURE_MODE: 'Dados sintéticos e revisão manual',
  NOT_CONFIGURED: 'Não configurada',
};

const dateTime = new Intl.DateTimeFormat('pt-BR', { dateStyle: 'short', timeStyle: 'short' });

function formatDate(value: string) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : dateTime.format(date);
}

function caseState(value: string) {
  const parsed = caseStatusEnum.safeParse(value);
  return parsed.success ? CASE_STATUS_LABELS[parsed.data] : value;
}

type ExceptionItem = OpsOverview['exceptions'][number];
type ExceptionFilter = 'all' | ExceptionItem['category'];

function isSimulatedFallback(item: ExceptionItem) {
  // The queue exposes the provider only in its formatted summary; the event exposes it as a field.
  return item.category === 'TECHNICAL_FALLBACK' && item.summary.endsWith('provedor: SIMULATED_FAILURE).');
}

export default function OpsWorkspace() {
  const [profile, setProfile] = useState<OpsProfile | null | undefined>(undefined);
  const [selectedOrg, setSelectedOrg] = useState('');
  const [overview, setOverview] = useState<OpsOverview | null>(null);
  const [correlated, setCorrelated] = useState<OpsCorrelatedEvent | null>(null);
  const [eventLoading, setEventLoading] = useState(false);
  const [eventError, setEventError] = useState<unknown>(null);
  const eventRequest = useRef<AbortController | null>(null);
  const eventHeading = useRef<HTMLHeadingElement>(null);
  const eventTrigger = useRef<HTMLButtonElement | null>(null);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState<ExceptionFilter>('all');
  const [refreshTick, setRefreshTick] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);

  useEffect(() => {
    const controller = new AbortController();
    void getOpsMe(controller.signal)
      .then(current => {
        if (!controller.signal.aborted) setProfile(current);
      })
      .catch(problem => {
        if (!controller.signal.aborted) {
          setError(problem);
          setProfile(null);
        }
      });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    if (!profile) return;
    const controller = new AbortController();
    setError(null);
    setLoading(true);
    void getOpsOverview(selectedOrg || undefined, controller.signal)
      .then(data => {
        if (!controller.signal.aborted) setOverview(data);
      })
      .catch(problem => {
        if (!controller.signal.aborted) setError(problem);
      })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [profile, selectedOrg, refreshTick]);

  useEffect(() => () => eventRequest.current?.abort(), []);

  useEffect(() => {
    if (correlated || eventError) eventHeading.current?.focus();
  }, [correlated, eventError]);

  async function enterOps() {
    setBusy(true);
    setError(null);
    try {
      const started = await startOpsSession();
      setProfile(started);
      setRefreshTick(v => v + 1);
    } catch (problem) {
      setError(problem);
    } finally {
      setBusy(false);
    }
  }

  async function exitOps() {
    setBusy(true);
    setError(null);
    try {
      await logoutOps();
      setProfile(null);
      setOverview(null);
      setLoading(true);
      closeEvent(false);
    } catch (problem) {
      setError(problem);
    } finally {
      setBusy(false);
    }
  }

  function closeEvent(restoreFocus: boolean) {
    eventRequest.current?.abort();
    eventRequest.current = null;
    setCorrelated(null);
    setEventLoading(false);
    setEventError(null);
    if (restoreFocus) eventTrigger.current?.focus();
    eventTrigger.current = null;
  }

  async function inspectEvent(correlationId: string, trigger: HTMLButtonElement) {
    closeEvent(false);
    eventTrigger.current = trigger;
    const controller = new AbortController();
    eventRequest.current = controller;
    setEventLoading(true);
    try {
      const event = await getOpsCorrelatedEvent(correlationId, controller.signal);
      if (!controller.signal.aborted) setCorrelated(event);
    } catch (problem) {
      if (!controller.signal.aborted) setEventError(problem);
    } finally {
      if (!controller.signal.aborted) setEventLoading(false);
    }
  }

  if (profile === undefined) {
    return (
      <main className="site-width workspace" id="conteudo" tabIndex={-1}>
        <Link className="back" href="/">← Entrada da demonstração</Link>
        <h1>Operação Continuum</h1>
        <p className="muted" role="status">Verificando sessão operacional…</p>
      </main>
    );
  }

  if (!profile) {
    return (
      <main className="site-width workspace" id="conteudo" tabIndex={-1}>
        <Link className="back" href="/">← Entrada da demonstração</Link>
        <p className="eyebrow">Equipe Continuum · Operação interna</p>
        <h1>Monitoramento de exceções e telemetria</h1>
        <p className="lead">
          Entre no console interno sanitizado (sem cadastro) para filtrar por organização, distinguir pendências de negócio de fallbacks técnicos e inspecionar eventos correlacionados sem abrir documentos da família.
        </p>
        <ErrorNotice error={error} />
        <section className="panel analyst-entry">
          <h2>Acesso operacional sintético</h2>
          <p className="muted">
            Sessão isolada por cookie próprio: não concede acesso a documentos, dados pessoais, prompts ou aprovação de casos.
          </p>
          <div className="actions">
            <button type="button" className="button primary" disabled={busy} onClick={enterOps}>
              Entrar como Renata Lima · Operação Continuum →
            </button>
          </div>
        </section>
      </main>
    );
  }

  const current = overview?.selected_organization_id === (selectedOrg || null) ? overview : null;
  const technical = current?.exceptions.filter(item => item.category === 'TECHNICAL_FALLBACK') ?? [];
  const business = current?.exceptions.filter(item => item.category === 'BUSINESS_PENDING') ?? [];
  // Preserve the server's recency order within each group; exercises follow operational signals.
  const prioritized = [...technical.filter(item => !isSimulatedFallback(item)), ...business, ...technical.filter(isSimulatedFallback)];
  const filtered = filter === 'all' ? prioritized : prioritized.filter(item => item.category === filter);
  const categories: { id: ExceptionFilter; label: string; count: number }[] = [
    { id: 'all', label: 'Todos', count: prioritized.length },
    { id: 'TECHNICAL_FALLBACK', label: 'Fallbacks técnicos', count: technical.length },
    { id: 'BUSINESS_PENDING', label: 'Pendências institucionais', count: business.length },
  ];

  return (
    <main className={`site-width workspace ${styles.console}`} id="conteudo" tabIndex={-1}>
      <div className="workspace-top">
        <Link className="back" href="/">← Entrada da demonstração</Link>
        <div className="analyst-session-bar">
          <span className="profile"><span aria-hidden="true">RL</span>{profile.actor_name}</span>
          <button type="button" className="button secondary compact-btn" disabled={busy} onClick={exitOps}>Encerrar sessão</button>
        </div>
      </div>
      <p className="eyebrow">Equipe Continuum · Ambiente de demonstração</p>
      <h1>Operação Continuum</h1>
      <p className="lead">Identifique quem deve agir e investigue eventos registrados sem abrir o dossiê da família.</p>
      <ErrorNotice error={error} />

      <div className={`panel ${styles.opsToolbar}`}>
        <div>
          <label className="select-label" htmlFor="org-filter">Organização</label>
          <select id="org-filter" value={selectedOrg} disabled={!overview}
            onChange={event => { closeEvent(false); setLoading(true); setSelectedOrg(event.target.value); }}>
            <option value="">Todas as organizações</option>
            {overview?.organizations.map(org => <option key={org} value={org}>{org}</option>)}
          </select>
        </div>
        <button type="button" className="button secondary compact-btn" disabled={loading || busy} onClick={() => setRefreshTick(v => v + 1)}>Atualizar operação</button>
        {loading && <p className="muted small" role="status">Carregando registros operacionais…</p>}
      </div>

      {current && (
        <div className="governance-stack">
          <section className="panel" aria-labelledby="ops-exceptions-title">
            <p className="eyebrow">Triagem operacional</p>
            <h2 id="ops-exceptions-title">Fila de exceções e pendências</h2>
            <p className="muted small">Fallbacks técnicos vêm primeiro, depois as pendências da instituição e os exercícios com falha induzida.</p>
            <div className={styles.filters} role="group" aria-label="Tipo de registro">
              {categories.map(category => (
                <button key={category.id} type="button" aria-pressed={filter === category.id}
                  className={`button secondary compact-btn ${filter === category.id ? styles.filterActive : ''}`}
                  onClick={() => setFilter(category.id)}>{category.label} <span className={styles.count}>{category.count}</span></button>
              ))}
            </div>
            {filtered.length ? (
              <ul className={`guardian-list ${styles.exceptionList}`}>
                {filtered.map(item => {
                  const simulated = isSimulatedFallback(item);
                  const technical = item.category === 'TECHNICAL_FALLBACK';
                  const correlationId = item.correlation_id;
                  return (
                    <li key={item.id} className={technical && !simulated ? styles.technicalRow : undefined}>
                      <div>
                        <div className={styles.exceptionMeta}>
                          <span className={`badge ${technical ? 'badge-demo' : 'active'}`}>
                            {simulated ? 'Exercício · falha induzida' : technical ? 'Exceção técnica · fallback manual' : 'Pendência institucional'}
                          </span>
                          <time className="small muted" dateTime={item.occurred_at}>{formatDate(item.occurred_at)}</time>
                        </div>
                        <strong>{simulated ? 'Timeout induzido no ambiente de demonstração' : item.summary}</strong>
                        <span className="small muted">{item.organization_id} · Caso <code>{item.case_ref}</code> · Família {item.family_code} ({item.policy_id})</span>
                        {!technical && <span className="small muted">Estado: {caseState(item.last_state)}</span>}
                        <p className={styles.exceptionAction}><strong>{item.owner}</strong> · {simulated ? 'Conferir o evento; este teste não indica indisponibilidade do provedor.' : item.next_action}</p>
                      </div>
                      {correlationId && (
                        <button type="button" className="button secondary compact-btn" onClick={event => inspectEvent(correlationId, event.currentTarget)}>
                          Ver evento correlacionado
                        </button>
                      )}
                    </li>
                  );
                })}
              </ul>
            ) : <p className="notice info-notice" role="status">{filter === 'all' ? 'Nenhuma exceção ou pendência registrada neste recorte.' : 'Nenhum registro deste tipo no recorte selecionado.'}</p>}
          </section>

          {(eventLoading || eventError || correlated) ? (
            <section className="panel" aria-labelledby="correlated-title" aria-busy={eventLoading}>
              <div className="panel-top">
                <h2 id="correlated-title" ref={eventHeading} tabIndex={-1}>Evento correlacionado</h2>
                <button type="button" className="button secondary compact-btn" onClick={() => closeEvent(true)}>Fechar detalhe</button>
              </div>
              {eventLoading && <p role="status">Consultando evento…</p>}
              <ErrorNotice error={eventError} />
              {correlated && (
                <>
                  <p className="small muted">Referência <code>{correlated.correlation_id}</code> · <time dateTime={correlated.occurred_at}>{formatDate(correlated.occurred_at)}</time></p>
                  <div className={styles.nextAction}>
                    <strong>{correlated.provider === 'SIMULATED_FAILURE' ? 'Falha induzida · sem evidência de queda do provedor' : correlated.fallback_used ? 'Fallback manual registrado' : 'Sem fallback manual'}</strong>
                    <p>{correlated.provider === 'SIMULATED_FAILURE' ? 'O timeout foi induzido neste exercício para verificar a continuidade da revisão manual.' : correlated.next_action}</p>
                  </div>
                  <dl className="meta-grid">
                    <div><dt>Organização e caso</dt><dd>{correlated.organization_id} · <code>{correlated.case_ref}</code> · {CASE_STATUS_LABELS[correlated.case_status]}</dd></div>
                    <div><dt>Etapa e resultado</dt><dd>{correlated.stage} · {correlated.outcome}</dd></div>
                    <div><dt>Origem / versão da instrução</dt><dd>{correlated.provider} · <code>{correlated.prompt_version}</code></dd></div>
                    <div><dt>Falha / duração</dt><dd>{correlated.failure_type ?? 'Nenhuma'} · {correlated.duration_ms} ms</dd></div>
                    <div><dt>Responsável</dt><dd>{correlated.owner}</dd></div>
                  </dl>
                  <p className="muted small">{correlated.privacy_boundary}</p>
                </>
              )}
            </section>
          ) : null}

          <details className={`panel ${styles.disclosurePanel}`}>
            <summary>Telemetria sanitizada <span className={styles.count}>{current.recent_telemetry.length}</span></summary>
            {current.recent_telemetry.length ? (
              <div className={styles.tableScroll} role="region" aria-label="Registros de extração" tabIndex={0}>
                <table className="comparison">
                  <thead><tr><th scope="col">Registrado em</th><th scope="col">Caso</th><th scope="col">Origem</th><th scope="col">Resultado</th><th scope="col">Evento</th></tr></thead>
                  <tbody>{current.recent_telemetry.map(row => (
                    <tr key={row.id}>
                      <td><time dateTime={row.created_at}>{formatDate(row.created_at)}</time></td>
                      <td><code>{row.case_ref}</code></td>
                      <td>{row.provider === 'SIMULATED_FAILURE' ? 'Falha induzida' : row.provider === 'FIXTURE' ? 'Dados sintéticos' : row.provider}</td>
                      <td>{row.fallback_used ? 'Fallback manual' : row.outcome} · {row.duration_ms} ms{row.failure_type && <><br /><code>{row.failure_type}</code></>}</td>
                      <td><button type="button" className="span-button" aria-label={`Ver evento ${row.correlation_id}`} onClick={event => inspectEvent(row.correlation_id, event.currentTarget)}>{row.correlation_id.slice(0, 8)}</button></td>
                    </tr>
                  ))}</tbody>
                </table>
              </div>
            ) : <p className="muted small">Nenhuma execução de extração registrada neste recorte.</p>}
          </details>

          <details className={`panel ${styles.disclosurePanel}`}>
            <summary>Indicadores e dependências</summary>
            <p className="muted small">Casos registrados no ambiente de demonstração. Execuções e fallbacks são contagens do recorte de telemetria da API; incluem exercícios registrados. Configuração não é confirmação de disponibilidade do provedor.</p>
            <dl className="meta-grid">
              <div><dt>Casos registrados</dt><dd>{current.aggregates.total_cases}</dd></div>
              <div><dt>Execuções de extração</dt><dd>{current.aggregates.total_extraction_runs}</dd></div>
              <div><dt>Execuções com fallback manual</dt><dd>{current.aggregates.fallback_runs} / {current.aggregates.total_extraction_runs}</dd></div>
            </dl>
            <ul className="guardian-list">{current.dependencies.map(dep => (
              <li key={dep.component}>
                <div><strong>{dep.component}</strong><span className="small muted">{dep.detail}</span></div>
                <span className={`badge ${dep.status === 'ACTIVE' ? 'active' : 'badge-demo'}`}>{dependencyStatusLabel[dep.status]}</span>
              </li>
            ))}</ul>
          </details>
          <details className={`panel ${styles.disclosurePanel}`}>
            <summary>Limites de acesso da operação</summary>
            <p className="muted small">{profile.scope_notice}</p>
            <p className="muted small">{current.privacy_boundary}</p>
          </details>
        </div>
      )}
    </main>
  );
}
