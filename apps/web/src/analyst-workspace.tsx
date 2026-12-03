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
import styles from './console-workspace.module.css';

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
  const [queueLoading, setQueueLoading] = useState(true);
  const [caseError, setCaseError] = useState<unknown>(null);
  const [decisionError, setDecisionError] = useState<unknown>(null);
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
    setQueueLoading(true);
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
      })
      .finally(() => { if (!controller.signal.aborted) setQueueLoading(false); });
    return () => controller.abort();
  }, [profile, refreshTick]);

  useEffect(() => {
    if (!profile || !selectedCaseId) {
      setCaseDetail(null);
      setGovernance(null);
      return;
    }
    const controller = new AbortController();
    setCaseError(null);
    setDecisionError(null);
    void getAnalystCase(selectedCaseId, controller.signal)
      .then(detail => {
        if (controller.signal.aborted) return;
        setCaseDetail(detail);
        setSelectedEvidenceId(current => {
          if (current && detail.evidences.some(item => item.id === current)) return current;
          return detail.evidences[0]?.id ?? null;
        });
      })
      .catch(problem => {
        if (!controller.signal.aborted) setCaseError(problem);
      });
    void getCaseDecision(selectedCaseId, controller.signal)
      .then(value => { if (!controller.signal.aborted) setGovernance(value); })
      .catch(problem => { if (!controller.signal.aborted) setDecisionError(problem); });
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
      setQueueLoading(true);
      setCases([]);
      setCatalog(null);
      setCaseDetail(null);
      setGovernance(null);
    } catch (problem) {
      setError(problem);
    } finally {
      setBusy(false);
    }
  }

  function selectCase(id: string) {
    if (id === selectedCaseId) return;
    setCaseError(null);
    setDecisionError(null);
    setCaseDetail(null);
    setGovernance(null);
    setSelectedEvidenceId(null);
    setActiveTab('decision');
    setSelectedCaseId(id);
  }

  async function loadFamilyB() {
    setBusy(true);
    setError(null);
    try {
      const created = await seedFamilyBScenario();
      selectCase(created.case_id);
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
        <h1>Console institucional</h1>
        <p className="lead">
          Entre com um perfil de demonstração para conferir documentos e acompanhar decisões da instituição.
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

  const detail = caseDetail?.case_id === selectedCaseId ? caseDetail : null;
  const gov = governance?.case_id === selectedCaseId ? governance : null;
  const activeEvidence = detail?.evidences.find(item => item.id === selectedEvidenceId);
  const nextAction = gov?.decision.next_steps[0] ?? (gov?.decision.execution_allowed
    ? 'Consulte o parecer. A autorização não registra liquidação.'
    : gov ? 'Consulte os requisitos e motivos no parecer.'
      : decisionError ? 'Confira as evidências disponíveis ou atualize a fila.' : 'Consultando o parecer…');

  return (
    <main className={`site-width workspace ${styles.console}`} id="conteudo" tabIndex={-1}>
      <div className="context-strip">
        <span>
          <strong>Visão Empresa &amp; Tecnologia · Fila de Casos:</strong> analise documentos PT-BR/EN lado a lado, compare regras A/B/C, gerencie menores/contestações e avance janelas auditadas.
        </span>
        <div className="analyst-session-bar">
          <span className="profile">
            <span aria-hidden="true">{profile.actor_name.slice(0, 2).toUpperCase()}</span>
            {profile.actor_name} · {profile.organization_id}
          </span>
          <button type="button" className="button secondary compact-btn" disabled={busy} onClick={signOut}>Trocar perfil</button>
        </div>
      </div>
      <p className="eyebrow">Instituição cliente · Ambiente de demonstração</p>
      <h1>Console institucional</h1>
      <p className="lead">Confira evidências, acompanhe o parecer e registre as ações da instituição.</p>
      <ErrorNotice error={error} />

      <div className={styles.caseDesk}>
        <section className={`panel ${styles.queue}`} aria-labelledby="queue-title">
          <div className="panel-top">
            <h2 id="queue-title">Fila de casos <span className={styles.count}>{cases.length}</span></h2>
            <button type="button" className="button secondary compact-btn" disabled={busy || queueLoading} onClick={() => setRefreshTick(v => v + 1)}>Atualizar fila</button>
          </div>
          {queueLoading && <p className="muted small" role="status">Atualizando fila…</p>}
          {cases.length ? (
            <div className={`queue-list ${styles.caseList}`} role="group" aria-label="Casos da organização">
              {cases.map(item => (
                <button key={item.case_id} type="button" aria-pressed={item.case_id === selectedCaseId}
                  className={`queue-card ${item.case_id === selectedCaseId ? 'queue-card-active' : ''}`}
                  onClick={() => selectCase(item.case_id)}>
                  <strong>{item.holder_name} · Família {item.family_code}</strong>
                  <span className="small muted">{CASE_STATUS_LABELS[item.case_status]} · {item.accepted_evidences}/{item.required_evidences} evidências</span>
                </button>
              ))}
            </div>
          ) : !queueLoading && !error && (
            <p className="muted small event-detail">Nenhum caso na fila. Comunique um evento da Família A em <Link href="/plano">Meu plano</Link> ou carregue o cenário abaixo.</p>
          )}
          <button type="button" className={`button secondary compact-btn ${styles.demoAction}`} disabled={busy || queueLoading} onClick={loadFamilyB}>
            {busy ? 'Aguarde…' : 'Carregar cenário fictício da Família B'}
          </button>
        </section>

        <section className={`panel ${styles.caseStatus}`} aria-label="Situação do caso selecionado">
          <ErrorNotice error={caseError} />
          {detail ? (
            <>
              <p className="eyebrow">Caso selecionado · Família {detail.family_code}</p>
              <h2>{detail.holder_name}</h2>
              <p className={styles.caseBadge}><span className="badge badge-demo">{CASE_STATUS_LABELS[detail.case_status]}</span></p>
              <div className={styles.nextAction}><strong>Próxima ação</strong><p>{nextAction}</p></div>
              <p className="small muted">{detail.accepted_evidences} de {detail.required_evidences} evidências obrigatórias aceitas</p>
              <details className={styles.disclosure}>
                <summary>Dados do caso e da posição</summary>
                <p className="small muted">Caso {detail.case_id.slice(0, 8)} · Plano v{detail.plan_version} · {detail.policy_id} v{detail.policy_version}</p>
                <p className="small muted">{detail.position.label} · Custódia: {detail.position.custodian_location} · {detail.position.units.toLocaleString('pt-BR')} cotas fictícias</p>
              </details>
            </>
          ) : selectedCaseId && !caseError ? <p role="status">Carregando caso…</p> : !caseError && <p>Selecione um caso na fila para ver a próxima ação.</p>}
        </section>
      </div>

      {detail && (
        <>
          <div className={`workspace-tabs ${styles.views}`} role="group" aria-label="Visões do caso">
            <button type="button" aria-pressed={activeTab === 'decision'} className={`doc-tab ${activeTab === 'decision' ? 'doc-tab-active' : ''}`} onClick={() => setActiveTab('decision')}>
              <span className="doc-tab-title">Parecer e ações</span><span className="doc-tab-meta">Requisitos, revisão e auditoria</span>
            </button>
            <button type="button" aria-pressed={activeTab === 'documents'} className={`doc-tab ${activeTab === 'documents' ? 'doc-tab-active' : ''}`} onClick={() => setActiveTab('documents')}>
              <span className="doc-tab-title">Evidências</span><span className="doc-tab-meta">Original e conferência · {detail.accepted_evidences}/{detail.required_evidences} aceitas</span>
            </button>
          </div>
          {activeTab === 'decision' && <ErrorNotice error={decisionError} />}
          {activeTab === 'decision' && gov && (
            <DecisionGovernancePanel key={`${gov.case_id}:${profile.actor_id}`} governance={gov} catalog={catalog}
              onUpdated={() => setRefreshTick(value => value + 1)} />
          )}
          {activeTab === 'documents' && (
            <>
              {detail.evidences.length ? (
                <div className="doc-tabs" role="group" aria-label="Documentos do caso">
                  {detail.evidences.map(doc => (
                    <button key={doc.id} type="button" aria-pressed={doc.id === selectedEvidenceId}
                      className={`doc-tab ${doc.id === selectedEvidenceId ? 'doc-tab-active' : ''}`} onClick={() => setSelectedEvidenceId(doc.id)}>
                      <span className="doc-tab-title">{doc.title}</span><span className="doc-tab-meta">{doc.language.toUpperCase()} · {reviewBadgeShort[doc.review_status]}</span>
                    </button>
                  ))}
                </div>
              ) : <p className="notice info-notice">Ainda não há evidências para conferir neste caso.</p>}
              {activeEvidence && (
                <EvidenceReviewPanel key={`${activeEvidence.id}:${activeEvidence.revision}:${activeEvidence.extraction_status}:${profile.actor_id}`}
                  evidence={activeEvidence} onUpdated={() => setRefreshTick(value => value + 1)} />
              )}
            </>
          )}
        </>
      )}
    </main>
  );
}
