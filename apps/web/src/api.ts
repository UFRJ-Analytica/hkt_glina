import { z } from 'zod';
import type { Allocation } from './allocation';

const planSchema = z.object({
  plan_id: z.uuid(),
  holder_name: z.string().min(1),
  position: z.object({ label: z.string().min(1), custodian_location: z.string().min(1), units: z.number().int().nonnegative() }),
  beneficiaries: z.array(z.object({ id: z.string().min(1), name: z.string().min(1) })).min(1),
  versions: z.array(z.object({
    number: z.number().int().positive(),
    status: z.enum(['ACTIVE', 'SUPERSEDED']),
    allocations: z.array(z.object({ beneficiary_id: z.string(), bps: z.number().int().min(0).max(10000) })),
  })).min(1),
  revision: z.number().int().nonnegative(),
}).refine(plan => plan.versions[0].status === 'ACTIVE' && plan.versions.slice(1).every(version => version.status === 'SUPERSEDED'));

export type Plan = z.infer<typeof planSchema>;
export type PlanVersion = Plan['versions'][number];
export type ActivationReceipt = { planId: Plan['plan_id']; version: PlanVersion['number'] };

export class ApiError extends Error {
  readonly status: number;
  readonly correlationId?: string;

  constructor(status: number, message: string, correlationId?: string) {
    super(message);
    this.status = status;
    this.correlationId = correlationId;
  }
}

const problemSchema = z.object({ code: z.string().optional(), correlation_id: z.string().optional() });

async function request(path: string, options?: RequestInit): Promise<Plan> {
  let response: Response;
  try {
    response = await fetch(`/api/v1${path}`, { credentials: 'same-origin', cache: 'no-store', ...options });
  } catch (error) {
    if (options?.signal?.aborted) throw error;
    throw new ApiError(0, 'Não foi possível conectar à demonstração. Verifique a conexão e tente novamente.');
  }

  const payload: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const problem = problemSchema.safeParse(payload);
    const message = response.status === 401 ? 'A sessão de demonstração não está ativa. Volte à entrada para continuar.'
      : response.status === 409 && problem.data?.code === 'STALE_PLAN' ? 'A sessão de demonstração mudou. Recarregue o plano e revise a divisão novamente.'
      : response.status === 409 && problem.data?.code === 'PLAN_FROZEN' ? 'Um evento foi comunicado para este plano. Recarregue para consultar a situação do caso.'
      : response.status === 409 ? 'O plano mudou desde que você começou. Recarregue o plano e revise a divisão novamente.'
      : response.status === 422 ? 'A nova divisão não foi aceita. Confira os percentuais e tente novamente.'
      : 'O serviço da demonstração está indisponível no momento. Tente novamente.';
    throw new ApiError(response.status, message, problem.data?.correlation_id);
  }

  const parsed = planSchema.safeParse(payload);
  if (!parsed.success) throw new ApiError(0, 'O serviço retornou um plano em formato inesperado. Tente novamente.');
  return parsed.data;
}

export function startDemo() {
  return request('/demo/session', { method: 'POST', headers: { 'X-Continuum-Demo': '1' } });
}

export function resetDemoSession() {
  return request('/demo/session/reset', { method: 'POST', headers: { 'X-Continuum-Demo': '1' } });
}

export function getPlan(signal?: AbortSignal) {
  return request('/plans/demo', { signal });
}

export async function activatePlan(
  planId: string,
  revision: number,
  allocations: Allocation[],
  key: string,
  beneficiaries?: Plan['beneficiaries'],
): Promise<ActivationReceipt> {
  const bodyPayload: Record<string, unknown> = {
    expected_plan_id: planId,
    expected_revision: revision,
    allocations,
  };
  if (beneficiaries) bodyPayload.beneficiaries = beneficiaries;
  const receipt = await request('/plans/demo/activate', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-Continuum-Demo': '1', 'Idempotency-Key': key },
    body: JSON.stringify(bodyPayload),
  });
  return { planId: receipt.plan_id, version: receipt.versions[0].number };
}

export async function getPlanAfterActivation(receipt: ActivationReceipt, signal?: AbortSignal) {
  const plan = await getPlan(signal);
  return { plan, activatedVersion: plan.plan_id === receipt.planId ? receipt.version : null };
}
