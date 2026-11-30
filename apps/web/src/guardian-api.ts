import { z } from 'zod';
import { ApiError } from './api.ts';
import { caseStatusEnum } from './decision-api.ts';

export type GuardianProfileId =
  | 'guardian_a1'
  | 'guardian_a1_alt'
  | 'guardian_a2'
  | 'guardian_a3'
  | 'guardian_a4_replacement'
  | 'guardian_outsider';

const profileSchema = z.object({
  person_id: z.string().min(1),
  display_name: z.string().min(1),
  credential_label: z.string().min(1),
  organization_id: z.string().min(1),
});

const assignedGuardianSchema = z.object({
  person_id: z.string().min(1),
  display_name: z.string().min(1),
  status: z.enum(['ACTIVE', 'REPLACED']),
  assigned_revision: z.number().int().positive(),
  confirmed_current_snapshot: z.boolean(),
});

const confirmationSchema = z.object({
  id: z.string().min(1),
  person_id: z.string().min(1),
  display_name: z.string().min(1),
  credential_label: z.string().min(1),
  plan_version: z.number().int().positive(),
  guardian_revision: z.number().int().positive(),
  snapshot_digest: z.string().length(64),
  status: z.enum(['ACTIVE', 'SUPERSEDED']),
  counts_toward_quorum: z.boolean(),
  note: z.string().nullable(),
  confirmed_at: z.string().min(1),
});

const caseSummarySchema = z.object({
  case_id: z.string().min(1),
  organization_id: z.string().min(1),
  holder_name: z.string().min(1),
  plan_version: z.number().int().positive(),
  case_status: caseStatusEnum,
  guardian_revision: z.number().int().positive(),
  snapshot_digest: z.string().length(64),
  quorum_threshold: z.number().int().positive(),
  eligible_guardians_count: z.number().int().positive(),
  active_confirmations_count: z.number().int().nonnegative(),
  quorum_reached: z.boolean(),
  quorum_reached_at: z.string().nullable(),
  authorization_granted: z.literal(false),
  current_actor_assigned: z.boolean(),
  current_actor_confirmed: z.boolean(),
});

const caseDetailSchema = caseSummarySchema.extend({
  guardians: z.array(assignedGuardianSchema),
  confirmations: z.array(confirmationSchema),
  privacy_notice: z.string().min(1),
  quorum_notice: z.string().min(1),
});

const problemSchema = z.object({
  code: z.string().optional(),
  message: z.string().optional(),
  correlation_id: z.string().optional(),
});

export type GuardianProfile = z.infer<typeof profileSchema>;
export type GuardianCaseSummary = z.infer<typeof caseSummarySchema>;
export type GuardianCaseDetail = z.infer<typeof caseDetailSchema>;

const demoHeaders = { 'Content-Type': 'application/json', 'X-Continuum-Demo': '1' };

async function call(path: string, options?: RequestInit) {
  try {
    return await fetch(`/api/v1/demo/guardian${path}`, {
      credentials: 'same-origin',
      cache: 'no-store',
      ...options,
    });
  } catch (error) {
    if (options?.signal?.aborted) throw error;
    throw new ApiError(0, 'Não foi possível conectar ao portal de guardiões. Tente novamente.');
  }
}

async function read<T>(response: Response, schema: z.ZodType<T>): Promise<T> {
  const payload: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const problem = problemSchema.safeParse(payload);
    const code = problem.data?.code;
    const message = response.status === 401
      ? 'Sua sessão de guardião não está ativa. Entre com um perfil sintético para continuar.'
      : code === 'GUARDIAN_NOT_ASSIGNED'
        ? 'Esta pessoa não é um guardião ativo atribuído a este caso.'
        : code === 'DUPLICATE_GUARDIAN_CONFIRMATION'
          ? 'Esta mesma pessoa já confirmou o snapshot atual (mesmo em outra credencial) e não eleva o quórum.'
          : code === 'STALE_SNAPSHOT' || code === 'STALE_PLAN_VERSION'
            ? 'Confirmação obsoleta rejeitada: o snapshot ou a versão do plano mudou e não eleva o quórum. Recarregue o caso.'
            : problem.data?.message || 'Não foi possível concluir a operação no portal de guardiões.';
    throw new ApiError(response.status, message, problem.data?.correlation_id);
  }
  const parsed = schema.safeParse(payload);
  if (!parsed.success) {
    throw new ApiError(0, 'A API retornou um formato inesperado para o portal de guardiões.');
  }
  return parsed.data;
}

export async function startGuardianSession(profile: GuardianProfileId) {
  return read(
    await call('/session', {
      method: 'POST',
      headers: demoHeaders,
      body: JSON.stringify({ profile }),
    }),
    profileSchema,
  );
}

export async function logoutGuardian() {
  const response = await call('/logout', {
    method: 'POST',
    headers: { 'X-Continuum-Demo': '1' },
  });
  if (!response.ok && response.status !== 204) {
    throw new ApiError(response.status, 'Não foi possível encerrar a sessão de guardião.');
  }
}

export async function getGuardianMe(signal?: AbortSignal) {
  const response = await call('/me', { signal });
  if (response.status === 401) return null;
  return read(response, profileSchema);
}

export async function listGuardianCases(signal?: AbortSignal) {
  return read(await call('/cases', { signal }), z.array(caseSummarySchema));
}

export async function getGuardianCase(caseId: string, signal?: AbortSignal) {
  return read(await call(`/cases/${caseId}`, { signal }), caseDetailSchema);
}

export type GuardianDivergenceReason =
  | 'HOLDER_ALIVE_SUSPECTED'
  | 'DOCUMENT_INCONSISTENCY'
  | 'BENEFICIARY_DISPUTE';

export async function reportGuardianDivergence(
  caseId: string,
  payload: { reason_code: GuardianDivergenceReason; description: string },
) {
  return read(
    await call(`/cases/${caseId}/contestations`, {
      method: 'POST',
      headers: demoHeaders,
      body: JSON.stringify(payload),
    }),
    caseDetailSchema,
  );
}

export async function confirmGuardianCase(
  caseId: string,
  payload: {
    expected_plan_version: number;
    expected_snapshot_digest: string;
    note: string | null;
  },
  requestKey: string,
) {
  return read(
    await call(`/cases/${caseId}/confirmations`, {
      method: 'POST',
      headers: { ...demoHeaders, 'Idempotency-Key': requestKey },
      body: JSON.stringify(payload),
    }),
    caseDetailSchema,
  );
}
