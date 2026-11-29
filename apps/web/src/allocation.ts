export type Allocation = { beneficiary_id: string; bps: number };

const percent = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 2 });

export function formatPercent(bps: number) {
  return `${percent.format(bps / 100)}%`;
}

export function allocationInput(bps: number) {
  return (bps / 100).toString().replace('.', ',');
}

export function parseAllocation(value: string): number | null {
  if (!/^\d{1,3}(?:[,.]\d{1,2})?$/.test(value.trim())) return null;
  const [whole, fraction = ''] = value.trim().split(/[,.]/);
  const bps = Number(whole) * 100 + Number(fraction.padEnd(2, '0'));
  return bps <= 10000 ? bps : null;
}

export function validateAllocation(ids: string[], values: string[]) {
  if (ids.length !== values.length || new Set(ids).size !== ids.length) {
    return { total: null, allocations: null };
  }

  const allocations: Allocation[] = [];
  for (const [index, id] of ids.entries()) {
    const bps = parseAllocation(values[index]);
    if (bps === null) return { total: null, allocations: null };
    allocations.push({ beneficiary_id: id, bps });
  }

  const total = allocations.reduce((sum, item) => sum + item.bps, 0);
  return { total, allocations: total === 10000 && allocations.every(item => item.bps > 0) ? allocations : null };
}
