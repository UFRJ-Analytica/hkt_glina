# Licenças de Terceiros e Declaração de Uso de IA

Documento preparado para atendimento aos itens **9.2 a 9.6** do [Edital nº 01/2026 do Hacklab Glina](https://hacklabglina.com/assets/docs/Edital_Hacklab_Glina_2026.pdf).

---

## 1. Inventário de dependências e licenças permissivas (sem copyleft)

Auditoria realizada diretamente sobre os lockfiles e pacotes instalados no repositório em **29/11/2026**.

### Backend (`apps/api` — Python 3.12 / `uv.lock`)
Driver PostgreSQL selecionado deliberadamente como **`pg8000` (BSD-3-Clause)** em vez de `psycopg` (LGPL) para manter **100% da árvore Python sob licenças permissivas**.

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

Todas as **36 distribuições** (diretas e transitivas) no ambiente virtual de `apps/api` possuem licenças permissivas (`MIT`, `MIT-0`, `BSD-2-Clause`, `BSD-3-Clause`, `Apache-2.0` ou `PSF-2.0`). **Zero componentes copyleft.**

### Frontend (`apps/web` — Node.js 22.18+ / `package-lock.json`)

| Pacote direto | Versão verificada | Licença |
|---|---|---|
| `next` | `16.4.6` | MIT |
| `react` | `19.3.1` | MIT |
| `react-dom` | `19.3.1` | MIT |
| `zod` | `4.6.7` | MIT |
| `typescript` (dev) | `5.9.3` | Apache-2.0 |
| `@types/node`, `@types/react`, `@types/react-dom` (dev) | `22.20.7` / `19.3.3` / `19.3.0` | MIT |

> **Nota crítica sobre `Sharp` / `libvips` (LGPL):** o projeto desabilita o otimizador de imagens do Next.js (`images: { unoptimized: true }` em `apps/web/next.config.ts`) e inclui `omit=optional` em `apps/web/.npmrc` para impedir a instalação de pacotes opcionais `@img/sharp-*` (que contêm `LGPL-3.0-or-later`). Em qualquer build/deploy, instale com `npm ci` respeitando `.npmrc` (e remova qualquer `node_modules` prévio que tenha sido instalado sem `omit=optional`).

### Infraestrutura local (`docker-compose.yml`)
- `postgres:16-alpine` — PostgreSQL License (licença permissiva equivalente a MIT/BSD).

---

## 2. Declaração transparente sobre uso de IA

### 2.1 Uso de IA no desenvolvimento
- **Assistência de engenharia:** modelos de IA generativa foram utilizados como copiloto de engenharia de software para acelerar scaffolding, revisão de arquitetura, geração de código (FastAPI, SQLAlchemy, Alembic, Next.js/TypeScript), testes automatizados e documentação técnica sob revisão humana.
- **Originalidade e conformidade:** todo o código em `apps/api` e `apps/web` foi desenvolvido especificamente para este desafio a partir de 29/11/2026; nenhum repositório copyleft ou código proprietário de terceiros foi copiado.

### 2.2 Papel da IA dentro do produto (Continuum)
- **Adaptador Anthropic Claude sem SDK proprietário (`apps/api/app/llm.py`):** integra a Messages API da Anthropic (`claude-haiku-4-5-20251001` por padrão, configurável por `LLM_MODEL` + `ANTHROPIC_API_KEY`) utilizando apenas a biblioteca padrão Python (`urllib.request`), sem adicionar novas dependências externas.
- **Extração documental assistida (`apps/api/app/extraction.py`):** limitada a sugerir campos candidatos com trecho literal verificável (`source_span`) e resumo auxiliar em português para o extrato estrangeiro em inglês. Sem `ANTHROPIC_API_KEY`, opera em modo **fixture determinística rotulado (`FIXTURE`)**; com chave, opera em modo **`LLM`** validado por Pydantic + verificação verbatim de `source_span` + detecção de *prompt injection*, caindo automaticamente para **`MANUAL_FALLBACK`** em timeout, erro HTTP, JSON inválido ou trecho alucinado.
- **Explicação de decisões A/B (`apps/api/app/ai_explainer.py`):** recebe exclusivamente a decisão determinística e a política fictícia versionada (zero PII e zero texto de documento). O backend rejeita e cai para `TEMPLATE_FALLBACK` se o modelo tentar alterar `outcome` (`OUTCOME_MISMATCH`) ou citar `rule_path` inexistente (`INVALID_RULE_PATH`).
- **Proibição estrutural de autonomia decisória:** a IA **nunca** aprova evidências (`needs_review: true` imposto no schema), **nunca** conta como guardião ou analista, **nunca** interpreta legislação real e **nunca** autoriza ou executa movimentações financeiras. Toda decisão é tomada pelo motor determinístico versionado (`apps/api/app/policies.py`) sobre fatos conferidos por humanos distintos.

---

## 3. Referências consultadas (com data de revisão)
- [Edital nº 01/2026 — Hacklab Glina](https://hacklabglina.com/assets/docs/Edital_Hacklab_Glina_2026.pdf) (consultado em 29/11/2026).
- [Catálogo de Desafios v3 — Hacklab Glina](https://hacklabglina.com/assets/docs/desafios-v3.pdf), pp. 16–18 e 25–27 (consultado em 29/11/2026).
- [Guia do Desafio 06 (`06-guia.md`)](https://hacklabglina.com/assets/recursos/06-guia.md) (revisão indicada de 28/10/2026; consultado em 29/11/2026).
- [OWASP Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html) e [OWASP Logging Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html).
- [Documentação CNB-CF — Validação de autenticidade de documentos (e-Notariado)](https://suporte.notariado.org.br/support/solutions/articles/43000796735-validac%C3%A3o-de-autenticidade-de-documentos-api) (referência arquitetural apenas; sem integração externa nesta demo).
