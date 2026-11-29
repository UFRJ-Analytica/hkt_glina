# Continuum API — plano versionado e convite privado

API local de demonstração, exclusivamente com dados sintéticos. Requer Python 3.12, `uv` e PostgreSQL 16. Execute em `apps/api` com `DATABASE_URL` apontando para o banco de demo (esquema `postgresql://` ou `postgresql+pg8000://`) e `DEMO_MODE=1` no ambiente. A migração insere o cenário de Augusto Almeida: 1.000 cotas, Marina e Pedro, v1 50/50 já substituída e v2 60/40 ativa.

```sh
uv sync --locked
uv run --locked alembic upgrade head
uv run --locked uvicorn app.main:app --host 127.0.0.1 --port 8000
```

A API não carrega `.env` automaticamente. As rotas de demo ficam ausentes se `DEMO_MODE` não for exatamente `1`. `DEMO_COOKIE_SECURE=1` habilita a flag `Secure` para uso em HTTPS; não exponha esta demo local à Internet como autenticação de produção.

| Método e rota | Contrato |
|---|---|
| `POST /api/v1/demo/session` | `X-Continuum-Demo: 1`, sem corpo. `201` com o estado atual se o cookie identificar uma sessão válida, sem renovar a expiração. Sem cookie válido, cria uma cópia isolada com cookie opaco HttpOnly / SameSite=Strict válido por até uma hora. |
| `GET /api/v1/plans/demo` | Cookie da sessão. `200` com o estado mais recente; `401` se a sessão estiver ausente ou expirada. |
| `POST /api/v1/plans/demo/activate` | Cookie, `X-Continuum-Demo: 1` e `Idempotency-Key` UUID. Envie `expected_plan_id` (UUID) e `expected_revision` copiados do plano revisado, além de `allocations` (ex.: `[{"beneficiary_id":"marina","bps":7000},{"beneficiary_id":"pedro","bps":3000}]`). `200` com nova versão ativa; anterior fica `SUPERSEDED`. |

O estado comum contém `plan_id` (UUID público estável, não autentica a sessão), `holder_name`, `position {label,custodian_location,units}`, `beneficiaries [{id,name}]`, `versions [{number,status,allocations}]` (mais recente primeiro) e `revision`. Os POSTs exigem um cabeçalho customizado e não habilitam CORS: use um proxy de mesma origem para o frontend. A ativação exige exatamente uma alocação inteira positiva por beneficiário, totalizando 10.000 bps; entradas inválidas retornam `422`. Se `expected_plan_id` não corresponder ao plano da sessão, retorna `409 STALE_PLAN` antes de consultar a chave idempotente ou a revisão. Uma revisão desatualizada ou uma chave reutilizada com outro comando no mesmo plano também retorna `409`. Repetir o mesmo comando com a mesma chave no mesmo plano devolve a resposta original sem nova versão. Erros incluem `code`, `message`, `details`, `correlation_id`.

Se o navegador não receber o cookie da primeira criação (por exemplo, se a resposta se perder), uma nova tentativa criará outra sessão; a demo não guarda o token em claro para recuperar a anterior.

Concorrência: `SELECT … FOR UPDATE` serializa a ativação e a abertura do caso por sessão. Estado e recibo idempotente são confirmados na mesma transação. O histórico em JSONB preserva alocações anteriores e é específico da demonstração; não é uma trilha jurídica de auditoria. Sessões expiradas são rejeitadas, mas a limpeza periódica do banco não integra esta fatia.

## Evento sucessório e convite privado (ticket #2)

