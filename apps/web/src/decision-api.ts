import { z } from 'zod';
import { ApiError } from './api.ts';

export const caseStatusEnum = z.enum([
  'REPORTED',
  'VERIFYING',
  'REVIEWING',
  'CHALLENGE_WINDOW',
  'AUTHORIZED',
  'DISPUTED',
  'SUSPENDED',
  'REJECTED',
]);

export type CaseStatus = z.infer<typeof caseStatusEnum>;

export const CASE_STATUS_LABELS: Record<CaseStatus, string> = {
  REPORTED: 'Evento comunicado',
  VERIFYING: 'Em conferência documental',
  REVIEWING: 'Em revisão institucional',
  CHALLENGE_WINDOW: 'Janela de contestação',
  AUTHORIZED: 'Autorizado (sem liquidação)',
  DISPUTED: 'Em contestação (suspenso)',
  SUSPENDED: 'Suspenso por revogação',
  REJECTED: 'Bloqueado / rejeitado',
};

const policySchema = z.object({
  schema_version: z.number().int().positive(),
  policy_id: z.string().min(1),
  version: z.string().min(1),
  fictional: z.literal(true),
  display_name: z.string().min(1),
  summary: z.string().min(1),
  required_evidence: z.array(z.string()),
  guardian_eligible_count: z.number().int().positive(),
  guardian_threshold: z.number().int().positive(),
  distinct_persons: z.literal(true),
  analyst_review_required: z.boolean(),
  challenge_period_seconds: z.number().int().positive(),
  minor: z.object({
    representative_required: z.boolean(),
    additional_review_required: z.boolean(),
    direct_receipt_allowed: z.boolean(),
  }),
  settlement: z.object({
    portability_allowed: z.boolean(),
    redemption_allowed: z.boolean(),
    lockup_days: z.number().int().nonnegative(),
    early_redemption_penalty_bps: z.number().int().nonnegative(),
  }),
  digest: z.string().min(1),
});

const matrixEntrySchema = z.object({
  structure_jurisdiction: z.string().min(1),
  beneficiary_jurisdiction: z.string().min(1),
  resolved_policy_id: z.string().nullable(),
  resolved_policy_version: z.string().nullable(),
  note: z.string().min(1),
});

const catalogSchema = z.object({
  fictional_disclaimer: z.string().min(1),
  policies: z.array(policySchema),
  jurisdiction_matrix: z.array(matrixEntrySchema),
});

const reasonSchema = z.object({
  code: z.string().min(1),
  rule_path: z.string().min(1),
  message: z.string().min(1),
  blocking: z.boolean(),
});

const contestationSchema = z.object({
  id: z.string().min(1),
  reason_code: z.string().min(1),
  description: z.string().min(1),
  opened_by: z.string().min(1),
  opened_by_name: z.string().min(1),
  opened_at: z.string().min(1),
  status: z.enum(['OPEN', 'DISMISSED', 'UPHELD']),
  resolved_by: z.string().nullable(),
  resolved_by_name: z.string().nullable(),
  resolved_at: z.string().nullable(),
  resolution_note: z.string().nullable(),
  can_current_actor_resolve: z.boolean(),
});

const auditSchema = z.object({
  id: z.string().min(1),
  actor_id: z.string().min(1),
  actor_role: z.string().min(1),
  action: z.string().min(1),
  previous_state: z.string().min(1),
  new_state: z.string().min(1),
  policy_version: z.string().min(1),
  correlation_id: z.string().min(1),
  created_at: z.string().min(1),
});

const governanceSchema = z.object({
  case_id: z.string().min(1),
  organization_id: z.string().min(1),
  family_code: z.string().min(1),
  holder_name: z.string().min(1),
  plan_version: z.number().int().positive(),
  case_status: caseStatusEnum,
  structure_jurisdiction: z.string().min(1),
  beneficiary_jurisdiction: z.string().min(1),
  policy: policySchema.nullable(),
  evidences_accepted: z.number().int().nonnegative(),
  evidences_required: z.number().int().positive(),
  distinct_guardians_confirmed: z.number().int().nonnegative(),
  guardian_threshold: z.number().int().positive(),
  minor_protection: z.object({
    has_minor: z.boolean(),
    minor_beneficiary_name: z.string().nullable(),
    direct_receipt_allowed: z.boolean(),
    representative_required: z.boolean(),
    representative_name: z.string().nullable(),
    approved_by: z.string().nullable(),
    approved_at: z.string().nullable(),
  }),
  analyst_final_review: z.object({
    required_by_policy: z.boolean(),
    approved: z.boolean(),
    approved_by: z.string().nullable(),
    approved_by_name: z.string().nullable(),
    approved_at: z.string().nullable(),
    note: z.string().nullable(),
  }),
  revoked: z.boolean(),
  revoked_by: z.string().nullable(),
  revoked_at: z.string().nullable(),
  revocation_reason: z.string().nullable(),
  contestations: z.array(contestationSchema),
  decision: z.object({
    policy_id: z.string().min(1),
    policy_version: z.string().min(1),
    policy_digest: z.string().min(1),
    fictional: z.literal(true),
    outcome: z.enum(['PENDING', 'BLOCKED', 'AUTHORIZED']),
    execution_allowed: z.boolean(),
    reasons: z.array(reasonSchema),
    next_steps: z.array(z.string()),
    evaluated_at: z.string().min(1),
    challenge_until: z.string().nullable(),
    challenge_remaining_seconds: z.number().int().nonnegative(),
  }),
  audit_events: z.array(auditSchema),
});

