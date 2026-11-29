import { z } from 'zod';
import { ApiError } from './api.ts';
import { caseStatusEnum } from './decision-api.ts';

const opsProfileSchema = z.object({
  actor_id: z.string().min(1),
  actor_name: z.string().min(1),
  scope_notice: z.string().min(1),
});

const dependencySchema = z.object({
  component: z.string().min(1),
  status: z.enum(['ACTIVE', 'FIXTURE_MODE', 'NOT_CONFIGURED']),
  detail: z.string().min(1),
});

const exceptionSchema = z.object({
  id: z.string().min(1),
  category: z.enum(['TECHNICAL_FALLBACK', 'BUSINESS_PENDING']),
  organization_id: z.string().min(1),
  case_ref: z.string().min(1),
  family_code: z.string().min(1),
  policy_id: z.string().min(1),
  last_state: z.string().min(1),
  owner: z.string().min(1),
  summary: z.string().min(1),
  next_action: z.string().min(1),
  correlation_id: z.string().nullable(),
  occurred_at: z.string().min(1),
});

const telemetryRowSchema = z.object({
  id: z.string().min(1),
  organization_id: z.string().min(1),
  case_ref: z.string().min(1),
  stage: z.string().min(1),
  provider: z.string().min(1),
  prompt_version: z.string().min(1),
  outcome: z.string().min(1),
  failure_type: z.string().nullable(),
  fallback_used: z.boolean(),
  duration_ms: z.number().int().nonnegative(),
  correlation_id: z.string().min(1),
  created_at: z.string().min(1),
});

const overviewSchema = z.object({
  selected_organization_id: z.string().nullable(),
  organizations: z.array(z.string()),
  privacy_boundary: z.string().min(1),
  dependencies: z.array(dependencySchema),
  aggregates: z.object({
    window_label: z.string().min(1),
    total_cases: z.number().int().nonnegative(),
    cases_by_status: z.record(z.string(), z.number().int().nonnegative()),
    total_extraction_runs: z.number().int().nonnegative(),
    fallback_runs: z.number().int().nonnegative(),
  }),
  exceptions: z.array(exceptionSchema),
  recent_telemetry: z.array(telemetryRowSchema),
});

const correlatedEventSchema = z.object({
  correlation_id: z.string().min(1),
  organization_id: z.string().min(1),
  case_ref: z.string().min(1),
  case_status: caseStatusEnum,
  family_code: z.string().min(1),
  policy_id: z.string().min(1),
  stage: z.string().min(1),
  provider: z.string().min(1),
  prompt_version: z.string().min(1),
  outcome: z.string().min(1),
  failure_type: z.string().nullable(),
  fallback_used: z.boolean(),
  duration_ms: z.number().int().nonnegative(),
  owner: z.string().min(1),
  next_action: z.string().min(1),
  occurred_at: z.string().min(1),
  privacy_boundary: z.string().min(1),
});

export type OpsProfile = z.infer<typeof opsProfileSchema>;
export type OpsOverview = z.infer<typeof overviewSchema>;
export type OpsCorrelatedEvent = z.infer<typeof correlatedEventSchema>;

const demoHeaders = { 'X-Continuum-Demo': '1' };

async function call(path: string, options?: RequestInit) {
  try {
    return await fetch(`/api/v1/demo/ops${path}`, {
      credentials: 'same-origin',
      cache: 'no-store',
      ...options,
    });
  } catch (error) {
    if (options?.signal?.aborted) throw error;
    throw new ApiError(0, 'Não foi possível conectar ao console de operação Continuum.');
  }
}

async function read<T>(response: Response, schema: z.ZodType<T>): Promise<T> {
  const payload: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    throw new ApiError(
      response.status,
      response.status === 401
        ? 'Sua sessão de operação Continuum não está ativa.'
        : 'Não foi possível carregar os dados operacionais.',
    );
  }
  const parsed = schema.safeParse(payload);
  if (!parsed.success) {
    throw new ApiError(0, 'Formato inesperado recebido da API de operação.');
  }
  return parsed.data;
}

export async function startOpsSession() {
  return read(await call('/session', { method: 'POST', headers: demoHeaders }), opsProfileSchema);
}

export async function logoutOps() {
  await call('/logout', { method: 'POST', headers: demoHeaders });
}

export async function getOpsMe(signal?: AbortSignal) {
  const response = await call('/me', { signal });
  if (response.status === 401) return null;
  return read(response, opsProfileSchema);
}

export async function getOpsOverview(organizationId?: string, signal?: AbortSignal) {
  const query = organizationId ? `?organization_id=${encodeURIComponent(organizationId)}` : '';
  return read(await call(`/overview${query}`, { signal }), overviewSchema);
}

export async function getOpsCorrelatedEvent(correlationId: string, signal?: AbortSignal) {
  return read(
    await call(`/events/${encodeURIComponent(correlationId)}`, { signal }),
    correlatedEventSchema,
  );
}
