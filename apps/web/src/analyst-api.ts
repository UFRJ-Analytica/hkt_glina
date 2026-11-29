import { z } from 'zod';
import { ApiError } from './api.ts';
import { caseStatusEnum } from './decision-api.ts';

export type AnalystProfileId = 'analyst_clara' | 'analyst_helena' | 'intake_bruno';
export type DocumentType = 'EVENT_NOTICE' | 'RELATIONSHIP' | 'CUSTODIAN_STATEMENT' | 'COMPLEMENTARY_PROOF';
export type FailureSimulation = 'PROVIDER_TIMEOUT' | 'INVALID_SCHEMA' | 'SPAN_VERIFICATION_FAILED';
export type ReviewDecision = 'ACCEPTED' | 'NEEDS_COMPLEMENT' | 'REJECTED';

const profileSchema = z.object({
  actor_id: z.string().min(1),
  actor_name: z.string().min(1),
  actor_role: z.enum(['ANALYST', 'INTAKE']),
  organization_id: z.string().min(1),
});

const extractedFieldSchema = z.object({
  name: z.string().min(1),
  label: z.string().min(1),
  original_value: z.string(),
  normalized_value: z.string().nullable(),
  page: z.number().int().positive(),
  source_span: z.string().min(1),
  needs_confirmation: z.boolean(),
  note: z.string().nullable(),
});

const extractionPayloadSchema = z.object({
  document_type: z.enum(['EVENT_NOTICE', 'RELATIONSHIP', 'CUSTODIAN_STATEMENT', 'COMPLEMENTARY_PROOF']),
  provider_mode: z.enum(['LLM', 'FIXTURE', 'MANUAL_FALLBACK']),
  model_label: z.string().min(1),
  prompt_version: z.string().min(1),
  needs_review: z.literal(true),
  auxiliary_summary_pt: z.string().nullable(),
  fields: z.array(extractedFieldSchema),
  missing_fields: z.array(z.string()),
  inconsistencies: z.array(z.string()),
  failure_type: z.string().nullable(),
});

const confirmedFieldSchema = z.object({
  name: z.string().min(1),
  label: z.string().min(1),
  value: z.string().min(1),
  source_span: z.string().nullable().optional(),
  page: z.number().int().positive(),
});

