'use client';

import { useEffect, useState } from 'react';
import { CASE_STATUS_LABELS } from './decision-api';
import { ErrorNotice } from './notice';
import {
  executeBeneficiarySettlement,
  getBeneficiarySettlement,
} from './settlement-api';
import type { SettlementKind, SettlementOverview } from './settlement-api';

const numberFmt = new Intl.NumberFormat('pt-BR');

export default function BeneficiarySettlement() {
  const [overview, setOverview] = useState<SettlementOverview | null>(null);
  const [selectedKind, setSelectedKind] = useState<SettlementKind>('REDEMPTION');
  const [destination, setDestination] = useState('Conta custódia sintética · Pedro (DEMO)');
  const [requestKey, setRequestKey] = useState(() => crypto.randomUUID());
  const [refreshTick, setRefreshTick] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);

  useEffect(() => {
    const controller = new AbortController();
    setError(null);
    void getBeneficiarySettlement(controller.signal)
      .then(data => {
        if (!controller.signal.aborted) setOverview(data);
      })
      .catch(problem => {
        if (!controller.signal.aborted) setError(problem);
      });
    return () => controller.abort();
  }, [refreshTick]);

  async function confirmSettlement() {
    if (!overview || busy || destination.trim().length < 4) return;
    setBusy(true);
    setError(null);
    try {
      await executeBeneficiarySettlement(
        { kind: selectedKind, destination_label: destination.trim() },
        requestKey,
      );
      setRefreshTick(v => v + 1);
    } catch (problem) {
      setError(problem);
    } finally {
      setBusy(false);
    }
  }

  if (!overview) {
    return (
      <section className="subpanel">
        <ErrorNotice error={error} />
        {!error && <p className="muted small" role="status">Carregando prévia de portabilidade e resgate…</p>}
      </section>
    );
  }

  const stageBanner = overview.stage === 'SETTLED_SIMULATED'
    ? { label: 'Etapa 3 · Liquidação simulada concluída', tone: 'success' }
    : overview.stage === 'AUTHORIZED_READY'
      ? { label: 'Etapa 2 · Caso autorizado (escolha liberada)', tone: 'success' }
      : { label: 'Etapa 1 · Prévia simulada (ainda NÃO autorizado)', tone: 'warning-notice' };

  return (
    <section className="subpanel" aria-labelledby="settlement-title">
      <div className="panel-top">
        <div>
          <p className="eyebrow">Simulação de saída · {overview.policy_id} v{overview.policy_version}</p>
          <h2 id="settlement-title">Comparar portabilidade e resgate</h2>
        </div>
        <span className={`badge ${overview.stage === 'SETTLED_SIMULATED' ? 'active' : 'badge-demo'}`}>
          {CASE_STATUS_LABELS[overview.case_status]}
        </span>
      </div>

      <p className={`notice ${stageBanner.tone}`} role="status">
        <strong>{stageBanner.label}</strong>
        {overview.stage === 'PREVIEW_NOT_AUTHORIZED' && (
          <> — Prévia apenas informativa. A liquidação simulada só é liberada quando o caso estiver <strong>AUTORIZADO</strong> sem pendências, janela encerrada e sem contestação ou revogação.</>
        )}
        {overview.stage === 'AUTHORIZED_READY' && (
          <> — Caso autorizado! Escolha abaixo portabilidade ou resgate para registrar uma única execução no livro-razão de demonstração (fora da blockchain, sem dinheiro real).</>
        )}
        {overview.stage === 'SETTLED_SIMULATED' && (
          <> — Sua alocação foi liquidada uma única vez no livro-razão de demonstração. Novos envios não movimentam saldo novamente.</>
        )}
      </p>

      {overview.stage === 'PREVIEW_NOT_AUTHORIZED' && overview.blocking_reasons.length > 0 && (
        <div className="notice info-notice">
          <strong>Por que a escolha ainda está bloqueada</strong>
          <ul className="alert-list">
            {overview.blocking_reasons.map(reason => (
              <li key={reason.code}><code>{reason.code}</code>: {reason.message}</li>
            ))}
          </ul>
          <div className="actions">
            <button type="button" className="button secondary compact-btn" onClick={() => setRefreshTick(v => v + 1)}>
              Atualizar autorização / janela
            </button>
          </div>
        </div>
      )}

      <div className="quote-grid">
        {overview.quotes.map(quote => (
          <div
            key={quote.kind}
            className={`quote-card ${selectedKind === quote.kind && overview.stage !== 'SETTLED_SIMULATED' ? 'quote-card-selected' : ''}`}
          >
            <p className="eyebrow">{quote.kind === 'PORTABILITY' ? 'Opção A · Portabilidade' : 'Opção B · Resgate simulado'}</p>
            <strong>
              {quote.kind === 'PORTABILITY'
                ? `${numberFmt.format(quote.units)} cotas integrais`
                : `${numberFmt.format(quote.net_amount)} ${quote.currency} líquidos`}
            </strong>
            <p className="muted small">{quote.summary}</p>
            <dl className="quote-breakdown">
              <div><dt>Valor bruto (NAV {quote.nav_per_unit})</dt><dd>{numberFmt.format(quote.gross_amount)} {quote.currency}</dd></div>
              <div><dt>Penalidade fictícia</dt><dd>{quote.penalty_bps / 100}% ({numberFmt.format(quote.penalty_amount)} {quote.currency})</dd></div>
              <div><dt>Carência fictícia</dt><dd>{quote.holding_days} de {quote.lockup_days} dias</dd></div>
            </dl>
            {overview.stage !== 'SETTLED_SIMULATED' && (
              <button
                type="button"
                className={`button ${selectedKind === quote.kind ? 'primary' : 'secondary'} compact-btn`}
                onClick={() => {
                  setSelectedKind(quote.kind);
                  setRequestKey(crypto.randomUUID());
                }}
              >
                {selectedKind === quote.kind ? 'Opção selecionada' : 'Selecionar esta opção'}
              </button>
            )}
          </div>
        ))}
      </div>

      {overview.stage !== 'SETTLED_SIMULATED' && (
        <div className="subpanel">
          <label className="select-label" htmlFor="settlement-dest">
            Destino fictício ({selectedKind === 'PORTABILITY' ? 'conta de custódia elegível' : 'conta de moeda DEMO-USD'})
          </label>
          <input
            id="settlement-dest"
            className="text-input"
            type="text"
            value={destination}
            onChange={event => setDestination(event.target.value)}
          />
          <ErrorNotice error={error} />
          <div className="actions">
            <button
              type="button"
              className="button primary"
              disabled={busy || !overview.execution_allowed || destination.trim().length < 4}
              onClick={confirmSettlement}
            >
              {busy
                ? 'Executando no livro-razão demo…'
                : overview.execution_allowed
                  ? `Confirmar ${selectedKind === 'PORTABILITY' ? 'portabilidade' : 'resgate'} (liquidação simulada)`
                  : 'Aguardando autorização do caso para liquidar'}
            </button>
          </div>
        </div>
      )}

      {overview.receipt && (
        <div className="receipt-box" aria-labelledby="receipt-title">
          <div className="panel-top">
            <div>
              <p className="eyebrow">Recibo verificável de demonstração · Ordem {overview.receipt.order_id.slice(0, 8)}</p>
              <h3 id="receipt-title" className="subheading" style={{ marginTop: '.25rem' }}>
                {overview.receipt.receipt_label}
              </h3>
            </div>
            <span className="badge active">Liquidação simulada</span>
          </div>
          <dl className="meta-grid">
            <div><dt>Modalidade</dt><dd>{overview.receipt.kind === 'PORTABILITY' ? 'Portabilidade' : 'Resgate'}</dd></div>
            <div><dt>Destino fictício</dt><dd>{overview.receipt.destination_label}</dd></div>
            <div><dt>Cotas</dt><dd>{numberFmt.format(overview.receipt.units)} cotas</dd></div>
            <div><dt>Líquido / Penalidade</dt><dd>{numberFmt.format(overview.receipt.net_amount)} {overview.receipt.currency} (penalidade {numberFmt.format(overview.receipt.penalty_amount)})</dd></div>
            <div><dt>Modo de liquidação</dt><dd><code>SIMULATED_LEDGER</code> (fora da blockchain)</dd></div>
            <div><dt>Política</dt><dd>{overview.receipt.policy_id} v{overview.receipt.policy_version}</dd></div>
          </dl>
          <p className="eyebrow">Lançamentos no livro-razão de demonstração (PostgreSQL)</p>
          <table className="comparison">
            <thead>
              <tr>
                <th scope="col">Conta demo</th>
                <th scope="col">Ativo</th>
                <th scope="col">Movimento</th>
                <th scope="col">Saldo após</th>
              </tr>
            </thead>
            <tbody>
              {overview.receipt.ledger_entries.map(entry => (
                <tr key={entry.id}>
                  <td><code>{entry.account_code}</code></td>
                  <td><code>{entry.asset_code}</code></td>
                  <td>{entry.delta > 0 ? `+${numberFmt.format(entry.delta)}` : numberFmt.format(entry.delta)}</td>
                  <td>{numberFmt.format(entry.balance_after)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
