import assert from 'node:assert/strict';
import test from 'node:test';
import { ApiError } from '../src/api.ts';
import {
  approveMinorRepresentation,
  explainCaseDecision,
  openContestation,
  resolveContestation,
} from '../src/decision-api.ts';

test('traduz bloqueio de recebimento direto por beneficiário menor (422)', async t => {
  t.mock.method(globalThis, 'fetch', async () =>
    Response.json({ code: 'DIRECT_MINOR_RECEIPT_PROHIBITED' }, { status: 422 }),
  );
  await assert.rejects(
    approveMinorRepresentation('case-b', {
      representative_name: 'Clara',
      direct_receipt_requested: true,
    }),
    (error: unknown) =>
      error instanceof ApiError
      && error.status === 422
      && /menor não pode receber diretamente/.test(error.message),
  );
});

test('traduz segregação de funções ao tentar resolver a própria contestação (403)', async t => {
  t.mock.method(globalThis, 'fetch', async () =>
    Response.json({ code: 'SEGREGATION_OF_DUTIES_VIOLATION' }, { status: 403 }),
  );
  await assert.rejects(
    resolveContestation('cont-1', {
      resolution: 'DISMISSED',
      resolution_note: 'Tentativa pela própria autora.',
    }),
    (error: unknown) =>
      error instanceof ApiError
      && error.status === 403
      && /quem abriu a contestação não pode resolvê-la/i.test(error.message),
  );
});

test('envia cabeçalho de demo e retorna estado DISPUTED ao abrir contestação', async t => {
  const fetch = t.mock.method(globalThis, 'fetch', async () =>
    Response.json({
      case_id: 'case-b',
      organization_id: 'org_continuum_br',
      family_code: 'B',
      holder_name: 'Helena Duarte',
      plan_version: 1,
      case_status: 'DISPUTED',
      structure_jurisdiction: 'A',
      beneficiary_jurisdiction: 'B',
      policy: null,
      evidences_accepted: 3,
      evidences_required: 3,
      distinct_guardians_confirmed: 2,
      guardian_threshold: 2,
      minor_protection: {
        has_minor: true,
        minor_beneficiary_name: 'Clara (menor · 30%)',
        direct_receipt_allowed: false,
        representative_required: true,
        representative_name: null,
        approved_by: null,
        approved_at: null,
      },
      analyst_final_review: {
        required_by_policy: true,
        approved: false,
        approved_by: null,
        approved_by_name: null,
        approved_at: null,
        note: null,
      },
      revoked: false,
      revoked_by: null,
      revoked_at: null,
      revocation_reason: null,
      contestations: [],
      decision: {
        policy_id: 'B-SUCCESSION',
        policy_version: '1.0.0',
        policy_digest: 'b'.repeat(64),
        fictional: true,
        outcome: 'BLOCKED',
        execution_allowed: false,
        reasons: [
          {
            code: 'ACTIVE_DISPUTE',
            rule_path: 'case.contestations',
            message: 'Contestação ativa suspende execução.',
            blocking: true,
          },
        ],
        next_steps: ['Resolver contestação com analista distinto.'],
        evaluated_at: '2026-11-29T19:00:00Z',
        challenge_until: null,
        challenge_remaining_seconds: 0,
      },
      audit_events: [],
    }),
  );

  const gov = await openContestation('case-b', {
    reason_code: 'MINOR_PROTECTION',
    description: 'Divergência sintética sobre poderes do representante.',
  });
  assert.equal(gov.case_status, 'DISPUTED');
  assert.equal(gov.decision.execution_allowed, false);
  const [path, init] = fetch.mock.calls[0].arguments;
  assert.equal(path, '/api/v1/demo/analyst/cases/case-b/contestations');
  assert.equal(new Headers(init?.headers).get('X-Continuum-Demo'), '1');
});

test('interpreta explicação assistida por Anthropic Claude sem alterar o outcome', async t => {
  const fetch = t.mock.method(globalThis, 'fetch', async () =>
    Response.json({
      provider_mode: 'LLM',
      provider: 'ANTHROPIC',
      model_label: 'claude-haiku-4-5-20251001',
      prompt_version: 'decision-explain-v1.0',
      policy_id: 'B-SUCCESSION',
      policy_version: '1.0.0',
      outcome: 'PENDING',
      summary_pt: 'Sob a regra fictícia B, falta revisão final de analista.',
      pending_items: ['ANALYST_APPROVAL_MISSING'],
      next_steps: ['Registrar revisão final.'],
      cited_rule_paths: ['policy.analyst_review_required'],
      fallback_used: false,
      failure_type: null,
      disclaimer: 'Explicação auxiliar; não altera o resultado determinístico.',
    }),
  );

  const result = await explainCaseDecision('case-b');
  assert.equal(result.provider_mode, 'LLM');
  assert.equal(result.provider, 'ANTHROPIC');
  assert.equal(result.outcome, 'PENDING');
  const [path, init] = fetch.mock.calls[0].arguments;
  assert.equal(path, '/api/v1/demo/analyst/cases/case-b/explain');
  assert.equal(new Headers(init?.headers).get('X-Continuum-Demo'), '1');
});
