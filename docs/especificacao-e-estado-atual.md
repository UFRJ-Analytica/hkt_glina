# Continuum Succession — Especificação Funcional, Arquitetura e Estado Atual do Projeto

> **Última atualização:** 02/12/2026 · **Branch `main`:** commit `79db1d8`  
> **Demo ao vivo (AWS · HTTPS · sem login):** **https://d9ad1xtesengw.cloudfront.net**  
> **Repositório público:** **https://github.com/UFRJ-Analytica/hkt_glina**  
> **Prazo final de submissão (Hacklab Glina 2026):** **04/12/2026 às 23h59 (BRT)**

Este documento consolida a visão técnica, funcional e de produto do **Continuum Succession**, reunindo tese de negócio, arquitetura em produção, cobertura de requisitos do desafio, decisões em aberto e plano de entrega final.

---

## 1. A Ideia em 30 Segundos

**Desafio escolhido:** **Desafio 06 — Cartório Digital** (Hacklab Glina 2026), cobrindo **100% do Nível Médio + 100% do Nível Difícil** (incluindo a integração exigida com o mercado secundário de câmbio tokenizado do **Desafio 09**).

### O problema real
Quando um investidor possui patrimônio fragmentado — investimentos no exterior, criptoativos, imóveis, cotas de empresa, previdência e renda fixa — e falece:
1. **A família frequentemente nem sabe que o investimento existe** (especialmente ativos internacionais ou digitais).
2. **Documentos chegam em idiomas e jurisdições diferentes** (certidão em PT-BR, extrato de custodiante em EN), travando analistas em processos manuais lentos.
3. **Soluções simplistas são perigosas:** o próprio guia do desafio alerta que *"automação irreversível por inatividade (dead man's switch) causa mais problemas do que resolve: o titular pode estar vivo e internado, um beneficiário pode ser menor de idade, duas partes podem discordar."*
4. **Risco de vazamento de privacidade, fraude e execução duplicada:** beneficiários não devem saber a parte uns dos outros; dois dispositivos da mesma pessoa não podem contar como dois guardiões; disputas precisam congelar tudo imediatamente.

### A solução (Continuum Succession)
Uma **infraestrutura institucional de continuidade patrimonial** composta por 4 camadas que se complementam:
1. **Descoberta privada sem vazamento:** convite de uso único que não revela valores nem custodiante antes da prova de identidade (3 etapas simuladas + `W3C VC v2`) e conferência documental humana.
2. **IA documental e jurídica fundamentada (sempre sob revisão humana):** extrai campos de documentos em PT-BR/EN lado a lado com destaque do trecho original e fallback manual; no Cofre Multi-Ativo, cruza 7 classes de ativos com artigos reais do Código Civil brasileiro (`ctresb/leis`, Domínio Público) para validar a **legítima de 50%** (`CC arts. 1.845/1.846`), segregar VGBL/seguro (`CC art. 794`), bloquear menor sem representante (`CC art. 1.690`) e estimar ITCMD (`CF art. 155`).
3. **Motor determinístico de governança e políticas sem código:** quórum de guardiões por **pessoa canônica distinta** (com possibilidade de recusa/divergência e substituição), segregação de funções em contestações, janela de contestação, **revogação pelo próprio titular** e cadastro de **novas jurisdições (ex.: País C) sem reprogramar o sistema**.
4. **Ancoragem criptográfica sem PII + Liquidação integrada ao Mercado 09:** Merkle Root e hashes ancorados na Continuum Testnet + contrato Solidity auditável (`ContinuumSuccessionVault.sol`), além de livro-razão transacional (`SELECT FOR UPDATE`) conectando **Portabilidade (`DEMO-CC`)** e **Resgate (`USD-T → BRL-T`)** ao Mercado de Câmbio Tokenizado com allowlist KYC e regra econômica aberta.

### Modelo de negócio (B2B2C) e limites honestos
- **Primeiro comprador comercial (B2B):** **instituições financeiras, gestoras internacionais, corretoras cross-border e emissores de ativos tokenizados**. Famílias passam por sucessão uma vez na vida; instituições administram cadastro de beneficiários, retenção de patrimônio entre gerações e espólios todos os meses.
- **Monetização:** SaaS/API institucional + taxa por processo (sem comissão sobre herança e sem operar custódia/exchange própria no início).
- **Fronteira Tecnologia × Lei:** *"Cartório Digital"* é o nome do desafio — o Continuum **não substitui cartório, inventário, juiz, RGI, Junta Comercial nem custódia regulada**. Ele elimina o caos documental e entrega o dossiê auditável pronto. Detalhes completos em [limites-tecnologia-e-lei.md](demo/limites-tecnologia-e-lei.md).

---

## 2. Alinhamento ao Edital Hacklab Glina 2026

