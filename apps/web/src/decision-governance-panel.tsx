'use client';

import { useEffect, useState } from 'react';
import {
  CASE_STATUS_LABELS,
  approveFinalReview,
  approveMinorRepresentation,
  evaluateCaseDecision,
  explainCaseDecision,
  fastForwardChallengeWindow,
  openContestation,
  resolveContestation,
  revokeCase,
} from './decision-api';
import type {
  CaseGovernance,
  ContestationReasonCode,
  DecisionExplanation,
  PolicyCatalog,
} from './decision-api';
import { ErrorNotice } from './notice';
import { replaceCaseGuardian } from './hard-level-api';
import styles from './console-workspace.module.css';

const outcomeLabels: Record<CaseGovernance['decision']['outcome'], string> = {
  PENDING: 'Pendente',
  BLOCKED: 'Bloqueado',
  AUTHORIZED: 'Autorizado (sem liquidação)',
};

export default function DecisionGovernancePanel({
  governance,
  catalog,
  onUpdated,
}: {
  governance: CaseGovernance;
  catalog: PolicyCatalog | null;
  onUpdated: (next: CaseGovernance) => void;
}) {
  const [repName, setRepName] = useState(
    governance.minor_protection.representative_name ?? 'Rafael Duarte (representante legal sintético)',
  );
  const [reviewNote, setReviewNote] = useState(
    governance.analyst_final_review.note ?? 'Requisitos da regra fictícia verificados; sem divergências pendentes.',
  );
  const [reasonCode, setReasonCode] = useState<ContestationReasonCode>('BENEFICIARY_DISPUTE');
  const [disputeDesc, setDisputeDesc] = useState('');
  const [replacePersonId, setReplacePersonId] = useState('person:a3');
  const [replaceReason, setReplaceReason] = useState('Guardião indisponível no prazo; substituição controlada para Renato Azevedo (A4).');
  const [resolutionNote, setResolutionNote] = useState('');
  const [revokeReason, setRevokeReason] = useState('');
  const [explanation, setExplanation] = useState<DecisionExplanation | null>(null);
  const [explainedAt, setExplainedAt] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [liveRemaining, setLiveRemaining] = useState(governance.decision.challenge_remaining_seconds);

  useEffect(() => {
    const computeRemaining = () => {
      if (!governance.decision.challenge_until) return 0;
      const ms = new Date(governance.decision.challenge_until).getTime() - Date.now();
      return Math.max(0, Math.ceil(ms / 1000));
    };
    setLiveRemaining(
      governance.decision.challenge_until
        ? computeRemaining()
        : governance.decision.challenge_remaining_seconds,
    );
    if (!governance.decision.challenge_until || governance.decision.challenge_remaining_seconds <= 0) {
      return;
    }
    const timer = window.setInterval(() => {
      const next = computeRemaining();
      setLiveRemaining(next);
      if (next <= 0) window.clearInterval(timer);
    }, 1000);
    return () => window.clearInterval(timer);
  }, [governance.decision.challenge_until, governance.decision.challenge_remaining_seconds]);

  async function requestExplanation() {
    if (busy) return;
    setBusy(true);
    setError(null);
    setFeedback(null);
    try {
      const result = await explainCaseDecision(governance.case_id);
      setExplanation(result);
      setExplainedAt(governance.decision.evaluated_at);
    } catch (problem) {
      setError(problem);
    } finally {
      setBusy(false);
    }
  }

  async function runAction(action: () => Promise<CaseGovernance>, successMessage: string) {
    if (busy) return;
    setBusy(true);
    setError(null);
    setFeedback(null);
    try {
      const next = await action();
      setExplanation(null);
      onUpdated(next);
      setFeedback(successMessage);
    } catch (problem) {
      setError(problem);
    } finally {
      setBusy(false);
    }
  }

  const { decision } = governance;

  return (
    <div className="governance-stack">
      <section className="panel" aria-labelledby="decision-title">
        <div className="panel-top">
          <div>
            <p className="eyebrow">
              Família {governance.family_code} · Jurisdições fictícias {governance.structure_jurisdiction}→{governance.beneficiary_jurisdiction} · Política {decision.policy_id} v{decision.policy_version}
            </p>
            <h2 id="decision-title">Parecer da política</h2>
          </div>
          <div className="status-row">
            <span className={`badge ${decision.outcome === 'AUTHORIZED' ? 'active' : 'badge-demo'}`}>
              {outcomeLabels[decision.outcome]}
            </span>
            <span className="badge badge-demo">{CASE_STATUS_LABELS[governance.case_status]}</span>
          </div>
        </div>

        <p className="muted small event-detail">
          Avaliação determinística das regras fictícias da demonstração.
        </p>

        <div className={`kpi-grid ${styles.gates}`}>
          <div className="kpi-card">
            <span className="eyebrow">Evidências</span>
            <strong>{governance.evidences_accepted} / {governance.evidences_required}</strong>
          </div>
          <div className="kpi-card">
            <span className="eyebrow">Guardiões distintos</span>
            <strong>{governance.distinct_guardians_confirmed} confirmados · mínimo {governance.guardian_threshold}</strong>
          </div>
          <div className="kpi-card">
            <span className="eyebrow">Revisão final analista</span>
            <strong>
              {!governance.analyst_final_review.required_by_policy
                ? 'Não exigida em A'
                : governance.analyst_final_review.approved
                  ? 'Aprovada'
                  : 'Pendente (exigida em B)'}
            </strong>
          </div>
          <div className="kpi-card">
            <span className="eyebrow">Janela de contestação</span>
            <strong>
              {decision.challenge_until
                ? liveRemaining > 0
                  ? `${liveRemaining} s restantes (ao vivo)`
                  : 'Prazo encerrado'
                : 'Não iniciada'}
            </strong>
          </div>
        </div>

        {decision.reasons.length > 0 ? (
          <div className={`notice ${decision.outcome === 'BLOCKED' ? 'error' : 'warning-notice'}`} role="status">
            <strong>O que o parecer identificou ({decision.reasons.length})</strong>
            <ul className="alert-list">
              {decision.reasons.map(reason => (
                <li key={reason.code}>
                  {reason.message}
                </li>
              ))}
            </ul>
          </div>
        ) : decision.execution_allowed ? (
          <p className="notice success" role="status">Execução autorizada para simulação. Este parecer não registra movimentação de cotas.</p>
        ) : null}

        <details className={styles.disclosure}>
          <summary>Próximos passos e referências da regra</summary>
          <ul className="alert-list">
            {decision.next_steps.map(step => <li key={step}>{step}</li>)}
          </ul>
          <p className="muted small">Hash da regra: <code>{decision.policy_digest}</code></p>
          {decision.reasons.length > 0 && <ul className="alert-list">{decision.reasons.map(reason => (
            <li key={reason.code}><code>{reason.code}</code> · <code>{reason.rule_path}</code></li>
          ))}</ul>}
        </details>

        {feedback && <p className="notice success" role="status">{feedback}</p>}
        <ErrorNotice error={error} />

        <div className="actions">
          <button
            type="button"
            className="button primary"
            disabled={busy}
            onClick={() => runAction(
              () => evaluateCaseDecision(governance.case_id),
              'Avaliação determinística atualizada e registrada no histórico.',
            )}
          >
            {busy ? 'Avaliando…' : 'Reavaliar política e janela agora'}
          </button>
          {decision.challenge_until && liveRemaining > 0 && !governance.revoked && governance.case_status !== 'DISPUTED' && (
            <button
              type="button"
              className="button secondary"
              disabled={busy}
              onClick={() => runAction(
                () => fastForwardChallengeWindow(governance.case_id),
                'Janela de contestação avançada em modo demonstração (evento auditado DEMO_WINDOW_FAST_FORWARD) e política reavaliada.',
              )}
            >
              {busy ? 'Avançando…' : 'Avançar janela de contestação (Simulação Demo)'}
            </button>
          )}
          <button
            type="button"
            className="button secondary"
            disabled={busy}
            onClick={requestExplanation}
          >
            {busy ? 'Aguarde…' : 'Gerar explicação assistida'}
          </button>
        </div>

        {explanation && explainedAt === decision.evaluated_at && (
          <div className="subpanel" role="status">
            <div className="panel-top">
              <div>
                <p className="eyebrow">
                  Explicação assistida · {explanation.provider_mode === 'LLM' ? 'Anthropic Claude' : 'Fallback determinístico'}
                </p>
                <p className="muted small">
                  Modelo: <code>{explanation.model_label}</code> · Prompt: <code>{explanation.prompt_version}</code>
                  {explanation.failure_type ? ` · Fallback por ${explanation.failure_type}` : ''}
                </p>
              </div>
              <span className="badge badge-demo">Parecer mantido: {outcomeLabels[explanation.outcome]}</span>
            </div>
            <p className="event-detail">{explanation.summary_pt}</p>
            {explanation.pending_items.length > 0 && (
              <ul className="alert-list">
                {explanation.pending_items.map(item => <li key={item}>{item}</li>)}
              </ul>
            )}
            <p className="muted small event-detail">
              Regras citadas e validadas: {explanation.cited_rule_paths.map(path => <code key={path} style={{ marginRight: '.4rem' }}>{path}</code>)}
            </p>
            <p className="muted small">{explanation.disclaimer}</p>
          </div>
        )}
      </section>

      <div className="evidence-split">
        <section className="panel" aria-labelledby="analyst-actions-title">
          <h2 id="analyst-actions-title">Revisão institucional e proteção de menor</h2>

          {governance.minor_protection.has_minor ? (
            <div className="subpanel">
              <p className="eyebrow">Beneficiário menor · {governance.minor_protection.minor_beneficiary_name}</p>
              <p className="muted small">
                Regra fictícia proíbe recebimento direto por menor. Informe um representante legal elegível para revisão adicional.
              </p>
              <label className="select-label" htmlFor="minor-rep-input">Representante legal elegível (sintético)</label>
              <input
                id="minor-rep-input"
                className="text-input"
                type="text"
                value={repName}
                onChange={event => setRepName(event.target.value)}
              />
              <div className="actions">
                <button
                  type="button"
                  className="button primary"
                  disabled={busy || repName.trim().length < 3}
                  onClick={() => runAction(
                    () => approveMinorRepresentation(governance.case_id, {
                      representative_name: repName.trim(),
                      direct_receipt_requested: false,
                    }),
                    'Representação do menor aprovada e auditada.',
                  )}
                >
                  Aprovar representante do menor
                </button>
                <button
                  type="button"
                  className="button secondary"
                  disabled={busy}
                  onClick={() => runAction(
                    () => approveMinorRepresentation(governance.case_id, {
                      representative_name: repName.trim() || 'Clara',
                      direct_receipt_requested: true,
                    }),
                    '',
                  )}
                >
                  Testar recebimento direto (bloqueio)
                </button>
              </div>
              {governance.minor_protection.approved_at && (
                <p className="muted small event-detail">
                  Representante aprovado: <strong>{governance.minor_protection.representative_name}</strong> ({governance.minor_protection.approved_by}).
                </p>
              )}
            </div>
          ) : (
            <p className="muted small">Este caso não possui beneficiário menor.</p>
          )}

          <div className="subpanel">
            <p className="eyebrow">Revisão final do analista ({governance.analyst_final_review.required_by_policy ? 'Obrigatória na regra B' : 'Opcional na regra A'})</p>
            <label className="select-label" htmlFor="final-review-note">Parecer institucional</label>
            <textarea
              id="final-review-note"
              className="text-area"
              rows={2}
              value={reviewNote}
              onChange={event => setReviewNote(event.target.value)}
            />
            <div className="actions">
              <button
                type="button"
                className="button primary"
                disabled={busy || reviewNote.trim().length < 5 || governance.revoked}
                onClick={() => runAction(
                  () => approveFinalReview(governance.case_id, reviewNote.trim()),
                  'Revisão final do analista registrada; política reavaliada.',
                )}
              >
                Registrar revisão final do analista
              </button>
            </div>
            {governance.analyst_final_review.approved_by_name && (
              <p className="muted small event-detail">
                Aprovada por <strong>{governance.analyst_final_review.approved_by_name}</strong>.
              </p>
            )}
          </div>
        </section>

        <section className="panel" aria-labelledby="dispute-revoke-title">
          <h2 id="dispute-revoke-title">Contestação e revogação (bloqueio de execução)</h2>
          <p className="muted small">
            Qualquer contestação aberta ou revogação posterior ao evento suspende imediatamente a autorização pendente. Quem abre uma contestação não pode resolvê-la.
          </p>

          <div className="subpanel">
            <p className="eyebrow">Abrir contestação sintética</p>
            <label className="select-label" htmlFor="dispute-reason">Motivo</label>
            <select
              id="dispute-reason"
              value={reasonCode}
              onChange={event => setReasonCode(event.target.value as ContestationReasonCode)}
            >
              <option value="BENEFICIARY_DISPUTE">Disputa entre beneficiários</option>
              <option value="DOCUMENT_INCONSISTENCY">Inconsistência documental</option>
              <option value="JURISDICTION_CONFLICT">Conflito de jurisdição fictícia</option>
              <option value="MINOR_PROTECTION">Proteção de menor / representante</option>
            </select>
            <label className="select-label" htmlFor="dispute-desc">Descrição</label>
            <textarea
              id="dispute-desc"
              className="text-area"
              rows={2}
              value={disputeDesc}
              placeholder="Ex.: Pedido de suspensão para conferência adicional de vínculo."
              onChange={event => setDisputeDesc(event.target.value)}
            />
            <div className="actions">
              <button
                type="button"
                className="button secondary"
                disabled={busy || disputeDesc.trim().length < 5}
                onClick={() => runAction(
                  async () => {
                    const updated = await openContestation(governance.case_id, {
                      reason_code: reasonCode,
                      description: disputeDesc.trim(),
                    });
                    setDisputeDesc('');
                    return updated;
                  },
                  'Contestação registrada; execução pendente suspensa (DISPUTED).',
                )}
              >
                Abrir contestação e suspender
              </button>
            </div>
          </div>

          {governance.contestations.length > 0 && (
            <div className="subpanel">
              <p className="eyebrow">Contestações do caso ({governance.contestations.length})</p>
              <label className="select-label" htmlFor="resolution-note">Justificativa de resolução (para analista distinto)</label>
              <input
                id="resolution-note"
                className="text-input"
                type="text"
                value={resolutionNote}
                placeholder="Ex.: Contestação analisada e improcedente após conferência."
                onChange={event => setResolutionNote(event.target.value)}
              />
              <ul className="guardian-list">
                {governance.contestations.map(item => (
                  <li key={item.id}>
                    <div>
                      <strong>{item.reason_code} · {item.status}</strong>
                      <span className="small muted">Aberta por {item.opened_by_name}: {item.description}</span>
                      {item.resolution_note && (
                        <span className="small muted">Resolvida por {item.resolved_by_name}: {item.resolution_note}</span>
                      )}
                    </div>
                    {item.status === 'OPEN' && (
                      <div className="actions">
                        <button
                          type="button"
                          className="button secondary compact-btn"
                          disabled={busy || resolutionNote.trim().length < 5}
                          onClick={() => runAction(
                            async () => {
                              const updated = await resolveContestation(item.id, {
                                resolution: 'DISMISSED',
                                resolution_note: resolutionNote.trim(),
                              });
                              setResolutionNote('');
                              return updated;
                            },
                            'Contestação julgada improcedente; janela reiniciada.',
                          )}
                        >
                          Julgar improcedente
                        </button>
                        <button
                          type="button"
                          className="button secondary compact-btn"
                          disabled={busy || resolutionNote.trim().length < 5}
                          onClick={() => runAction(
                            async () => {
                              const updated = await resolveContestation(item.id, {
                                resolution: 'UPHELD',
                                resolution_note: resolutionNote.trim(),
                              });
                              setResolutionNote('');
                              return updated;
                            },
                            'Contestação julgada procedente; caso mantido bloqueado.',
                          )}
                        >
                          Manter bloqueado
                        </button>
                      </div>
                    )}
                  </li>
                ))}
              </ul>
            </div>
          )}

          <div className="subpanel">
            <p className="eyebrow">Revogação posterior ao evento</p>
            {governance.revoked ? (
              <p className="notice error">
                Revogado por <strong>{governance.revoked_by}</strong>: {governance.revocation_reason}
              </p>
            ) : (
              <>
                <label className="select-label" htmlFor="revoke-reason">Motivo da revogação</label>
                <input
                  id="revoke-reason"
                  className="text-input"
                  type="text"
                  value={revokeReason}
                  placeholder="Ex.: Pedido autenticado de revogação após abertura do caso."
                  onChange={event => setRevokeReason(event.target.value)}
                />
                <div className="actions">
                  <button
                    type="button"
                    className="button secondary"
                    disabled={busy || revokeReason.trim().length < 5}
                    onClick={() => runAction(
                      async () => {
                        const updated = await revokeCase(governance.case_id, revokeReason.trim());
                        setRevokeReason('');
                        return updated;
                      },
                      'Revogação registrada; execução suspensa (SUSPENDED).',
                    )}
                  >
                    Registrar revogação e suspender caso
                  </button>
                </div>
              </>
            )}
          </div>

          <div className="subpanel">
            <p className="eyebrow">Substituição de guardião (Nível Difícil)</p>
            <p className="muted small">
              Substitui um guardião elegível pelo substituto A4 (Renato Azevedo), incrementa a revisão do snapshot e invalida confirmações antigas.
            </p>
            <label className="select-label" htmlFor="replace-guardian-select">Guardião a substituir</label>
            <select
              id="replace-guardian-select"
              value={replacePersonId}
              onChange={event => setReplacePersonId(event.target.value)}
            >
              <option value="person:a1">Beatriz Nogueira · Guardiã A1</option>
              <option value="person:a2">Eduardo Ramos · Guardião A2</option>
              <option value="person:a3">Patrícia Lopes · Guardiã A3</option>
            </select>
            <label className="select-label" htmlFor="replace-guardian-reason">Justificativa da substituição</label>
            <input
              id="replace-guardian-reason"
              className="text-input"
              type="text"
              value={replaceReason}
              onChange={event => setReplaceReason(event.target.value)}
            />
            <div className="actions">
              <button
                type="button"
                className="button secondary"
                disabled={busy || replaceReason.trim().length < 5}
                onClick={() => runAction(
                  async () => {
                    await replaceCaseGuardian(governance.case_id, {
                      replace_person_id: replacePersonId,
                      replacement_person_id: 'person:a4',
                      replacement_display_name: 'Renato Azevedo · Guardião substituto A4',
                      reason: replaceReason.trim(),
                    });
                    return evaluateCaseDecision(governance.case_id);
                  },
                  'Guardião substituído com sucesso (A4 ativo) e snapshot atualizado; política reavaliada.',
                )}
              >
                Substituir por guardião A4 (Renato Azevedo)
              </button>
            </div>
          </div>
        </section>
      </div>

      {catalog && (
        <details className={`panel ${styles.disclosurePanel}`}>
          <summary>Comparar regras fictícias A e B</summary>
          <p className="muted small">{catalog.fictional_disclaimer}</p>
          <table className="comparison">
            <thead>
              <tr>
                <th scope="col">Critério fictício</th>
                {catalog.policies.map(policy => (
                  <th key={policy.policy_id} scope="col">{policy.display_name}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              <tr>
                <th scope="row">Guardiões distintos</th>
                {catalog.policies.map(p => <td key={p.policy_id}>{p.guardian_threshold} de {p.guardian_eligible_count}</td>)}
              </tr>
              <tr>
                <th scope="row">Revisão final de analista</th>
                {catalog.policies.map(p => <td key={p.policy_id}>{p.analyst_review_required ? 'Obrigatória' : 'Não obrigatória'}</td>)}
              </tr>
              <tr>
                <th scope="row">Janela de contestação (demo)</th>
                {catalog.policies.map(p => <td key={p.policy_id}>{p.challenge_period_seconds} s</td>)}
              </tr>
              <tr>
                <th scope="row">Menor / recebimento direto</th>
                {catalog.policies.map(p => (
                  <td key={p.policy_id}>
                    {p.minor.direct_receipt_allowed ? 'Permitido' : 'Proibido (exige representante)'}
                  </td>
                ))}
              </tr>
              <tr>
                <th scope="row">Carência e penalidade simulada</th>
                {catalog.policies.map(p => (
                  <td key={p.policy_id}>{p.settlement.lockup_days} dias · {p.settlement.early_redemption_penalty_bps / 100}%</td>
                ))}
              </tr>
            </tbody>
          </table>
        </details>
      )}

      <details className={`panel ${styles.disclosurePanel}`}>
        <summary>Auditoria privada do caso <span className={styles.count}>{governance.audit_events.length}</span></summary>
        <p className="muted small">
          Acesso institucional controlado: registra ator, papel, ação, transição de estado, versão da política e instante UTC sem dados pessoais reais.
        </p>
        <div className={styles.tableScroll} role="region" aria-label="Eventos da auditoria privada" tabIndex={0}>
        <table className="comparison">
          <thead>
            <tr>
              <th scope="col">Instante (UTC)</th>
              <th scope="col">Ator / Papel</th>
              <th scope="col">Ação</th>
              <th scope="col">Estado</th>
              <th scope="col">Política</th>
            </tr>
          </thead>
          <tbody>
            {governance.audit_events.map(item => (
              <tr key={item.id}>
                <td><code>{item.created_at.slice(0, 19).replace('T', ' ')}</code></td>
                <td>{item.actor_id} ({item.actor_role})</td>
                <td><strong>{item.action}</strong></td>
                <td><code>{item.previous_state} → {item.new_state}</code></td>
                <td><code>{item.policy_version}</code></td>
              </tr>
            ))}
          </tbody>
        </table>
        </div>
      </details>
    </div>
  );
}
