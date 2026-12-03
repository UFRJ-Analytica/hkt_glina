# Validação da Demo e Checklist de Submissão (Desafio 06 · Médio + Difícil)

Este documento consolida as evidências automatizadas e de produção na AWS para o **Nível Médio** e o **Nível Difícil**, separando claramente as ações humanas pendentes antes do envio oficial.

---

## 1. Matriz de cobertura — Nível Médio + Guia 06 + Nível Difícil

| Fronteira / Requisito | Onde está provada (código, rotas e testes) | Status |
|---|---|---|
| **Jornada A completa até recibo simulado** | `/plano` → `/convite` → `/analista` → `/guardiao` → recibo em `/convite`; `test_demo.py`, `test_succession.py`, `test_evidence.py`, `test_guardians.py`, `test_ops_settlement.py`. | ✅ Validado (CI Postgres 16 + AWS) |
| **Cenário comparativo B (2 guardiões + menor)** | Família B (Helena Duarte + menor Clara) bloqueia mesmo com 2/3 guardiões por `ANALYST_APPROVAL_MISSING` e `MINOR_REPRESENTATIVE_MISSING`; recebimento direto por menor rejeitado (`422`). | ✅ Validado (`test_decisions.py`) |
| **Privacidade e isolamento (zero PII em logs/Ops)** | `/convite` retorna `IDENTITY_PENDING` antes da conferência; `/guardiao` não vê patrimônio; `/operacao` sem nomes/documentos; hash-only (Merkle Root) na Continuum Testnet. | ✅ Validado |
| **Cofre Multi-Ativo (7 classes), Menores dinâmicos & ITCMD (`ctresb/leis`)** | `/cofre`, `apps/api/app/legal_corpus.py`, `apps/api/app/vault.py`, `test_vault_legal_blockchain.py`: 7 classes de ativos, herdeiros dinâmicos com trava de menor (`CC-1690`/`CPC-610`), estimativa didática de ITCMD (`CF-155`), VGBL/Seguro fora da legítima (`CC-794`) e trava de legítima 50% (`CC-1845/1846`). | ✅ Validado (CI + AWS live) |
| **Prova de identidade simulada + Documento Tecnologia × Lei (Guia p. 17)** | `/convite` (3 etapas simuladas: documento + liveness sem câmera real + W3C VC v2) e [`docs/demo/limites-tecnologia-e-lei.md`](limites-tecnologia-e-lei.md) + seção dedicada na home `/`. | ✅ Validado |
| **Validador de Smart Contract + Merkle Testnet** | `contracts/ContinuumSuccessionVault.sol` (MIT), `/cofre` (abas Testnet & Solidity): verificação bloco a bloco (`chain_valid`), provas Merkle (`merkle_valid`) e trace de `executeSuccession()` (`CONFIRMED` / `REVERTED`, incluindo trava de menor). | ✅ Validado (AWS live) |
| **Difícil: Contestação + Revogação + Avanço auditado de janela** | Contestação com segregação de funções em `/analista`; revogação em `/analista` e pelo **próprio Titular** em `/plano` (`POST /api/v1/demo/succession-event/revoke`, `actor_role="HOLDER"`); contagem ao vivo e `POST .../fast-forward-window` auditado (`DEMO_WINDOW_FAST_FORWARD`). | ✅ Validado (`test_hard_level.py`) |
| **Difícil: Substituição de guardião** | API (`POST /api/v1/demo/analyst/cases/{id}/guardians/replace`) + UI em `/analista` substituindo por guardião A4 (Renato Azevedo) e invalidando snapshot anterior. | ✅ Validado (`test_guardians.py` + UI) |
| **Difícil: Nova jurisdição (País C) sem reprogramar** | `/mercado` (aba 1), `apps/api/app/custom_policies.py`, migração `0010_demo_hard_level.py`: cadastro declarativo versionado e imutável com SHA-256, comparador A vs. B vs. C em runtime e abertura direta de caso real no `/analista`. | ✅ Validado (`test_hard_level.py`) |
| **Difícil: Integração completa com Mercado Desafio 09 + Conta Aberta** | `/mercado` (aba 2), `apps/api/app/fx_market.py`, migração `0011_demo_product_upgrades.py`: portabilidade (`DEMO-CC`) e resgate (`USD-T → BRL-T`) integrados à carteira aprovada KYC, regra econômica aberta (taxa de tela vs. spread vs. penalidade), liquidação atômica DvP e bloqueio `403 WALLET_NOT_APPROVED`. | ✅ Validado (`test_hard_level.py`) |
| **Difícil: Concorrência crítica & bloqueio de transferências indevidas** | `test_hard_level.py::test_concurrent_holder_revocation_contestation_and_settlement_never_double_executes` (`ThreadPoolExecutor` no Postgres 16) + bloqueio de execução dupla FX (`409`) e carteira bloqueada (`403`). | ✅ Validado (CI Postgres 16) |

---

## 2. Ambiente público e CI/CD

- **URL pública HTTPS:** `https://d9ad1xtesengw.cloudfront.net` (AWS EC2 `us-east-1`, Docker Compose + PostgreSQL 16 + Caddy Let's Encrypt).
- **CI (`.github/workflows/ci.yml`):** executa `ruff`, `mypy`, Alembic (`0001`→`0010`), toda a suíte `pytest` contra PostgreSQL 16 real, verificação anti-Sharp/LGPL, testes unitários frontend (`27` testes), `tsc --noEmit`, `next build` e build das imagens Docker.
- **CD (`.github/workflows/deploy-ec2.yml`):** deploy automático via GitHub OIDC + AWS SSM na EC2 após CI verde na `main`, com health check `/healthz`.

---

## 3. Ações humanas pendentes antes do envio oficial (prazo: 04/12/2026 às 23h59)

- [ ] **1. Gravação do vídeo (até 3 min) + slides:** demonstrar ao vivo em `https://d9ad1xtesengw.cloudfront.net` (Cofre Multi-Ativo + Testnet, País C + Mercado 09, e jornada A/B com privacidade e quórum).
- [ ] **2. Revisão final da equipe:** confirmar que não há credenciais/segredos no histórico e que a licença [LICENSE](../../LICENSE) (MIT) está aprovada por todos.
- [ ] **3. Aceite individual dos termos do Edital (item 13):** cada integrante deve aceitar individualmente na plataforma oficial.
- [ ] **4. Envio oficial na plataforma:** submeter URL do repositório público (`https://github.com/UFRJ-Analytica/hkt_glina`), URL da demo (`https://d9ad1xtesengw.cloudfront.net`), vídeo e referência à declaração de IA (`docs/demo/licencas-e-ia.md`).