- **Regra do Edital (itens 4.2 e 5.5):** cada equipe escolhe **1 desafio** (`D-6 Cartório Digital`). A integração com o **Desafio 09** está presente porque é requisito explícito do **Nível Difícil do D-6** (Catálogo v3, p. 18).
- **Critérios de avaliação (Anexo III — 100 pts):**
  - **Impacto** (0–20 · 1º critério de desempate)
  - **Criatividade** (0–20 · 2º critério de desempate)
  - **Validação** (0–20 · **ELIMINATÓRIO < 12**) → atacado diretamente com 53 testes Postgres 16, 29 testes frontend e o laboratório ao vivo `/evidencias`.
  - **Relevância** (0–20 · **ELIMINATÓRIO < 12**, inclui completude e usabilidade) → atacado com cobertura 100% Médio + Difícil e UX reorganizada por intenção do usuário.
  - **Apresentação** (0–20) → nosso foco principal nos próximos 2 dias!
- **Restrições obrigatórias (item 9.2-A — eliminatórias):** repositório público, zero licença copyleft (LGPL/GPL/AGPL — projeto em **MIT**, `pg8000` BSD-3-Clause, zero `sharp`/LGPL), zero instalação/login na demo, dados **100% sintéticos**, sem biometria/câmera real nem promessa de efeitos jurídicos reais.

---

## 3. Estado Atual da Implementação (Tudo no Ar na AWS)

O produto está **estável, testado e em produção** em **https://d9ad1xtesengw.cloudfront.net** (AWS EC2 `us-east-1`, Docker Compose + PostgreSQL 16 + Caddy Let's Encrypt HTTPS, deploy automático via GitHub Actions OIDC + AWS SSM sempre que a CI passa na `main`).

### Mapa das 9 rotas em produção

