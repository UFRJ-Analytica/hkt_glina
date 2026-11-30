import { z } from 'zod';
import { ApiError } from './api.ts';
import type { Plan } from './api.ts';
import { caseStatusEnum } from './decision-api.ts';

const eventSchema = z.object({
  case_id: z.string().min(1),
  plan_version: z.number().int().positive(),
  status: caseStatusEnum,
  invitation_status: z.enum(['PENDING', 'REDEEMED', 'EXPIRED']),
});
const receiptSchema = eventSchema.extend({ invitation_token: z.string().regex(/^[A-Za-z0-9_-]+$/).nullable() });

const beneficiaryPendingSchema = z.object({
  status: z.literal('IDENTITY_PENDING'),
});

const beneficiaryVerifiedSchema = z.object({
  status: z.literal('VERIFIED'),
  case_id: z.string().min(1),
  plan_version: z.number().int().positive(),
  beneficiary: z.object({
    id: z.string().min(1),
    name: z.string().min(1),
  }),
  allocation: z.object({
    bps: z.number().int().min(1).max(10000),
    units: z.number().int().nonnegative(),
    position_label: z.string().min(1),
    custodian_location: z.string().min(1),
  }),
  verification: z.object({
    accepted_evidences: z.number().int().positive(),
    required_evidences: z.number().int().positive(),
    origin_status: z.enum(['NOT_CONSULTED', 'SOURCE_VERIFIED', 'SOURCE_REJECTED']),
  }),
  verifiable_credential: z
    .object({
      context: z.array(z.string()),
      credential_type: z.array(z.string()),
      issuer_did: z.string(),
      subject_did: z.string(),
      subject_name: z.string(),
      case_id: z.string(),
      verification_status: z.literal('SYNTHETIC_VC_VERIFIED'),
      proof_sha256: z.string(),
      disclaimer: z.string(),
    })
    .nullable()
    .optional(),
});

const beneficiarySchema = z.discriminatedUnion('status', [
  beneficiaryPendingSchema,
  beneficiaryVerifiedSchema,
]);

export type SuccessionEvent = z.infer<typeof eventSchema>;
export type BeneficiaryState = z.infer<typeof beneficiarySchema>;
export type VerifiedBeneficiaryState = z.infer<typeof beneficiaryVerifiedSchema>;

async function call(path: string, options?: RequestInit) {
  try {
    return await fetch(`/api/v1/demo${path}`, { credentials: 'same-origin', cache: 'no-store', ...options });
  } catch (error) {
    if (options?.signal?.aborted) throw error;
    throw new ApiError(0, 'Não foi possível conectar à demonstração. Verifique sua conexão e tente novamente.');
  }
}

async function read<T>(response: Response, schema: z.ZodType<T>, messages: Record<number, string> = {}): Promise<T> {
  if (!response.ok) {
    throw new ApiError(response.status, messages[response.status] ?? 'O serviço da demonstração está indisponível. Tente novamente.');
  }
  const parsed = schema.safeParse(await response.json().catch(() => null));
  if (!parsed.success) throw new ApiError(0, 'Não foi possível confirmar a resposta da demonstração. Tente novamente.');
  return parsed.data;
}

const demoHeaders = { 'Content-Type': 'application/json', 'X-Continuum-Demo': '1' };
const sessionMessage = 'Sua sessão de titular não está ativa. Volte à entrada para continuar.';

export async function getSuccessionEvent(signal?: AbortSignal) {
  const response = await call('/succession-event', { signal });
  return response.status === 404 ? null : read(response, eventSchema, { 401: sessionMessage });
}

export async function reportSuccessionEvent(plan: Pick<Plan, 'plan_id' | 'revision'>, requestKey: string) {
  return read(await call('/succession-event', {
    method: 'POST',
    headers: { ...demoHeaders, 'Idempotency-Key': requestKey },
    body: JSON.stringify({ expected_plan_id: plan.plan_id, expected_revision: plan.revision }),
  }), receiptSchema, {
    401: sessionMessage,
    409: 'O plano ou o caso mudou. Recarregue a página para consultar a situação atual.',
  });
}

export async function reissueSuccessionInvitation() {
  return read(
    await call('/succession-event/reissue-invitation', {
      method: 'POST',
      headers: demoHeaders,
    }),
    receiptSchema,
    {
      401: sessionMessage,
      409: 'Não foi possível reemitir o convite (já utilizado ou caso suspenso).',
    },
  );
}

export async function redeemInvitation(token: string): Promise<BeneficiaryState | null> {
  const response = await call('/invitations/redeem', {
    method: 'POST', headers: demoHeaders, body: JSON.stringify({ token }),
  });
  if (response.status === 404 || response.status === 410) return null;
  return read(response, beneficiarySchema);
}

export async function getBeneficiarySession(signal?: AbortSignal): Promise<BeneficiaryState | null> {
  const response = await call('/beneficiary', { signal });
  if (response.status === 401) return null;
  return read(response, beneficiarySchema);
}
