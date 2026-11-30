'use client';

import { useEffect, useRef, useState } from 'react';
import { formatPercent } from './allocation';
import BeneficiarySettlement from './beneficiary-settlement';
import { ErrorNotice } from './notice';
import { getBeneficiarySession, redeemInvitation } from './succession-api';
import type { VerifiedBeneficiaryState } from './succession-api';
import styles from './invitation-journey.module.css';

type Stage = 'checking' | 'ready' | 'unavailable' | 'pending' | 'verified';
const units = new Intl.NumberFormat('pt-BR');

const originLabels: Record<VerifiedBeneficiaryState['verification']['origin_status'], string> = {
  NOT_CONSULTED: 'Origem notarial não consultada (fixtures sintéticas)',
  SOURCE_VERIFIED: 'Origem verificada',
  SOURCE_REJECTED: 'Origem rejeitada',
};

export default function InvitationPortal() {
  const token = useRef('');
  const submitting = useRef(false);
  const heading = useRef<HTMLHeadingElement>(null);
  const [stage, setStage] = useState<Stage>('checking');
  const [verifiedData, setVerifiedData] = useState<VerifiedBeneficiaryState | null>(null);
  const [retry, setRetry] = useState(0);
  const [busy, setBusy] = useState(false);
  const [vcPresented, setVcPresented] = useState(true);
  const [error, setError] = useState<unknown>(null);

  useEffect(() => {
    const fragment = window.location.hash.slice(1);
    if (fragment && fragment !== 'conteudo') {
      window.history.replaceState(window.history.state, '', '/convite');
      token.current = fragment;
    }
    if (token.current) {
      if (/^[A-Za-z0-9_-]+$/.test(token.current)) setStage('ready');
      else {
        token.current = '';
        setStage('unavailable');
      }
      return;
    }

    const controller = new AbortController();
    void getBeneficiarySession(controller.signal).then(state => {
      if (controller.signal.aborted) return;
      if (!state) {
        setVerifiedData(null);
        setStage('unavailable');
      } else if (state.status === 'VERIFIED') {
        setVerifiedData(state);
        setStage('verified');
      } else {
        setVerifiedData(null);
        setStage('pending');
      }
    }).catch(problem => {
      if (!controller.signal.aborted) setError(problem);
    });
    return () => controller.abort();
  }, [retry]);

  useEffect(() => {
    if (stage === 'pending' || stage === 'unavailable' || stage === 'verified') {
      heading.current?.focus();
    }
  }, [stage]);

  async function openInvitation() {
    if (!token.current || submitting.current) return;
    submitting.current = true;
    setBusy(true);
    setError(null);
    try {
      const state = await redeemInvitation(token.current);
      token.current = '';
      if (!state) {
        setStage('unavailable');
      } else if (state.status === 'VERIFIED') {
        setVerifiedData(state);
        setStage('verified');
      } else {
        setStage('pending');
      }
    } catch (problem) {
      setError(problem);
    } finally {
      submitting.current = false;
      setBusy(false);
    }
  }

  function refreshStatus() {
    setError(null);
    setStage('checking');
    setRetry(value => value + 1);
  }

  const title = stage === 'verified' ? 'Sua parcela foi liberada para consulta'
    : stage === 'pending' ? 'Verificação pendente'
    : stage === 'unavailable' ? 'Convite indisponível'
    : stage === 'ready' ? 'Você recebeu um convite privado' : 'Convite privado';

  return <main className="site-width workspace invitation-workspace" id="conteudo" tabIndex={-1}>
    <section className="panel private-invitation" aria-labelledby="invitation-title">
      <p className="eyebrow">Área do beneficiário · Demonstração</p>
      <h1 id="invitation-title" ref={heading} tabIndex={-1}>{title}</h1>
      {(stage === 'ready' || stage === 'pending' || stage === 'verified') && (
        <ol className={styles.journey} aria-label="Etapas do acesso privado">
          <li aria-current={stage === 'ready' ? 'step' : undefined}>
            <small>{stage === 'ready' ? '01 · Agora' : '01 · Concluído'}</small>
            <strong>Abrir convite</strong>
          </li>
          <li aria-current={stage === 'pending' ? 'step' : undefined}>
            <small>{stage === 'pending' ? '02 · Agora' : stage === 'verified' ? '02 · Concluído' : '02 · A seguir'}</small>
            <strong>Conferir documentos</strong>
          </li>
          <li aria-current={stage === 'verified' ? 'step' : undefined}>
            <small>{stage === 'verified' ? '03 · Disponível' : '03 · Aguardando'}</small>
            <strong>Consultar sua parcela</strong>
          </li>
        </ol>
      )}
      {stage === 'checking' && (error ? <>
        <ErrorNotice error={error} />
        <button className="button secondary" type="button" onClick={refreshStatus}>Tentar novamente</button>
      </> : <p className="lead" role="status">Consultando acesso…</p>)}
      {stage === 'ready' && <>
        <p className="lead">Há uma comunicação reservada para você. Para proteger sua privacidade, nenhum detalhe do caso é exibido antes da conferência de identidade e vínculo.</p>
        <div className="notice info-notice" style={{ marginTop: '1rem' }}>
          <p className="eyebrow">Prova independente de identidade · W3C Verifiable Credential (Sintética)</p>
          <p className="small" style={{ marginTop: '0.3rem' }}>
            Para vincular este convite de uso único ao beneficiário indicado (sem biometria real), apresente a credencial verificável sintética da demonstração.
          </p>
          <label style={{ display: 'flex', alignItems: 'center', gap: '0.55rem', marginTop: '0.6rem', fontWeight: 650, fontSize: '0.88rem' }}>
            <input
              type="checkbox"
              checked={vcPresented}
              onChange={e => setVcPresented(e.target.checked)}
            />
            Apresentar Credencial Verificável sintética (<code>did:continuum:demo:beneficiary</code>)
          </label>
        </div>
        <p className="muted small invitation-note">O convite só pode ser usado uma vez. Depois de abrir, volte neste mesmo navegador para retomar seu acesso.</p>
        <ErrorNotice error={error} />
        <div className="actions"><button className="button primary" type="button" disabled={busy || !vcPresented} onClick={openInvitation}>{busy ? 'Validando credencial e abrindo…' : 'Apresentar credencial e abrir convite'}</button></div>
      </>}
      {stage === 'unavailable' && <>
        <p className="lead">Não foi possível abrir este convite. Ele pode estar incompleto, expirado ou já ter sido usado.</p>
        <p className="muted small invitation-note">Se você já abriu o convite neste navegador, recarregue a página para tentar retomar o acesso. Caso contrário, procure quem compartilhou o link.</p>
      </>}
      {stage === 'pending' && <>
        <p className="lead">Seu acesso foi iniciado. Antes de mostrar os detalhes, a instituição precisa conferir os documentos do evento, o seu vínculo e o extrato da posição.</p>
        <p className="notice invitation-notice">Você não precisa enviar nada agora. Não informe documentos ou dados pessoais nesta demonstração.</p>
        <div className="actions">
          <button className="button secondary" type="button" onClick={refreshStatus}>Atualizar situação</button>
        </div>
      </>}
      {stage === 'verified' && verifiedData && <>
        <p className="lead">Olá, <strong>{verifiedData.beneficiary.name}</strong>. A conferência documental foi concluída por um analista autorizado. Por privacidade, exibimos apenas a sua própria alocação.</p>
        <div className="position">
          <div>
            <p className="eyebrow">Sua parcela · Versão {verifiedData.plan_version} do plano</p>
            <strong>{verifiedData.allocation.position_label}</strong>
            <p className="muted small">Custódia: {verifiedData.allocation.custodian_location}</p>
          </div>
          <div className="beneficiary-share">
            <strong className="quantity">{formatPercent(verifiedData.allocation.bps)}</strong>
            <p className="muted small">{units.format(verifiedData.allocation.units)} cotas fictícias atribuídas a você</p>
          </div>
        </div>
        <div className="status-row">
          <span className="badge active">Evidências conferidas ({verifiedData.verification.accepted_evidences} de {verifiedData.verification.required_evidences})</span>
          {verifiedData.verifiable_credential && (
            <span className="badge active">✓ W3C VC verificada</span>
          )}
          <span className="badge badge-demo">{originLabels[verifiedData.verification.origin_status]}</span>
        </div>
        {verifiedData.verifiable_credential && (
          <details className="notice info-notice" style={{ marginTop: '0.85rem' }}>
            <summary style={{ cursor: 'pointer', fontWeight: 700 }}>
              Credencial Verificável sintética (W3C VC v2) · Proof {verifiedData.verifiable_credential.proof_sha256.slice(0, 12)}…
            </summary>
            <dl className="meta-grid" style={{ marginTop: '0.65rem' }}>
              <div><dt>Emissor (Issuer DID)</dt><dd><code>{verifiedData.verifiable_credential.issuer_did}</code></dd></div>
              <div><dt>Titular (Subject DID)</dt><dd><code>{verifiedData.verifiable_credential.subject_did}</code></dd></div>
              <div><dt>Assinatura SHA-256</dt><dd><code>{verifiedData.verifiable_credential.proof_sha256}</code></dd></div>
            </dl>
            <p className="small muted">{verifiedData.verifiable_credential.disclaimer}</p>
          </details>
        )}
        <p className="notice invitation-notice">Conferência documental concluída não significa autorização de pagamento. Compare abaixo as opções fictícias; a liquidação simulada só libera após autorização sem bloqueios.</p>
        <BeneficiarySettlement />
        <div className="actions">
          <button className="button secondary" type="button" onClick={refreshStatus}>Atualizar situação</button>
        </div>
      </>}
    </section>
  </main>;
}
