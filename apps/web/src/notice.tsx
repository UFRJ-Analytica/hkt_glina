import { ApiError } from './api';

export function ErrorNotice({ error }: { error: unknown }) {
  if (!error) return null;
  return (
    <div className="notice error" role="alert">
      {error instanceof Error ? error.message : 'Algo não funcionou. Tente novamente.'}
      {error instanceof ApiError && error.correlationId && <small>Referência: {error.correlationId}</small>}
    </div>
  );
}
