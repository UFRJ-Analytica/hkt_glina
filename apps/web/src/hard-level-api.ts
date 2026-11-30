import { z } from 'zod';
import { ApiError } from './api.ts';

const minorRuleSchema = z.object({
  representative_required: z.boolean(),
  additional_review_required: z.boolean(),
  direct_receipt_allowed: z.boolean(),
});

const settlementRuleSchema = z.object({
  portability_allowed: z.boolean(),
  redemption_allowed: z.boolean(),
  lockup_days: z.number().int(),
  early_redemption_penalty_bps: z.number().int(),
});

const policyDefinitionSchema = z.object({
  schema_version: z.number().int().default(1),
  policy_id: z.string(),
  version: z.string(),
  fictional: z.literal(true),
  display_name: z.string(),
  summary: z.string(),
  required_evidence: z.array(z.string()),
  guardian_eligible_count: z.number().int(),
  guardian_threshold: z.number().int(),
  distinct_persons: z.literal(true),
  analyst_review_required: z.boolean(),
  challenge_period_seconds: z.number().int(),
  minor: minorRuleSchema,
  settlement: settlementRuleSchema,
  digest: z.string(),
});

const customPolicyRecordSchema = z.object({
  id: z.uuid().nullable(),
  source: z.string(),
  jurisdiction_code: z.string(),
  policy: policyDefinitionSchema,
  created_by: z.string(),
  created_at: z.string().nullable(),
});

const createPolicyTemplateSchema = z.object({
  jurisdiction_code: z.string(),
  policy_id: z.string(),
  version: z.string(),
  display_name: z.string(),
  summary: z.string(),
  guardian_eligible_count: z.number().int(),
  guardian_threshold: z.number().int(),
  analyst_review_required: z.boolean(),
  challenge_period_seconds: z.number().int(),
  minor_representative_required: z.boolean(),
  minor_additional_review_required: z.boolean(),
  portability_allowed: z.boolean(),
  redemption_allowed: z.boolean(),
  lockup_days: z.number().int(),
  early_redemption_penalty_bps: z.number().int(),
});

const customPolicyCatalogSchema = z.object({
  builtin_policies: z.array(customPolicyRecordSchema),
  custom_policies: z.array(customPolicyRecordSchema),
  suggested_country_c_template: createPolicyTemplateSchema,
});

export type CustomPolicyCatalog = z.infer<typeof customPolicyCatalogSchema>;
export type CreateCustomPolicyInput = z.infer<typeof createPolicyTemplateSchema>;

const simulationComparisonSchema = z.object({
  target_policy_id: z.string(),
  evaluated_at: z.string(),
  comparisons: z.array(
    z.object({
      policy_id: z.string(),
      version: z.string(),
      display_name: z.string(),
      source: z.string(),
      outcome: z.enum(['PENDING', 'BLOCKED', 'AUTHORIZED']),
      execution_allowed: z.boolean(),
      recommended_case_status: z.string(),
      reasons: z.array(
        z.object({
          code: z.string(),
          rule_path: z.string(),
          message: z.string(),
          blocking: z.boolean(),
        }),
      ),
      next_steps: z.array(z.string()),
      penalty_bps: z.number().int(),
      lockup_days: z.number().int(),
      challenge_period_seconds: z.number().int(),
    }),
  ),
});

export type PolicySimulationComparison = z.infer<typeof simulationComparisonSchema>;

const fxWalletSchema = z.object({
  wallet_address: z.string(),
  owner_label: z.string(),
  owner_role: z.string(),
  kyc_status: z.enum(['APPROVED', 'PENDING', 'BLOCKED']),
  usd_t_balance_cents: z.number().int(),
  brl_t_balance_cents: z.number().int(),
  demo_cc_units_balance: z.number().int().optional().default(0),
  updated_at: z.string(),
});

