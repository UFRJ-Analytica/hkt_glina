# Licenças de Terceiros e Declaração de Uso de IA

Documento preparado para atendimento aos itens **9.2 a 9.6** do [Edital nº 01/2026 do Hacklab Glina](https://hacklabglina.com/assets/docs/Edital_Hacklab_Glina_2026.pdf).

---

## 1. Inventário de dependências e fontes permissivas (zero copyleft)

Auditoria realizada diretamente sobre os lockfiles e fontes do repositório em **29/11/2026**.

### Backend (`apps/api` — Python 3.12 / `uv.lock`)
Driver PostgreSQL escolhido como **`pg8000` (BSD-3-Clause)** em vez de `psycopg` (LGPL) para manter **100% da árvore Python sob licenças permissivas**.

| Pacote direto / principal | Versão verificada | Licença |
|---|---|---|
| `fastapi` | `0.165.0` | MIT |
| `starlette` (transitiva) | `1.10.0` | BSD-3-Clause |
| `pydantic` / `pydantic_core` | `2.14.4` / `2.50.5` | MIT |
| `SQLAlchemy` | `2.0.58` | MIT |
| `alembic` | `1.20.1` | MIT |
| `pg8000` | `1.31.6` | BSD-3-Clause |
| `uvicorn` | `0.55.0` | BSD-3-Clause |
| `pytest` (dev) | `9.2.0` | MIT |
| `httpx2` / `httpcore2` (dev) | `2.16.2` | BSD-3-Clause |
| `ruff` (dev) | `0.17.6` | MIT |
| `mypy` (dev) | `1.15.0` | MIT |

Todas as **36 distribuições** no ambiente virtual de `apps/api` possuem licenças permissivas (`MIT`, `MIT-0`, `BSD-2-Clause`, `BSD-3-Clause`, `Apache-2.0` ou `PSF-2.0`). **Zero componentes copyleft.**

### Frontend (`apps/web` — Node.js 22.18+ / `package-lock.json`)

| Pacote / Fonte | Versão / Origem | Licença |
|---|---|---|
| `next` | `16.4.6` | MIT |
| `react` / `react-dom` | `19.3.1` | MIT |
| `zod` | `4.6.7` | MIT |
| `typescript` (dev) | `5.9.3` | Apache-2.0 |
| `@types/node`, `@types/react`, `@types/react-dom` (dev) | `22.20.7` / `19.3.3` / `19.3.0` | MIT |
| `Plus Jakarta Sans` & `JetBrains Mono` (`next/font/google`) | Google Fonts | SIL OFL 1.1 (permissiva) |

> **Proteção anti-Sharp/LGPL:** `apps/web/next.config.ts` define `images: { unoptimized: true }`, `apps/web/.npmrc` define `omit=optional` e o CI valida explicitamente a ausência de `sharp` / `@img/sharp*` em cada build.

### Corpus jurídico, contrato Solidity e infraestrutura
- **Textos de leis federais brasileiras** (`apps/api/app/legal_corpus.py`): **Domínio Público** nos termos do art. 8º, IV da Lei nº 9.610/1998, estruturados com referência aos repositórios abertos **`ctresb/leis` (MIT)** e **`danalec/legalize-br` (BSD-3-Clause)**.
- **Smart Contract** (`contracts/ContinuumSuccessionVault.sol`): código próprio sob licença **MIT**, sem imports externos copyleft.
- **Infraestrutura (`docker-compose.prod.yml`):** `postgres:16-alpine` (PostgreSQL License) e `caddy:2-alpine` (Apache-2.0).

---

## 2. Declaração transparente sobre uso de IA

### 2.1 Uso de IA no desenvolvimento
- **Assistência de engenharia:** modelos de IA generativa foram utilizados como copiloto de engenharia para scaffolding, arquitetura, geração de código (FastAPI, SQLAlchemy, Alembic, Solidity, Next.js/TypeScript), testes automatizados, CI/CD e documentação, sempre sob revisão e verificação humana.
- **Originalidade:** todo o código do projeto foi desenvolvido especificamente para o Hacklab Glina 2026; nenhum código proprietário ou copyleft de terceiros foi copiado.

### 2.2 Papel da IA dentro do produto (Continuum)
- **Extração documental assistida (`apps/api/app/extraction.py`):** sugere campos candidatos com trecho literal verificável (`source_span`) e resumo auxiliar em português para extratos em inglês. Em falha, timeout ou trecho não encontrado, cai automaticamente para `MANUAL_FALLBACK`.
- **Explicação de decisões A/B e parecer jurídico (`apps/api/app/ai_explainer.py`, `apps/api/app/vault.py`):** opera em modo híbrido seguro com RAG determinístico sobre o corpus curado `ctresb/leis` (zero alucinação de artigo, zero PII) e adaptador opcional Anthropic Claude via stdlib `urllib.request` (`apps/api/app/llm.py`) sem adicionar SDKs externos.
- **Limites rígidos:** a IA **nunca** aprova evidências, **nunca** conta como guardião ou analista, **nunca** substitui cartório/advogado e **nunca** executa liquidações ou contratos. Toda decisão é determinística e toda liberação depende de pessoas distintas e travas de banco/contrato.
