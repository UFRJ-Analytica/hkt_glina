# Continuum — Cartório Digital (Hacklab Glina 2026 · Desafio 06)

> **Ambiente de demonstração com dados 100% sintéticos.** Não representa parecer jurídico, produto financeiro autorizado, cartório real nem movimentação de dinheiro real. As jurisdições **A** e **B** são convenções didáticas fictícias e não representam leis de países reais.

**Continuum Succession** é uma demonstração institucional (entrega **Nível Médio**) para organizar beneficiários, evidências documentais em português e inglês, confirmações independentes de guardiões (2 de 3), políticas determinísticas versionadas A/B, revisão humana com segregação de funções, observabilidade sanitizada e liquidação simulada em livro-razão PostgreSQL.

---

## Experiências navegáveis (sem cadastro manual)

A demonstração foi construída para atender ao item 9.2-A do edital: basta abrir a URL e escolher o perfil sintético, sem cadastro nem fornecimento de dados pessoais.

| Rota | Experiência | Sessão isolada (`HttpOnly`, `SameSite=Strict`) | O que demonstra |
|---|---|---|---|
| `/` | Entrada da demonstração | — | Acesso direto às jornadas funcionais sem login manual |
| `/plano` | **Titular** (Augusto Almeida) | `continuum_demo` (`path=/api/v1`) | Plano versionado (10.000 bps exatos), histórico comparável, comunicação do evento (`PLAN_FROZEN`) e geração de convite privado de uso único |
| `/convite` | **Beneficiário** (Pedro) | `continuum_beneficiary` (`path=/api/v1/demo/beneficiary`) | Convite sem vazamento patrimonial (`IDENTITY_PENDING`), liberação exclusiva da própria parcela após conferência (`VERIFIED`), prévia portabilidade vs. resgate e recibo de **liquidação simulada** |
| `/guardiao` | **Guardiões** (A1, A1 2ª credencial, A2, A3, não atribuído) | `continuum_guardian` (`path=/api/v1/demo/guardian`) | Quórum 2 de 3 por pessoa canônica distinta (sem ver cotas/alocações), bloqueio de duplicidade/snapshot obsoleto e separação explícita entre quórum e autorização |
| `/analista` | **Instituição cliente** (Clara, Helena, Bruno) | `continuum_analyst` (`path=/api/v1/demo/analyst`) | Conferência documental lado a lado (PT-BR e extrato estrangeiro EN), fallback manual em falha de extração, comparação A vs. B (cenário Helena Duarte), proteção de menor, contestação, revogação e auditoria privada |
| `/operacao` | **Operação Continuum** (Renata) | `continuum_ops` (`path=/api/v1/demo/ops`) | Filtro por organização, fila separando fallback técnico real de pendência de negócio, evento correlacionado e dependências reais **sem acesso a documentos ou PII** |

---

## Arquitetura

```mermaid
flowchart LR
  Web["Next.js App Router (apps/web)\nProxy same-origin /api/v1/*"] --> API["FastAPI (apps/api)\nSessões por papel · Idempotência · Locks"]
  API --> Core["Domínio & Políticas A/B\nplans · succession · evidence · extraction · guardians · policies · decisions · settlement · ops"]
  Core --> PG[("PostgreSQL 16\nConstraints SQL · SELECT FOR UPDATE · Livro-razão demo")]
```

- **Backend (`apps/api`):** Python 3.12 (`uv`), FastAPI, Pydantic 2, SQLAlchemy 2, Alembic (migrações `0001_demo` a `0007_demo_ops_settlement`), driver `pg8000` (BSD-3-Clause).
- **Frontend (`apps/web`):** Next.js 16, React 19, TypeScript `strict`, Zod 4, CSS próprio sem dependência de otimizador de imagem (`images.unoptimized: true` e `.npmrc` com `omit=optional`).
- **Tese arquitetural:** extração assistida sugere com trecho verificável (`source_span`); políticas determinísticas verificam; pessoas distintas autorizam; o banco aplica locks, constraints únicas e execução única no livro-razão simulado.

---

## Regras fictícias A e B (tabela comparativa)

