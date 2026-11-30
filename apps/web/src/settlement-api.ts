import { z } from 'zod';
import { ApiError } from './api.ts';
import { caseStatusEnum } from './decision-api.ts';

export type SettlementKind = 'PORTABILITY' | 'REDEMPTION';

const quoteBindingSchema = z.object({
  quote_digest: z.string().regex(/^[0-9a-f]{64}$/),
  quote_expires_at: z.iso.datetime({ offset: true }),
});

const quoteSchema = z.object({
  kind: z.enum(['PORTABILITY', 'REDEMPTION']),
  quote_digest: quoteBindingSchema.shape.quote_digest.nullable(),
  quote_expires_at: quoteBindingSchema.shape.quote_expires_at.nullable(),
  units: z.number().int().positive(),
  nav_per_unit: z.number().int().positive(),
  holding_days: z.number().int().nonnegative(),
  lockup_days: z.number().int().nonnegative(),
  lockup_applies: z.boolean(),
  gross_amount: z.number().int().nonnegative(),
  penalty_bps: z.number().int().nonnegative(),
  penalty_amount: z.number().int().nonnegative(),
  net_amount: z.number().int().nonnegative(),
  currency: z.string().min(1),
  summary: z.string().min(1),
});

const ledgerEntrySchema = z.object({
  id: z.string().min(1),
  account_code: z.string().min(1),
  asset_code: z.string().min(1),
  delta: z.number().int(),
  balance_after: z.number().int(),
  created_at: z.string().min(1),
});

const receiptSchema = z.object({
  order_id: z.string().min(1),
  case_id: z.string().min(1),
  decision_id: z.string().min(1).nullable(),
  quote_digest: quoteBindingSchema.shape.quote_digest.nullable(),
  quote_expires_at: quoteBindingSchema.shape.quote_expires_at.nullable(),
  plan_version: z.number().int().positive(),
  policy_id: z.string().min(1),
  policy_version: z.string().min(1),
  kind: z.enum(['PORTABILITY', 'REDEMPTION']),
  destination_label: z.string().min(1),
  units: z.number().int().positive(),
  nav_per_unit: z.number().int().positive(),
  holding_days: z.number().int().nonnegative(),
  lockup_days: z.number().int().nonnegative(),
  gross_amount: z.number().int().nonnegative(),
  penalty_bps: z.number().int().nonnegative(),
  penalty_amount: z.number().int().nonnegative(),
  net_amount: z.number().int().nonnegative(),
  currency: z.string().min(1),
  settlement_mode: z.literal('SIMULATED_LEDGER'),
  on_chain: z.literal(false),
  receipt_label: z.string().min(1),
  settled_at: z.string().min(1),
  ledger_entries: z.array(ledgerEntrySchema),
  fx_market_wallet: z.string().nullable().optional(),
  fx_market_credited_usd_t_cents: z.number().int().nullable().optional(),
  fx_market_credited_cc_units: z.number().int().nullable().optional(),
});

const reasonSchema = z.object({
  code: z.string().min(1),
  rule_path: z.string().min(1),
  message: z.string().min(1),
  blocking: z.boolean(),
});

const settlementOverviewSchema = z.object({
  case_id: z.string().min(1),
  decision_id: z.string().min(1).nullable(),
  plan_version: z.number().int().positive(),
  case_status: caseStatusEnum,
  policy_id: z.string().min(1),
  policy_version: z.string().min(1),
  beneficiary_name: z.string().min(1),
  position_label: z.string().min(1),
  custodian_location: z.string().min(1),
  allocated_bps: z.number().int().positive(),
  allocated_units: z.number().int().positive(),
  stage: z.enum(['PREVIEW_NOT_AUTHORIZED', 'AUTHORIZED_READY', 'SETTLED_SIMULATED']),
  execution_allowed: z.boolean(),
  blocking_reasons: z.array(reasonSchema),
  challenge_remaining_seconds: z.number().int().nonnegative(),
  quotes: z.array(quoteSchema),
  receipt: receiptSchema.nullable(),
});

const problemSchema = z.object({
  code: z.string().optional(),
  message: z.string().optional(),
  correlation_id: z.string().optional(),
});

export type SettlementOverview = z.infer<typeof settlementOverviewSchema>;
export type SettlementReceipt = z.infer<typeof receiptSchema>;

const demoHeaders = { 'Content-Type': 'application/json', 'X-Continuum-Demo': '1' };

async function call(options?: RequestInit) {
  try {
    return await fetch('/api/v1/demo/beneficiary/settlement', {
      credentials: 'same-origin',
      cache: 'no-store',
      ...options,
    });
  } catch (error) {
    if (options?.signal?.aborted) throw error;
    throw new ApiError(0, 'Não foi possível conectar ao simulador de liquidação.');
  }
}

async function read<T>(response: Response, schema: z.ZodType<T>): Promise<T> {
  const payload: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const problem = problemSchema.safeParse(payload);
    const code = problem.data?.code;
    const message = code === 'CASE_NOT_AUTHORIZED'
      ? 'O caso ainda não está autorizado ou possui bloqueio ativo (guardiões, janela, contestação ou revogação). Nenhuma movimentação foi executada.'
      : code === 'ALLOCATION_ALREADY_SETTLED'
        ? 'Esta alocação já foi liquidada anteriormente na simulação; reenvios não movimentam saldo novamente.'
        : problem.data?.message || 'Não foi possível concluir a operação de liquidação simulada.';
    throw new ApiError(response.status, message, problem.data?.correlation_id);
  }
  const parsed = schema.safeParse(payload);
  if (!parsed.success) {
    throw new ApiError(0, 'Resposta inesperada do livro-razão de demonstração.');
  }
  return parsed.data;
}

export async function getBeneficiarySettlement(signal?: AbortSignal) {
  return read(await call({ signal }), settlementOverviewSchema);
}

export async function executeBeneficiarySettlement(
  payload: { kind: SettlementKind; destination_label: string } & z.infer<typeof quoteBindingSchema>,
  requestKey: string,
) {
  return read(
    await call({
      method: 'POST',
      headers: { ...demoHeaders, 'Idempotency-Key': requestKey },
      body: JSON.stringify(payload),
    }),
    receiptSchema,
  );
}