const telemetrySchema = z.object({
  id: z.string().min(1),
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

const evidenceSchema = z.object({
  id: z.string().min(1),
  case_id: z.string().min(1),
  document_type: z.enum(['EVENT_NOTICE', 'RELATIONSHIP', 'CUSTODIAN_STATEMENT', 'COMPLEMENTARY_PROOF']),
  language: z.string().min(1),
  title: z.string().min(1),
  source_label: z.string().min(1),
  raw_content: z.string(),
  content_digest: z.string().min(1),
  submitted_by: z.string().min(1),
  submitted_by_name: z.string().min(1),
  submitted_at: z.string().min(1),
  extraction_status: z.enum(['UPLOADED', 'EXTRACTED', 'MANUAL_FALLBACK']),
  extraction_payload: extractionPayloadSchema.nullable(),
  origin_verification_status: z.enum(['NOT_CONSULTED', 'SOURCE_VERIFIED', 'SOURCE_REJECTED']),
  review_status: z.enum(['PENDING', 'ACCEPTED', 'NEEDS_COMPLEMENT', 'REJECTED']),
  confirmed_fields: z.array(confirmedFieldSchema).nullable(),
  review_note: z.string().nullable(),
  reviewed_by: z.string().nullable(),
  reviewed_by_name: z.string().nullable(),
  reviewed_at: z.string().nullable(),
  revision: z.number().int().positive(),
  can_current_actor_review: z.boolean(),
  recent_telemetry: z.array(telemetrySchema),
});

const caseSummarySchema = z.object({
  case_id: z.string().min(1),
  organization_id: z.string().min(1),
  family_code: z.string().min(1).default('A'),
  policy_id: z.string().min(1).default('A-SUCCESSION'),
  policy_version: z.string().min(1).default('1.0.0'),
  holder_name: z.string().min(1),
  plan_version: z.number().int().positive(),
  case_status: caseStatusEnum,
  invitation_status: z.enum(['PENDING', 'REDEEMED', 'EXPIRED']),
  reported_at: z.string().min(1),
  evidences_verified_at: z.string().nullable(),
  required_evidences: z.number().int().positive(),
  accepted_evidences: z.number().int().nonnegative(),
});

const caseDetailSchema = caseSummarySchema.extend({
  position: z.object({
    label: z.string().min(1),
    custodian_location: z.string().min(1),
    units: z.number().int().nonnegative(),
  }),
  evidences: z.array(evidenceSchema),
  audit_events: z.array(auditSchema),
});

const reviewResultSchema = z.object({
  evidence: evidenceSchema,
  case_status: caseStatusEnum,
  required_evidences: z.number().int().positive(),
  accepted_evidences: z.number().int().nonnegative(),
  evidences_verified_at: z.string().nullable(),
});

const problemSchema = z.object({
  code: z.string().optional(),
  message: z.string().optional(),
  correlation_id: z.string().optional(),
});

export type AnalystProfile = z.infer<typeof profileSchema>;
export type CaseSummary = z.infer<typeof caseSummarySchema>;
export type AnalystCaseDetail = z.infer<typeof caseDetailSchema>;
export type EvidenceItem = z.infer<typeof evidenceSchema>;
export type ConfirmedField = z.infer<typeof confirmedFieldSchema>;
export type ReviewFieldDraft = {
  name: string;
  label: string;
  originalValue: string;
  value: string;
  sourceSpan: string | null;
  page: number;
  needsConfirmation: boolean;
  note: string | null;
};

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
    throw new ApiError(0, 'Não foi possível conectar ao console do analista. Tente novamente.');
  }
}

async function read<T>(response: Response, schema: z.ZodType<T>): Promise<T> {
  const payload: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const problem = problemSchema.safeParse(payload);
    const message = response.status === 401
      ? 'Sua sessão institucional não está ativa. Entre com um perfil sintético para continuar.'
      : response.status === 403 && problem.data?.code === 'SEGREGATION_OF_DUTIES_VIOLATION'
        ? 'Segregação de funções: quem enviou esta evidência não pode revisá-la ou aceitá-la.'
        : response.status === 403 && problem.data?.code === 'ANALYST_ROLE_REQUIRED'
          ? 'Este perfil de triagem não tem permissão para registrar parecer documental. Entre como analista.'
          : problem.data?.message || 'Não foi possível concluir a operação no console do analista.';
    throw new ApiError(response.status, message, problem.data?.correlation_id);
  }
  const parsed = schema.safeParse(payload);
  if (!parsed.success) {
    throw new ApiError(0, 'A API retornou um formato inesperado para a conferência documental.');
  }
  return parsed.data;
}

export async function startAnalystSession(profile: AnalystProfileId) {
  return read(
    await call('/session', {
      method: 'POST',
      headers: demoHeaders,
      body: JSON.stringify({ profile }),
    }),
    profileSchema,
  );
}

export async function logoutAnalyst() {
  const response = await call('/logout', {
    method: 'POST',
    headers: { 'X-Continuum-Demo': '1' },
  });
  if (!response.ok && response.status !== 204) {
    throw new ApiError(response.status, 'Não foi possível encerrar a sessão institucional.');
  }
}

export async function getAnalystMe(signal?: AbortSignal) {
  const response = await call('/me', { signal });
  if (response.status === 401) return null;
  return read(response, profileSchema);
}

export async function listAnalystCases(signal?: AbortSignal) {
  return read(await call('/cases', { signal }), z.array(caseSummarySchema));
}

