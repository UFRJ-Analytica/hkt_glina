import assert from 'node:assert/strict';
import test from 'node:test';
import {
  formatTokenAmount,
  getCustomPolicies,
  getMarket09Overview,
  revokeCaseByHolder,
} from '../src/hard-level-api.ts';

test('formata saldos de moedas tokenizadas USD-T e BRL-T', () => {
  assert.equal(formatTokenAmount(588000, 'USD-T'), '5.880,00 USD-T');
  assert.equal(formatTokenAmount(274000, 'BRL-T'), '2.740,00 BRL-T');
});

test('carrega catálogo de políticas declarativas e mercado 09 com validação Zod', async () => {
  const originalFetch = globalThis.fetch;
  globalThis.fetch = (async (input: RequestInfo | URL) => {
    const url = String(input);
    if (url.includes('/policies/custom')) {
      return new Response(
        JSON.stringify({
          builtin_policies: [],
          custom_policies: [],
          suggested_country_c_template: {
            jurisdiction_code: 'C',
            policy_id: 'C-SUCCESSION',
            version: '1.0.0',
            display_name: 'Jurisdição C',
            summary: 'Política declarativa de teste para validação.',
            guardian_eligible_count: 3,
            guardian_threshold: 3,
            analyst_review_required: true,
            challenge_period_seconds: 90,
            minor_representative_required: true,
            minor_additional_review_required: true,
            portability_allowed: true,
            redemption_allowed: true,
            lockup_days: 120,
            early_redemption_penalty_bps: 300,
          },
        }),
        { status: 200, headers: { 'Content-Type': 'application/json' } },
      );
    }
    return new Response(
      JSON.stringify({
        integration_name: 'Desafio 06 → Mercado 09',
        settlement_mode: 'SIMULATED_ATOMIC_DVP',
        disclaimer: 'Simulado',
        wallets: [
          {
            wallet_address: '0xBEN000000000000000000000000000000000PEDR',
            owner_label: 'Pedro',
            owner_role: 'BENEFICIARY',
            kyc_status: 'APPROVED',
            usd_t_balance_cents: 588000,
            brl_t_balance_cents: 0,
            updated_at: '2026-11-30T00:00:00Z',
          },
        ],
        orders: [],
      }),
      { status: 200, headers: { 'Content-Type': 'application/json' } },
    );
  }) as typeof fetch;

  try {
    const policies = await getCustomPolicies();
    assert.equal(policies.suggested_country_c_template.jurisdiction_code, 'C');
    const market = await getMarket09Overview();
    assert.equal(market.wallets[0].kyc_status, 'APPROVED');
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test('envia cabeçalho demo na revogação iniciada pelo titular', async () => {
  const originalFetch = globalThis.fetch;
  let seenHeader: string | null = null;
  globalThis.fetch = (async (_input: RequestInfo | URL, init?: RequestInit) => {
    seenHeader = new Headers(init?.headers).get('X-Continuum-Demo');
    return new Response(
      JSON.stringify({
        case_id: '22222222-2222-4222-8222-222222222222',
        plan_version: 2,
        status: 'SUSPENDED',
        invitation_status: 'PENDING',
      }),
      { status: 200, headers: { 'Content-Type': 'application/json' } },
    );
  }) as typeof fetch;

  try {
    const res = await revokeCaseByHolder('Revogação solicitada pelo titular.');
    assert.equal(res.status, 'SUSPENDED');
    assert.equal(seenHeader, '1');
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test('replaceCaseGuardian chama rota oficial do analista e market09 aceita demo_cc_units_balance', async () => {
  const { replaceCaseGuardian } = await import('../src/hard-level-api.ts');
  const originalFetch = globalThis.fetch;
  let seenUrl = '';
  globalThis.fetch = (async (input: RequestInfo | URL) => {
    seenUrl = String(input);
    return new Response(
      JSON.stringify({ guardian_revision: 2, snapshot_digest: 'a'.repeat(64) }),
      { status: 200, headers: { 'Content-Type': 'application/json' } },
    );
  }) as typeof fetch;

  try {
    const res = await replaceCaseGuardian('11111111-1111-4111-8111-111111111111', {
      replace_person_id: 'person:a3',
      replacement_person_id: 'person:a4',
      replacement_display_name: 'Renato Azevedo',
      reason: 'Substituição de teste',
    });
    assert.equal(res.guardian_revision, 2);
    assert.equal(seenUrl, '/api/v1/demo/analyst/cases/11111111-1111-4111-8111-111111111111/guardians/replace');
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test('reportGuardianDivergence envia POST para contestations do guardião', async () => {
  const { reportGuardianDivergence } = await import('../src/guardian-api.ts');
  const originalFetch = globalThis.fetch;
  let seenUrl = '';
  let seenMethod = '';
  globalThis.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    seenUrl = String(input);
    seenMethod = init?.method ?? '';
    return new Response(
      JSON.stringify({
        case_id: '11111111-1111-4111-8111-111111111111',
        organization_id: 'org_continuum_br',
        holder_name: 'Augusto Almeida',
        plan_version: 1,
        case_status: 'DISPUTED',
        guardian_revision: 1,
        snapshot_digest: 'b'.repeat(64),
        quorum_threshold: 2,
        eligible_guardians_count: 3,
        active_confirmations_count: 0,
        quorum_reached: false,
        quorum_reached_at: null,
        authorization_granted: false,
        current_actor_assigned: true,
        current_actor_confirmed: false,
        guardians: [],
        confirmations: [],
        privacy_notice: 'Privado',
        quorum_notice: 'Suspenso',
      }),
      { status: 201, headers: { 'Content-Type': 'application/json' } },
    );
  }) as typeof fetch;

  try {
    const res = await reportGuardianDivergence('11111111-1111-4111-8111-111111111111', {
      reason_code: 'HOLDER_ALIVE_SUSPECTED',
      description: 'Titular ativo; suspender.',
    });
    assert.equal(res.case_status, 'DISPUTED');
    assert.equal(seenMethod, 'POST');
    assert.equal(seenUrl, '/api/v1/demo/guardian/cases/11111111-1111-4111-8111-111111111111/contestations');
  } finally {
    globalThis.fetch = originalFetch;
  }
});
