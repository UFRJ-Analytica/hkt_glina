import assert from 'node:assert/strict';
import test from 'node:test';
import { parseAllocation, validateAllocation } from '../src/allocation.ts';

test('converte percentuais de PT-BR em pontos-base exatos', () => {
  assert.equal(parseAllocation('60,25'), 6025);
  assert.equal(parseAllocation('39.75'), 3975);
  assert.equal(parseAllocation('30,001'), null);
  assert.equal(parseAllocation('1e2'), null);
});

test('só permite a divisão completa de 100% entre beneficiários distintos', () => {
  assert.deepEqual(validateAllocation(['marina', 'pedro'], ['60,25', '39,75']), {
    total: 10000,
    allocations: [{ beneficiary_id: 'marina', bps: 6025 }, { beneficiary_id: 'pedro', bps: 3975 }],
  });
  assert.equal(validateAllocation(['marina', 'pedro'], ['60', '39,99']).allocations, null);
  assert.equal(validateAllocation(['marina', 'pedro'], ['60', '40,01']).allocations, null);
  assert.equal(validateAllocation(['marina', 'marina'], ['60', '40']).allocations, null);
  assert.equal(validateAllocation(['marina', 'pedro'], ['100', '0']).allocations, null);
  assert.equal(validateAllocation(['marina', 'pedro'], ['100']).allocations, null);
});