export async function getAnalystCase(caseId: string, signal?: AbortSignal) {
  return read(await call(`/cases/${caseId}`, { signal }), caseDetailSchema);
}

export async function extractEvidence(evidenceId: string, simulateFailure?: FailureSimulation) {
  return read(
    await call(`/evidences/${evidenceId}/extract`, {
      method: 'POST',
      headers: demoHeaders,
      body: JSON.stringify({ simulate_failure: simulateFailure ?? null }),
    }),
    evidenceSchema,
  );
}

export async function reviewEvidence(
  evidenceId: string,
  payload: {
    expected_revision: number;
    decision: ReviewDecision;
    confirmed_fields: ConfirmedField[];
    review_note: string | null;
  },
  requestKey: string,
) {
  return read(
    await call(`/evidences/${evidenceId}/review`, {
      method: 'POST',
      headers: { ...demoHeaders, 'Idempotency-Key': requestKey },
      body: JSON.stringify(payload),
    }),
    reviewResultSchema,
  );
}

const REQUIRED_TEMPLATES: Record<DocumentType, Array<{ name: string; label: string }>> = {
  EVENT_NOTICE: [
    { name: 'holder_name', label: 'Titular declarado' },
    { name: 'declared_domicile', label: 'Domicílio declarado' },
    { name: 'event_date', label: 'Data informada do evento' },
    { name: 'protocol_ref', label: 'Protocolo fictício' },
  ],
  RELATIONSHIP: [
    { name: 'beneficiary_name', label: 'Beneficiário identificado' },
    { name: 'beneficiary_id', label: 'Identificador canônico' },
    { name: 'holder_name', label: 'Titular relacionado' },
    { name: 'relationship_kind', label: 'Vínculo declarado' },
  ],
  CUSTODIAN_STATEMENT: [
    { name: 'account_holder', label: 'Titular da conta' },
    { name: 'custodian_location', label: 'Local do custodiante' },
    { name: 'issuance_jurisdiction', label: 'Jurisdição de emissão' },
    { name: 'instrument', label: 'Ativo (cotas)' },
    { name: 'holdings_units', label: 'Quantidade de cotas' },
    { name: 'statement_date', label: 'Data do extrato' },
  ],
  COMPLEMENTARY_PROOF: [
    { name: 'reference', label: 'Referência' },
    { name: 'summary', label: 'Resumo' },
  ],
};

export function buildReviewDraft(evidence: Pick<EvidenceItem, 'document_type' | 'extraction_payload' | 'confirmed_fields'>): ReviewFieldDraft[] {
  const confirmedByName = new Map((evidence.confirmed_fields ?? []).map(item => [item.name, item]));
  const extracted = evidence.extraction_payload?.fields ?? [];
  if (extracted.length > 0) {
    return extracted.map(field => {
      const confirmed = confirmedByName.get(field.name);
      return {
        name: field.name,
        label: field.label,
        originalValue: field.original_value,
        value: confirmed?.value ?? field.normalized_value ?? '',
        sourceSpan: field.source_span,
        page: field.page,
        needsConfirmation: field.needs_confirmation && !confirmed,
        note: field.note,
      };
    });
  }

  return REQUIRED_TEMPLATES[evidence.document_type].map(template => {
    const confirmed = confirmedByName.get(template.name);
    return {
      name: template.name,
      label: template.label,
      originalValue: '',
      value: confirmed?.value ?? '',
      sourceSpan: confirmed?.source_span ?? null,
      page: confirmed?.page ?? 1,
      needsConfirmation: !confirmed,
      note: 'Preenchimento manual a partir do documento original.',
    };
  });
}

export function splitHighlightedText(rawContent: string, span: string | null): { before: string; match: string; after: string } | null {
  if (!span) return null;
  const index = rawContent.indexOf(span);
  if (index === -1) return null;
  return {
    before: rawContent.slice(0, index),
    match: rawContent.slice(index, index + span.length),
    after: rawContent.slice(index + span.length),
  };
}
