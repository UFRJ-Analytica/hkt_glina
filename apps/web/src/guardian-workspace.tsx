'use client';

import Link from 'next/link';
import { useEffect, useState } from 'react';
import {
  confirmGuardianCase,
  getGuardianCase,
  getGuardianMe,
  listGuardianCases,
  logoutGuardian,
  reportGuardianDivergence,
  startGuardianSession,
} from './guardian-api';
import type {
  GuardianCaseDetail,
  GuardianCaseSummary,
  GuardianDivergenceReason,
  GuardianProfile,
  GuardianProfileId,
} from './guardian-api';
import { ErrorNotice } from './notice';

export default function GuardianWorkspace() {
  const [profile, setProfile] = useState<GuardianProfile | null | undefined>(undefined);
  const [cases, setCases] = useState<GuardianCaseSummary[]>([]);
  const [selectedCaseId, setSelectedCaseId] = useState<string | null>(null);
  const [caseDetail, setCaseDetail] = useState<GuardianCaseDetail | null>(null);
  const [note, setNote] = useState('');
  const [divReason, setDivReason] = useState<GuardianDivergenceReason>('HOLDER_ALIVE_SUSPECTED');
  const [divDesc, setDivDesc] = useState('');
  const [refreshTick, setRefreshTick] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  useEffect(() => {
    const queryCase = new URLSearchParams(window.location.search).get('case');
    if (queryCase) setSelectedCaseId(queryCase);
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void getGuardianMe(controller.signal)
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
    void listGuardianCases(controller.signal)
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
      return;
    }
    const controller = new AbortController();
    void getGuardianCase(selectedCaseId, controller.signal)
      .then(detail => {
        if (!controller.signal.aborted) setCaseDetail(detail);
      })
      .catch(problem => {
        if (!controller.signal.aborted) setError(problem);
      });
    return () => controller.abort();
  }, [profile, selectedCaseId, refreshTick]);

  async function signIn(target: GuardianProfileId) {
    setBusy(true);
    setError(null);
    setFeedback(null);
    try {
      const started = await startGuardianSession(target);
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
    setFeedback(null);
    try {
      await logoutGuardian();
      setProfile(null);
      setCases([]);
      setCaseDetail(null);
    } catch (problem) {
      setError(problem);
    } finally {
      setBusy(false);
    }
  }

  async function submitConfirmation(options?: { staleSnapshot?: boolean }) {
    if (!caseDetail || busy) return;
    setBusy(true);
    setError(null);
    setFeedback(null);
    try {
      const updated = await confirmGuardianCase(
        caseDetail.case_id,
        {
          expected_plan_version: caseDetail.plan_version,
          expected_snapshot_digest: options?.staleSnapshot ? '0'.repeat(64) : caseDetail.snapshot_digest,
          note: note.trim() || null,
        },
        crypto.randomUUID(),
      );
      setCaseDetail(updated);
      setNote('');
      setFeedback(
        updated.quorum_reached
          ? 'Confirmação registrada. Quórum de 2 de 3 pessoas distintas atingido — lembre-se de que quórum NÃO equivale a autorização de movimentação.'
          : `Confirmação registrada (${updated.active_confirmations_count} de ${updated.eligible_guardians_count} pessoas distintas). Aguardando mais confirmações independentes.`,
      );
      setRefreshTick(value => value + 1);
    } catch (problem) {
      setError(problem);
    } finally {
      setBusy(false);
    }
  }

  async function submitDivergence() {
    if (!caseDetail || busy || divDesc.trim().length < 5) return;
    setBusy(true);
    setError(null);
    setFeedback(null);
    try {
      const updated = await reportGuardianDivergence(caseDetail.case_id, {
        reason_code: divReason,
        description: divDesc.trim(),
      });
      setCaseDetail(updated);
      setDivDesc('');
      setFeedback(
        'Divergência registrada pelo guardião. O caso foi imediatamente suspenso (DISPUTED) até análise institucional independente.',
      );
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
        <h1>Portal do guardião</h1>
        <p className="muted" role="status">Verificando sessão de guardião…</p>
      </main>
    );
  }

  if (!profile) {
    return (
      <main className="site-width workspace" id="conteudo" tabIndex={-1}>
        <Link className="back" href="/">← Entrada da demonstração</Link>
        <p className="eyebrow">Guardiões · Demonstração</p>
        <h1>Confirmações independentes (2 de 3)</h1>
        <p className="lead">
          Entre como um dos guardiões sintéticos atribuídos para confirmar o evento sucessório sem acessar detalhes patrimoniais da família.
        </p>
        <ErrorNotice error={error} />
        <section className="panel analyst-entry" aria-labelledby="guardian-profiles-title">
          <h2 id="guardian-profiles-title">Perfis sintéticos de guardião</h2>
          <p className="muted">
            Cada sessão usa cookie isolado. A contagem de quórum considera apenas pessoas canônicas distintas: entrar pela segunda credencial de Beatriz (A1) não conta duas vezes.
          </p>
          <div className="actions">
            <button type="button" className="button primary" disabled={busy} onClick={() => signIn('guardian_a1')}>
              Beatriz Nogueira · Guardiã A1 →
            </button>
            <button type="button" className="button secondary" disabled={busy} onClick={() => signIn('guardian_a1_alt')}>
              Beatriz Nogueira · 2ª credencial (mesma pessoa A1)
            </button>
            <button type="button" className="button primary" disabled={busy} onClick={() => signIn('guardian_a2')}>
              Eduardo Ramos · Guardião A2 →
            </button>
            <button type="button" className="button secondary" disabled={busy} onClick={() => signIn('guardian_a3')}>
              Patrícia Lopes · Guardiã A3
            </button>
            <button type="button" className="button secondary" disabled={busy} onClick={() => signIn('guardian_outsider')}>
              Marcos Silva · Não atribuído (testar bloqueio)
            </button>
          </div>
        </section>
      </main>
    );
  }

  return (
    <main className="site-width workspace" id="conteudo" tabIndex={-1}>
      <div className="context-strip">
        <span>
          <strong>Visão Beneficiário &amp; Família · Portal do Guardião (2/3):</strong> pessoas de confiança confirmam o fato sem nunca ver valores patrimoniais — ou suspendem o caso se houver suspeita.
        </span>
        <div className="analyst-session-bar">
          <span className="profile">
            <span aria-hidden="true">{profile.display_name.slice(0, 2).toUpperCase()}</span>
            {profile.display_name} · {profile.credential_label}
          </span>
          <button type="button" className="button secondary compact-btn" disabled={busy} onClick={signOut}>
            Trocar guardião sintético
          </button>
        </div>
      </div>

      <p className="eyebrow">Portal do guardião · Quórum 2 de 3</p>
      <h1>Confirmação do evento</h1>
      <p className="lead">
        Confirme o evento atribuído vinculado ao snapshot vigente. O quórum exige duas pessoas canônicas distintas e não autoriza movimentação financeira.
      </p>

      <ErrorNotice error={error} />

      {cases.length === 0 ? (
        <section className="panel">
          <h2>Nenhum caso disponível nesta organização</h2>
          <p className="muted">
            Abra primeiro a jornada do titular, comunique o evento sucessório e depois volte ao portal do guardião para registrar confirmações independentes.
          </p>
          <div className="actions">
            <Link className="button primary" href="/plano">Ir para a área do titular →</Link>
            <button type="button" className="button secondary" onClick={() => setRefreshTick(v => v + 1)}>
              Recarregar casos
            </button>
          </div>
        </section>
      ) : (
        <>
          <section className="panel queue-strip" aria-labelledby="guardian-queue-title">
            <div className="panel-top">
              <h2 id="guardian-queue-title">Casos atribuídos ({cases.length})</h2>
              <button type="button" className="button secondary compact-btn" onClick={() => setRefreshTick(v => v + 1)}>
                Atualizar
              </button>
            </div>
            <div className="queue-list">
              {cases.map(item => (
                <button
                  key={item.case_id}
                  type="button"
                  className={`queue-card ${item.case_id === selectedCaseId ? 'queue-card-active' : ''}`}
                  onClick={() => setSelectedCaseId(item.case_id)}
                >
                  <strong>{item.holder_name} · Plano versão {item.plan_version}</strong>
                  <span className="small muted">
                    Quórum: {item.active_confirmations_count} de {item.eligible_guardians_count} (mínimo {item.quorum_threshold})
                  </span>
                </button>
              ))}
            </div>
          </section>

          {caseDetail && (
            <>
              <div className="position">
                <div>
                  <p className="eyebrow">
                    Caso {caseDetail.case_id.slice(0, 8)} · Plano v{caseDetail.plan_version} · Revisão guardiões #{caseDetail.guardian_revision}
                  </p>
                  <strong>Titular: {caseDetail.holder_name}</strong>
                  <p className="muted small">
                    Snapshot ativo: <code>{caseDetail.snapshot_digest.slice(0, 16)}…</code>
                  </p>
                </div>
                <div className="beneficiary-share">
                  <strong className="quantity">
                    {caseDetail.active_confirmations_count} / {caseDetail.eligible_guardians_count} <span>pessoas distintas</span>
                  </strong>
                  <p className="muted small">
                    {caseDetail.quorum_reached
                      ? 'Quórum atingido (não equivale a autorização)'
                      : `Faltam ${Math.max(0, caseDetail.quorum_threshold - caseDetail.active_confirmations_count)} confirmação(ões) distinta(s)`}
                  </p>
                </div>
              </div>

              <p className="notice info-notice">{caseDetail.privacy_notice}</p>
              <p className={`notice ${caseDetail.quorum_reached ? 'warning-notice' : 'info-notice'}`} role="status">
                <strong>{caseDetail.quorum_reached ? 'Quórum atingido — autorização ainda NÃO concedida' : 'Quórum em andamento'}</strong>
                <br />
                {caseDetail.quorum_notice}
              </p>

              <div className="evidence-split">
                <section className="panel" aria-labelledby="confirm-action-title">
                  <div className="panel-top">
                    <h2 id="confirm-action-title">Sua confirmação</h2>
                    <span className={`badge ${caseDetail.current_actor_confirmed ? 'active' : 'badge-demo'}`}>
                      {!caseDetail.current_actor_assigned
                        ? 'Não atribuído'
                        : caseDetail.current_actor_confirmed
                          ? 'Já confirmado no snapshot atual'
                          : 'Aguardando sua ação'}
                    </span>
                  </div>

                  {!caseDetail.current_actor_assigned ? (
                    <p className="notice error">
                      Seu perfil atual ({profile.person_id}) não é um guardião ativo neste caso. O botão abaixo permanece disponível apenas para validar a rejeição no servidor (403).
                    </p>
                  ) : caseDetail.current_actor_confirmed ? (
                    <p className="notice success">
                      Você ({profile.person_id}) já confirmou o snapshot vigente. Mesmo trocando para outro dispositivo da mesma pessoa, uma nova tentativa será rejeitada e não aumentará o quórum.
                    </p>
                  ) : (
                    <p className="muted">
                      Ao confirmar, seu voto fica vinculado exclusivamente ao snapshot atual (plano v{caseDetail.plan_version}, revisão de guardiões #{caseDetail.guardian_revision}).
                    </p>
                  )}

                  <label className="select-label" htmlFor="guardian-note">
                    Observação opcional (sem dados pessoais reais)
                  </label>
                  <textarea
                    id="guardian-note"
                    className="text-area"
                    rows={3}
                    value={note}
                    placeholder="Ex.: Confirmo o recebimento da comunicação do evento sintético."
                    onChange={event => setNote(event.target.value)}
                  />

                  {feedback && <p className="notice success" role="status">{feedback}</p>}

                  <div className="actions">
                    <button
                      type="button"
                      className="button primary"
                      disabled={busy}
                      onClick={() => submitConfirmation()}
                    >
                      {busy ? 'Registrando…' : 'Confirmar evento neste snapshot'}
                    </button>
                    <button
                      type="button"
                      className="button secondary"
                      disabled={busy}
                      onClick={() => submitConfirmation({ staleSnapshot: true })}
                    >
                      Testar snapshot obsoleto
                    </button>
                  </div>

                  <div className="subpanel" style={{ marginTop: '1.1rem' }}>
                    <p className="eyebrow">Recusa ou suspeita de irregularidade</p>
                    <p className="muted small">
                      Se você tem motivo para não confirmar (por exemplo, o titular está vivo ou há inconsistência), reporte a divergência para suspender imediatamente o processo (<code>DISPUTED</code>).
                    </p>
                    <label className="select-label" htmlFor="guardian-div-reason">Motivo da divergência</label>
                    <select
                      id="guardian-div-reason"
                      value={divReason}
                      onChange={e => setDivReason(e.target.value as GuardianDivergenceReason)}
                    >
                      <option value="HOLDER_ALIVE_SUSPECTED">Suspeita de titular vivo / evento incorreto</option>
                      <option value="DOCUMENT_INCONSISTENCY">Inconsistência na comunicação do evento</option>
                      <option value="BENEFICIARY_DISPUTE">Conflito familiar / disputa reportada</option>
                    </select>
                    <label className="select-label" htmlFor="guardian-div-desc">Descrição da divergência</label>
                    <input
                      id="guardian-div-desc"
                      className="text-input"
                      type="text"
                      value={divDesc}
                      placeholder="Ex.: Falei com o titular ontem; suspender imediatamente."
                      onChange={e => setDivDesc(e.target.value)}
                    />
                    <div className="actions">
                      <button
                        type="button"
                        className="button secondary"
                        disabled={busy || divDesc.trim().length < 5}
                        onClick={submitDivergence}
                      >
                        {busy ? 'Suspendendo…' : 'Reportar divergência e suspender caso'}
                      </button>
                    </div>
                  </div>
                </section>

                <section className="panel" aria-labelledby="guardians-list-title">
                  <h2 id="guardians-list-title">Guardiões atribuídos e progresso</h2>
                  <progress
                    max={caseDetail.eligible_guardians_count}
                    value={caseDetail.active_confirmations_count}
                    aria-label="Progresso de confirmações de guardiões distintos"
                  />
                  <ul className="guardian-list">
                    {caseDetail.guardians.map(item => (
                      <li key={`${item.person_id}:${item.assigned_revision}`}>
                        <div>
                          <strong>{item.display_name}</strong>
                          <span className="small muted">
                            ID canônico: <code>{item.person_id}</code> · rev. #{item.assigned_revision}
                          </span>
                        </div>
                        <span className={`badge ${item.confirmed_current_snapshot ? 'active' : 'badge-demo'}`}>
                          {item.status === 'REPLACED'
                            ? 'Substituído'
                            : item.confirmed_current_snapshot
                              ? 'Confirmado'
                              : 'Pendente'}
                        </span>
                      </li>
                    ))}
                  </ul>

                  <h3 className="subheading">Histórico de confirmações</h3>
                  {caseDetail.confirmations.length === 0 ? (
                    <p className="muted small">Nenhuma confirmação registrada até o momento.</p>
                  ) : (
                    <ul className="audit-list">
                      {caseDetail.confirmations.map(item => (
                        <li key={item.id}>
                          <strong>{item.display_name}</strong> ({item.credential_label}) ·{' '}
                          <code>{item.counts_toward_quorum ? 'CONTA NO QUÓRUM' : 'OBSOLETA / FORA DO QUÓRUM'}</code>
                          {' · '}snapshot <code>{item.snapshot_digest.slice(0, 10)}</code>
                          {item.note ? ` · "${item.note}"` : ''}
                        </li>
                      ))}
                    </ul>
                  )}
                </section>
              </div>
            </>
          )}
        </>
      )}
    </main>
  );
}
