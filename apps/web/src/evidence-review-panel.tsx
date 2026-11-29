'use client';

import { useState } from 'react';
import {
  buildReviewDraft,
  extractEvidence,
  reviewEvidence,
  splitHighlightedText,
} from './analyst-api';
import type {
  EvidenceItem,
  FailureSimulation,
  ReviewDecision,
  ReviewFieldDraft,
} from './analyst-api';
import { ErrorNotice } from './notice';
import styles from './console-workspace.module.css';

const extractionLabels: Record<EvidenceItem['extraction_status'], string> = {
  UPLOADED: 'Sem extração executada',
  EXTRACTED: 'Extração concluída',
  MANUAL_FALLBACK: 'Fallback manual (falha de extração)',
};

const originLabels: Record<EvidenceItem['origin_verification_status'], string> = {
  NOT_CONSULTED: 'Origem não consultada (sem cartório real)',
  SOURCE_VERIFIED: 'Origem verificada',
  SOURCE_REJECTED: 'Origem rejeitada',
};

const reviewLabels: Record<EvidenceItem['review_status'], string> = {
  PENDING: 'Parecer pendente',
  ACCEPTED: 'Evidência aceita',
  NEEDS_COMPLEMENT: 'Complemento solicitado',
  REJECTED: 'Evidência rejeitada',
};

const docTypeLabels: Record<EvidenceItem['document_type'], string> = {
  EVENT_NOTICE: 'Comunicação de evento',
  RELATIONSHIP: 'Prova de vínculo',
  CUSTODIAN_STATEMENT: 'Extrato de custódia (posição)',
  COMPLEMENTARY_PROOF: 'Complemento sintético',
};

