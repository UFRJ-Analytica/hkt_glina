'use client';

import { useState } from 'react';
import { formatPercent } from './allocation';
import type { Plan, PlanVersion } from './api';

export function Comparison({ people, from, to, toLabel }: {
  people: Plan['beneficiaries']; from: PlanVersion; to: Pick<PlanVersion, 'allocations'>; toLabel: string;
}) {
  function share(version: Pick<PlanVersion, 'allocations'>, id: string) {
    const item = version.allocations.find(allocation => allocation.beneficiary_id === id);
    return item ? formatPercent(item.bps) : '—';
  }

  return <table className="comparison">
    <caption className="sr-only">Comparação da divisão de cotas entre as duas versões</caption>
    <thead><tr><th scope="col">Beneficiário</th><th scope="col">Versão {from.number}</th><th scope="col">{toLabel}</th></tr></thead>
    <tbody>{people.map(person => <tr key={person.id}>
      <th scope="row">{person.name}</th><td>{share(from, person.id)}</td><td>{share(to, person.id)}</td>
    </tr>)}</tbody>
  </table>;
}

export function History({ plan }: { plan: Plan }) {
  const [active, ...previous] = plan.versions;
  const [selected, setSelected] = useState(previous[0]?.number);
  const baseline = previous.find(version => version.number === selected);

  return <section className="panel history" aria-labelledby="history-title">
    <h2 id="history-title">Histórico de versões</h2>
    <p className="muted">Compare a divisão atual com uma versão substituída.</p>
    <div className="current-version"><strong>Versão {active.number}</strong><span className="badge active">Ativa</span></div>
    {previous.length ? <>
      <label className="select-label" htmlFor="compare-version">Comparar com</label>
      <select id="compare-version" value={selected} onChange={event => setSelected(Number(event.target.value))}>
        {previous.map(version => <option key={version.number} value={version.number}>Versão {version.number} · Substituída</option>)}
      </select>
      {baseline && <Comparison people={plan.beneficiaries} from={baseline} to={active} toLabel={`Versão ${active.number} (ativa)`} />}
    </> : <p className="muted small">Ainda não há versões anteriores para comparar.</p>}
  </section>;
}