| Método e rota | Contrato |
|---|---|
| `POST /api/v1/demo/succession-event` | Cookie do titular, `X-Continuum-Demo: 1` e `Idempotency-Key` UUID. Envie `expected_plan_id` (UUID) e `expected_revision` (inteiro). `201` com `{case_id, plan_version, status: "REPORTED", invitation_status, invitation_token}`. |
| `GET /api/v1/demo/succession-event` | Cookie do titular. `200` com `{case_id, plan_version, status: "REPORTED", invitation_status}` ou `404` se o plano ainda não tiver caso. `invitation_status`: `PENDING`, `REDEEMED` ou `EXPIRED`. |
| `POST /api/v1/demo/invitations/redeem` | `X-Continuum-Demo: 1`, corpo `{token}`. `200` com `{status: "IDENTITY_PENDING"}` e cookie de beneficiário independente. Convite desconhecido, expirado ou consumido: `404 INVITATION_UNAVAILABLE`. |
| `GET /api/v1/demo/beneficiary` | Cookie `continuum_beneficiary` (HttpOnly, SameSite=Strict, até uma hora); `200` com `{status: "IDENTITY_PENDING"}` ou `401` sem sessão válida. O cookie não dá acesso às rotas do titular. |

O caso registra a comunicação simulada do evento e referencia o plano e a versão ativa naquele momento. É criado uma vez por plano. Novas ativações são bloqueadas com `409 PLAN_FROZEN`; replays de ativações já confirmadas continuam devolvendo o recibo antigo sem mutação. Um Plano/revisão divergente ou novo comando para um plano com caso retorna `409`.

`invitation_token` é uma string opaca na criação e `null` no replay idempotente (que retorna o estado atual). **Capture o token na primeira resposta**: só o hash é persistido, sem recuperação ou reemissão nesta fatia. O convite dura 15 minutos. Use um canal privado simulado para Pedro e envie o token apenas no corpo do resgate; não o registre em logs, query strings ou analytics. A marcação como usado e a criação da sessão do beneficiário ocorrem na mesma transação.

O resgate não comprova identidade nem vínculo e não revela nome, plano ou patrimônio. Não há integração de notificação real, conferência documental, autenticação de produção ou movimentação financeira.

## Conferência documental em português e inglês (ticket #3)

Ao comunicar o evento, o caso recebe 3 evidências sintéticas imutáveis (comunicação de evento e prova de vínculo em `pt-BR`, mais extrato fictício de custodiante no exterior em `en`).

| Método e rota | Contrato |
|---|---|
| `POST /api/v1/demo/analyst/session` | `X-Continuum-Demo: 1`, corpo opcional `{profile}` (`analyst_clara`, `analyst_helena`, `intake_bruno` ou `analyst_other_org`). `201` com perfil institucional e cookie `continuum_analyst` (`HttpOnly`, `SameSite=Strict`, `path=/api/v1/demo/analyst`). |
| `POST /api/v1/demo/analyst/logout` | `X-Continuum-Demo: 1`. Encerra a sessão institucional (`204`). |
| `GET /api/v1/demo/analyst/me` | Cookie institucional. `200` com ator e organização ou `401`. |
| `GET /api/v1/demo/analyst/cases` | Lista casos da mesma `organization_id` (isolamento entre organizações). |
| `GET /api/v1/demo/analyst/cases/{case_id}` | Detalhe do caso com as evidências originais, telemetria sanitizada e trilha de auditoria restrita (`404` fora da organização). |
| `POST /api/v1/demo/analyst/cases/{case_id}/evidences` | `X-Continuum-Demo: 1`. Envia complemento sintético registrando `submitted_by` do ator atual. |
| `POST /api/v1/demo/analyst/evidences/{evidence_id}/extract` | `X-Continuum-Demo: 1`, corpo opcional `{simulate_failure: "PROVIDER_TIMEOUT" \| "INVALID_SCHEMA" \| "SPAN_VERIFICATION_FAILED"}`. Executa extração de fixture validada por schema e verificação de trecho (`source_span`), ou cai em `MANUAL_FALLBACK`. Nunca altera `review_status` nem `origin_verification_status` (`NOT_CONSULTED`). Grava telemetria sanitizada sem texto bruto nem PII. |
| `POST /api/v1/demo/analyst/evidences/{evidence_id}/review` | `X-Continuum-Demo: 1` e `Idempotency-Key` UUID. Corpo `{expected_revision, decision, confirmed_fields, review_note}`. Exige papel `ANALYST` distinto de `submitted_by` (`403 SEGREGATION_OF_DUTIES_VIOLATION` no servidor e constraint no PostgreSQL). |

