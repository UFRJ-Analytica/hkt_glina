import assert from 'node:assert/strict';
import test from 'node:test';
import { activatePlan, ApiError, getPlan, getPlanAfterActivation } from '../src/api.ts';

const planId = '00000000-0000-4000-8000-000000000001';
const otherPlanId = '00000000-0000-4000-8000-000000000002';
const allocations = [{ beneficiary_id: 'marina', bps: 6025 }, { beneficiary_id: 'pedro', bps: 3975 }];

function snapshot(plan_id: string, revision: number) {
  return {
    plan_id, revision, holder_name: 'Titular',
    position: { label: 'Cotas', custodian_location: 'Demo', units: 100 },
    beneficiaries: [{ id: 'marina', name: 'Marina' }, { id: 'pedro', name: 'Pedro' }],
    versions: [{ number: revision, status: 'ACTIVE', allocations }],
  };
}

test('envia o ID e a revisão do plano que foi revisado', async t => {
  const fetch = t.mock.method(globalThis, 'fetch', async () => Response.json(snapshot(planId, 2)));
  const receipt = await activatePlan(planId, 1, allocations, 'pedido');
  assert.equal(fetch.mock.callCount(), 1);
  const [path, init] = fetch.mock.calls[0].arguments;
  assert.equal(path, '/api/v1/plans/demo/activate');
  assert.equal(init?.method, 'POST');
  assert.equal(new Headers(init?.headers).get('Idempotency-Key'), 'pedido');
  assert.deepEqual(JSON.parse(String(init?.body)), { expected_plan_id: planId, expected_revision: 1, allocations });
  assert.deepEqual(receipt, { planId, version: 2 });
});

test('distingue troca de plano de revisão obsoleta no conflito 409', async t => {
  const fetch = t.mock.method(globalThis, 'fetch', async () => Response.json({ code: 'STALE_REVISION' }, { status: 409 }));
  fetch.mock.mockImplementationOnce(async () => Response.json({ code: 'STALE_PLAN', correlation_id: 'ref' }, { status: 409 }));
  await assert.rejects(activatePlan(planId, 1, allocations, 'pedido'), (error: unknown) =>
    error instanceof ApiError && error.status === 409 && error.correlationId === 'ref' && /sessão/i.test(error.message));
  await assert.rejects(activatePlan(planId, 1, allocations, 'pedido'), (error: unknown) =>
    error instanceof ApiError && error.status === 409 && /O plano mudou/.test(error.message));
});

test('rejeita um plano sem ID válido antes da confirmação', async t => {
  t.mock.method(globalThis, 'fetch', async () => Response.json(snapshot('não é UUID', 1)));
  await assert.rejects(getPlan(), (error: unknown) => error instanceof ApiError && error.status === 0);
});

test('recupera somente com GET sem cache e separa a confirmação da versão atual', async t => {
  let reads = 0;
  const fetch = t.mock.method(globalThis, 'fetch', async () =>
    ++reads === 1 ? Response.json({}, { status: 503 }) : Response.json(snapshot(planId, 3)));
  const receipt = { planId, version: 2 };
  await assert.rejects(getPlanAfterActivation(receipt), (error: unknown) => error instanceof ApiError && error.status === 503);
  const loaded = await getPlanAfterActivation(receipt);
  assert.equal(loaded.activatedVersion, 2);
  assert.equal(loaded.plan.versions[0].number, 3);
  assert.equal(fetch.mock.callCount(), 2);
  for (const { arguments: [path, init] } of fetch.mock.calls) {
    assert.equal(path, '/api/v1/plans/demo');
    assert.equal(init?.method ?? 'GET', 'GET');
    assert.equal(init?.cache, 'no-store');
  }
});

test('não associa o recibo ao plano de uma nova sessão', async t => {
  t.mock.method(globalThis, 'fetch', async () => Response.json(snapshot(otherPlanId, 2)));
  const loaded = await getPlanAfterActivation({ planId, version: 2 });
  assert.equal(loaded.plan.plan_id, otherPlanId);
  assert.equal(loaded.activatedVersion, null);
});
