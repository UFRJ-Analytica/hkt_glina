'use client';

import Link from 'next/link';
import { useRef, useState } from 'react';
import { CASE_STATUS_LABELS } from './decision-api';
import { revokeCaseByHolder } from './hard-level-api';
import { ErrorNotice } from './notice';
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
  const invitationPath = token ? `/convite#${token}` : null;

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
          <label className="select-label" htmlFor="private-link">Link privado de uso único</label>
          <input id="private-link" className="private-link" ref={link} readOnly value={`${window.location.origin}${invitationPath}`} onFocus={e => e.target.select()} />
          <p className="muted small event-detail">Nenhuma mensagem foi enviada. Guarde ou copie o link antes de sair desta tela; o código não é exibido de novo.</p>
          <div className="actions">
            <button className="button primary" type="button" onClick={copyInvitation}>Copiar convite</button>
            <a className="button secondary" href={invitationPath} target="_blank" rel="noopener noreferrer">Testar convite (nova aba)</a>
            <Link className="button secondary" href={`/analista?case=${event.case_id}`}>Console do analista</Link>
            <Link className="button secondary" href={`/guardiao?case=${event.case_id}`}>Portal do guardião</Link>
          </div>
          <p className="muted small event-detail" role="status">{copyFeedback}</p>
        </>
      ) : (
        <>
          {event.invitation_status === 'PENDING' && <p className="muted small event-detail">Use o link obtido na comunicação. Por privacidade, o código não fica disponível nesta tela após sair ou recarregar.</p>}
          <div className="actions">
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
