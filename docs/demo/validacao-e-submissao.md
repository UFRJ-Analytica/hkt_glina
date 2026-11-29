# Validação da Demo e Checklist de Submissão (Desafio 06)

Este documento consolida as evidências automatizadas das fronteiras críticas exigidas pela Issue #8 e separa explicitamente as ações humanas pendentes antes do envio oficial.

---

## 1. Matriz de provas exigidas (Issue #8)

| Fronteira exigida | Onde está provada (código e testes) | Status atual |
|---|---|---|
| **Jornada A completa até recibo simulado** | Plano v2→v3 (`apps/api/tests/test_demo.py`), evento + convite privado (`test_succession.py`), conferência PT-BR/EN + liberação da parcela (`test_evidence.py`), 2/3 guardiões (`test_guardians.py`), janela 60 s + liquidação simulada com recibo balanceado (`test_ops_settlement.py::test_ops_tracks_real_fallback_without_pii_and_settlement_executes_once`). | Implementada e coberta por testes unitários + integração Postgres |
| **Cenário comparativo B (pendente com 2 guardiões)** | `test_decisions.py::test_policy_a_advances_while_policy_b_stays_pending_with_same_facts` e `test_family_b_minor_review_contestation_segregation_and_revocation` (Família B — Helena Duarte com 2/3 guardiões permanece bloqueada por `ANALYST_APPROVAL_MISSING` e `MINOR_REPRESENTATIVE_MISSING`; recebimento direto por menor rejeitado com `422`). | Passando (unitário verificado; integração pronta para Postgres) |
| **Privacidade e isolamento** | Convite antes da conferência retorna estritamente `{"status":"IDENTITY_PENDING"}`; após conferência Pedro vê apenas sua própria alocação (sem Marina); guardião nunca vê cotas/alocações (`test_guardians.py`); Operação Continuum nunca vê nomes/documentos (`test_ops_settlement.py`); isolamento entre organizações (`404` em `test_evidence.py` e `test_guardians.py`); cookies isolados por `path` (`continuum_demo`, `continuum_beneficiary`, `continuum_analyst`, `continuum_guardian`, `continuum_ops`). | Passando (unitário + contratos de API verificados) |
| **Concorrência** | Ativação concorrente de plano (`test_demo.py::test_concurrent_activation_applies_only_once`), resgate concorrente de convite único (`test_succession.py`), confirmação concorrente da mesma pessoa em 2 credenciais e de 2 guardiões distintos sem duplicar `GUARDIAN_QUORUM_REACHED` (`test_guardians.py`), e liquidação concorrente executando apenas uma vez (`test_ops_settlement.py`), todos com `SELECT ... FOR UPDATE` + constraints `UNIQUE` no PostgreSQL. | Implementada com `ThreadPoolExecutor` (executar com `TEST_DATABASE_URL`) |
| **Execução única (liquidação simulada)** | `UNIQUE (case_id, beneficiary_id)` em `demo_settlement_orders`, gate reavaliando `execution_allowed` sob lock, bloqueio de casos pendentes/janela aberta/contestados/revogados (`409 CASE_NOT_AUTHORIZED`), replay idempotente devolvendo recibo original e bloqueio de segunda chave (`409 ALLOCATION_ALREADY_SETTLED`). | Implementada e coberta em backend + frontend (`ops-settlement-api.test.mts`) |

---

## 2. Resultados da verificação local mais recente (29/11/2026)

| Verificação | Comando | Resultado |
|---|---|---|
| Tipagem estrita Python | `uv run --locked mypy app` | **0 erros** (15 arquivos) |
| Lint Python | `uv run --locked ruff check app alembic tests` | **All checks passed** |
| Migrações SQL Alembic | `uv run --locked alembic upgrade head --sql` | **`0001_demo` → `0007_demo_ops_settlement` OK** |
| Testes unitários Backend | `uv run --locked pytest -q` (sem `TEST_DATABASE_URL`) | **18 passed, 20 skipped** *(os 20 testes de integração/concorrência requerem PostgreSQL 16 em `TEST_DATABASE_URL`)* |
| Testes unitários Frontend | `npm test` | **21/21 passed** |
| Typecheck Frontend | `npm run typecheck` | **0 erros** |
| Build de produção Next.js | `npm run build` | **Sucesso** (`/`, `/plano`, `/convite`, `/analista`, `/guardiao`, `/operacao`) |

> **Evidência do deploy de referência (`12b0f26`):** [CI](https://github.com/UFRJ-Analytica/hkt_glina/actions/runs/46309845707) registrou 40 testes backend passando com PostgreSQL 16; o [deploy](https://github.com/UFRJ-Analytica/hkt_glina/actions/runs/46317379435) concluiu com health check interno. A entrada pública, a fila institucional e o console operacional foram observados separadamente no navegador. Isso não comprova a jornada pública completa até o recibo nem a versão local após o redesign. Antes de divulgar nova revisão, validar a jornada no navegador, as fronteiras alteradas em banco de teste e a revisão efetivamente publicada.

---

## 3. Ações humanas separadas (não automatizadas)

Conforme o critério de aceite da Issue #8 e o Edital nº 01/2026, cada decisão abaixo é uma **ação humana independente** que exige aprovação explícita da equipe antes de ser executada:

- [ ] **1. Revisão e autorização para publicação do código:** revisar o histórico/arquivos do repositório, confirmar inexistência de segredos ou material preexistente não declarado, fazer os commits na branch `main`, publicar em repositório público (obrigatório até a divulgação do resultado, item 9.2-A) e confirmar a licença aberta escolhida.
- [ ] **2. Decisão e custo de deploy público da demo:** escolher provedor de hospedagem para a demo acessível por link sem instalação (ex.: Railway/Render/Fly para FastAPI + PostgreSQL 16 com `DEMO_MODE=1` e `DEMO_COOKIE_SECURE=1`; Vercel para `apps/web` com `CONTINUUM_API_URL` apontando para a API), confirmar eventuais custos e validar a URL pública em aba anônima.
- [ ] **3. Gravação do vídeo / slides:** gravar demonstração de até 3 minutos seguindo [docs/demo/pitch-e-roteiro.md](pitch-e-roteiro.md) (sem dados pessoais reais).
- [ ] **4. Aceite individual dos termos do Edital (item 13):** cada integrante da equipe deve revisar e aceitar individualmente na plataforma oficial os termos de cessão exclusiva (top 3) / licença não exclusiva (demais equipes) e responsabilidade de tornar o repositório privado ou transferi-lo se solicitado após premiação (item 13.8).
- [ ] **5. Envio oficial da submissão:** submeter link do repositório público, URL da demo funcional, vídeo e declaração de uso de IA na plataforma oficial até **04/12/2026 às 23h59 (horário de Brasília)**.
