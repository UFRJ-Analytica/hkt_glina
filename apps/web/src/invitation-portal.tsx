'use client';

import Link from 'next/link';
import { useEffect, useRef, useState } from 'react';
import { formatPercent } from './allocation';
import { resetDemoSession } from './api';
import BeneficiarySettlement from './beneficiary-settlement';
import { ErrorNotice } from './notice';
import { getBeneficiarySession, redeemInvitation, reportSuccessionEvent } from './succession-api';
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
  const [docChecked, setDocChecked] = useState(true);
  const [livenessState, setLivenessState] = useState<'idle' | 'scanning' | 'passed'>('idle');
  const [vcPresented, setVcPresented] = useState(false);
  const [error, setError] = useState<unknown>(null);

  const identityReady = docChecked && livenessState === 'passed' && vcPresented;

  function runSimulatedLiveness() {
    if (livenessState !== 'idle') return;
    setLivenessState('scanning');
    window.setTimeout(() => {
      setLivenessState('passed');
      setVcPresented(true);
    }, 550);
  }

  function completeAllIdentitySteps() {
    setDocChecked(true);
    setLivenessState('passed');
    setVcPresented(true);
  }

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

  async function launchDemoInvitationForPedro() {
    if (busy) return;
    setBusy(true);
    setError(null);
    try {
      const freshPlan = await resetDemoSession();
      const reported = await reportSuccessionEvent(freshPlan, crypto.randomUUID());
      if (!reported.invitation_token) {
        throw new Error('Não foi possível gerar o convite sintético de demonstração.');
      }
      token.current = reported.invitation_token;
      setDocChecked(true);
      setLivenessState('idle');
      setVcPresented(false);
      setStage('ready');
    } catch (problem) {
      setError(problem);
    } finally {
      setBusy(false);
    }
  }

  const title = stage === 'verified' ? 'Sua parcela foi liberada para consulta'
    : stage === 'pending' ? 'Verificação pendente'
    : stage === 'unavailable' ? 'Acesso do beneficiário (convite privado)'
    : stage === 'ready' ? 'Você recebeu um convite privado' : 'Convite privado';

  return <main className="site-width workspace invitation-workspace" id="conteudo" tabIndex={-1}>
    <div className="context-strip">
      <span>
        <strong>Visão Beneficiário &amp; Família:</strong> aqui Pedro descobre um legado do qual não sabia — com sigilo total antes da conferência, linguagem humana e zero jargão de blockchain.
      </span>
      <Link className="button secondary compact-btn" href="/guardiao">
        Sou Guardião (2/3) →
      </Link>
    </div>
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
        <div className={styles.identityBox} aria-label="Prova independente de identidade em 3 etapas simuladas">
          <div className={styles.identityHead}>
            <div>
              <p className="eyebrow">Prova independente de identidade · 3 etapas (Simulação sem câmera/biometria real)</p>
              <p className="small muted">
                O beneficiário comprova identidade antes de vincular o convite de uso único, sem coletar biometria real nem documentos verdadeiros.
              </p>
            </div>
            {!identityReady && (
              <button
                type="button"
                className="button secondary compact-btn"
                onClick={completeAllIdentitySteps}
              >
                Completar 3 etapas demo
              </button>
            )}
          </div>

          <ol className={styles.identitySteps}>
            <li className={`${styles.identityStep} ${docChecked ? styles.identityStepDone : ''}`}>
              <div className={styles.identityMeta}>
                <strong>1. Documento sintético conferido</strong>
                <span>RG / Passaporte fictício · Hash documental validado localmente (sem upload real)</span>
              </div>
              <label style={{ display: 'inline-flex', alignItems: 'center', gap: '0.45rem', fontWeight: 700, fontSize: '0.84rem' }}>
                <input
                  type="checkbox"
                  checked={docChecked}
                  onChange={e => setDocChecked(e.target.checked)}
                />
                {docChecked ? 'Conferido' : 'Confirmar'}
              </label>
            </li>

            <li className={`${styles.identityStep} ${livenessState === 'passed' ? styles.identityStepDone : ''}`}>
              <div className={styles.identityMeta}>
                <strong>2. Prova de vida simulada (Liveness Check Demo)</strong>
                <span>Reconhecimento facial simulado (sem acesso à câmera e sem dados biométricos reais)</span>
              </div>
              {livenessState === 'passed' ? (
                <span className={styles.livenessBadge}>✓ Liveness sintético aprovado</span>
              ) : (
                <button
                  type="button"
                  className="button secondary compact-btn"
                  disabled={livenessState === 'scanning'}
                  onClick={runSimulatedLiveness}
                >
                  {livenessState === 'scanning' ? 'Verificando liveness…' : 'Executar prova de vida simulada'}
                </button>
              )}
            </li>

            <li className={`${styles.identityStep} ${vcPresented ? styles.identityStepDone : ''}`}>
              <div className={styles.identityMeta}>
                <strong>3. Credencial Verificável W3C VC v2</strong>
                <span>
                  Emite atestado assinado <code>did:continuum:demo:beneficiary</code> vinculado ao convite
                </span>
              </div>
              <label style={{ display: 'inline-flex', alignItems: 'center', gap: '0.45rem', fontWeight: 700, fontSize: '0.84rem' }}>
                <input
                  type="checkbox"
                  checked={vcPresented}
                  disabled={livenessState !== 'passed'}
                  onChange={e => setVcPresented(e.target.checked)}
                />
                {vcPresented ? 'W3C VC pronta' : 'Aguardando etapa 2'}
              </label>
            </li>
          </ol>
        </div>
        <p className="muted small invitation-note">
          O convite só pode ser usado uma vez. Nenhum pagamento, senha bancária ou frase-semente de carteira será solicitado nesta etapa.
        </p>
        <ErrorNotice error={error} />
        <div className="actions"><button className="button primary" type="button" disabled={busy || !identityReady} onClick={openInvitation}>{busy ? 'Validando credencial e abrindo…' : 'Confirmar identidade e abrir convite'}</button></div>
      </>}
      {stage === 'unavailable' && <>
        <p className="lead">
          Na vida real, o beneficiário acessa esta tela clicando em um <strong>link privado de uso único</strong> enviado sem revelar valores. Como você entrou direto pela Visão Beneficiário, pode simular a chegada desse aviso agora em 1 clique.
        </p>
        <div className="notice info-notice" style={{ marginTop: '1rem' }}>
          <p className="eyebrow">Demonstração direta · Experiência de Pedro Almeida</p>
          <p className="small" style={{ marginTop: '0.25rem' }}>
            Gera um caso sintético isolado no seu navegador e entrega a caixa de entrada sigilosa de Pedro imediatamente, sem precisar passar antes pela visão do Titular.
          </p>
          <ErrorNotice error={error} />
          <div className="actions" style={{ marginTop: '0.7rem' }}>
            <button
              type="button"
              className="button primary"
              disabled={busy}
              onClick={launchDemoInvitationForPedro}
            >
              {busy ? 'Gerando convite sigiloso…' : 'Simular recebimento do convite privado de Pedro →'}
            </button>
            <button className="button secondary" type="button" disabled={busy} onClick={refreshStatus}>
              Tentar retomar sessão ativa
            </button>
          </div>
        </div>
        <div className="subpanel" style={{ marginTop: '1rem' }}>
          <p className="eyebrow">Já recebeu um link que expirou ou foi usado?</p>
          <ul className="alert-list">
            <li><strong>Se você já abriu o convite neste navegador:</strong> clique em <em>Tentar retomar sessão ativa</em> acima.</li>
            <li><strong>Se o link expirou ou foi aberto em outro dispositivo:</strong> solicite ao titular a reemissão de um novo convite privado em <Link href="/plano">Plano &amp; Evento</Link> (o anterior é revogado automaticamente).</li>
            <li><strong>Privacidade preservada:</strong> nenhuma informação patrimonial ou vínculo familiar foi exibida.</li>
          </ul>
        </div>
      </>}
      {stage === 'pending' && <>
        <p className="lead">Sua identidade sintética foi vinculada ao convite. Para sua proteção, os detalhes da sua parcela só serão exibidos depois que a instituição conferir os documentos do caso.</p>
        <div className="notice info-notice" role="status" style={{ marginTop: '0.85rem' }}>
          <strong>Preciso fazer algo agora? Não.</strong> A conferência documental está com a equipe de análise institucional. Não informe documentos reais nem dados bancários nesta demonstração.
        </div>
        <div className="tableScroll" style={{ marginTop: '1rem' }}>
          <table className="comparison" aria-label="Acompanhamento das etapas do processo">
            <thead>
              <tr>
                <th scope="col">Etapa</th>
                <th scope="col">Situação atual</th>
                <th scope="col">Quem age agora</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <th scope="row">1. Identidade &amp; Convite</th>
                <td><span className="badge active">Concluída</span></td>
                <td>Nenhuma ação pendente</td>
              </tr>
              <tr>
                <th scope="row">2. Documentos do caso</th>
                <td><span className="badge badge-demo">Em conferência</span></td>
                <td>Analista institucional (PT-BR e EN)</td>
              </tr>
              <tr>
                <th scope="row">3. Confirmação independente</th>
                <td><span className="badge badge-demo">Aguardando</span></td>
                <td>Guardiões independentes (2 de 3 pessoas)</td>
              </tr>
              <tr>
                <th scope="row">4. Janela &amp; Autorização</th>
                <td><span className="badge badge-demo">Aguardando</span></td>
                <td>Motor de regras + revisão humana</td>
              </tr>
              <tr>
                <th scope="row">5. Recebimento (Portabilidade / Resgate)</th>
                <td><span className="badge badge-demo">Ainda indisponível</span></td>
                <td>Liberado para você após autorização sem bloqueios</td>
              </tr>
            </tbody>
          </table>
        </div>
        <div className="actions">
          <button className="button primary" type="button" onClick={refreshStatus}>Atualizar situação agora</button>
          <Link className="button secondary" href="/analista">Avaliador: conferir documentos no Console →</Link>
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
