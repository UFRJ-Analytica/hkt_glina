import { z } from 'zod';
import { ApiError } from './api.ts';

export const assetClassCodeSchema = z.enum([
  'OFFSHORE_INVESTMENT',
  'CRYPTO_WEB3',
  'REAL_ESTATE',
  'EQUITY_COMPANY',
  'BR_FINANCIAL',
  'PENSION_INSURANCE',
  'DIGITAL_IP',
]);

export type AssetClassCode = z.infer<typeof assetClassCodeSchema>;

export const successionRegimeSchema = z.enum([
  'INVENTORY_LEGITIMA',
  'OUTSIDE_INVENTORY',
  'PROGRAMMABLE_ONCHAIN',
]);

export type SuccessionRegimeCode = z.infer<typeof successionRegimeSchema>;

export const jurisdictionSchema = z.enum(['BR', 'US', 'OFFSHORE', 'GLOBAL']);
export type JurisdictionCode = z.infer<typeof jurisdictionSchema>;

const legalArticleSchema = z.object({
  code: z.string(),
  law_name: z.string(),
  law_number: z.string(),
  article_ref: z.string(),
  topic: z.string(),
  summary: z.string(),
  verbatim_text: z.string(),
  applies_to_classes: z.array(z.string()),
  source_repo: z.string(),
  source_url: z.string(),
  content_sha256: z.string(),
});

export type LegalArticle = z.infer<typeof legalArticleSchema>;

const legalCorpusSchema = z.object({
  source_attribution: z.string(),
  license_note: z.string(),
  disclaimer: z.string(),
  article_count: z.number().int(),
  corpus_merkle_root: z.string(),
  articles: z.array(legalArticleSchema),
});

export type LegalCorpus = z.infer<typeof legalCorpusSchema>;

const assetClassMetaSchema = z.object({
  code: assetClassCodeSchema,
  label: z.string(),
  short_label: z.string(),
  description: z.string(),
  default_jurisdiction: jurisdictionSchema,
  default_regime: successionRegimeSchema,
  metadata_hint: z.string(),
  legal_article_codes: z.array(z.string()),
});

export type AssetClassMeta = z.infer<typeof assetClassMetaSchema>;

const heirProfileSchema = z.object({
  heir_id: z.string(),
  name: z.string(),
  relationship: z.string(),
  is_necessary_heir: z.boolean(),
  is_minor: z.boolean(),
});

const assetAllocationSchema = z.object({
  heir_id: z.string(),
  heir_name: z.string(),
  relationship: z.string(),
  is_necessary_heir: z.boolean(),
  is_minor: z.boolean(),
  bps: z.number().int(),
});

const portfolioAssetSchema = z.object({
  id: z.uuid(),
  asset_class: assetClassCodeSchema,
  asset_class_label: z.string(),
  title: z.string(),
  custodian: z.string(),
  jurisdiction: jurisdictionSchema,
  succession_regime: successionRegimeSchema,
  estimated_value_cents: z.number().int(),
  currency_code: z.string(),
  metadata: z.record(z.string(), z.string()),
  allocations: z.array(assetAllocationSchema),
  leaf_hash: z.string(),
  legal_article_codes: z.array(z.string()),
  created_at: z.string(),
});

export type PortfolioAsset = z.infer<typeof portfolioAssetSchema>;

const legalAlertSchema = z.object({
  severity: z.enum(['OK', 'WARNING', 'BLOCKER']),
  code: z.string(),
  title: z.string(),
  detail: z.string(),
  article_codes: z.array(z.string()),
});

const heirDistributionSchema = z.object({
  heir_id: z.string(),
  heir_name: z.string(),
  relationship: z.string(),
  is_necessary_heir: z.boolean(),
  is_minor: z.boolean(),
  inventory_cents: z.number().int(),
  outside_inventory_cents: z.number().int(),
  total_cents: z.number().int(),
  inventory_share_bps: z.number().int(),
});

