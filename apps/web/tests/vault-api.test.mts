import assert from 'node:assert/strict';
import test from 'node:test';
import {
  formatBrlFromCents,
  formatPercentBps,
  getLegalCorpus,
  shortHash,
  simulateVaultContract,
  verifyVaultChain,
} from '../src/vault-api.ts';

test('formata valores em centavos BRL, percentuais bps e hashes encurtados', () => {
  assert.match(formatBrlFromCents(565000000), /5\.650\.000,00/);
  assert.equal(formatPercentBps(5000), '50%');
  assert.equal(formatPercentBps(6250), '62,5%');
  assert.equal(shortHash('0x1234567890abcdef1234567890abcdef', 8, 6), '0x123456…abcdef');
});

test('consulta corpus legal brasileiro e valida estrutura Zod', async () => {
  const originalFetch = globalThis.fetch;
  globalThis.fetch = (async () =>
    new Response(
      JSON.stringify({
        source_attribution: 'ctresb/leis (MIT)',
        license_note: 'Domínio Público',
        disclaimer: 'Uso demo',
        article_count: 1,
        corpus_merkle_root: '0x' + 'a'.repeat(64),
        articles: [
          {
            code: 'CC-1846',
            law_name: 'Código Civil Brasileiro',
            law_number: 'Lei nº 10.406/2002',
            article_ref: 'Art. 1.846',
            topic: 'Reserva obrigatória da legítima',
            summary: 'Metade dos bens da herança.',
            verbatim_text: 'Art. 1.846. Pertence aos herdeiros necessários...',
            applies_to_classes: ['REAL_ESTATE'],
            source_repo: 'ctresb/leis (MIT)',
            source_url: 'https://www.planalto.gov.br',
            content_sha256: 'b'.repeat(64),
          },
        ],
      }),
      { status: 200, headers: { 'Content-Type': 'application/json' } },
    )) as typeof fetch;

  try {
    const corpus = await getLegalCorpus({ query: 'legítima' });
    assert.equal(corpus.article_count, 1);
    assert.equal(corpus.articles[0].code, 'CC-1846');
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test('envia cabeçalho demo ao verificar cadeia Merkle e simular contrato na Testnet', async () => {
  const originalFetch = globalThis.fetch;
  const seenHeaders: Array<string | null> = [];
  globalThis.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const headers = new Headers(init?.headers);
    seenHeaders.push(headers.get('X-Continuum-Demo'));
    const url = String(input);
    if (url.includes('/verify-chain')) {
      return new Response(
        JSON.stringify({
          chain_valid: true,
          merkle_valid: true,
          verified_blocks: 2,
          expected_merkle_root: '0x' + 'c'.repeat(64),
          latest_block_merkle_root: '0x' + 'c'.repeat(64),
          legal_corpus_root: '0x' + 'd'.repeat(64),
          block_errors: [],
          asset_proofs: [],
          checked_at: '2026-11-30T00:00:00Z',
        }),
        { status: 200, headers: { 'Content-Type': 'application/json' } },
      );
    }
    return new Response(
      JSON.stringify({
        method: 'ContinuumSuccessionVault.executeSuccession()',
        status: 'REVERTED',
        revert_reason: 'QUORUM_NOT_REACHED',
        emitted_event: null,
        gas_used: 48210,
        tx_hash: '0x' + 'e'.repeat(64),
        block_number: 2,
        contract_address: '0x' + '1'.repeat(40),
        merkle_root: '0x' + 'c'.repeat(64),
        checks: [
          {
            expression: 'require(guardianApprovalsCount >= GUARDIAN_THRESHOLD, "QUORUM_NOT_REACHED")',
            revert_code: 'QUORUM_NOT_REACHED',
            passed: false,
            detail: 'Quórum insuficiente',
          },
        ],
        block: {
          id: '11111111-1111-4111-8111-111111111111',
          block_number: 2,
          tx_hash: '0x' + 'e'.repeat(64),
          block_hash: '0x' + 'f'.repeat(64),
          prev_hash: '0x' + 'a'.repeat(64),
          merkle_root: '0x' + 'c'.repeat(64),
          legal_corpus_root: '0x' + 'd'.repeat(64),
          contract_address: '0x' + '1'.repeat(40),
          contract_method: 'executeSuccession()',
          event_type: 'CONTRACT_SIMULATION_REVERTED',
          status: 'REVERTED',
          gas_used: 48210,
          payload_summary: { revert_reason: 'QUORUM_NOT_REACHED' },
          created_at: '2026-11-30T00:00:00Z',
        },
      }),
      { status: 200, headers: { 'Content-Type': 'application/json' } },
    );
  }) as typeof fetch;

  try {
    const verified = await verifyVaultChain();
    assert.equal(verified.chain_valid, true);
    const sim = await simulateVaultContract({
      evidence_sealed: true,
      guardian_approvals: 1,
      disputed: false,
      enforce_legitima: true,
    });
    assert.equal(sim.status, 'REVERTED');
    assert.equal(sim.revert_reason, 'QUORUM_NOT_REACHED');
    assert.deepEqual(seenHeaders, ['1', '1']);
  } finally {
    globalThis.fetch = originalFetch;
  }
});
