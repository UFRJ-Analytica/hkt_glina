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
