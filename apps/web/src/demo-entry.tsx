'use client';

import { useRouter } from 'next/navigation';
import { useState } from 'react';
import { ApiError, getPlan, startDemo } from './api';
import { ErrorNotice } from './notice';

export default function DemoEntry() {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);

  async function enter() {
    setBusy(true);
    setError(null);
    try {
      try {
        await getPlan();
      } catch (problem) {
        if (!(problem instanceof ApiError) || problem.status !== 401) throw problem;
        await startDemo();
      }
      router.push('/plano');
    } catch (problem) {
      setError(problem instanceof ApiError ? problem : new Error('Não foi possível abrir a demonstração. Tente novamente.'));
      setBusy(false);
    }
  }

  return (
    <div className="entry-action">
      <button type="button" className="button primary" disabled={busy} onClick={enter}>
        {busy ? 'Abrindo demonstração…' : 'Entrar como titular'} <span aria-hidden="true">→</span>
      </button>
      <ErrorNotice error={error} />
    </div>
  );
}