| Critério didático fictício | `A-SUCCESSION` v1.0.0 | `B-SUCCESSION` v1.0.0 |
|---|---|---|
| Evidências obrigatórias | Evento (`pt-BR`), Vínculo (`pt-BR`), Extrato custodiante (`en`) | Mesmas + revisão final obrigatória de analista |
| Confirmações de guardiões | 2 de 3 pessoas canônicas distintas | 2 de 3 pessoas canônicas distintas |
| Revisão final do analista | Não obrigatória para abrir a janela | **Obrigatória** (`ANALYST_APPROVAL_MISSING` mesmo com 2 guardiões) |
| Janela de contestação (demo) | 60 segundos | 120 segundos |
| Menor de idade | Representante exigido; recebimento direto proibido | Representante exigido + revisão adicional; recebimento direto proibido (`422 DIRECT_MINOR_RECEIPT_PROHIBITED`) |
| Carência / penalidade antecipada | 90 dias fictícios / 200 bps (2%) | 180 dias fictícios / 400 bps (4%) |
| Matriz de combinações | `A→A = A` | `A→B = B`, `B→B = B` (`B→A` → `UNKNOWN_JURISDICTION_PAIR`, bloqueado para revisão) |

---

## Execução local reproduzível

### Pré-requisitos
- Docker (ou PostgreSQL 16 local)
- Python 3.12 e `uv`
- Node.js 22.18+ e `npm`

