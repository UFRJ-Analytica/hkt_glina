# Continuum — Cartório Digital (Hacklab Glina 2026 · Desafio 06 · Nível Médio + Difícil)

> **Ambiente de demonstração com dados 100% sintéticos.** Não representa parecer jurídico, produto financeiro autorizado, cartório real, custódia real nem movimentação de dinheiro ou criptoativos reais. As jurisdições **A**, **B** e **C** são convenções didáticas fictícias; os artigos brasileiros exibidos em `/cofre` são referências educacionais de Domínio Público (Lei nº 9.610/1998, art. 8º, IV).

**Continuum Succession** é uma demonstração institucional completa (**Nível Médio + Nível Difícil**) que organiza planejamento sucessório multi-ativo, evidências documentais bilíngues (PT-BR e EN), confirmações independentes de guardiões (2 de 3 pessoas canônicas distintas + substituição), políticas determinísticas versionadas (**A**, **B** e **nova Jurisdição C criada sem reprogramar**), contestação e revogação (pelo analista ou pelo próprio titular), proteção de beneficiário menor, ancoragem criptográfica verificável (**Merkle Tree + Hash-Chain + contrato Solidity `ContinuumSuccessionVault.sol`**), observabilidade sanitizada e integração de saída com o **Mercado de Câmbio de Moedas Tokenizadas (Desafio 09)**.

---

## Demonstração pública (AWS CloudFront · HTTPS · Sem cadastro)

- **URL pública:** **https://d9ad1xtesengw.cloudfront.net**
- **Cofre Multi-Ativo & Blockchain Testnet:** **https://d9ad1xtesengw.cloudfront.net/cofre**
- **Jurisdição C (Sem Código) & Mercado 09:** **https://d9ad1xtesengw.cloudfront.net/mercado**
- **Verification Lab (Provas ao vivo):** **https://d9ad1xtesengw.cloudfront.net/evidencias**

Atende integralmente ao **item 9.2-A do Edital**: funciona sem instalação, cadastro, login manual ou dados pessoais reais.

| Rota | Experiência | O que demonstra |
|---|---|---|
| `/` | **Entrada** | Navegação direta para todas as jornadas sem login manual |
| `/cofre` | **Cofre Multi-Ativo, IA Jurídica & Testnet** | Cadastro de **7 classes de ativos**, **herdeiros dinâmicos (incluindo menor de idade com trava CC art. 1.690)**, estimativa didática de **ITCMD (CF art. 155)**, motor da **Legítima 50% (Código Civil — base `ctresb/leis`)**, parecer IA fundamentado, verificação de **provas Merkle + hash-chain**, simulador interativo de `ContinuumSuccessionVault.executeSuccession()` e código Solidity auditável |
| `/mercado` | **Nível Difícil: Jurisdição C & Mercado 09** | Cadastro declarativo de **nova jurisdição (País C) sem reprogramar** (com abertura de caso real no Analista) + integração de saída (**Portabilidade `DEMO-CC` e Resgate `USD-T → BRL-T`**) com o **Mercado de Câmbio Tokenizado (Desafio 09)**, tabela de **regra econômica aberta** (taxa de tela vs. spread vs. penalidade), allowlist KYC, bloqueio `403` e liquidação atômica DvP |
| `/plano` | **Titular** (Augusto Almeida) | Plano versionado (10.000 bps exatos) com inclusão/remoção de beneficiários, histórico comparável, comunicação do evento (`PLAN_FROZEN`), convite privado de uso único, preview do e-mail blindado e **revogação iniciada pelo próprio titular** |
| `/convite` | **Beneficiário** (Pedro) | Prova de identidade simulada em **3 etapas (documento sintético + liveness check simulado sem câmera + W3C VC v2)**, convite sem vazamento patrimonial (`IDENTITY_PENDING`), liberação exclusiva da própria parcela após conferência (`VERIFIED`), comparação portabilidade vs. resgate com penalidade e recibo conectado ao Mercado 09 |
| `/guardiao` | **Guardiões** (A1, A1 2ª credencial, A2, A3, A4 substituto, externo) | Quórum 2 de 3 por pessoa canônica distinta (sem ver cotas/valores), bloqueio de duplicidade/snapshot obsoleto e **reporte de divergência / recusa que suspende o caso (`DISPUTED`)** |
| `/analista` | **Instituição cliente** (Clara, Helena, Bruno) | Conferência documental lado a lado (PT-BR e extrato EN), fallback manual, comparação A vs. B vs. C, **contagem regressiva ao vivo + botão auditado de avanço da janela de contestação (`DEMO_WINDOW_FAST_FORWARD`)**, contestação com segregação de funções, revogação, **substituição de guardião (A4)** e auditoria privada |
| `/evidencias` | **Continuum Verification Lab** | Laboratório ao vivo para a banca: dispara **5 provas reais contra a API e o PostgreSQL 16** (cadeia Merkle, revert `QUORUM_NOT_REACHED`, bloqueio `403` sem KYC, matriz A vs. B e zero vazamento em token forjado) + defesa objetiva das perguntas críticas |
| `/operacao` | **Operação Continuum** (Renata) | Filtro por organização, fila separando fallback técnico real de pendência de negócio, evento correlacionado e dependências reais **sem acesso a documentos ou PII** |