const legitimaSchema = z.object({
  total_portfolio_cents: z.number().int(),
  inventory_base_cents: z.number().int(),
  outside_inventory_cents: z.number().int(),
  programmable_onchain_cents: z.number().int(),
  necessary_heirs_inventory_cents: z.number().int(),
  third_party_inventory_cents: z.number().int(),
  necessary_heirs_share_bps: z.number().int(),
  minimum_required_bps: z.number().int(),
  legitima_compliant: z.boolean(),
  deficit_cents: z.number().int(),
  has_minor_heir: z.boolean().optional().default(false),
  estimated_itcmd_rate_bps: z.number().int().optional().default(0),
  estimated_itcmd_cents: z.number().int().optional().default(0),
  itcmd_exempt_cents: z.number().int().optional().default(0),
  itcmd_disclaimer: z.string().optional().default(''),
  heir_summaries: z.array(heirDistributionSchema),
  alerts: z.array(legalAlertSchema),
});

const aiOpinionSchema = z.object({
  provider_mode: z.enum(['DETERMINISTIC_RAG', 'ANTHROPIC_CLAUDE_RAG']),
  model_id: z.string(),
  headline: z.string(),
  summary: z.string(),
  recommendations: z.array(z.string()),
  cited_articles: z.array(legalArticleSchema),
  disclaimer: z.string(),
});

const chainBlockSchema = z.object({
  id: z.uuid(),
  block_number: z.number().int(),
  tx_hash: z.string(),
  block_hash: z.string(),
  prev_hash: z.string(),
  merkle_root: z.string(),
  legal_corpus_root: z.string(),
  contract_address: z.string(),
  contract_method: z.string(),
  event_type: z.string(),
  status: z.enum(['CONFIRMED', 'REVERTED']),
  gas_used: z.number().int(),
  payload_summary: z.record(z.string(), z.unknown()),
  created_at: z.string(),
});

export type ChainBlock = z.infer<typeof chainBlockSchema>;

const contractStateSchema = z.object({
  network_name: z.string(),
  contract_name: z.string(),
  contract_address: z.string(),
  solidity_version: z.string(),
  source_sha256: z.string(),
  source_code: z.string(),
  plan_merkle_root: z.string(),
  legal_corpus_root: z.string(),
  registered_asset_count: z.number().int(),
  guardian_threshold: z.number().int(),
  legitima_compliant: z.boolean(),
  total_blocks: z.number().int(),
  latest_block_hash: z.string(),
  privacy_guarantee: z.string(),
});

const liveCaseSyncSchema = z.object({
  case_id: z.uuid(),
  case_status: z.string(),
  policy_id: z.string(),
  policy_version: z.string(),
  evidences_accepted: z.number().int(),
  evidences_required: z.number().int(),
  evidences_sealed: z.boolean(),
  distinct_guardians_confirmed: z.number().int(),
  disputed: z.boolean(),
  revoked: z.boolean(),
  settled: z.boolean(),
});

const vaultOverviewSchema = z.object({
  plan_id: z.uuid(),
  holder_name: z.string(),
  heirs: z.array(heirProfileSchema),
  asset_classes: z.array(assetClassMetaSchema),
  assets: z.array(portfolioAssetSchema),
  legitima: legitimaSchema,
  ai_opinion: aiOpinionSchema,
  contract: contractStateSchema,
  blocks: z.array(chainBlockSchema),
  live_case: liveCaseSyncSchema.nullable().optional(),
});

export type VaultOverview = z.infer<typeof vaultOverviewSchema>;

const chainVerificationSchema = z.object({
  chain_valid: z.boolean(),
  merkle_valid: z.boolean(),
  verified_blocks: z.number().int(),
  expected_merkle_root: z.string(),
  latest_block_merkle_root: z.string(),
  legal_corpus_root: z.string(),
  block_errors: z.array(z.string()),
  asset_proofs: z.array(
    z.object({
      asset_id: z.uuid(),
      title: z.string(),
      asset_class: assetClassCodeSchema,
      leaf_hash: z.string(),
      proof_steps: z.array(z.string()),
      verified_against_root: z.boolean(),
    }),
  ),
  checked_at: z.string(),
});

export type ChainVerification = z.infer<typeof chainVerificationSchema>;

const contractSimulationSchema = z.object({
  method: z.string(),
  status: z.enum(['CONFIRMED', 'REVERTED']),
  revert_reason: z.string().nullable(),
  emitted_event: z.string().nullable(),
  gas_used: z.number().int(),
  tx_hash: z.string(),
  block_number: z.number().int(),
  contract_address: z.string(),
  merkle_root: z.string(),
  checks: z.array(
    z.object({
      expression: z.string(),
      revert_code: z.string(),
      passed: z.boolean(),
      detail: z.string(),
    }),
  ),
  block: chainBlockSchema,
});