export default function EvidenceReviewPanel({
  evidence,
  onUpdated,
}: {
  evidence: EvidenceItem;
  onUpdated: () => void;
}) {
  const [drafts, setDrafts] = useState<ReviewFieldDraft[]>(() => buildReviewDraft(evidence));
  const [reviewNote, setReviewNote] = useState(evidence.review_note ?? '');
  const [activeSpan, setActiveSpan] = useState<string | null>(
    () => evidence.extraction_payload?.fields[0]?.source_span ?? null,
  );
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const highlighted = splitHighlightedText(evidence.raw_content, activeSpan);
  const payload = evidence.extraction_payload;

  async function runExtraction(simulateFailure?: FailureSimulation) {
    if (busy) return;
    setBusy(true);
    setError(null);
    setFeedback(null);
    try {
      const updated = await extractEvidence(evidence.id, simulateFailure);
      setDrafts(buildReviewDraft(updated));
      setActiveSpan(updated.extraction_payload?.fields[0]?.source_span ?? null);
      setFeedback(
        updated.extraction_status === 'MANUAL_FALLBACK'
          ? 'Falha na extração registrada na telemetria operacional. Prossiga com conferência e preenchimento manual ao lado do original.'
          : 'Extração assistida concluída. Revise e confirme cada campo; a IA nunca aprova a evidência.',
      );
      onUpdated();
    } catch (problem) {
      setError(problem);
    } finally {
      setBusy(false);
    }
  }

  async function submitDecision(decision: ReviewDecision) {
    if (busy) return;
    setBusy(true);
    setError(null);
    setFeedback(null);
    try {
      const confirmedFields = drafts
        .filter(item => item.value.trim().length > 0)
        .map(item => ({
          name: item.name,
          label: item.label,
          value: item.value.trim(),
          source_span: item.sourceSpan,
          page: item.page,
        }));
      const result = await reviewEvidence(
        evidence.id,
        {
          expected_revision: evidence.revision,
          decision,
          confirmed_fields: confirmedFields,
          review_note: reviewNote.trim() || null,
        },
        crypto.randomUUID(),
      );
      setFeedback(
        result.evidences_verified_at
          ? `Parecer registrado (${reviewLabels[result.evidence.review_status]}). Todas as ${result.required_evidences} evidências obrigatórias foram aceitas; confira o estado do caso antes de avançar.`
          : `Parecer registrado (${reviewLabels[result.evidence.review_status]}). Progresso do dossiê: ${result.accepted_evidences} de ${result.required_evidences} evidências obrigatórias aceitas.`,
      );
      onUpdated();
    } catch (problem) {
      setError(problem);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="evidence-split">
      <section className={`panel doc-panel ${styles.original}`} aria-labelledby="doc-original-title">
        <div className="panel-top">
          <div>
            <p className="eyebrow">{docTypeLabels[evidence.document_type]} · {evidence.language.toUpperCase()}</p>
            <h2 id="doc-original-title">{evidence.title}</h2>
          </div>
          <span className="badge badge-demo">Original imutável</span>
        </div>

        <details className={styles.disclosure}>
          <summary>Origem e identificação do documento</summary>
          <dl className="meta-grid">
          <div><dt>Origem do arquivo</dt><dd>{evidence.source_label}</dd></div>
          <div><dt>Enviado por</dt><dd>{evidence.submitted_by_name}</dd></div>
          <div><dt>Verificação notarial / origem</dt><dd>{originLabels[evidence.origin_verification_status]}</dd></div>
          <div><dt>Resumo SHA-256</dt><dd><code>{evidence.content_digest.slice(0, 16)}…</code></dd></div>
          </dl>
        </details>

        {evidence.document_type === 'CUSTODIAN_STATEMENT' && (
          <p className="notice info-notice">
            Este extrato em inglês é evidência apenas da <strong>posição em cotas no exterior</strong>; não comprova vínculo familiar nem define a política aplicável isoladamente.
          </p>
        )}

        <pre className="doc-raw" aria-label="Conteúdo original do documento sintético" tabIndex={0}>
          {highlighted ? (
            <>
              {highlighted.before}
              <mark className="doc-highlight">{highlighted.match}</mark>
              {highlighted.after}
            </>
          ) : (
            evidence.raw_content
          )}
        </pre>

        {payload?.auxiliary_summary_pt && (
          <div className="notice info-notice">
            <strong>Resumo auxiliar (PT-BR)</strong>
            <p className="small">{payload.auxiliary_summary_pt}</p>
          </div>
        )}
      </section>

      <section className="panel review-panel" aria-labelledby="doc-review-title">
        <div className="panel-top">
          <div>
            <p className="eyebrow">Extração assistida e parecer humano</p>
            <h2 id="doc-review-title">Conferência do analista</h2>
          </div>
          <span className={`badge ${evidence.review_status === 'ACCEPTED' ? 'active' : 'badge-demo'}`}>
            {reviewLabels[evidence.review_status]}
          </span>
        </div>

        <div className="status-row">
          <span className="badge badge-demo">{extractionLabels[evidence.extraction_status]}</span>
          <span className="badge badge-demo">{originLabels[evidence.origin_verification_status]}</span>
        </div>

        <div className="actions">
          <button
            type="button"
            className="button secondary"
            disabled={busy}
            onClick={() => runExtraction()}
          >
            {busy ? 'Processando…' : 'Executar extração assistida'}
          </button>
          <button
            type="button"
            className="button secondary"
            disabled={busy}
            onClick={() => runExtraction('PROVIDER_TIMEOUT')}
          >
            Simular falha (fallback manual)
          </button>
        </div>

        {payload && (
          <p className="muted small event-detail">
            Modo: <strong>
              {payload.provider_mode === 'LLM'
                ? 'Anthropic Claude (LLM validado)'
                : payload.provider_mode === 'FIXTURE'
                  ? 'Fixture sintética determinística'
                  : 'Fallback manual'}
            </strong> · Modelo: <code>{payload.model_label}</code> · Prompt: <code>{payload.prompt_version}</code>
          </p>
        )}

        {payload && payload.inconsistencies.length > 0 && (
          <div className="notice warning-notice" role="status">
            <strong>Pendências / alertas identificados</strong>
            <ul className="alert-list">
              {payload.inconsistencies.map(item => <li key={item}>{item}</li>)}
            </ul>
          </div>
        )}

        {!evidence.can_current_actor_review && (
          <div className="notice error" role="alert">
            Segregação de funções ativa: o perfil atual ({evidence.submitted_by_name}) não pode aprovar ou rejeitar esta evidência. Entre como uma analista distinta (ex.: Clara Mendes ou Helena Prado) para registrar o parecer.
          </div>
        )}

        <div className="field-review-list">
          {drafts.map((field, index) => (
            <div className={`field-review-item ${field.needsConfirmation ? 'needs-check' : ''}`} key={field.name}>
              <div className="field-review-top">
                <label htmlFor={`field-${evidence.id}-${field.name}`}>{field.label}</label>
                {field.sourceSpan && (
                  <button
                    type="button"
                    className={`span-button ${activeSpan === field.sourceSpan ? 'span-active' : ''}`}
                    aria-pressed={activeSpan === field.sourceSpan}
                    onClick={() => setActiveSpan(field.sourceSpan)}
                  >
                    Destacar trecho (Pág. {field.page})
                  </button>
                )}
              </div>
              {field.originalValue && (
                <p className="muted small">Original extraído: <strong>{field.originalValue}</strong></p>
              )}
              <input
                id={`field-${evidence.id}-${field.name}`}
                className="text-input"
                type="text"
                value={field.value}
                placeholder="Informe ou corrija o valor conferido"
                onFocus={() => { if (field.sourceSpan) setActiveSpan(field.sourceSpan); }}
                onChange={event => {
                  const nextValue = event.target.value;
                  setDrafts(current => current.map((item, i) => (
                    i === index ? { ...item, value: nextValue, needsConfirmation: false } : item
                  )));
                }}
              />
              {field.note && <p className="muted small">{field.note}</p>}
            </div>
          ))}
        </div>

        <label className="select-label" htmlFor={`note-${evidence.id}`}>
          Nota do parecer (obrigatória para pedir complemento ou rejeitar)
        </label>
        <textarea
          id={`note-${evidence.id}`}
          className="text-area"
          rows={3}
          value={reviewNote}
          placeholder="Ex.: Data ambígua confirmada ao lado do extrato original em inglês."
          onChange={event => setReviewNote(event.target.value)}
        />

        {feedback && <p className="notice success" role="status">{feedback}</p>}
        <ErrorNotice error={error} />

        <div className="actions">
          <button
            type="button"
            className="button primary"
            disabled={busy}
            onClick={() => submitDecision('ACCEPTED')}
          >
            Confirmar e aceitar evidência
          </button>
          <button
            type="button"
            className="button secondary"
            disabled={busy}
            onClick={() => submitDecision('NEEDS_COMPLEMENT')}
          >
            Pedir complemento
          </button>
          <button
            type="button"
            className="button secondary"
            disabled={busy}
            onClick={() => submitDecision('REJECTED')}
          >
            Rejeitar evidência
          </button>
        </div>

        {evidence.reviewed_by_name && (
          <p className="muted small event-detail">
            Último parecer por <strong>{evidence.reviewed_by_name}</strong> (revisão {evidence.revision}).
          </p>
        )}

        {evidence.recent_telemetry.length > 0 && (
          <div className="telemetry-box">
            <p className="eyebrow">Telemetria operacional sanitizada (sem texto bruto nem PII)</p>
            <ul className="telemetry-list">
              {evidence.recent_telemetry.slice(0, 4).map(item => (
                <li key={item.id}>
                  <code>{item.outcome}</code> · {item.provider} · {item.prompt_version}
                  {item.failure_type ? ` · falha: ${item.failure_type}` : ''} · {item.duration_ms} ms
                  <span className="muted"> · ref {item.correlation_id.slice(0, 8)}</span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </section>
    </div>
  );
}
