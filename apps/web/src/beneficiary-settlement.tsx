'use client';

import Link from 'next/link';
import { useEffect, useRef, useState } from 'react';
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
  const lastRequest = useRef<{ payload: string; key: string } | null>(null);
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

  const selectedQuote = overview?.quotes.find(quote => quote.kind === selectedKind);
  const hasValidDestination = destination.trim().length >= 4;

  function refreshQuote() {
    setOverview(null);
    setRefreshTick(v => v + 1);
  }

  async function confirmSettlement() {
    if (!overview?.execution_allowed || busy || !hasValidDestination ||
        !selectedQuote?.quote_digest || !selectedQuote.quote_expires_at) return;
    const command = {
      kind: selectedQuote.kind,
      destination_label: destination.trim(),
      quote_digest: selectedQuote.quote_digest,
      quote_expires_at: selectedQuote.quote_expires_at,
    };
    const payload = JSON.stringify(command);
    if (lastRequest.current?.payload !== payload) {
      lastRequest.current = { payload, key: crypto.randomUUID() };
    }
    setBusy(true);
    setError(null);
    try {
      const receipt = await executeBeneficiarySettlement(command, lastRequest.current.key);
      setOverview({ ...overview, execution_allowed: false, stage: 'SETTLED_SIMULATED', receipt });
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
        {error != null && <button type="button" className="button secondary" onClick={refreshQuote}>Tentar novamente</button>}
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
          <> — Prévia apenas informativa. Após o fim da janela, a equipe de análise deve registrar a autorização. Contestações e revogações bloqueiam a liquidação.</>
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
                disabled={busy}
                onClick={() => setSelectedKind(quote.kind)}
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
            disabled={busy}
            maxLength={160}
            onChange={event => setDestination(event.target.value)}
          />
          {selectedQuote?.quote_expires_at && (
            <p className="muted small">
              Cotação válida até {new Date(selectedQuote.quote_expires_at).toLocaleTimeString('pt-BR')}.
              Revise os valores antes de confirmar.
            </p>
          )}
          <ErrorNotice error={error} />
          <div className="actions">
            <button
              type="button"
              className="button primary"
              disabled={busy || !overview.execution_allowed || !hasValidDestination ||
                !selectedQuote?.quote_digest || !selectedQuote.quote_expires_at}
              onClick={confirmSettlement}
            >
              {busy
                ? 'Executando no livro-razão demo…'
                : overview.execution_allowed
                  ? `Confirmar ${selectedKind === 'PORTABILITY' ? 'portabilidade' : 'resgate'} (liquidação simulada)`
                  : 'Aguardando autorização do caso para liquidar'}
            </button>
            <button type="button" className="button secondary" disabled={busy} onClick={refreshQuote}>
              Atualizar cotação e autorização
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
            {overview.receipt.decision_id && <div><dt>Decisão registrada</dt><dd><code>{overview.receipt.decision_id}</code></dd></div>}
            {overview.receipt.quote_digest && <div><dt>Referência da cotação</dt><dd><code title={overview.receipt.quote_digest}>{overview.receipt.quote_digest.slice(0, 12)}</code></dd></div>}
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
          {overview.receipt.fx_market_wallet && (
            <div className="notice info-notice" style={{ marginTop: '1rem' }}>
              <strong>Integração Mercado Secundário &amp; Câmbio Tokenizado (Desafio 09)</strong>
              {overview.receipt.kind === 'REDEMPTION' ? (
                <p className="small" style={{ marginTop: '0.25rem' }}>
                  O resgate líquido de{' '}
                  <strong>
                    {numberFmt.format(
                      Math.round((overview.receipt.fx_market_credited_usd_t_cents ?? overview.receipt.net_amount * 100) / 100),
                    )}{' '}
                    USD-T
                  </strong>{' '}
                  foi creditado automaticamente na carteira aprovada{' '}
                  <code>{overview.receipt.fx_market_wallet.slice(0, 10)}…{overview.receipt.fx_market_wallet.slice(-6)}</code>.
                </p>
              ) : (
                <p className="small" style={{ marginTop: '0.25rem' }}>
                  As{' '}
                  <strong>
                    {numberFmt.format(overview.receipt.fx_market_credited_cc_units ?? overview.receipt.units)} cotas DEMO-CC
                  </strong>{' '}
                  portadas (penalidade 0%) foram registradas automaticamente na carteira aprovada{' '}
                  <code>{overview.receipt.fx_market_wallet.slice(0, 10)}…{overview.receipt.fx_market_wallet.slice(-6)}</code>.
                </p>
              )}
              <div className="actions" style={{ marginTop: '0.6rem' }}>
                <Link className="button primary compact-btn" href="/mercado?tab=market09">
                  {overview.receipt.kind === 'REDEMPTION'
                    ? 'Converter saída USD-T → BRL-T no Mercado 09 →'
                    : 'Ver posição portada & regra econômica no Mercado 09 →'}
                </Link>
              </div>
            </div>
          )}
        </div>
      )}
    </section>
  );
}