Somente quando as 3 evidências obrigatórias (`EVENT_NOTICE`, `RELATIONSHIP`, `CUSTODIAN_STATEMENT`) são `ACCEPTED` por analista distinto, `GET /api/v1/demo/beneficiary` passa de `{"status":"IDENTITY_PENDING"}` para `status: "VERIFIED"`, exibindo **exclusivamente a alocação do próprio beneficiário** na versão congelada do plano (sem expor outros beneficiários).

## Guardiões distintos e quórum 2 de 3 (ticket #4)

Ao comunicar o evento, o caso recebe 3 guardiões sintéticos distintos (`person:a1`, `person:a2`, `person:a3`) vinculados a um `guardian_snapshot_digest` canônico (`case_id`, `plan_version`, `guardian_revision`, conjunto ativo de guardiões).

| Método e rota | Contrato |
|---|---|
| `POST /api/v1/demo/guardian/session` | `X-Continuum-Demo: 1`, corpo `{profile}` (`guardian_a1`, `guardian_a1_alt`, `guardian_a2`, `guardian_a3`, `guardian_a4_replacement`, `guardian_outsider`, `guardian_other_org`). Cookie isolado `continuum_guardian` (`path=/api/v1/demo/guardian`). |
| `POST /api/v1/demo/guardian/logout` | `X-Continuum-Demo: 1`. Encerra a sessão (`204`). |
| `GET /api/v1/demo/guardian/me` | Perfil de guardião atual ou `401`. |
| `GET /api/v1/demo/guardian/cases` / `GET /api/v1/demo/guardian/cases/{case_id}` | Lista/detalhe dos casos da organização sem detalhes patrimoniais nem alocações de beneficiários. `authorization_granted` é sempre `false`. |
| `POST /api/v1/demo/guardian/cases/{case_id}/confirmations` | `X-Continuum-Demo: 1` e `Idempotency-Key` UUID. Corpo `{expected_plan_version, expected_snapshot_digest, note?}`. Serializado com `SELECT … FOR UPDATE` e `UNIQUE (case_id, person_id, snapshot_digest)`: mesma pessoa (mesmo em `guardian_a1_alt`) retorna `409 DUPLICATE_GUARDIAN_CONFIRMATION`; snapshot/versão obsoleta retorna `409 STALE_SNAPSHOT`/`STALE_PLAN_VERSION`; pessoa não atribuída retorna `403 GUARDIAN_NOT_ASSIGNED`. A transição `GUARDIAN_QUORUM_REACHED` é gravada no máximo uma vez por snapshot. |
| `POST /api/v1/demo/analyst/cases/{case_id}/guardians/replace` | Cookie institucional `ANALYST`, `X-Continuum-Demo: 1`. Substitui um guardião ativo, incrementa `guardian_revision`, marca confirmações anteriores como `SUPERSEDED` e invalida o snapshot anterior. |

## Motor determinístico A/B, menor, contestação, revogação e auditoria (ticket #5)

Regras fictícias versionadas (`A-SUCCESSION@1.0.0` com janela de 60 s e `B-SUCCESSION@1.0.0` com revisão de analista obrigatória, proteção de menor e janela de 120 s) com hash canônico e matriz `A→A = A`, `A→B / B→B = B`, `B→A = UNKNOWN_JURISDICTION_PAIR`.