const economicScenarioSchema = z.object({
  code: z.enum(['PORTABILITY', 'REDEMPTION_MARKET09', 'REDEMPTION_RETAIL_BENCHMARK']),
  label: z.string(),
  early_redemption_penalty_bps: z.number().int(),
  penalty_usd_t_cents: z.number().int(),
  fx_spread_bps: z.number().int(),
  effective_rate_brl_per_usd: z.number(),
  net_output_label: z.string(),
  net_brl_t_equivalent_cents: z.number().int(),
  total_friction_bps: z.number().int(),
  rationale: z.string(),
});

const economicComparisonSchema = z.object({
  reference_units: z.number().int(),
  nav_usd_t_per_unit: z.number().int(),
  gross_usd_t_cents: z.number().int(),
  screen_rate_brl_per_usd: z.number(),
  market09_rate_brl_per_usd: z.number(),
  early_redemption_penalty_bps: z.number().int(),
  savings_market09_vs_retail_brl_cents: z.number().int(),
  scenarios: z.array(economicScenarioSchema),
  methodology_note: z.string(),
});

const fxTransferSchema = z.object({
  id: z.uuid(),
  order_id: z.uuid(),
  wallet_address: z.string(),
  currency: z.string(),
  delta_cents: z.number().int(),
  balance_after_cents: z.number().int(),
  created_at: z.string(),
});

const fxOrderSchema = z.object({
  id: z.uuid(),
  source_settlement_order_id: z.uuid().nullable(),
  maker_wallet: z.string(),
  taker_wallet: z.string().nullable(),
  sell_currency: z.string(),
  buy_currency: z.string(),
  sell_amount_cents: z.number().int(),
  rate_bps: z.number().int(),
  buy_amount_cents: z.number().int(),
  status: z.enum(['OPEN_OFFER', 'PROPOSED', 'SETTLED', 'REJECTED_UNAPPROVED']),
  atomic_tx_hash: z.string().nullable(),
  created_at: z.string(),
  settled_at: z.string().nullable(),
  transfers: z.array(fxTransferSchema),
});

const fxMarketOverviewSchema = z.object({
  integration_name: z.string(),
  settlement_mode: z.literal('SIMULATED_ATOMIC_DVP'),
  disclaimer: z.string(),
  wallets: z.array(fxWalletSchema),
  orders: z.array(fxOrderSchema),
  economic_comparison: economicComparisonSchema.nullable().optional(),
});

export type FxMarketOverview = z.infer<typeof fxMarketOverviewSchema>;
export type FxOrder = z.infer<typeof fxOrderSchema>;

const holderRevokeResponseSchema = z.object({
  case_id: z.uuid(),
  plan_version: z.number().int(),
  status: z.string(),
  invitation_status: z.enum(['PENDING', 'REDEEMED', 'EXPIRED']),
});

const problemSchema = z.object({
  code: z.string().optional(),
  message: z.string().optional(),
  correlation_id: z.string().optional(),
});