| Rota | Perfil / Objetivo | O que já funciona de verdade |
|---|---|---|
| `/` | **Entrada & Posicionamento** | Hero orientado por intenção (*Acessar meu patrimônio*, *Recebi comunicação de legado*, *Explorar demo Glina*), roteiro em 4 etapas, seção **Tecnologia × Lei** (rejeitando *dead man's switch*), bloco comercial **B2B2C** e acesso a todos os perfis. |
| `/cofre` | **Cofre Multi-Ativo, IA Jurídica & Testnet** | 7 classes de ativos, **herdeiros dinâmicos** (botão `+ Adicionar herdeiro menor` aciona trava `CC art. 1.690`), **estimativa didática de ITCMD** (`CF art. 155`, isentando VGBL `CC art. 794`), motor determinístico da **Legítima 50%** (`ctresb/leis`), verificador de **provas Merkle + hash-chain**, simulador de `ContinuumSuccessionVault.executeSuccession()` sincronizado ao caso real, código `.sol` auditável e botão **`Reiniciar minha demo`**. |
| `/plano` | **Titular (Augusto Almeida)** | Edição de beneficiários e divisão (exatamente `10.000 bps`), histórico versionado comparável, comunicação do evento (`PLAN_FROZEN`), preview do e-mail blindado, **reemissão segura de convite** (revoga o anterior), **revogação pelo próprio titular** e botão **`Reiniciar minha demo`**. |
| `/convite` | **Beneficiário (Pedro)** | Prova de identidade simulada em **3 etapas** (documento sintético + liveness demo sem câmera + `W3C VC v2`), sigilo total antes da conferência (`IDENTITY_PENDING`), **tabela empática das 5 etapas** (*o que falta / quem age*), revelação exclusiva da própria parcela (`VERIFIED`), comparação Portabilidade (0%) vs. Resgate (2% penalidade) e recibo conectado ao Mercado 09. |
| `/analista` | **Instituição Cliente (Clara, Helena, Bruno)** | Fila de casos (Família A, Família B com menor Clara e casos criados sob País C), revisão documental lado a lado PT-BR/EN com destaque de trecho e fallback manual, comparação A vs. B vs. C, **contagem regressiva ao vivo + botão auditado `Avançar janela de contestação (Simulação Demo)`** (`DEMO_WINDOW_FAST_FORWARD`), aprovação de representante de menor, contestação com segregação de funções, revogação, **substituição de guardião (A4)** e auditoria privada. |
| `/guardiao` | **Guardiões (A1, A1 2ª credencial, A2, A3, A4, externo)** | Quórum 2/3 por **pessoa canônica distinta** sem ver valores, rejeição `409` para 2ª credencial da mesma pessoa ou snapshot obsoleto, rejeição `403` para não atribuído e **botão de recusa / reporte de divergência** que suspende o caso para `DISPUTED`. |
| `/mercado` | **Regras Declarativas (País C) & Mercado 09** | **Aba 1:** cadastro de nova jurisdição (País C/D) sem reprogramar (SHA-256 imutável), comparador ao vivo A vs. B vs. C e abertura direta de caso real no `/analista`. **Aba 2:** carteiras allowlist KYC (saldos `USD-T`, `BRL-T` e **cotas `DEMO-CC` portadas**), tabela de **Regra Econômica Aberta** (taxa de tela vs. spread Mercado 09 vs. penalidade vs. varejo), fluxo Oferta → Proposta → Liquidação Atômica DvP e bloqueio `403` para carteira sem KYC. |
| `/evidencias` | **Continuum Verification Lab** | Dispara **5 provas ao vivo contra a API e o PostgreSQL 16** (cadeia Merkle, revert `QUORUM_NOT_REACHED`, bloqueio `403` sem KYC, matriz A vs. B e token forjado `404` sem PII) — zero dados fabricados — + respostas às perguntas críticas da banca. |
| `/operacao` | **Operação Continuum (Renata)** | Visão interna sanitizada (**zero PII/documentos**), filtro por organização, separação entre fallback técnico real e pendência de negócio e eventos correlacionados. |

### Arquitetura técnica e saúde de engenharia
- **Backend (`apps/api`):** Python 3.12 (`uv`), FastAPI, Pydantic 2, SQLAlchemy 2, Alembic (**11 migrações** `0001_demo` → `0011_demo_product_upgrades`), `pg8000` (BSD-3-Clause).
- **Frontend (`apps/web`):** Next.js 16 (App Router, Turbopack), React 19, TypeScript `strict`, Zod 4, design Phantom + DexTech (`Plus Jakarta Sans` + `JetBrains Mono` via Google Fonts SIL OFL 1.1).
- **Smart Contract:** [`contracts/ContinuumSuccessionVault.sol`](../contracts/ContinuumSuccessionVault.sol) (MIT) + cópia empacotada no container em `apps/api/app/contracts/`.
- **Qualidade automatizada (CI `46424284118` · 100% verde):**
  - `ruff`: 0 erros · `mypy`: 0 erros (20 arquivos)
  - `pytest` contra PostgreSQL 16 real: **53/53 passando** (incluindo concorrência com `ThreadPoolExecutor`)
  - Frontend unit tests: **29/29 passando** · `tsc --noEmit` · `next build` (11/11 rotas) · verificação anti-Sharp/LGPL · build das imagens Docker.

### Como qualquer pessoa da equipe testa tudo em 5 minutos
1. Abra **https://d9ad1xtesengw.cloudfront.net/evidencias** e clique em **"Executar todas as 5 provas ao vivo →"** (comprova API, DB, Solidity e bloqueios em 5 segundos).
2. Abra **/cofre** → clique em **`+ Adicionar herdeiro menor`** (veja a trava `CC art. 1.690` + estimativa ITCMD) → teste **`! Testar bloqueio da legítima`** → na aba **3. Testnet**, verifique as provas Merkle e simule `executeSuccession()`.
3. Abra **/plano** (clique em **`Reiniciar minha demo`** se quiser começar limpo) → comunique o evento → abra o link de Pedro em nova aba (`/convite`) → complete as **3 etapas de identidade** → veja a tela de espera empática.
4. Abra **/analista** (Clara) → aceite os 3 documentos PT-BR/EN → abra **/guardiao** e confirme com **A1** (tente A1 2ª credencial para ver o bloqueio `409`) e **A2** → volte ao **/analista**, clique em **`Avançar janela de contestação (Simulação Demo)`** (caso vai para `AUTHORIZED`) → compare com a **Família B (menor Clara)**.
5. Volte na aba de Pedro (`/convite`) → atualize e escolha **Portabilidade** ou **Resgate** → clique no link do recibo para ver os saldos e a **Regra Econômica Aberta** em **/mercado** (e publique o **País C** na aba 1!).

---

## 4. Pontos em Aberto e Discussões para a Equipe (Hoje · 02/12)

O produto técnico está muito forte. Agora precisamos alinhar **5 decisões rápidas** em equipe:

1. **Apresentação (20 pontos no Edital) — vídeo de até 3 min + slides:**
   - ⚠️ **Atenção:** o arquivo [`docs/demo/pitch-e-roteiro.md`](demo/pitch-e-roteiro.md) está **DESATUALIZADO** (foi escrito quando só existia o Nível Médio e ainda diz *"sem blockchain nesta entrega"*). Precisamos reescrevê-lo refletindo o produto completo (Médio + Difícil + Cofre + País C + Mercado 09 + Verification Lab).
   - **Definir:** quem grava a narração, quem opera a tela, e se vamos gravar em 1080p mostrando tanto um **caminho feliz completo** quanto **2 bloqueios reais** (ex.: menor / legítima ou carteira sem KYC `403`).
2. **Ativar ou não `ANTHROPIC_API_KEY` na AWS EC2?**
   - Hoje o backend usa o motor determinístico + fallback estruturado (`LLM_PROVIDER=fixture` por padrão na EC2), que é 100% rápido, gratuito e previsível.
   - **Discussão:** vale colocar uma chave Anthropic com limite baixo na EC2 para mostrar extração/explicação com Claude ao vivo na demo (e manter o botão de simulação de falha para provar o fallback), ou manter determinístico para zero risco de latência/cota durante a avaliação da banca?
3. **Limpeza do repositório antes da submissão:**
   - O arquivo `CONTINUUM_PRODUCT_GRILL.md` está local (não commitado). Manter fora do repositório público.
   - Revisar se `CONTINUUM_SPEC.md`, `06-guia.md` e `docs/ux/medio-delivery-draft.md` (documentos da fase inicial) devem receber um aviso de "histórico" no topo para não confundir avaliadores com o estado atual.
4. **Teste de usabilidade com 1 ou 2 pessoas de fora do código (02/12 ou 03/12):**
   - Pedir para alguém navegar em `https://d9ad1xtesengw.cloudfront.net` sem explicação prévia para confirmar que nada confunde nem quebra no celular (`/convite` e `/guardiao`).
5. **Congelar novas features até 03/12 à tarde:**
   - A partir de amanhã, só entrar correção de bug real ou ajuste de texto/pitch — zero risco de regressão perto do prazo.

---

## 5. Checklist Final até a Submissão (04/12 às 23h59 BRT)

### Obrigatório / Eliminatório (Edital item 9.2-A e item 13)
- [x] Repositório público no GitHub com licença permissiva (`MIT` em [`LICENSE`](../LICENSE)) e zero copyleft
- [x] Demo pública funcionando sem instalação, sem login manual e com dados 100% sintéticos (`https://d9ad1xtesengw.cloudfront.net`)
- [x] Documento curto *"o que o sistema resolve e o que continua dependendo da lei"* ([`docs/demo/limites-tecnologia-e-lei.md`](demo/limites-tecnologia-e-lei.md))
- [x] Declaração de licenças de terceiros e uso de IA ([`docs/demo/licencas-e-ia.md`](demo/licencas-e-ia.md))
- [ ] **Atualizar roteiro e criar slides finais** (substituir o antigo `docs/demo/pitch-e-roteiro.md`)
- [ ] **Gravar vídeo de demonstração (até 3 min)** e subir com link público (sem pedido de permissão!)
- [ ] **Verificação final do histórico Git** (confirmar zero segredos/chaves) e revisão da equipe
- [ ] **Aceite individual dos termos do Edital (item 13)** por TODOS os integrantes na plataforma oficial
- [ ] **Submissão oficial** na plataforma do Hacklab Glina antes de **04/12/2026 às 23h59**

---

## 6. Mapa dos Outros Documentos do Repositório

| Documento | Status | Para que serve |
|---|---|---|
| [`docs/especificacao-e-estado-atual.md`](especificacao-e-estado-atual.md) *(este arquivo)* | ✅ **Atualizado (02/12)** | **Documento mestre** — especificação funcional, arquitetura, estado atual e próximos passos |
| [`README.md`](../README.md) | ✅ **Atualizado** | Vitrine pública do repositório para a banca (URLs, rotas, arquitetura e comandos) |
| [`docs/demo/limites-tecnologia-e-lei.md`](demo/limites-tecnologia-e-lei.md) | ✅ **Atualizado** | Entregável obrigatório do Guia D-6 (p. 17): Tecnologia × Lei + B2B2C + rejeição de *dead man's switch* |
| [`docs/demo/validacao-e-submissao.md`](demo/validacao-e-submissao.md) | ✅ **Atualizado** | Matriz de evidências técnicas Médio + Difícil e status de CI/CD |
| [`docs/demo/licencas-e-ia.md`](demo/licencas-e-ia.md) | ✅ **Atualizado** | Licenças de terceiros (zero copyleft) e transparência de uso de IA |
| [`docs/deploy/aws-ec2.md`](deploy/aws-ec2.md) | ✅ **Atualizado** | Infraestrutura AWS EC2, Docker Compose, Caddy HTTPS e CI/CD via OIDC + SSM |
| [`docs/demo/pitch-e-roteiro.md`](demo/pitch-e-roteiro.md) | ⚠️ **Desatualizado** | Ainda reflete apenas o Nível Médio antigo — precisa ser atualizado para o vídeo final |
| [`CONTINUUM_SPEC.md`](../CONTINUUM_SPEC.md) · [`docs/ux/`](ux/experience-map.md) · [`docs/research/`](research/auditoria-demo-e-desafio-06.md) | 📦 **Histórico** | Especificação e auditorias de fases anteriores (úteis para contexto de decisões, mas já superados pelo código atual) |
