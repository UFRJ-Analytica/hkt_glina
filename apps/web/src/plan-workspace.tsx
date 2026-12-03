'use client';

import Link from 'next/link';
import { useEffect, useRef, useState } from 'react';
import type { FormEvent } from 'react';
import { allocationInput, formatPercent, validateAllocation } from './allocation';
import { activatePlan, ApiError, getPlan, getPlanAfterActivation, resetDemoSession, startDemo } from './api';
import type { ActivationReceipt, Plan, PlanVersion } from './api';
import { ErrorNotice } from './notice';
import { Comparison, History } from './plan-history';
import SuccessionStatus from './succession-status';
import { getSuccessionEvent, reportSuccessionEvent } from './succession-api';
import type { SuccessionEvent } from './succession-api';

const units = new Intl.NumberFormat('pt-BR');
type Step = 'view' | 'edit' | 'review' | 'report';

export default function PlanWorkspace() {
  const [plan, setPlan] = useState<Plan | null>(null);
  const [eventState, setEventState] = useState<SuccessionEvent | null | undefined>();
  const [eventError, setEventError] = useState<unknown>(null);
  const [invitationToken, setInvitationToken] = useState<string | null>(null);
  const [loadRequest, setLoadRequest] = useState<{ receipt?: ActivationReceipt }>({});
  const [error, setError] = useState<unknown>(null);
  const [step, setStep] = useState<Step>('view');
  const [draftBeneficiaries, setDraftBeneficiaries] = useState<Plan['beneficiaries']>([]);
  const [newBenName, setNewBenName] = useState('');
  const [values, setValues] = useState<string[]>([]);
  const [requestKey, setRequestKey] = useState('');
  const [busy, setBusy] = useState(false);
  const [feedback, setFeedback] = useState<{ message: string; confirmed: boolean } | null>(null);
  const confirming = useRef(false);
  const heading = useRef<HTMLHeadingElement>(null);
  const editButton = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    const controller = new AbortController();
    const { receipt } = loadRequest;
    void getSuccessionEvent(controller.signal).then(current => {
      if (!controller.signal.aborted) setEventState(current);
    }).catch(problem => {
      if (!controller.signal.aborted) setEventError(problem);
    });
    async function load() {
      try {
        if (!receipt) {
          let current: Plan;
          try {
            current = await getPlan(controller.signal);
          } catch (err) {
            if (!(err instanceof ApiError) || err.status !== 401) throw err;
            current = await startDemo();
            if (!controller.signal.aborted) {
              setEventState(null);
              setEventError(null);
            }
          }
          if (!controller.signal.aborted) setPlan(current);
          return;
        }
        const { plan: current, activatedVersion } = await getPlanAfterActivation(receipt, controller.signal);
        if (controller.signal.aborted) return;
        setPlan(current);
        setFeedback(activatedVersion === null
          ? { message: 'A sessão mudou durante a atualização. O plano exibido é o da sessão atual.', confirmed: false }
          : { message: `Ativação da versão ${activatedVersion} confirmada. Versão ${current.versions[0].number} ativa no plano carregado.`, confirmed: true });
      } catch (problem) {
        if (!controller.signal.aborted) setError(problem);
      }
    }
    void load();
    return () => controller.abort();
  }, [loadRequest]);

  const loaded = plan !== null;
  const canEdit = eventState === null;
  useEffect(() => {
    (step === 'view' && eventState ? document.getElementById('event-title')
      : step === 'view' && canEdit ? editButton.current : heading.current)?.focus();
  }, [step, loaded, canEdit, eventState]);

  function changeStep(next: Step) {
    setError(null);
    setStep(next);
  }

  function reloadPlan(receipt?: ActivationReceipt) {
    setPlan(null);
    setEventState(undefined);
    setEventError(null);
    setInvitationToken(null);
    setError(null);
    setFeedback(null);
    setRequestKey('');
    setStep('view');
    setLoadRequest({ receipt });
  }

  async function handleResetDemo() {
    if (busy) return;
    setBusy(true);
    setError(null);
    try {
      const fresh = await resetDemoSession();
      setPlan(fresh);
      setEventState(null);
      setEventError(null);
      setInvitationToken(null);
      setStep('view');
      setFeedback({
        message: 'Nova sessão isolada iniciada para o seu navegador (sem afetar outros avaliadores).',
        confirmed: true,
      });
    } catch (problem) {
      setError(problem);
    } finally {
      setBusy(false);
    }
  }

  if (!plan) {
    return <main className="site-width workspace" id="conteudo" tabIndex={-1}>
      <Link className="back" href="/">← Entrada da demonstração</Link>
      <h1>Meu plano</h1>
      {error ? <>
        {loadRequest.receipt && <p role="status">A ativação foi confirmada, mas não foi possível carregar o plano atualizado.</p>}
        <ErrorNotice error={error} />
        {!(error instanceof ApiError && error.status === 401) &&
          <button type="button" className="button secondary" onClick={() => reloadPlan(loadRequest.receipt)}>
            {loadRequest.receipt ? 'Recarregar plano' : 'Tentar novamente'}
          </button>}
      </> : <p role="status" className="muted">{loadRequest.receipt ? 'Atualizando o plano após a ativação…' : 'Carregando seu plano…'}</p>}
    </main>;
  }

  const active = plan.versions[0];
  const editedBeneficiaries = draftBeneficiaries.length > 0 ? draftBeneficiaries : plan.beneficiaries;
  const ids = editedBeneficiaries.map(person => person.id);
  const { total, allocations } = validateAllocation(ids, values);
  const beneficiariesChanged =
    editedBeneficiaries.length !== plan.beneficiaries.length ||
    editedBeneficiaries.some((person, idx) => person.id !== plan.beneficiaries[idx]?.id || person.name !== plan.beneficiaries[idx]?.name);
  const changed =
    beneficiariesChanged ||
    (allocations?.some(item => item.bps !== allocationFor(active, item.beneficiary_id)) ?? false);
  const stale = error instanceof ApiError && error.status === 409;
  const expired = error instanceof ApiError && error.status === 401;
  const outcomeUncertain = Boolean(error && (!(error instanceof ApiError) || error.status === 0 || error.status >= 500));

  function beginEdit() {
    setDraftBeneficiaries(plan ? [...plan.beneficiaries] : []);
    setNewBenName('');
    setValues((plan ? plan.beneficiaries : []).map(person => allocationInput(allocationFor(active, person.id))));
    setFeedback(null);
    changeStep('edit');
  }

  function addDraftBeneficiary() {
    const clean = newBenName.trim();
    if (clean.length < 2) return;
    const slug = clean.toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_|_$/g, '').slice(0, 24) || 'benef';
    const nextId = `ben_${slug}_${Math.random().toString(36).slice(2, 6)}`;
    setDraftBeneficiaries(current => [...current, { id: nextId, name: clean }]);
    setValues(current => [...current, '10']);
    setNewBenName('');
  }

  function removeDraftBeneficiary(index: number) {
    if (editedBeneficiaries.length <= 1) return;
    setDraftBeneficiaries(current => current.filter((_, i) => i !== index));
    setValues(current => current.filter((_, i) => i !== index));
  }

  function review(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!allocations || !changed) return;
    setRequestKey(crypto.randomUUID());
    changeStep('review');
  }

  async function confirm() {
    if (!plan || !allocations || !requestKey || confirming.current || stale || expired) return;
    confirming.current = true;
    setBusy(true);
    setError(null);
    try {
      const receipt = await activatePlan(
        plan.plan_id,
        plan.revision,
        allocations,
        requestKey,
        beneficiariesChanged ? editedBeneficiaries : undefined,
      );
      reloadPlan(receipt);
    } catch (problem) {
      setError(problem);
    } finally {
      confirming.current = false;
      setBusy(false);
    }
  }

  async function confirmReport() {
    if (!plan || !requestKey || confirming.current || stale || expired) return;
    confirming.current = true;
    setBusy(true);
    setError(null);
    try {
      const { invitation_token, ...current } = await reportSuccessionEvent(plan, requestKey);
      setEventState(current);
      setInvitationToken(current.invitation_status === 'PENDING' ? invitation_token : null);
      changeStep('view');
    } catch (problem) {
      setError(problem);
    } finally {
      confirming.current = false;
      setBusy(false);
    }
  }

  return (
    <main className="site-width workspace" id="conteudo" tabIndex={-1}>
      <div className="context-strip">
        <span>
          <strong>Visão Titular · Plano &amp; Evento:</strong> aqui você versiona a divisão da posição internacional ativa (1.000 cotas), comunica o evento sucessório para gerar o convite sigiloso ou revoga sua instrução.
        </span>
        <div className="analyst-session-bar">
          <Link className="button secondary compact-btn" href="/cofre">← Ver Mapa Patrimonial (7 classes)</Link>
          <button
            type="button"
            className="button secondary compact-btn"
            disabled={busy}
            onClick={handleResetDemo}
            title="Cria uma nova sessão sintética isolada apenas neste navegador"
          >
            Reiniciar minha demo
          </button>
        </div>
      </div>
      <div className="workspace-top">
        <p className="eyebrow">Área do titular · Posição internacional ativa</p>
        <span className="profile"><span aria-hidden="true">{plan.holder_name.trim().split(/\s+/).slice(0, 2).map(word => word[0]).join('')}</span> {plan.holder_name} · Titular</span>
      </div>
      <h1>Meu plano sucessório</h1>
      <p className="lead">Consulte a divisão das cotas fictícias e atualize as instruções quando precisar.</p>
      <div className="position">
        <div><p className="eyebrow">Investimento fictício</p><strong>{plan.position.label}</strong><p className="muted small">Custódia: {plan.position.custodian_location}</p></div>
        <strong className="quantity">{units.format(plan.position.units)} <span>cotas</span></strong>
      </div>
      {feedback && <p className={feedback.confirmed ? 'notice success' : 'muted'} role="status">{feedback.message}</p>}
      {eventState && <SuccessionStatus key={eventState.case_id} event={eventState} token={invitationToken} onRefresh={() => reloadPlan()} />}
      <div className="plan-grid">
        <section className="panel" aria-labelledby="step-title">
          {step === 'view' && <>
            <div className="panel-top"><h2 id="step-title">Divisão atual</h2><span className="badge active">Versão {active.number} ativa</span></div>
            <ul className="allocation-list">
              {plan.beneficiaries.map(person => <li key={person.id}>
                <div><span>{person.name}</span><strong>{formatPercent(allocationFor(active, person.id))}</strong></div>
                <progress max={10000} value={allocationFor(active, person.id)} aria-label={`Parcela de ${person.name}`} />
              </li>)}
            </ul>
            {canEdit && <div className="actions">
              <button ref={editButton} className="button primary" type="button" onClick={beginEdit}>Editar divisão <span aria-hidden="true">→</span></button>
              <button className="button secondary" type="button" onClick={() => {
                setRequestKey(crypto.randomUUID());
                changeStep('report');
              }}>Comunicar evento</button>
            </div>}
            {eventState && <p className="muted small">A edição da divisão está bloqueada porque o evento foi comunicado.</p>}
            {eventState === undefined && (eventError ? <>
              <ErrorNotice error={eventError} />
              <button type="button" className="button secondary" onClick={() => reloadPlan()}>Recarregar situação</button>
            </> : <p className="muted small" role="status">Consultando a situação do plano…</p>)}
          </>}
          {step === 'report' && <>
            <p className="eyebrow">Evento sucessório · Demonstração</p>
            <h2 id="step-title" ref={heading} tabIndex={-1}>Comunicar evento</h2>
            <p className="muted">Ao confirmar, você registra um evento fictício. O caso fica vinculado à versão {active.number}, e a divisão do plano não poderá mais ser editada.</p>
            <p className="muted small event-detail">Será gerado um convite privado para o beneficiário da demonstração. Nenhuma mensagem será enviada, e nenhum patrimônio ou valor será divulgado no convite.</p>
            <ErrorNotice error={error} />
            {outcomeUncertain && <p className="muted small">O registro pode ter sido concluído. Tente confirmar novamente com o mesmo pedido ou recarregue a situação.</p>}
            <div className="actions">
              {expired ? <Link className="button secondary" href="/">Voltar à entrada</Link>
                : stale || outcomeUncertain ? <button className="button secondary" type="button" disabled={busy} onClick={() => reloadPlan()}>Recarregar situação</button>
                : <button className="button secondary" type="button" disabled={busy} onClick={() => changeStep('view')}>Cancelar</button>}
              {!stale && !expired && <button className="button primary" type="button" disabled={busy} onClick={confirmReport}>{busy ? 'Registrando…' : 'Confirmar comunicação'}</button>}
            </div>
          </>}
          {step === 'edit' && <>
            <p className="eyebrow">Etapa 1 de 2</p>
            <h2 id="step-title" ref={heading} tabIndex={-1}>Editar beneficiários e divisão</h2>
            <p id="allocation-hint" className="muted">Adicione ou remova beneficiários e atribua um percentual maior que zero para cada pessoa. A soma deve ser 100%.</p>
            <form onSubmit={review}>
              <div className="editor-fields">
                {editedBeneficiaries.map((person, index) => <div className="editor-row" key={person.id}>
                  <label htmlFor={`allocation-${index}`}>{person.name}</label>
                  <div className="analyst-session-bar">
                    <div className="input-wrap"><input id={`allocation-${index}`} inputMode="decimal" autoComplete="off" maxLength={7}
                      aria-describedby="allocation-hint" value={values[index] ?? ''} onChange={event => {
                        const value = event.target.value;
                        setValues(current => current.map((before, i) => i === index ? value : before));
                      }} /><span aria-hidden="true">%</span></div>
                    {editedBeneficiaries.length > 1 && (
                      <button
                        type="button"
                        className="button secondary compact-btn"
                        onClick={() => removeDraftBeneficiary(index)}
                      >
                        Remover
                      </button>
                    )}
                  </div>
                </div>)}
              </div>
              <div className="subpanel">
                <label className="select-label" htmlFor="new-beneficiary-name">Incluir novo beneficiário sintético</label>
                <div className="analyst-session-bar">
                  <input
                    id="new-beneficiary-name"
                    className="text-input"
                    style={{ maxWidth: '18rem' }}
                    placeholder="Ex.: Clara Almeida (fictício)"
                    value={newBenName}
                    onChange={e => setNewBenName(e.target.value)}
                  />
                  <button
                    type="button"
                    className="button secondary compact-btn"
                    disabled={newBenName.trim().length < 2}
                    onClick={addDraftBeneficiary}
                  >
                    + Adicionar
                  </button>
                </div>
              </div>
              <p className="editor-total" role="status">Total: <strong>{total === null ? 'Confira os percentuais' : formatPercent(total)}</strong></p>
              {!allocations && total === 10000 && <p className="muted small">Cada beneficiário precisa receber mais de 0%.</p>}
              {allocations && !changed && <p className="muted small">Altere beneficiários ou percentuais para criar uma nova versão.</p>}
              <div className="actions"><button className="button secondary" type="button" onClick={() => changeStep('view')}>Cancelar</button>
                <button className="button primary" disabled={!allocations || !changed} type="submit">Revisar alteração</button></div>
            </form>
          </>}
          {step === 'review' && allocations && <>
            <p className="eyebrow">Etapa 2 de 2</p>
            <h2 id="step-title" ref={heading} tabIndex={-1}>Revisar nova divisão</h2>
            <p className="muted">Ao confirmar, a nova divisão passa a ser a instrução ativa de demonstração. A versão {active.number} continua disponível no histórico. Nenhuma cota é movimentada.</p>
            <Comparison
              people={[
                ...plan.beneficiaries,
                ...editedBeneficiaries.filter(b => !plan.beneficiaries.some(orig => orig.id === b.id)),
              ]}
              from={active}
              to={{ allocations }}
              toLabel="Nova divisão"
            />
            <ErrorNotice error={error} />
            {outcomeUncertain && <p className="muted small">Não foi possível confirmar o resultado. Tente novamente com o mesmo pedido ou recarregue para conferir o plano.</p>}
            <div className="actions">
              {(stale || outcomeUncertain) ? <button type="button" className="button secondary" disabled={busy} onClick={() => reloadPlan()}>Recarregar plano</button>
                : expired ? <Link className="button secondary" href="/">Voltar à entrada</Link>
                : <button type="button" className="button secondary" disabled={busy} onClick={() => changeStep('edit')}>Voltar à edição</button>}
              {!stale && !expired && <button type="button" className="button primary" disabled={busy} onClick={confirm}>{busy ? 'Ativando…' : 'Confirmar ativação'}</button>}
            </div>
          </>}
        </section>
        <History key={`${plan.plan_id}:${plan.revision}`} plan={plan} />
      </div>
    </main>
  );
}

function allocationFor(version: PlanVersion, id: string) {
  return version.allocations.find(item => item.beneficiary_id === id)?.bps ?? 0;
}
