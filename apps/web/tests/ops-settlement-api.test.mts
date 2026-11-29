import assert from 'node:assert/strict';
import test from 'node:test';
import { ApiError } from '../src/api.ts';
import { getOpsOverview } from '../src/ops-api.ts';
import { executeBeneficiarySettlement } from '../src/settlement-api.ts';

const reviewedQuote = {
  quote_digest: 'a'.repeat(64),
  quote_expires_at: '2026-11-29T20:10:00Z',
};

test('filtra visão operacional por organização e distingue fallback técnico de pendência de negócio', async t => {
  const fetch = t.mock.method(globalThis, 'fetch', async () =>
    Response.json({
      selected_organization_id: 'org_continuum_br',
      organizations: ['org_continuum_br'],
      privacy_boundary: 'Zero documento bruto ou PII.',
      dependencies: [
        { component: 'Blockchain', status: 'NOT_CONFIGURED', detail: 'Não configurada.' },
      ],
      aggregates: {
        window_label: 'Sessão atual',
        total_cases: 2,
        cases_by_status: { REVIEWING: 1, VERIFYING: 1 },
        total_extraction_runs: 1,
        fallback_runs: 1,
      },
      exceptions: [
        {
          id: 'ev-1',
          category: 'TECHNICAL_FALLBACK',
          organization_id: 'org_continuum_br',
          case_ref: '12345678',
          family_code: 'A',
          policy_id: 'A-SUCCESSION',
          last_state: 'DOCUMENT_EXTRACTION:FALLBACK_MANUAL',
          owner: 'Equipe Continuum · Plataforma',
          summary: 'Fallback acionado.',
          next_action: 'Verificar extrator.',
          correlation_id: 'corr-1',
          occurred_at: '2026-11-29T20:00:00Z',
        },
      ],
      recent_telemetry: [],
    }),
  );

  const data = await getOpsOverview('org_continuum_br');
  assert.equal(data.exceptions[0].category, 'TECHNICAL_FALLBACK');
  assert.equal(data.dependencies[0].status, 'NOT_CONFIGURED');
  const [path] = fetch.mock.calls[0].arguments;
  assert.equal(path, '/api/v1/demo/ops/overview?organization_id=org_continuum_br');
});

test('exige settlement_mode=SIMULATED_LEDGER e on_chain=false na liquidação simulada', async t => {
  const fetch = t.mock.method(globalThis, 'fetch', async () =>
    Response.json({
      order_id: 'ord-1',
      case_id: 'case-1',
      decision_id: 'dec-1',
      ...reviewedQuote,
      plan_version: 2,
      policy_id: 'A-SUCCESSION',
      policy_version: '1.0.0',
      kind: 'REDEMPTION',
      destination_label: 'Conta demo Pedro',
      units: 400,
      nav_per_unit: 10,
      holding_days: 45,
      lockup_days: 90,
      gross_amount: 4000,
      penalty_bps: 200,
      penalty_amount: 80,
      net_amount: 3920,
      currency: 'DEMO-USD',
      settlement_mode: 'SIMULATED_LEDGER',
      on_chain: false,
      receipt_label: 'Liquidação simulada',
      settled_at: '2026-11-29T20:05:00Z',
      ledger_entries: [],
    }),
  );

  const receipt = await executeBeneficiarySettlement(
    { kind: 'REDEMPTION', destination_label: 'Conta demo Pedro', ...reviewedQuote },
    'idem-1',
  );
  assert.equal(receipt.settlement_mode, 'SIMULATED_LEDGER');
  assert.equal(receipt.on_chain, false);
  assert.equal(receipt.net_amount, 3920);
  assert.equal(receipt.decision_id, 'dec-1');
  assert.equal(receipt.quote_digest, reviewedQuote.quote_digest);
  const [path, init] = fetch.mock.calls[0].arguments;
  assert.equal(path, '/api/v1/demo/beneficiary/settlement');
  assert.equal(new Headers(init?.headers).get('Idempotency-Key'), 'idem-1');
  assert.deepEqual(JSON.parse(String(init?.body)), {
    kind: 'REDEMPTION', destination_label: 'Conta demo Pedro', ...reviewedQuote,
  });
});

test('traduz bloqueio de caso não autorizado (409) e execução dupla (409)', async t => {
  const fetch = t.mock.method(globalThis, 'fetch', async () =>
    Response.json({ code: 'CASE_NOT_AUTHORIZED' }, { status: 409 }),
  );
  await assert.rejects(
    executeBeneficiarySettlement(
      { kind: 'PORTABILITY', destination_label: 'Conta demo', ...reviewedQuote },
      'k-1',
    ),
    (error: unknown) =>
      error instanceof ApiError && error.status === 409 && /não está autorizado/.test(error.message),
  );

  fetch.mock.mockImplementationOnce(async () =>
    Response.json({ code: 'ALLOCATION_ALREADY_SETTLED' }, { status: 409 }),
  );
  await assert.rejects(
    executeBeneficiarySettlement(
      { kind: 'PORTABILITY', destination_label: 'Conta demo', ...reviewedQuote },
      'k-2',
    ),
    (error: unknown) =>
      error instanceof ApiError && error.status === 409 && /já foi liquidada/.test(error.message),
  );
});
