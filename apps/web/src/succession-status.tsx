'use client';

import Link from 'next/link';
import { useRef, useState } from 'react';
import { CASE_STATUS_LABELS } from './decision-api';
import { revokeCaseByHolder } from './hard-level-api';
import { ErrorNotice } from './notice';
import { reissueSuccessionInvitation } from './succession-api';
import type { SuccessionEvent } from './succession-api';

const invitationStatus: Record<SuccessionEvent['invitation_status'], string> = {
  PENDING: 'Aguardando abertura',
  REDEEMED: 'Convite utilizado',
  EXPIRED: 'Convite expirado',
};

export default function SuccessionStatus({ event, token, onRefresh }: {
  event: SuccessionEvent; token: string | null; onRefresh: () => void;
}) {
  const link = useRef<HTMLInputElement>(null);
  const [copyFeedback, setCopyFeedback] = useState('');
  const [revokeReason, setRevokeReason] = useState('');
  const [revoking, setRevoking] = useState(false);
  const [revokeError, setRevokeError] = useState<unknown>(null);
  const [revokeDone, setRevokeDone] = useState('');
  const [reissuedToken, setReissuedToken] = useState<string | null>(null);
  const [reissuing, setReissuing] = useState(false);
  const effectiveToken = reissuedToken ?? token;
  const invitationPath = effectiveToken ? `/convite#${effectiveToken}` : null;

  async function handleReissueInvitation() {
    setReissuing(true);
    setRevokeError(null);
    try {
      const result = await reissueSuccessionInvitation();
      setReissuedToken(result.invitation_token);
      setCopyFeedback('Novo convite privado gerado. O link anterior foi revogado.');
    } catch (err) {
      setRevokeError(err);
    } finally {
      setReissuing(false);
    }
  }

  async function copyInvitation() {
    if (!link.current) return;
    try {
      await navigator.clipboard.writeText(link.current.value);
      setCopyFeedback('Link copiado. Compartilhe apenas com o destinatário.');
    } catch {
      link.current.focus();
      link.current.select();
      setCopyFeedback('Link selecionado. Copie o texto para compartilhá-lo.');
    }
  }

  async function handleHolderRevoke() {
    if (revokeReason.trim().length < 5) return;
    setRevoking(true);
    setRevokeError(null);
    setRevokeDone('');
    try {
      await revokeCaseByHolder(revokeReason.trim());
      setRevokeReason('');
      setRevokeDone('Revogação registrada pelo titular (HOLDER). O caso foi suspenso imediatamente.');
      onRefresh();
    } catch (err) {
      setRevokeError(err);
    } finally {
      setRevoking(false);
    }
  }

  return (
    <section className="panel event-receipt" aria-labelledby="event-title">
      <div className="panel-top">
        <h2 id="event-title" tabIndex={-1}>{CASE_STATUS_LABELS[event.status]}</h2>
        <span className="badge active">{invitationStatus[event.invitation_status]}</span>
      </div>
      <p className="muted">O caso de demonstração está vinculado à versão {event.plan_version} do plano.</p>
      {invitationPath ? (
        <>
          <div className="notice info-notice" style={{ marginTop: '0.9rem' }}>
            <p className="eyebrow">Caixa de entrada sigilosa · Descoberta sem vazamento</p>
            <p className="small" style={{ marginTop: '0.3rem' }}>
              <strong>Para:</strong> Pedro Almeida (beneficiário que não sabia da existência do investimento)<br />
              <strong>Assunto:</strong> Comunicação reservada de planejamento sucessório — verificação necessária<br />
              <strong>Corpo:</strong> &ldquo;Há um registro institucional reservado vinculado ao seu nome. Nenhum valor, custodiante ou outro beneficiário é revelado antes da conferência documental.&rdquo;
            </p>
          </div>
          <label className="select-label" htmlFor="private-link">Link privado de uso único</label>
          <input id="private-link" className="private-link" ref={link} readOnly value={`${window.location.origin}${invitationPath}`} onFocus={e => e.target.select()} />
          <p className="muted small event-detail">Nenhuma mensagem real foi enviada. Abra o convite diretamente em outra aba ou copie o link.</p>
          <div className="actions">
            <a className="button primary" href={invitationPath} target="_blank" rel="noopener noreferrer">Abrir aviso como Pedro (nova aba) →</a>
            <button className="button secondary" type="button" onClick={copyInvitation}>Copiar convite</button>
            <Link className="button secondary" href={`/analista?case=${event.case_id}`}>Console do analista</Link>
            <Link className="button secondary" href={`/guardiao?case=${event.case_id}`}>Portal do guardião</Link>
          </div>
          <p className="muted small event-detail" role="status">{copyFeedback}</p>
        </>
      ) : (
        <>
          {event.invitation_status === 'PENDING' && <p className="muted small event-detail">Use o link obtido na comunicação. Por privacidade, o código não fica disponível nesta tela após sair ou recarregar — se precisar, reemita abaixo (o link anterior será revogado).</p>}
          {event.invitation_status === 'EXPIRED' && <p className="notice warning-notice">O convite anterior expirou antes de ser aberto. Gere um novo convite privado de uso único abaixo.</p>}
          <div className="actions">
            {event.invitation_status !== 'REDEEMED' && event.status !== 'SUSPENDED' && (
              <button
                type="button"
                className="button primary"
                disabled={reissuing}
                onClick={handleReissueInvitation}
              >
                {reissuing ? 'Gerando novo link…' : 'Reemitir convite privado (revoga anterior)'}
              </button>
            )}
            <button className="button secondary" type="button" onClick={onRefresh}>Atualizar situação</button>
            <Link className="button secondary" href={`/analista?case=${event.case_id}`}>Console do analista</Link>
            <Link className="button secondary" href={`/guardiao?case=${event.case_id}`}>Portal do guardião</Link>
          </div>
        </>
      )}

      {event.status !== 'SUSPENDED' && event.status !== 'REJECTED' && (
        <div className="subpanel">
          <p className="eyebrow">Controle do titular · Revogação antes da liquidação</p>
          <label className="select-label" htmlFor="holder-revoke-reason">Revogar minha instrução sucessória</label>
          <input
            id="holder-revoke-reason"
            className="text-input"
            type="text"
            placeholder="Ex.: Titular solicitou suspensão imediata antes da execução."
            value={revokeReason}
            onChange={e => setRevokeReason(e.target.value)}
          />
          <div className="actions">
            <button
              type="button"
              className="button secondary"
              disabled={revoking || revokeReason.trim().length < 5}
              onClick={handleHolderRevoke}
            >
              {revoking ? 'Revogando…' : 'Revogar instrução como titular'}
            </button>
          </div>
          {revokeDone && <p className="notice warning-notice" role="status">{revokeDone}</p>}
          <ErrorNotice error={revokeError} />
        </div>
      )}
    </section>
  );
}