const problemSchema = z.object({
  code: z.string().optional(),
  message: z.string().optional(),
  correlation_id: z.string().optional(),
});

const explanationSchema = z.object({
  provider_mode: z.enum(['LLM', 'TEMPLATE_FALLBACK']),
  provider: z.enum(['ANTHROPIC', 'TEMPLATE']),
  model_label: z.string().min(1),
  prompt_version: z.string().min(1),
  policy_id: z.string().min(1),
  policy_version: z.string().min(1),
  outcome: z.enum(['PENDING', 'BLOCKED', 'AUTHORIZED']),
  summary_pt: z.string().min(1),
  pending_items: z.array(z.string()),
  next_steps: z.array(z.string()),
  cited_rule_paths: z.array(z.string()),
  fallback_used: z.boolean(),
  failure_type: z.string().nullable(),
  disclaimer: z.string().min(1),
});

export type PolicyCatalog = z.infer<typeof catalogSchema>;
export type CaseGovernance = z.infer<typeof governanceSchema>;
export type DecisionExplanation = z.infer<typeof explanationSchema>;
export type ContestationReasonCode =
  | 'BENEFICIARY_DISPUTE'
  | 'DOCUMENT_INCONSISTENCY'
  | 'JURISDICTION_CONFLICT'
  | 'MINOR_PROTECTION';

const demoHeaders = { 'Content-Type': 'application/json', 'X-Continuum-Demo': '1' };

async function call(path: string, options?: RequestInit) {
  try {
    return await fetch(`/api/v1/demo/analyst${path}`, {
      credentials: 'same-origin',
      cache: 'no-store',
      ...options,
    });
  } catch (error) {
    if (options?.signal?.aborted) throw error;
    throw new ApiError(0, 'Não foi possível conectar ao motor de decisão A/B. Tente novamente.');
  }
}

async function read<T>(response: Response, schema: z.ZodType<T>): Promise<T> {
  const payload: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const problem = problemSchema.safeParse(payload);
    const code = problem.data?.code;
    const message = code === 'DIRECT_MINOR_RECEIPT_PROHIBITED'
      ? 'Bloqueado pela política fictícia: beneficiário menor não pode receber diretamente; informe representante legal elegível.'
      : code === 'SEGREGATION_OF_DUTIES_VIOLATION'
        ? 'Segregação de funções: quem abriu a contestação não pode resolvê-la. Entre com outra analista.'
        : problem.data?.message || 'Não foi possível concluir a ação institucional.';
    throw new ApiError(response.status, message, problem.data?.correlation_id);
  }
  const parsed = schema.safeParse(payload);
  if (!parsed.success) {
    throw new ApiError(0, 'A API retornou um formato inesperado para o parecer A/B.');
  }
  return parsed.data;
}

export async function getPolicyCatalog(signal?: AbortSignal) {
  return read(await call('/policies', { signal }), catalogSchema);
}

export async function seedFamilyBScenario() {
  return read(
    await call('/scenarios/family-b', { method: 'POST', headers: demoHeaders }),
    governanceSchema,
  );
}

export async function getCaseDecision(caseId: string, signal?: AbortSignal) {
  return read(await call(`/cases/${caseId}/decision`, { signal }), governanceSchema);
}

export async function evaluateCaseDecision(caseId: string) {
  return read(
    await call(`/cases/${caseId}/evaluate`, { method: 'POST', headers: demoHeaders }),
    governanceSchema,
  );
}

export async function fastForwardChallengeWindow(caseId: string) {
  return read(
    await call(`/cases/${caseId}/fast-forward-window`, { method: 'POST', headers: demoHeaders }),
    governanceSchema,
  );
}

export async function explainCaseDecision(caseId: string) {
  return read(
    await call(`/cases/${caseId}/explain`, { method: 'POST', headers: demoHeaders }),
    explanationSchema,
  );
}

export async function approveMinorRepresentation(
  caseId: string,
  payload: { representative_name: string; direct_receipt_requested: boolean; note?: string | null },
) {
  return read(
    await call(`/cases/${caseId}/minor-representation`, {
      method: 'POST',
      headers: demoHeaders,
      body: JSON.stringify(payload),
    }),
    governanceSchema,
  );
}

export async function approveFinalReview(caseId: string, note: string) {
  return read(
    await call(`/cases/${caseId}/final-review`, {
      method: 'POST',
      headers: demoHeaders,
      body: JSON.stringify({ note }),
    }),
    governanceSchema,
  );
}

export async function openContestation(
  caseId: string,
  payload: { reason_code: ContestationReasonCode; description: string },
) {
  return read(
    await call(`/cases/${caseId}/contestations`, {
      method: 'POST',
      headers: demoHeaders,
      body: JSON.stringify(payload),
    }),
    governanceSchema,
  );
}

export async function resolveContestation(
  contestationId: string,
  payload: { resolution: 'DISMISSED' | 'UPHELD'; resolution_note: string },
) {
  return read(
    await call(`/contestations/${contestationId}/resolve`, {
      method: 'POST',
      headers: demoHeaders,
      body: JSON.stringify(payload),
    }),
    governanceSchema,
  );
}

export async function revokeCase(caseId: string, reason: string) {
  return read(
    await call(`/cases/${caseId}/revoke`, {
      method: 'POST',
      headers: demoHeaders,
      body: JSON.stringify({ reason }),
    }),
    governanceSchema,
  );
}