export type ContractSimulation = z.infer<typeof contractSimulationSchema>;

export type CreateAssetInput = {
  asset_class: AssetClassCode;
  title: string;
  custodian: string;
  jurisdiction: JurisdictionCode;
  succession_regime?: SuccessionRegimeCode;
  estimated_value_brl: number;
  identifier_reference: string;
  notes?: string;
  allocations: Array<{ heir_id: string; bps: number }>;
};

export type SimulateContractInput = {
  evidence_sealed: boolean;
  guardian_approvals: number;
  disputed: boolean;
  enforce_legitima: boolean;
  minor_representative_approved?: boolean;
};

export type CreateVaultHeirInput = {
  name: string;
  relationship: string;
  is_necessary_heir: boolean;
  is_minor: boolean;
};

const problemSchema = z.object({
  code: z.string().optional(),
  message: z.string().optional(),
  correlation_id: z.string().optional(),
});

async function fetchJson<T>(path: string, schema: z.ZodType<T>, options?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api/v1${path}`, { credentials: 'same-origin', cache: 'no-store', ...options });
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') throw error;
    throw new ApiError(0, 'Não foi possível conectar ao cofre da demonstração. Tente novamente.');
  }

  const payload: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const problem = problemSchema.safeParse(payload);
    const detail = problem.data?.message;
    const message =
      response.status === 401
        ? 'Sessão do titular não iniciada.'
        : detail || 'Não foi possível concluir a operação no cofre. Confira os dados e tente novamente.';
    throw new ApiError(response.status, message, problem.data?.correlation_id);
  }

  const parsed = schema.safeParse(payload);
  if (!parsed.success) {
    throw new ApiError(0, 'O servidor retornou uma resposta inesperada para o cofre.');
  }
  return parsed.data;
}

export function getVaultOverview(signal?: AbortSignal) {
  return fetchJson('/vault/overview', vaultOverviewSchema, { signal });
}

export function registerVaultAsset(input: CreateAssetInput) {
  return fetchJson('/vault/assets', vaultOverviewSchema, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-Continuum-Demo': '1' },
    body: JSON.stringify(input),
  });
}

export function removeVaultAsset(assetId: string) {
  return fetchJson(`/vault/assets/${assetId}`, vaultOverviewSchema, {
    method: 'DELETE',
    headers: { 'X-Continuum-Demo': '1' },
  });
}

export function registerVaultHeir(input: CreateVaultHeirInput) {
  return fetchJson('/vault/heirs', vaultOverviewSchema, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-Continuum-Demo': '1' },
    body: JSON.stringify(input),
  });
}

export function removeVaultHeir(heirId: string) {
  return fetchJson(`/vault/heirs/${encodeURIComponent(heirId)}`, vaultOverviewSchema, {
    method: 'DELETE',
    headers: { 'X-Continuum-Demo': '1' },
  });
}

export function verifyVaultChain() {
  return fetchJson('/vault/verify-chain', chainVerificationSchema, {
    method: 'POST',
    headers: { 'X-Continuum-Demo': '1' },
  });
}

export function simulateVaultContract(input: SimulateContractInput) {
  return fetchJson('/vault/simulate-contract', contractSimulationSchema, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-Continuum-Demo': '1' },
    body: JSON.stringify(input),
  });
}

export function getLegalCorpus(params?: { query?: string; assetClass?: string }, signal?: AbortSignal) {
  const qs = new URLSearchParams();
  if (params?.query) qs.set('query', params.query);
  if (params?.assetClass) qs.set('asset_class', params.assetClass);
  const suffix = qs.toString() ? `?${qs.toString()}` : '';
  return fetchJson(`/legal/corpus${suffix}`, legalCorpusSchema, { signal });
}

const brlFormatter = new Intl.NumberFormat('pt-BR', {
  style: 'currency',
  currency: 'BRL',
  maximumFractionDigits: 2,
});

export function formatBrlFromCents(cents: number): string {
  return brlFormatter.format(cents / 100);
}

export function formatPercentBps(bps: number): string {
  const pct = bps / 100;
  return `${pct.toLocaleString('pt-BR', { minimumFractionDigits: pct % 1 === 0 ? 0 : 1, maximumFractionDigits: 2 })}%`;
}

export function shortHash(hash: string, left = 10, right = 6): string {
  if (hash.length <= left + right + 3) return hash;
  return `${hash.slice(0, left)}…${hash.slice(-right)}`;
}