### 1. Subir PostgreSQL 16 (demo + banco dedicado de testes)
```bash
docker compose up -d
```
Veja os placeholders de ambiente em [.env.example](file:///C:/Users/lucas/documents/hkt_glina/.env.example). A API não carrega `.env` automaticamente e só expõe as rotas de demonstração quando `DEMO_MODE=1`.

### 2. Migrar banco e iniciar a API (`apps/api`)
```bash
cd apps/api
uv sync --locked
export DATABASE_URL="postgresql+pg8000://continuum:continuum_demo_local@127.0.0.1:5432/continuum_demo"
export DEMO_MODE=1
export DEMO_AUTO_SEED=1
# Opcional: habilita Anthropic Claude na extração documental e na explicação de decisões A/B
export LLM_PROVIDER=anthropic
export ANTHROPIC_API_KEY="sua-chave-anthropic-aqui"
export LLM_MODEL="claude-haiku-4-5-20251001"
uv run --locked alembic upgrade head
uv run --locked uvicorn app.main:app --host 127.0.0.1 --port 8000
```
*(No PowerShell: `$env:DATABASE_URL="..."` e `$env:DEMO_MODE="1"`.)*

### 3. Iniciar o frontend (`apps/web`)
```bash
cd apps/web
npm ci
npm run dev -- --hostname 127.0.0.1
```
Abra `http://127.0.0.1:3000`. O Next encaminha `/api/v1/*` para `http://127.0.0.1:8000` (ajustável por `CONTINUUM_API_URL` em `apps/web/.env.local`).

---

## Verificação e testes automatizados

### Backend (`apps/api`)
```bash
cd apps/api
uv run --locked mypy app
uv run --locked ruff check app alembic tests

# Testes unitários (sempre executam, sem banco)
uv run --locked pytest -q

# Testes completos de integração e concorrência em PostgreSQL real
export DATABASE_URL="postgresql+pg8000://continuum:continuum_demo_local@127.0.0.1:5432/continuum_test"
uv run --locked alembic upgrade head
export TEST_DATABASE_URL="$DATABASE_URL"
uv run --locked pytest -q
```

### Frontend (`apps/web`)
```bash
cd apps/web
npm test
npm run typecheck
npm run build
```

---

## Roteiro rápido de demonstração

1. **Família A — Titular e convite privado (`/plano` → `/convite`):** entre como Augusto Almeida, ajuste a divisão (ex.: 60/40 → 70/30), ative a v3 e compare no histórico. Clique em **Comunicar evento** (congela o plano e gera o link privado único). Abra o link em outra aba/perfil como Pedro: status **Verificação pendente**, zero vazamento de nome, cotas ou Marina.
2. **Conferência documental PT-BR/EN e fallback (`/analista`):** entre como **Clara Mendes**, abra o caso de Augusto, execute **Simular falha (fallback manual)** no extrato em inglês (mostrando degradação segura para preenchimento manual e telemetria sanitizada) e **Executar extração assistida**, corrija as datas ambíguas (`03/04/2026` e `11/10/2026`) ao lado do original e aceite as 3 evidências. Volte em `/convite`: Pedro vê **apenas a própria parcela** (sem Marina).
3. **Guardiões 2 de 3 (`/guardiao`):** confirme como **Beatriz A1** (`1/3`), troque para **Beatriz A1 (2ª credencial)** para ver o bloqueio `409` da mesma pessoa, teste **Testar snapshot obsoleto** (`409`) e confirme como **Eduardo A2** (`2/3`). A UI deixa explícito que quórum não é autorização.
4. **Comparação A vs. B, menor, contestação e auditoria (`/analista`):** clique em **Carregar cenário comparativo Família B (Helena Duarte)**. Com os mesmos 2 guardiões, A inicia a janela de 60 s enquanto **B permanece pendente/bloqueado** (`ANALYST_APPROVAL_MISSING` e `MINOR_REPRESENTATIVE_MISSING`). Em B, teste recebimento direto pelo menor (`422`), aprove o representante, registre a revisão final, abra uma contestação como Clara (`DISPUTED`) e resolva como **Helena Prado** (segregação de funções).
5. **Operação Continuum (`/operacao`):** entre como **Renata Lima**, filtre por `org_continuum_br`, inspecione o evento real de fallback correlacionado separado das pendências de negócio (sem abrir documentos da família) e veja as dependências reais (`Não configurada` para cartório e blockchain).
6. **Liquidação simulada (`/convite`):** após o encerramento da janela de 60 s no caso A (reavaliado em `/analista`), Pedro compara **Portabilidade** (0% penalidade) e **Resgate simulado** (2% antes da carência de 90 dias), executa uma única vez e recebe o **Recibo de Liquidação Simulada** (`SIMULATED_LEDGER`, `on_chain: false`) com lançamentos balanceados no PostgreSQL.

---

## Limitações explícitas e escopo futuro

- **Sem cartório real nem certidões reais:** origem documental fica marcada como `NOT_CONSULTED` (conferência manual de fixtures sintéticas; fronteira notarial documentada em [docs/architecture/document-workflow.md](file:///C:/Users/lucas/documents/hkt_glina/docs/architecture/document-workflow.md)).
- **Sem blockchain nem dinheiro real nesta entrega (Nível Médio):** a liquidação atual usa livro-razão transacional em PostgreSQL explicitamente rotulado `SIMULATED_LEDGER`, sem hashes de transação inventados. Contratos EVM (Solidity/Foundry), jurisdição C por configuração dinâmica e integração com o mercado de moedas do Desafio 9 pertencem à extensão do **Nível Difícil** ([CONTINUUM_SPEC.md](file:///C:/Users/lucas/documents/hkt_glina/CONTINUUM_SPEC.md)).
- **Sessões de demonstração:** cookies sintéticos locais (`DEMO_MODE=1`) com expiração de 1 hora não substituem autenticação institucional de produção (OIDC/SAML/MFA).
- **IA (Anthropic Claude com fallback seguro):** defina `ANTHROPIC_API_KEY` (e opcionalmente `LLM_MODEL`, padrão `claude-haiku-4-5-20251001`) para executar a extração documental (`POST .../extract`) e a explicação de decisões A/B (`POST .../explain`) via API oficial da Anthropic sem SDK proprietário (usando `urllib` da biblioteca padrão). Se a chave estiver ausente, a API usa fixture/template determinístico explicitamente rotulado; se o provedor falhar ou tentar alucinar `source_span`, alterar `outcome` ou inventar `rule_path`, o backend cai automaticamente para `MANUAL_FALLBACK` / `TEMPLATE_FALLBACK`.

---

## Documentação complementar de entrega

- [docs/deploy/aws-ec2.md](file:///C:/Users/lucas/documents/hkt_glina/docs/deploy/aws-ec2.md) — guia completo de deploy profissional na AWS EC2 (Docker Compose + Caddy HTTPS automático + auto-seed + opção RDS).
- [docs/demo/pitch-e-roteiro.md](file:///C:/Users/lucas/documents/hkt_glina/docs/demo/pitch-e-roteiro.md) — narrativa de até 3 minutos e estrutura de slides focada nas pessoas, no caso B e no console.
- [docs/demo/licencas-e-ia.md](file:///C:/Users/lucas/documents/hkt_glina/docs/demo/licencas-e-ia.md) — inventário completo de licenças permissivas (sem copyleft) e declaração transparente de uso de IA.
- [docs/demo/validacao-e-submissao.md](file:///C:/Users/lucas/documents/hkt_glina/docs/demo/validacao-e-submissao.md) — matriz de provas (jornada A, cenário B, privacidade, concorrência, execução única) e checklist separado de ações humanas antes da submissão.
- [apps/api/README.md](file:///C:/Users/lucas/documents/hkt_glina/apps/api/README.md) e [apps/web/README.md](file:///C:/Users/lucas/documents/hkt_glina/apps/web/README.md) — contratos detalhados de API e verificação por fatia.
- [CONTINUUM_SPEC.md](file:///C:/Users/lucas/documents/hkt_glina/CONTINUUM_SPEC.md), [06-guia.md](file:///C:/Users/lucas/documents/hkt_glina/06-guia.md) e [docs/research/hacklab-glina.md](file:///C:/Users/lucas/documents/hkt_glina/docs/research/hacklab-glina.md) — especificação, guia oficial e conferência do edital.