async function fetchHard<T>(path: string, schema: z.ZodType<T>, options?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api/v1${path}`, { credentials: 'same-origin', cache: 'no-store', ...options });
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') throw error;
    throw new ApiError(0, 'Não foi possível conectar ao serviço da demonstração.');
  }
  const payload: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const problem = problemSchema.safeParse(payload);
    throw new ApiError(
      response.status,
      problem.data?.message || `Operação rejeitada (${response.status}).`,
      problem.data?.correlation_id,
    );
  }
  const parsed = schema.safeParse(payload);
  if (!parsed.success) {
    throw new ApiError(0, 'Resposta inesperada do servidor para esta operação.');
  }
  return parsed.data;
}

export function getCustomPolicies(signal?: AbortSignal) {
  return fetchHard('/demo/policies/custom', customPolicyCatalogSchema, { signal });
}

export function createCustomPolicy(input: CreateCustomPolicyInput) {
  return fetchHard('/demo/policies/custom', customPolicyRecordSchema, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-Continuum-Demo': '1' },
    body: JSON.stringify(input),
  });
}

export function simulateCustomPolicy(input: {
  policy_id: string;
  version: string;
  evidences_accepted: number;
  distinct_guardians_confirmed: number;
  analyst_review_approved: boolean;
  has_minor: boolean;
  minor_representative_approved: boolean;
  open_contestations: number;
  plan_revoked: boolean;
  challenge_window_elapsed: boolean;
}) {
  return fetchHard('/demo/policies/custom/simulate', simulationComparisonSchema, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-Continuum-Demo': '1' },
    body: JSON.stringify(input),
  });
}

const openedCustomCaseSchema = z.object({
  case_id: z.uuid(),
  jurisdiction_code: z.string(),
  policy_id: z.string(),
  policy_version: z.string(),
  holder_name: z.string(),
  case_status: z.string(),
  outcome: z.enum(['PENDING', 'BLOCKED', 'AUTHORIZED']),
  reasons: z.array(
    z.object({
      code: z.string(),
      rule_path: z.string(),
      message: z.string(),
      blocking: z.boolean(),
    }),
  ),
});

export type OpenedCustomCase = z.infer<typeof openedCustomCaseSchema>;

export function openCustomPolicyCase(policyId: string, version: string) {
  return fetchHard('/demo/policies/custom/open-case', openedCustomCaseSchema, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-Continuum-Demo': '1' },
    body: JSON.stringify({ policy_id: policyId, version }),
  });
}

export function getMarket09Overview(signal?: AbortSignal) {
  return fetchHard('/demo/market09/overview', fxMarketOverviewSchema, { signal });
}

export function createMarket09Offer(input: {
  maker_wallet: string;
  sell_amount_usd_t: number;
  rate_brl_per_usd: number;
}) {
  return fetchHard('/demo/market09/offers', fxOrderSchema, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-Continuum-Demo': '1' },
    body: JSON.stringify(input),
  });
}

export function proposeMarket09Match(
  orderId: string,
  input: { taker_wallet: string; proposed_rate_brl_per_usd: number },
) {
  return fetchHard(`/demo/market09/offers/${orderId}/propose`, fxOrderSchema, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-Continuum-Demo': '1' },
    body: JSON.stringify(input),
  });
}

export function settleMarket09Order(orderId: string, idempotencyKey?: string) {
  return fetchHard(`/demo/market09/offers/${orderId}/settle`, fxOrderSchema, {
    method: 'POST',
    headers: {
      'X-Continuum-Demo': '1',
      ...(idempotencyKey ? { 'Idempotency-Key': idempotencyKey } : {}),
    },
  });
}

export function revokeCaseByHolder(reason: string) {
  return fetchHard('/demo/succession-event/revoke', holderRevokeResponseSchema, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-Continuum-Demo': '1' },
    body: JSON.stringify({ reason }),
  });
}

export async function replaceCaseGuardian(
  caseId: string,
  input: {
    replace_person_id: string;
    replacement_person_id: string;
    replacement_display_name: string;
    reason: string;
  },
): Promise<{ guardian_revision: number; snapshot_digest: string }> {
  const response = await fetch(`/api/v1/demo/analyst/cases/${caseId}/guardians/replace`, {
    method: 'POST',
    credentials: 'same-origin',
    cache: 'no-store',
    headers: { 'Content-Type': 'application/json', 'X-Continuum-Demo': '1' },
    body: JSON.stringify(input),
  });
  const payload: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const problem = problemSchema.safeParse(payload);
    throw new ApiError(
      response.status,
      problem.data?.message || 'Não foi possível substituir o guardião.',
      problem.data?.correlation_id,
    );
  }
  const parsed = z
    .object({ guardian_revision: z.number().int(), snapshot_digest: z.string() })
    .safeParse(payload);
  if (!parsed.success) {
    throw new ApiError(0, 'Resposta inesperada ao substituir o guardião.');
  }
  return parsed.data;
}

export function formatTokenAmount(cents: number, symbol: 'USD-T' | 'BRL-T'): string {
  const value = (cents / 100).toLocaleString('pt-BR', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
  return `${value} ${symbol}`;
}
