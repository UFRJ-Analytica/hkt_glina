import assert from 'node:assert/strict';
import test from 'node:test';
import { ApiError } from '../src/api.ts';
import { confirmGuardianCase } from '../src/guardian-api.ts';

const digest = 'a'.repeat(64);

test('envia cabeçalhos corretos e exige authorization_granted=false no quórum', async t => {
  const fetch = t.mock.method(globalThis, 'fetch', async () =>
    Response.json({
      case_id: 'case-1',
      organization_id: 'org_continuum_br',
      holder_name: 'Augusto Almeida',
      plan_version: 2,
      case_status: 'REPORTED',
      guardian_revision: 1,
      snapshot_digest: digest,
      quorum_threshold: 2,
      eligible_guardians_count: 3,
      active_confirmations_count: 2,
      quorum_reached: true,
      quorum_reached_at: '2026-11-29T18:30:00Z',
      authorization_granted: false,
      current_actor_assigned: true,
      current_actor_confirmed: true,
      guardians: [],
      confirmations: [],
      privacy_notice: 'Sem detalhes patrimoniais.',
      quorum_notice: 'Quórum atingido, mas não é autorização.',
    }),
  );

  const detail = await confirmGuardianCase(
    'case-1',
    { expected_plan_version: 2, expected_snapshot_digest: digest, note: 'Confirmo' },
    'key-123',
  );
  assert.equal(detail.quorum_reached, true);
  assert.equal(detail.authorization_granted, false);
  const [path, init] = fetch.mock.calls[0].arguments;
  assert.equal(path, '/api/v1/demo/guardian/cases/case-1/confirmations');
  assert.equal(new Headers(init?.headers).get('X-Continuum-Demo'), '1');
  assert.equal(new Headers(init?.headers).get('Idempotency-Key'), 'key-123');
});

test('explica rejeição de mesma pessoa duplicada e snapshot obsoleto', async t => {
  const fetch = t.mock.method(globalThis, 'fetch', async () =>
    Response.json({ code: 'DUPLICATE_GUARDIAN_CONFIRMATION' }, { status: 409 }),
  );
  await assert.rejects(
    confirmGuardianCase(
      'case-1',
      { expected_plan_version: 2, expected_snapshot_digest: digest, note: null },
      'key-1',
    ),
    (error: unknown) =>
      error instanceof ApiError
      && error.status === 409
      && /mesma pessoa/.test(error.message),
  );

  fetch.mock.mockImplementationOnce(async () =>
    Response.json({ code: 'STALE_SNAPSHOT' }, { status: 409 }),
  );
  await assert.rejects(
    confirmGuardianCase(
      'case-1',
      { expected_plan_version: 2, expected_snapshot_digest: '0'.repeat(64), note: null },
      'key-2',
    ),
    (error: unknown) =>
      error instanceof ApiError
      && error.status === 409
      && /obsoleta/i.test(error.message),
  );
});
