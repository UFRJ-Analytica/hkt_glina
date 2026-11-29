import assert from 'node:assert/strict';
import test from 'node:test';
import {
  buildReviewDraft,
  extractEvidence,
  reviewEvidence,
  splitHighlightedText,
} from '../src/analyst-api.ts';
import { ApiError } from '../src/api.ts';
import { getBeneficiarySession } from '../src/succession-api.ts';

test('destaca o trecho exato no documento original sem alterar o texto', () => {
  const raw = 'Page 1\nHoldings quantity: 1,000 shares\nStatement date: 11/10/2026';
  const result = splitHighlightedText(raw, 'Statement date: 11/10/2026');
  assert.deepEqual(result, {
    before: 'Page 1\nHoldings quantity: 1,000 shares\n',
    match: 'Statement date: 11/10/2026',
    after: '',
  });
  assert.equal(splitHighlightedText(raw, 'trecho ausente'), null);
});

test('prepara campos manuais quando a extração entra em fallback manual', () => {
  const drafts = buildReviewDraft({
    document_type: 'CUSTODIAN_STATEMENT',
    extraction_payload: {
      document_type: 'CUSTODIAN_STATEMENT',
      provider_mode: 'MANUAL_FALLBACK',
      model_label: 'manual-fallback',
      prompt_version: 'doc-extract-v1.0',
      needs_review: true,
      auxiliary_summary_pt: null,
      fields: [],
      missing_fields: ['account_holder', 'statement_date'],
      inconsistencies: ['Extração assistida indisponível (PROVIDER_TIMEOUT).'],
      failure_type: 'PROVIDER_TIMEOUT',
    },
    confirmed_fields: null,
  });
  assert.equal(drafts.length, 6);
  assert.equal(drafts[0].name, 'account_holder');
  assert.equal(drafts[0].needsConfirmation, true);
});

test('trata erro 403 de segregação de funções ao revisar evidência enviada pela mesma pessoa', async t => {
  t.mock.method(globalThis, 'fetch', async () =>
    Response.json(
      { code: 'SEGREGATION_OF_DUTIES_VIOLATION', correlation_id: 'corr-1' },
      { status: 403 },
    ),
  );
  await assert.rejects(
    reviewEvidence(
      'ev-1',
      {
        expected_revision: 1,
        decision: 'ACCEPTED',
        confirmed_fields: [],
        review_note: null,
      },
      'req-1',
    ),
    (error: unknown) =>
      error instanceof ApiError
      && error.status === 403
      && error.correlationId === 'corr-1'
      && /Segregação de funções/.test(error.message),
  );
});

test('envia cabeçalho de demo e simulação de falha ao extrair evidência', async t => {
  const fetch = t.mock.method(globalThis, 'fetch', async () =>
    Response.json({
      id: 'ev-1',
      case_id: 'case-1',
      document_type: 'CUSTODIAN_STATEMENT',
      language: 'en',
      title: 'Foreign statement',
      source_label: 'Extrato EN',
      raw_content: 'Page 1\nAccount holder: Augusto Almeida',
      content_digest: 'abc123',
      submitted_by: 'custodian:northstar_ops',
      submitted_by_name: 'Northstar',
      submitted_at: '2026-11-29T18:00:00Z',
      extraction_status: 'MANUAL_FALLBACK',
      extraction_payload: {
        document_type: 'CUSTODIAN_STATEMENT',
        provider_mode: 'MANUAL_FALLBACK',
        model_label: 'manual-fallback',
        prompt_version: 'doc-extract-v1.0',
        needs_review: true,
        auxiliary_summary_pt: null,
        fields: [],
        missing_fields: ['account_holder'],
        inconsistencies: ['Fallback manual'],
        failure_type: 'PROVIDER_TIMEOUT',
      },
      origin_verification_status: 'NOT_CONSULTED',
      review_status: 'PENDING',
      confirmed_fields: null,
      review_note: null,
      reviewed_by: null,
      reviewed_by_name: null,
      reviewed_at: null,
      revision: 1,
      can_current_actor_review: true,
      recent_telemetry: [],
    }),
  );

  const item = await extractEvidence('ev-1', 'PROVIDER_TIMEOUT');
  assert.equal(item.extraction_status, 'MANUAL_FALLBACK');
  assert.equal(item.review_status, 'PENDING');
  const [path, init] = fetch.mock.calls[0].arguments;
  assert.equal(path, '/api/v1/demo/analyst/evidences/ev-1/extract');
  assert.equal(new Headers(init?.headers).get('X-Continuum-Demo'), '1');
  assert.deepEqual(JSON.parse(String(init?.body)), { simulate_failure: 'PROVIDER_TIMEOUT' });
});

test('interpreta sessão do beneficiário antes e depois da conferência documental', async t => {
  const fetch = t.mock.method(globalThis, 'fetch', async () =>
    Response.json({ status: 'IDENTITY_PENDING' }),
  );
  const pending = await getBeneficiarySession();
  assert.deepEqual(pending, { status: 'IDENTITY_PENDING' });

  fetch.mock.mockImplementationOnce(async () =>
    Response.json({
      status: 'VERIFIED',
      case_id: 'case-1',
      plan_version: 2,
      beneficiary: { id: 'pedro', name: 'Pedro' },
      allocation: {
        bps: 4000,
        units: 400,
        position_label: 'Cotas Continuum',
        custodian_location: 'Exterior (fictício)',
      },
      verification: {
        accepted_evidences: 3,
        required_evidences: 3,
        origin_status: 'NOT_CONSULTED',
      },
    }),
  );
  const verified = await getBeneficiarySession();
  assert.equal(verified?.status, 'VERIFIED');
  if (verified?.status === 'VERIFIED') {
    assert.equal(verified.allocation.bps, 4000);
    assert.equal(verified.allocation.units, 400);
  }
});
