'use client';

import Link from 'next/link';
import { useEffect, useState } from 'react';
import { CASE_STATUS_LABELS } from './decision-api';
import { ErrorNotice } from './notice';
import {
  getOpsCorrelatedEvent,
  getOpsMe,
  getOpsOverview,
  logoutOps,
  startOpsSession,
} from './ops-api';
import type { OpsCorrelatedEvent, OpsOverview, OpsProfile } from './ops-api';

const dependencyStatusLabel: Record<'ACTIVE' | 'FIXTURE_MODE' | 'NOT_CONFIGURED', string> = {
  ACTIVE: 'Ativo',
  FIXTURE_MODE: 'Fixture sintética + fallback',
  NOT_CONFIGURED: 'Não configurada',
};

export default function OpsWorkspace() {
  const [profile, setProfile] = useState<OpsProfile | null | undefined>(undefined);
  const [selectedOrg, setSelectedOrg] = useState('');
  const [overview, setOverview] = useState<OpsOverview | null>(null);
  const [correlated, setCorrelated] = useState<OpsCorrelatedEvent | null>(null);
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
    void getOpsOverview(selectedOrg || undefined, controller.signal)
      .then(data => {
        if (!controller.signal.aborted) setOverview(data);
      })
      .catch(problem => {
        if (!controller.signal.aborted) setError(problem);
      });
    return () => controller.abort();
  }, [profile, selectedOrg, refreshTick]);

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
    try {
      await logoutOps();
      setProfile(null);
      setOverview(null);
      setCorrelated(null);
    } finally {
      setBusy(false);
    }
  }

  async function inspectEvent(correlationId: string) {
    setError(null);
    try {
      setCorrelated(await getOpsCorrelatedEvent(correlationId));
    } catch (problem) {
      setError(problem);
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

  return (
    <main className="site-width workspace" id="conteudo" tabIndex={-1}>
      <div className="workspace-top">
        <Link className="back" href="/">← Entrada da demonstração</Link>
        <div className="analyst-session-bar">
          <span className="profile">
            <span aria-hidden="true">RL</span>
            {profile.actor_name}
          </span>
          <button type="button" className="button secondary compact-btn" disabled={busy} onClick={exitOps}>
            Encerrar sessão
          </button>
        </div>
      </div>

      <p className="eyebrow">Equipe Continuum · Operação interna</p>
      <h1>Fila de exceções e telemetria real</h1>
      <p className="lead">{profile.scope_notice}</p>

      <ErrorNotice error={error} />

      {overview && (
        <div className="governance-stack">
          <p className="notice info-notice">{overview.privacy_boundary}</p>

          <section className="panel" aria-labelledby="ops-filter-title">
            <div className="panel-top">
              <div>
                <h2 id="ops-filter-title">Filtro por organização e indicadores reais</h2>
                <p className="muted small">{overview.aggregates.window_label}</p>
              </div>
              <div className="analyst-session-bar">
                <label className="sr-only" htmlFor="org-filter">Filtrar por organização</label>
                <select
                  id="org-filter"
                  value={selectedOrg}
                  onChange={event => setSelectedOrg(event.target.value)}
                >
                  <option value="">Todas as organizações</option>
                  {overview.organizations.map(org => (
                    <option key={org} value={org}>{org}</option>
                  ))}
                </select>
                <button type="button" className="button secondary compact-btn" onClick={() => setRefreshTick(v => v + 1)}>
                  Atualizar
                </button>
              </div>
            </div>

            <div className="kpi-grid">
              <div className="kpi-card">
                <span className="eyebrow">Casos persistidos</span>
                <strong>{overview.aggregates.total_cases}</strong>
              </div>
              <div className="kpi-card">
                <span className="eyebrow">Execuções de extração</span>
                <strong>{overview.aggregates.total_extraction_runs}</strong>
              </div>
              <div className="kpi-card">
                <span className="eyebrow">Fallbacks manuais reais</span>
                <strong>
                  {overview.aggregates.fallback_runs} / {overview.aggregates.total_extraction_runs}
                </strong>
              </div>
              <div className="kpi-card">
                <span className="eyebrow">Itens na fila</span>
                <strong>{overview.exceptions.length}</strong>
              </div>
            </div>
          </section>

          <section className="panel" aria-labelledby="ops-exceptions-title">
            <h2 id="ops-exceptions-title">Fila de exceções e pendências ({overview.exceptions.length})</h2>
            <p className="muted small">
              Separa explicitamente <strong>falha técnica / fallback</strong> (responsabilidade da plataforma Continuum) de <strong>pendência de negócio</strong> (trabalho normal do analista da instituição cliente).
            </p>
            {overview.exceptions.length === 0 ? (
              <p className="muted small event-detail">
                Nenhum evento real registrado ainda. Para gerar um evento técnico real, abra o <Link href="/analista">Console do analista</Link> e clique em <strong>Simular falha (fallback manual)</strong> ou carregue o cenário da Família B.
              </p>
            ) : (
              <ul className="guardian-list">
                {overview.exceptions.map(item => (
                  <li key={item.id}>
                    <div>
                      <div className="status-row" style={{ marginTop: 0 }}>
                        <span className={`badge ${item.category === 'TECHNICAL_FALLBACK' ? 'badge-demo' : 'active'}`}>
                          {item.category === 'TECHNICAL_FALLBACK' ? 'Falha técnica · Fallback' : 'Pendência de negócio'}
                        </span>
                        <span className="small muted">
                          {item.organization_id} · Caso <code>{item.case_ref}</code> · Família {item.family_code} ({item.policy_id})
                        </span>
                      </div>
                      <strong>{item.summary}</strong>
                      <span className="small muted">
                        Último estado: <code>{item.last_state}</code> · Responsável: <strong>{item.owner}</strong>
                      </span>
                      <span className="small muted">Orientação: {item.next_action}</span>
                    </div>
                    {item.correlation_id && (
                      <button
                        type="button"
                        className="button secondary compact-btn"
                        onClick={() => inspectEvent(item.correlation_id!)}
                      >
                        Ver evento correlacionado
                      </button>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </section>

          {correlated && (
            <section className="panel" aria-labelledby="correlated-title">
              <div className="panel-top">
                <div>
                  <p className="eyebrow">Evento técnico correlacionado · {correlated.correlation_id}</p>
                  <h2 id="correlated-title">
                    {correlated.stage} · {correlated.outcome}
                  </h2>
                </div>
                <button type="button" className="button secondary compact-btn" onClick={() => setCorrelated(null)}>
                  Fechar detalhe
                </button>
              </div>
              <dl className="meta-grid">
                <div><dt>Organização</dt><dd>{correlated.organization_id}</dd></div>
                <div><dt>Caso (ref.)</dt><dd><code>{correlated.case_ref}</code> · {CASE_STATUS_LABELS[correlated.case_status]}</dd></div>
                <div><dt>Provedor / Prompt</dt><dd>{correlated.provider} · <code>{correlated.prompt_version}</code></dd></div>
                <div><dt>Falha / Duração</dt><dd>{correlated.failure_type ?? 'Nenhuma'} · {correlated.duration_ms} ms</dd></div>
                <div><dt>Responsável</dt><dd>{correlated.owner}</dd></div>
                <div><dt>Próxima ação</dt><dd>{correlated.next_action}</dd></div>
              </dl>
              <p className="muted small">{correlated.privacy_boundary}</p>
            </section>
          )}

          <div className="evidence-split">
            <section className="panel" aria-labelledby="deps-title">
              <h2 id="deps-title">Dependências da plataforma</h2>
              <ul className="guardian-list">
                {overview.dependencies.map(dep => (
                  <li key={dep.component}>
                    <div>
                      <strong>{dep.component}</strong>
                      <span className="small muted">{dep.detail}</span>
                    </div>
                    <span className={`badge ${dep.status === 'ACTIVE' ? 'active' : 'badge-demo'}`}>
                      {dependencyStatusLabel[dep.status]}
                    </span>
                  </li>
                ))}
              </ul>
            </section>

            <section className="panel" aria-labelledby="telemetry-table-title">
              <h2 id="telemetry-table-title">Telemetria sanitizada recente ({overview.recent_telemetry.length})</h2>
              {overview.recent_telemetry.length === 0 ? (
                <p className="muted small event-detail">Nenhuma execução de extração registrada nesta sessão.</p>
              ) : (
                <table className="comparison">
                  <thead>
                    <tr>
                      <th scope="col">Caso</th>
                      <th scope="col">Resultado</th>
                      <th scope="col">Falha</th>
                      <th scope="col">Ref.</th>
                    </tr>
                  </thead>
                  <tbody>
                    {overview.recent_telemetry.slice(0, 10).map(row => (
                      <tr key={row.id}>
                        <td><code>{row.case_ref}</code></td>
                        <td><code>{row.outcome}</code> ({row.duration_ms} ms)</td>
                        <td>{row.failure_type ?? '—'}</td>
                        <td>
                          <button
                            type="button"
                            className="span-button"
                            onClick={() => inspectEvent(row.correlation_id)}
                          >
                            {row.correlation_id.slice(0, 8)}
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </section>
          </div>
        </div>
      )}
    </main>
  );
}