---

## Arquitetura

```mermaid
flowchart LR
  Web["Next.js 16 (apps/web)\nDesign Phantom + DexTech · Proxy /api/v1/*"] --> API["FastAPI (apps/api)\nSessões por papel · Idempotência · Locks"]
  API --> Core["Domínio Nível Médio + Difícil\nplans · succession · evidence · guardians · policies · custom_policies · vault · fx_market"]
  API --> Legal["Corpus Legal Curado\nctresb/leis (MIT / Domínio Público) · SHA-256"]
  API --> Sol["Contrato Verificável\nContinuumSuccessionVault.sol (MIT)"]
  Core --> PG[("PostgreSQL 16\nMigrações 0001..0011 · SELECT FOR UPDATE · Hash-Chain & Ledger")]
```

- **Backend (`apps/api`):** Python 3.12 (`uv`), FastAPI, Pydantic 2, SQLAlchemy 2, Alembic (`0001_demo` a `0011_demo_product_upgrades`), driver `pg8000` (BSD-3-Clause).
- **Frontend (`apps/web`):** Next.js 16, React 19, TypeScript `strict`, Zod 4, Google Fonts `Plus Jakarta Sans` + `JetBrains Mono` (SIL OFL 1.1), `images.unoptimized: true` e `omit=optional` (zero LGPL/Sharp).
- **Contrato Solidity:** [`contracts/ContinuumSuccessionVault.sol`](contracts/ContinuumSuccessionVault.sol) (MIT) — privacidade LGPD (apenas Merkle Root e hashes on-chain).
- **Infraestrutura & CI/CD:** Docker Compose + Caddy HTTPS automático em AWS EC2 (`docs/deploy/aws-ec2.md`), CI no GitHub Actions (`.github/workflows/ci.yml`) + CD via GitHub OIDC + AWS SSM (`.github/workflows/deploy-ec2.yml`).

---

## Execução local reproduzível

```bash
# 1. Subir PostgreSQL 16 (demo + banco de testes)
docker compose up -d

# 2. Backend (apps/api)
cd apps/api
uv sync --locked
export DATABASE_URL="postgresql+pg8000://continuum:continuum_demo_local@127.0.0.1:5432/continuum_demo"
export DEMO_MODE=1
export DEMO_AUTO_SEED=1
uv run --locked alembic upgrade head
uv run --locked uvicorn app.main:app --host 127.0.0.1 --port 8000

# 3. Frontend (apps/web)
cd apps/web
npm ci --omit=optional
npm run dev -- --hostname 127.0.0.1
```

## Verificação e testes automatizados

```bash
# Backend (unitários + integração/concorrência em PostgreSQL 16)
cd apps/api
uv run --locked ruff check app alembic tests
uv run --locked mypy app
uv run --locked pytest -q

# Frontend (27 testes unitários + typecheck + build de produção)
cd apps/web
npm test && npm run typecheck && npm run build
```

## Documentação complementar
- [O que a tecnologia resolve vs. o que continua dependendo da lei (Guia D-6 p. 17)](docs/demo/limites-tecnologia-e-lei.md)
- [Validação da Demo e Checklist de Submissão](docs/demo/validacao-e-submissao.md)
- [Licenças de Terceiros e Declaração de Uso de IA](docs/demo/licencas-e-ia.md)
- [Pitch e Roteiro de Demonstração (3 min)](docs/demo/pitch-e-roteiro.md)
- [Deploy Profissional na AWS EC2 + CI/CD](docs/deploy/aws-ec2.md)
- [Licença do Projeto (MIT)](LICENSE)
