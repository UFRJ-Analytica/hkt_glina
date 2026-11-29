'use client';

import Link from 'next/link';
import { useEffect, useState } from 'react';
import {
  getAnalystCase,
  getAnalystMe,
  listAnalystCases,
  logoutAnalyst,
  startAnalystSession,
} from './analyst-api';
import type {
  AnalystCaseDetail,
  AnalystProfile,
  AnalystProfileId,
  CaseSummary,
} from './analyst-api';
import {
  CASE_STATUS_LABELS,
  getCaseDecision,
  getPolicyCatalog,
  seedFamilyBScenario,
} from './decision-api';
import type { CaseGovernance, PolicyCatalog } from './decision-api';
import DecisionGovernancePanel from './decision-governance-panel';
import EvidenceReviewPanel from './evidence-review-panel';
import { ErrorNotice } from './notice';

const reviewBadgeShort: Record<string, string> = {
  PENDING: 'Pendente',
  ACCEPTED: 'Aceita',
  NEEDS_COMPLEMENT: 'Complemento',
  REJECTED: 'Rejeitada',
};

type CaseTab = 'decision' | 'documents';

export default function AnalystWorkspace() {
  const [profile, setProfile] = useState<AnalystProfile | null | undefined>(undefined);
  const [catalog, setCatalog] = useState<PolicyCatalog | null>(null);
  const [cases, setCases] = useState<CaseSummary[]>([]);
  const [selectedCaseId, setSelectedCaseId] = useState<string | null>(null);
  const [caseDetail, setCaseDetail] = useState<AnalystCaseDetail | null>(null);
  const [governance, setGovernance] = useState<CaseGovernance | null>(null);
  const [activeTab, setActiveTab] = useState<CaseTab>('decision');
  const [selectedEvidenceId, setSelectedEvidenceId] = useState<string | null>(null);
  const [refreshTick, setRefreshTick] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);

  useEffect(() => {
    const queryCase = new URLSearchParams(window.location.search).get('case');
    if (queryCase) setSelectedCaseId(queryCase);
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void getAnalystMe(controller.signal)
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
    void getPolicyCatalog(controller.signal)
      .then(data => {
        if (!controller.signal.aborted) setCatalog(data);
      })
      .catch(() => {
        // Catalog is supplementary to case actions; errors appear on main actions if API is down.
      });
    void listAnalystCases(controller.signal)
      .then(items => {
        if (controller.signal.aborted) return;
        setCases(items);
        setSelectedCaseId(current => {
          if (current && items.some(item => item.case_id === current)) return current;
          return items[0]?.case_id ?? null;
        });
      })
      .catch(problem => {
        if (!controller.signal.aborted) setError(problem);
      });
    return () => controller.abort();
  }, [profile, refreshTick]);

  useEffect(() => {
    if (!profile || !selectedCaseId) {
      setCaseDetail(null);
      setGovernance(null);
      return;
    }
    const controller = new AbortController();
    void Promise.all([
      getAnalystCase(selectedCaseId, controller.signal),
      getCaseDecision(selectedCaseId, controller.signal),
    ])
      .then(([detail, gov]) => {
        if (controller.signal.aborted) return;
        setCaseDetail(detail);
        setGovernance(gov);
        setSelectedEvidenceId(current => {
          if (current && detail.evidences.some(item => item.id === current)) return current;
          return detail.evidences[0]?.id ?? null;
        });
      })
      .catch(problem => {
        if (!controller.signal.aborted) setError(problem);
      });
    return () => controller.abort();
  }, [profile, selectedCaseId, refreshTick]);

  async function signIn(target: AnalystProfileId) {
    setBusy(true);
    setError(null);
    try {
      const started = await startAnalystSession(target);
      setProfile(started);
      setRefreshTick(value => value + 1);
    } catch (problem) {
      setError(problem);
    } finally {
      setBusy(false);
    }
  }

  async function signOut() {
    setBusy(true);
    setError(null);
    try {
      await logoutAnalyst();
      setProfile(null);
      setCases([]);
      setCaseDetail(null);
      setGovernance(null);
    } catch (problem) {
      setError(problem);
    } finally {
      setBusy(false);
    }
  }

  async function loadFamilyB() {
    setBusy(true);
    setError(null);
    try {
      const created = await seedFamilyBScenario();
      setSelectedCaseId(created.case_id);
      setActiveTab('decision');
      setRefreshTick(value => value + 1);
    } catch (problem) {
      setError(problem);
    } finally {
      setBusy(false);
    }
  }

  if (profile === undefined) {
    return (
      <main className="site-width workspace" id="conteudo" tabIndex={-1}>
        <Link className="back" href="/">← Entrada da demonstração</Link>
        <h1>Console institucional</h1>
        <p className="muted" role="status">Verificando sessão institucional…</p>
      </main>
    );
  }

  if (!profile) {
    return (
      <main className="site-width workspace" id="conteudo" tabIndex={-1}>
        <Link className="back" href="/">← Entrada da demonstração</Link>
        <p className="eyebrow">Instituição cliente · Demonstração</p>
        <h1>Fila institucional, conferência e decisão A/B</h1>
        <p className="lead">
          Entre com uma conta sintética institucional (sem cadastro) para conferir evidências em português e inglês, comparar regras A e B, tratar menor/contestação e inspecionar a auditoria privada.
        </p>
        <ErrorNotice error={error} />
        <section className="panel analyst-entry" aria-labelledby="entry-profiles-title">
          <h2 id="entry-profiles-title">Perfis sintéticos de demonstração</h2>
          <p className="muted">
            Cada sessão usa cookie isolado. Segregação de funções: Bruno não aprova documentos enviados por ele; quem abre uma contestação não pode resolvê-la (use Clara e Helena).
          </p>
          <div className="actions">
            <button
              type="button"
              className="button primary"
              disabled={busy}
              onClick={() => signIn('analyst_clara')}
            >
              Entrar como Clara Mendes (Analista documental) →
            </button>
            <button
              type="button"
              className="button secondary"
              disabled={busy}
              onClick={() => signIn('analyst_helena')}
            >
              Helena Prado (Analista sênior)
            </button>
            <button
              type="button"
              className="button secondary"
              disabled={busy}
              onClick={() => signIn('intake_bruno')}
            >
              Bruno Ferreira (Triagem — testar bloqueio)
            </button>
          </div>
        </section>
      </main>
    );
  }

  const activeEvidence = caseDetail?.evidences.find(item => item.id === selectedEvidenceId) ?? null;

  return (
    <main className="site-width workspace" id="conteudo" tabIndex={-1}>
      <div className="workspace-top">
        <Link className="back" href="/">← Entrada da demonstração</Link>
        <div className="analyst-session-bar">
          <span className="profile">
            <span aria-hidden="true">{profile.actor_name.slice(0, 2).toUpperCase()}</span>
            {profile.actor_name} · {profile.organization_id}
          </span>
          <button type="button" className="button secondary compact-btn" disabled={busy} onClick={signOut}>
            Trocar conta sintética
          </button>
        </div>
      </div>

      <p className="eyebrow">Instituição cliente · Fila, evidências e decisões A/B</p>
      <h1>Console institucional</h1>
      <p className="lead">
        Compare por que a Família A avança após quórum e evidências enquanto a Família B permanece pendente sem revisão do analista e representação de menor.
      </p>

      <ErrorNotice error={error} />

      <section className="panel queue-strip" aria-labelledby="queue-title">
        <div className="panel-top">
          <h2 id="queue-title">Fila da organização ({cases.length})</h2>
          <div className="actions" style={{ marginTop: 0 }}>
            <button
              type="button"
              className="button primary compact-btn"
              disabled={busy}
              onClick={loadFamilyB}
            >
              Carregar cenário comparativo Família B (Helena Duarte)
            </button>
            <button type="button" className="button secondary compact-btn" onClick={() => setRefreshTick(v => v + 1)}>
              Atualizar fila
            </button>
          </div>
        </div>
        {cases.length === 0 ? (
          <p className="muted small event-detail">
            Nenhum caso na fila ainda. Comunique um evento da Família A em <Link href="/plano">Meu plano</Link> ou carregue o cenário comparativo da Família B acima.
          </p>
        ) : (
          <div className="queue-list">
            {cases.map(item => (
              <button
                key={item.case_id}
                type="button"
                className={`queue-card ${item.case_id === selectedCaseId ? 'queue-card-active' : ''}`}
                onClick={() => setSelectedCaseId(item.case_id)}
              >
                <strong>Família {item.family_code} · {item.holder_name} (v{item.plan_version})</strong>
                <span className="small muted">
                  {item.policy_id} v{item.policy_version} · {CASE_STATUS_LABELS[item.case_status]} · {item.accepted_evidences}/{item.required_evidences} evidências
                </span>
              </button>
            ))}
          </div>
        )}
      </section>

      {caseDetail && (
        <>
          <div className="position">
            <div>
              <p className="eyebrow">
                Caso {caseDetail.case_id.slice(0, 8)} · Família {caseDetail.family_code} · {caseDetail.policy_id} v{caseDetail.policy_version}
              </p>
              <strong>{caseDetail.holder_name} — {caseDetail.position.label}</strong>
              <p className="muted small">
                Custódia: {caseDetail.position.custodian_location} · {caseDetail.position.units.toLocaleString('pt-BR')} cotas fictícias
              </p>
            </div>
            <div className="beneficiary-share">
              <span className="badge active">{CASE_STATUS_LABELS[caseDetail.case_status]}</span>
              <p className="muted small">
                {caseDetail.accepted_evidences} de {caseDetail.required_evidences} evidências obrigatórias aceitas
              </p>
            </div>
          </div>

          <div className="workspace-tabs" role="tablist" aria-label="Visões do caso">
            <button
              type="button"
              role="tab"
              aria-selected={activeTab === 'decision'}
              className={`doc-tab ${activeTab === 'decision' ? 'doc-tab-active' : ''}`}
              onClick={() => setActiveTab('decision')}
            >
              <span className="doc-tab-title">Decisão A/B, menor, contestação e auditoria</span>
              <span className="doc-tab-meta">
                {governance ? `Parecer: ${governance.decision.outcome}` : 'Carregando parecer…'}
              </span>
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={activeTab === 'documents'}
              className={`doc-tab ${activeTab === 'documents' ? 'doc-tab-active' : ''}`}
              onClick={() => setActiveTab('documents')}
            >
              <span className="doc-tab-title">Conferência documental lado a lado (PT-BR / EN)</span>
              <span className="doc-tab-meta">
                {caseDetail.accepted_evidences}/{caseDetail.required_evidences} obrigatórias aceitas
              </span>
            </button>
          </div>

          {activeTab === 'decision' && governance && (
            <DecisionGovernancePanel
              key={`${governance.case_id}:${governance.decision.evaluated_at}:${profile.actor_id}`}
              governance={governance}
              catalog={catalog}
              onUpdated={next => {
                setGovernance(next);
                setRefreshTick(value => value + 1);
              }}
            />
          )}

          {activeTab === 'documents' && (
            <>
              <div className="doc-tabs" role="tablist" aria-label="Evidências do caso">
                {caseDetail.evidences.map(doc => (
                  <button
                    key={doc.id}
                    type="button"
                    role="tab"
                    aria-selected={doc.id === selectedEvidenceId}
                    className={`doc-tab ${doc.id === selectedEvidenceId ? 'doc-tab-active' : ''}`}
                    onClick={() => setSelectedEvidenceId(doc.id)}
                  >
                    <span className="doc-tab-title">{doc.title}</span>
                    <span className="doc-tab-meta">
                      {doc.language.toUpperCase()} · {reviewBadgeShort[doc.review_status]}
                    </span>
                  </button>
                ))}
              </div>

              {activeEvidence && (
                <EvidenceReviewPanel
                  key={`${activeEvidence.id}:${activeEvidence.revision}:${activeEvidence.extraction_status}:${profile.actor_id}`}
                  evidence={activeEvidence}
                  onUpdated={() => setRefreshTick(value => value + 1)}
                />
              )}
            </>
          )}
        </>
      )}
    </main>
  );
}