| Método e rota | Contrato |
|---|---|
| `GET /api/v1/demo/analyst/policies` | Catálogo das políticas fictícias A/B e matriz de combinações. |
| `POST /api/v1/demo/analyst/scenarios/family-b` | `X-Continuum-Demo: 1`. Carrega cenário comparativo da Família B (Helena Duarte, 2.000 cotas, menor Clara 30%, 2/3 guardiões já confirmados, pendente de revisão e representante). |
| `GET /api/v1/demo/analyst/cases/{case_id}/decision` / `POST .../evaluate` | Lê ou persiste avaliação determinística (`PENDING` / `BLOCKED` / `AUTHORIZED`), motivos (`ANALYST_APPROVAL_MISSING`, `MINOR_REPRESENTATIVE_MISSING`, `CHALLENGE_WINDOW_OPEN`, `ACTIVE_DISPUTE`, `PLAN_REVOKED`), janela de demo e trilha privada de auditoria. |
| `POST /api/v1/demo/analyst/cases/{case_id}/explain` | `X-Continuum-Demo: 1`. Gera explicação estruturada em PT-BR via **Anthropic Claude** (quando `ANTHROPIC_API_KEY` está configurada) ou `TEMPLATE_FALLBACK`, validando que `outcome` e `cited_rule_paths` nunca divergem da decisão determinística. |
| `POST /api/v1/demo/analyst/cases/{case_id}/minor-representation` | Aprova representante legal elegível do menor; bloqueia `direct_receipt_requested: true` com `422 DIRECT_MINOR_RECEIPT_PROHIBITED`. |
| `POST /api/v1/demo/analyst/cases/{case_id}/final-review` | Registra revisão final obrigatória do analista em B e inicia janela de contestação se os demais requisitos estiverem satisfeitos. |
| `POST /api/v1/demo/analyst/cases/{case_id}/contestations` / `POST /api/v1/demo/analyst/contestations/{id}/resolve` | Abre contestação (`DISPUTED`, suspende execução); resolução (`DISMISSED` / `UPHELD`) exige analista distinto de `opened_by` (`403 SEGREGATION_OF_DUTIES_VIOLATION` + constraint SQL). |
| `POST /api/v1/demo/analyst/cases/{case_id}/revoke` | Revoga instrução posterior ao evento (`SUSPENDED`, `PLAN_REVOKED`, bloqueia execução). |

## Operação Continuum sanitizada (ticket #6) e liquidação simulada (ticket #7)

| Método e rota | Contrato |
|---|---|
| `POST /api/v1/demo/ops/session` / `POST .../logout` / `GET .../me` | Cookie isolado `continuum_ops` (`path=/api/v1/demo/ops`) sem acesso a documentos, prompts ou aprovações. |
| `GET /api/v1/demo/ops/overview?organization_id=...` | Fila real separando `TECHNICAL_FALLBACK` (ex.: `PROVIDER_TIMEOUT`) de `BUSINESS_PENDING` (ex.: caso B aguardando analista), dependências reais (`NOT_CONFIGURED` para notarial/blockchain) e agregados sem PII. |
| `GET /api/v1/demo/ops/events/{correlation_id}` | Detalhe sanitizado do evento técnico correlacionado. |
| `GET /api/v1/demo/beneficiary/settlement` | Cookie `continuum_beneficiary` (após verificação documental). Retorna prévia reproduzível de portabilidade e resgate (`gross`, `penalty_bps`, `penalty_amount`, `net_amount`), estágio (`PREVIEW_NOT_AUTHORIZED` / `AUTHORIZED_READY` / `SETTLED_SIMULATED`) e motivos bloqueantes. |
| `POST /api/v1/demo/beneficiary/settlement` | `X-Continuum-Demo: 1` e `Idempotency-Key` UUID. Só executa quando o caso está `AUTHORIZED` sem bloqueios (`409 CASE_NOT_AUTHORIZED` caso contrário). Grava ordem única (`UNIQUE (case_id, beneficiary_id)`) e lançamentos balanceados em `demo_ledger_entries` com `settlement_mode: "SIMULATED_LEDGER"` e `on_chain: false`. Reenvios com mesma chave devolvem o recibo original; nova chave retorna `409 ALLOCATION_ALREADY_SETTLED`. |

## Testes

Aponte `TEST_DATABASE_URL` para um **banco PostgreSQL de teste dedicado** já migrado (`alembic upgrade head` com esse banco em `DATABASE_URL`). Sem `TEST_DATABASE_URL`, os testes de integração são pulados explicitamente.

```sh
uv run --locked pytest -q
uv run --locked ruff check app alembic tests
uv run --locked mypy app
```

O driver é `pg8000` (BSD), em vez de psycopg, para manter o driver sob licença permissiva.
