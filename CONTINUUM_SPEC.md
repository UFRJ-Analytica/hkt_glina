# Continuum — especificação mestre de produto e implementação

**Versão:** 1.0 | **Data:** 29/11/2026 | **Idioma:** português (código e identificadores em inglês)  
**Competição:** Hacklab Glina 2026, desafio 06 — Cartório Digital  
**Finalidade:** fonte de verdade para agentes de código, desenvolvedores, testes, UX e apresentação.  
**Status:** especificação proposta; não representa software implementado, parecer jurídico nem produto financeiro autorizado.

## 0. Instruções aos agentes

- Leia este documento integralmente antes de modificar o repositório. Não trate a visão futura como backlog obrigatório.
- P0 = núcleo indispensável; P1 = nível avançado e demonstração financeira; P2 = somente após P0/P1 estáveis. A prioridade não substitui o enunciado oficial.
- Implemente verticalmente, com testes e contratos de integração antes de conectar componentes. Não declare funcionalidades prontas sem evidência executável.
- Use exclusivamente pessoas, documentos, fundos, moedas, identidades e valores sintéticos. Testnet/local; nunca mainnet, dinheiro real, biometria ou certidões reais.
- Não invente regras de países reais. As jurisdições A/B são convenções didáticas. A IA não decide direitos, autentica fatos ou assina movimentações.
- Quando houver divergência, prevalece o enunciado oficial, depois os critérios de segurança e os contratos de domínio deste documento. Registre alterações em `docs/adr/` e atualize testes; não altere silenciosamente uma regra para fazer um teste passar.
- Entregue código modular, documentação de execução, seeds reproduzíveis, testes negativos, configuração de ambiente sem segredos e evidências de funcionamento. Não introduza mocks silenciosos: identifique simuladores na UI e nas respostas da API.

## 1. Contexto da competição e rastreabilidade

O desafio 06 trata da indicação de beneficiários, comunicação de evento sucessório, comprovação de vínculo, regras de jurisdições diferentes, revisão humana, portabilidade/resgate e auditoria. O material complementar oficial pede duas famílias sintéticas, instruções versionadas, revogação, confirmações de pessoas distintas, segregação de funções, testes de concorrência e proteção de dados.

Fontes: [site](https://hacklabglina.com/#desafios), [catálogo v3](https://hacklabglina.com/assets/docs/desafios-v3.pdf), [guia 06](https://hacklabglina.com/assets/recursos/06-guia.md). Guia consultado em 29/11/2026, com revisão indicada de 28/10/2026. O PDF do catálogo não pôde ser reaberto nesta consulta; requisitos adicionais abaixo foram recuperados da pesquisa anterior e devem ser conferidos pela equipe na aba Enunciado antes de fechar a submissão.

Janela recuperada da pesquisa anterior: 28/11 a 04/12/2026, submissão com código aberto, documentação, demonstração e vídeo de até três minutos. Confirmar horários, formato, licença e critérios no regulamento vigente. Titularidade, licença e reaproveitamento comercial não devem ser presumidos sem leitura do regulamento.

| ID | Requisito ou objetivo | Prioridade | Evidência de aceitação |
|---|---|---|---|
| G01 | Indicação e alteração de beneficiários; 100% da posição | P0 | Plano ativo e histórico; rejeição de duplicatas e soma inválida |
| G02 | Comunicação do evento, descoberta por beneficiário antes desinformado | P0 | Jornada com convite privado e comprovação de vínculo |
| G03 | Evidências fictícias, conferência e papéis separados | P0 | Documento extraído, verificado e aprovado por responsável distinto |
| G04 | Confirmações independentes, 2 de 3 guardiões | P0 | Duplicação por mesma pessoa rejeitada |
| G05 | Jurisdições A/B e decisão fundamentada | P0 | A avança; B com mesmos fatos permanece pendente sem analista |
| G06 | Revogação, substituição de guardião, disputa | P0 | Versões obsoletas não são aceitas; disputa suspende execução |
| G07 | Auditoria com acesso controlado | P0 | Histórico por caso, ator, papel, estado, instante, versão |
| G08 | Menor, representação e revisão adicional | P1 | Recebimento direto proibido onde regra fictícia determina |
| G09 | Portabilidade e resgate com penalidade | P1 | Alteração real de saldo de token fictício; cálculo reproduzível |
| G10 | Nova jurisdição por configuração | P1 | C criada sem alteração de código dentro das primitivas suportadas |
| G11 | Concorrência e execução única | P0/P1 | Testes paralelos no banco e contratos; replay rejeitado |
| G12 | Integração com mercado secundário restrito do desafio 9 | P1 | Oferta, proposta, aceite e troca de moedas fictícias; confirmar interface exata com organização |
| G13 | Entrega e documentação | P0 | README, deploy, vídeo, testes, limitações, fontes e licença |

## 2. Produto, problema e tese comercial

**Continuum** é uma infraestrutura de continuidade patrimonial e autoridade jurídica digital. Primeiro produto: **Continuum Succession**, uma solução institucional para planejar e administrar a sucessão de investimentos internacionais e tokenizados. O titular mantém o controle possível sobre seus ativos; beneficiários descobrem seus direitos e acompanham o processo; instituições coordenam evidências, políticas, aprovações e execução.

Problemas: patrimônio fragmentado; familiares desconhecem posições; repetição de documentos; demora e falta de transparência; diferenças de jurisdição e instrumentos; risco de fraude e pagamentos duplicados; perda de acesso a ativos digitais; dependência desnecessária de um fornecedor.

Proposta de valor B2B2C: reduzir retrabalho e tempo de processamento, melhorar atendimento e rastreabilidade, diminuir risco operacional, permitir continuidade do relacionamento patrimonial. Clientes iniciais: gestoras, plataformas de investimentos internacionais, emissores de ativos tokenizados e family offices. Bancos e seguradoras são expansão; cartórios e advogados são parceiros de autoridade e evidência. Usuários: titular, beneficiário, representante, guardião, analista e operador institucional.

Receitas a validar: licença SaaS institucional, cobrança por caso/API, implantação e módulos de políticas. Não assumir comissão sobre herança, intermediação financeira ou custódia comercial. Validação futura: entrevistas, volume anual de casos, horas por caso, tempo de espera, custo de integração, disposição a pagar, retenção patrimonial. Não há TAM monetário validado nem contratos comerciais confirmados.

### 2.1 Mercado e diferenciação

| Referência | O que aprender | Implicação |
|---|---|---|
| [Wealth.com](https://www.wealth.com/) | Planejamento patrimonial B2B | Distribuição institucional |
| [Estateably](https://www.estateably.com/) / [Exizent](https://www.exizent.com/) | Administração de espólios | Gestão operacional é mercado existente |
| [Settld](https://www.settld.care/) / [Empathy](https://www.empathy.com/) | Comunicação e suporte | Jornada familiar importa mais que jargão tecnológico |
| [Herdei](https://euherdei.com.br/) | Liquidez para custos sucessórios | Possível parceiro futuro, fora do MVP |
| [e-Notariado](https://www.e-notariado.org.br/) | Atos notariais digitais | Não substituir cartórios nem alegar fé pública |
| [Casa](https://casa.io/inheritance), [Liana](https://lianawallet.com/), [Nunchuk](https://nunchuk.io/), [Unchained](https://www.unchained.com/) | Recuperação e controle de chaves | Não reinventar carteira; reduzir dependência e perda patrimonial |

Hipótese de diferenciação: unir gestão institucional, motor de políticas versionadas, IA documental, autoridade verificável e execução de ativos compatíveis. A ausência de um concorrente idêntico não está comprovada. A vantagem defensável futura é a biblioteca validada de políticas/testes, integrações, confiança operacional e distribuição, não o LLM ou Solidity isoladamente.

### 2.2 Princípios selecionados da autocustódia

Apenas necessidades com utilidade concreta: (1) evitar que a perda de uma chave ou indisponibilidade do fornecedor torne o patrimônio inacessível; (2) permitir portabilidade para carteira elegível; (3) não entregar à startup poder unilateral de movimentação; (4) permitir verificação independente de execução e exportação de evidências; (5) proteger dados familiares. Não criar carteira Bitcoin, token de governança, mecanismo de fuga tributária, anonimizador ou produto ideológico. Autocustódia de token não elimina emissor, lastro, resgate ou legislação. Não prometer recuperação integral sem dependências externas.

## 3. Escopo e não objetivos

P0: portais por papel, autenticação de demo segura, planos e versões, convite privado, casos, evidências, regras A/B, guardiões, contestação, auditoria, IA de extração/explicação e testes. P1: execução EVM, cotas fictícias, representação de menor, mercado restrito, exportação/execução independente de autorização já registrada, jurisdição C, testes de invariantes. P2: assistente de criação de políticas, credenciais W3C completas, smart accounts avançadas, métricas institucionais.

Fora do MVP: Bitcoin nativo, custódia de fundos reais, conexão governamental real, KYC biométrico, interpretação automática de leis reais, inventário judicial, emissão de escrituras, procurações com validade real, pagamentos Pix reais, câmbio real, integração com bancos sem contrato, marketplace público, bridge, ZK, microserviços e multiagentes autônomos.

## 4. Arquitetura e stack

Monorepo, monólito modular Python, frontend separado, contratos EVM pequenos. Evitar duplicar lógica jurídica no front. Backend é fonte de verdade para dados privados e workflow; contrato é fonte de verdade para autorização operacional registrada, contestação on-chain e saldos. Nenhuma IA tem chave ou permissão de execução.

```mermaid
flowchart TD
 U[Portais Next.js] --> API[FastAPI: autenticação e comandos]
 API --> D[Domain Core: planos casos políticas evidências]
 D --> DB[(PostgreSQL)]
 D --> S[Storage privado]
 D --> AI[LLM: extração e explicação]
 D --> O[Outbox e worker de reconciliação]
 O --> G[Gateway de atestações e transações]
 G --> C[Authorization Registry EVM]
 C --> T[ShareToken e Settlement]
 T --> M[Mercado restrito de moedas]
 C --> R[Indexer e confirmação]
 R --> DB
```

| Camada | Stack escolhida |
|---|---|
| Frontend | Next.js App Router, TypeScript strict, Tailwind, shadcn/ui, TanStack Query, Zod, React Hook Form |
| Backend | Python 3.12, FastAPI, Pydantic 2, SQLAlchemy 2, Alembic, psycopg 3 |
| Banco | PostgreSQL 16; transações e constraints; sem SQLite nos testes de concorrência |
| Políticas | YAML + schema Pydantic, funções determinísticas, hash de JSON canônico |
| IA | Adaptador de LLM com saída JSON estruturada; Gemini ou OpenAI conforme chave disponível; fixture explícita para testes; busca lexical em corpus fictício, RAG opcional |
| Documentos | S3 compatível/MinIO local, bucket privado, limites de upload |
| Blockchain | Solidity 0.8.x fixado, OpenZeppelin Contracts 5.x, Foundry/Anvil, Base Sepolia ou Sepolia (selecionar uma) |
| Web3 | viem/wagmi no front; web3.py no worker; EIP-712 para assinaturas |
| Auth | Sessão HttpOnly segura, Argon2id para senhas demo, CSRF, autorização por objeto; carteira vinculada por desafio assinado |
| Testes | pytest, Hypothesis, Foundry, Vitest, Playwright |
| Infra | Docker Compose local, GitHub Actions, Railway (API/worker/Postgres) e Vercel (front), storage privado |

Fixar versões exatas em lockfiles após verificar compatibilidade. Não incluir secrets no repo nem depender de um SDK proprietário para o núcleo. Seleção de LLM e rede depende de credenciais e disponibilidade; local Anvil é fallback explícito, não substituto silencioso da testnet.

```text
continuum/
  apps/web/
  apps/api/app/{auth,domain,policies,evidence,ai,audit,settlement,db,routers}/
  apps/api/alembic/
  apps/api/tests/
  contracts/{src,test,script}/
  packages/api-client/
  policies/{A,B,C}/
  fixtures/{families,documents,scenarios}/
  docs/{adr,architecture,security,demo,api}/
  infra/
  .github/workflows/
  docker-compose.yml
  .env.example
  README.md
```

## 5. Modelo de domínio e persistência

UUIDs internos, timestamps UTC, montantes inteiros nas unidades mínimas, percentuais em basis points (10.000 = 100%). Entidades jurídicas privadas nunca são identificadas em eventos públicos por nome/CPF. Valores on-chain podem revelar posições; usar apenas dados fictícios no MVP.

| Entidade | Campos essenciais e restrições |
|---|---|
| Organization | id, name, status |
| User / Membership | id, organization_id, role, status; identidade única canônica para contar guardiões |
| WalletBinding | user_id, chain_id, address, verified_at, revoked_at; prova de controle e unicidade adequada |
| AssetPosition | owner_id, asset_id, units, acquired_at, issuer, structure_jurisdiction, wallet |
| SuccessionPlan | id, owner_id, position_id, current_version_id, status, revision |
| PlanVersion | id, plan_id, version_no, policy_ref, status, approved_at; imutável após ativação |
| Allocation | version_id, beneficiary_id, bps; unique(version, beneficiary); soma 10.000 |
| GuardianAssignment | version_id, person_id, wallet, status; unique(version, person_id) |
| Case | id, plan_version_id, policy_version_id, organization_id, event_at, status, revision, challenge_until |
| Claim | case_id, allocation_id, claimant_id, destination, status; uma por alocação |
| Evidence | case_id, type, storage_ref, digest, source, extraction, verification_status, verified_by |
| Approval | case_id, actor_id, purpose, snapshot_digest, status, signature; unique(case, actor, purpose, snapshot) |
| Contestation | case_id, actor_id, reason_code, opened_at, resolved_at, resolution_ref |
| PolicyVersion | policy_id, version, schema_version, content, digest, status; publicada imutável |
| Decision | case_id, snapshot_digest, policy_version, outcome, reason_codes, input_refs, evaluated_at |
| SettlementOrder | case_id, claim_id, operation_id, kind, quantity, destination, quote, expiry, status, tx_hash |
| AuditEvent | id, case_id, actor, role, action, previous/new state, policy version, timestamp, correlation_id, outcome |
| Outbox / ChainEvent | event_id, payload, attempts, status; unique(chain_id, tx_hash, log_index) |
| Invitation | opaque token digest, claim_id, expires_at, consumed_at; nunca revelar patrimônio antes da verificação |

Cada tabela de dados institucionais deve possuir escopo de organização ou relacionamento verificável; testes de isolamento. Ativação do plano valida soma e unicidade dentro de uma transação; não depender apenas de validação do navegador. Se posição não estiver bloqueada/reservada, reavaliar saldo antes de autorizar. Distribuir arredondamento de cotas por método determinístico de maiores restos, desempate por ID estável; soma das unidades deve ser exata.

## 6. Papéis e controle de acesso

| Ação | Titular | Beneficiário/representante | Guardião | Analista | Executor |
|---|---|---|---|---|---|
| Criar/alterar plano antes do caso | próprio | não | não | não | não |
| Revogar instrução | próprio, conforme estado | não | não | não | não |
| Comunicar evento | conforme cenário | sim | sim | sim | não |
| Enviar evidência | própria | próprio caso | escopo atribuído | caso atribuído | não |
| Confirmar evento | não | não | atribuído | não como guardião | não |
| Verificar documento/aprovar revisão | não | não | não | atribuído | não |
| Contestar | participante autorizado | próprio caso | atribuído | atribuído | não |
| Escolher operação | não | própria alocação/representação | não | não | não |
| Executar | não como titular | pode submeter autorização já válida | não | não | relayer permissionless ou operador sem poder discricionário |

Segregação por pessoa, não apenas papel ou endereço. Solicitante não aprova sua própria evidência; analista não conta como guardião no mesmo caso; quem revisa uma contestação não deve ser seu autor. Executor não pode alterar destino/quantia. Admin institucional gerencia usuários e políticas, não movimenta fundos. Deny by default; verificar autorização a cada requisição. Não oferecer troca de papel livre em sessão real; demo usa contas sintéticas distintas.

## 7. Cenários e políticas fictícias

Família A: Augusto Almeida, 1.000 cotas; plano v1 substituído/revogado (Marina 50%, Pedro 50%); v2 ativo (Marina 60%, Pedro 40%). Pedro não sabia da indicação. Três guardiões distintos A1/A2/A3. Família B: Helena Duarte, 2.000 cotas; Rafael 50%, Clara menor 30%, Beatriz 20%; três guardiões B1/B2/B3. Estrutura em A, beneficiários em B no segundo caso; matriz A→B explicitamente aceita política B. Todos fictícios.

| Regra | A v1 | B v1 |
|---|---|---|
| Evidências | evento, identidade, vínculo, conferência | mesmas + revisão do analista |
| Confirmações | 2 pessoas de 3 | 2 pessoas de 3 |
| Contestação | 60 s de demo | 120 s de demo |
| Menor | revisão e representante | revisão adicional e representante elegível; proibir recebimento direto |
| Destino | carteira elegível do beneficiário | carteira elegível; menor via representante aprovado |
| Carência | 90 dias fictícios | 180 dias fictícios |
| Penalidade antecipada | 200 bps | 400 bps |

Política de combinação: A→A = A; A→B e B→B = B; B→A inicialmente não configurada (revisão, sem execução). Não inferir lei a partir de nacionalidade. Caso fixa versão do plano e política; atualização regulatória requer migração explícita com novas aprovações ou cancelamento, não mudança silenciosa.

Exemplo `policies/B/v1.yaml`:

```yaml
schema_version: 1
policy_id: B-SUCCESSION
version: 1.0.0
fictional: true
required_evidence: [EVENT_NOTICE, IDENTITY, RELATIONSHIP, REVIEW]
guardians: {eligible_count: 3, threshold: 2, distinct_persons: true}
analyst_review_required: true
challenge_period_seconds: 120
minor:
  representative_required: true
  additional_review_required: true
  direct_receipt_allowed: false
settlement:
  portability_allowed: true
  redemption_allowed: true
  lockup_days: 180
  early_redemption_penalty_bps: 400
```

Validar limites, campos desconhecidos, versões duplicadas, thresholds, combinações e valores. Política C opcional: três confirmações, 180 s e 500 bps, sem mudanças no código. Não permitir execução de scripts arbitrários dentro de YAML. Política publicada possui hash e testes de aceitação. Motor devolve `PENDING`, `BLOCKED`, `AUTHORIZED` e códigos de razão estáveis (`ANALYST_APPROVAL_MISSING`, `INSUFFICIENT_DISTINCT_GUARDIANS`, `ACTIVE_DISPUTE`, `PLAN_REVOKED`, `MINOR_REPRESENTATIVE_MISSING`, `UNKNOWN_JURISDICTION_PAIR`, `CHALLENGE_WINDOW_OPEN`, `STALE_SNAPSHOT`, `INSUFFICIENT_BALANCE`, `INELIGIBLE_DESTINATION`).

## 8. Máquinas de estados

Plan: DRAFT → ACTIVE → SUPERSEDED ou REVOKED. Após abertura de caso, alterações comuns bloqueadas; pedido de revogação autenticado deve suspender caso e autorizações pendentes, jamais simplesmente editar plano histórico. Conflitos sobre revogação após evento exigem revisão. Nenhuma revogação retroativa de transferência finalizada.

Case: REPORTED → VERIFYING → REVIEWING → CHALLENGE_WINDOW → AUTHORIZED → CLOSED. Estados laterais: DISPUTED, SUSPENDED, REJECTED. A janela só começa após requisitos preliminares satisfeitos; evidência, plano, política ou aprovação material alterada invalida snapshot, reinicia revisão e janela. Contestação bloqueia todos os claims não executados até decisão humana registrada. Claims já concluídos permanecem no histórico.

Claim: INVITED → IDENTITY_PENDING → VERIFIED → CHOICE_PENDING → ORDER_CREATED → SETTLED. Beneficiário desconhecido só vê dados mínimos em convite genérico; após prova de vínculo tem acesso à própria alocação, não a informações de terceiros. Menor tem fluxo de representante e aprovação adicional.

Order: REQUESTED → RESERVED → REGISTERED → SUBMITTED → CONFIRMED. Alternativas: EXPIRED, CANCELLED, FAILED, RECONCILING. `SUBMITTED` não significa liquidado; falha de RPC é ambígua, reconciliar antes de reenviar. Uma alocação pode ser consumida uma única vez no MVP (portabilidade OU resgate integral). Casos encerram apenas após todas as alocações resolvidas.

## 9. APIs e contratos de integração

Prefixo `/api/v1`; OpenAPI gerado pelo FastAPI; cliente TS gerado ou tipado. Commands mutáveis recebem `Idempotency-Key`; operações com revisão esperada usam `If-Match` ou `expected_revision`. Respostas de erro padronizadas `{code,message,details,correlation_id}`. 401 não autenticado, 403 sem direito, 404 objeto fora do escopo quando necessário, 409 conflito/stale, 422 inválido, 503 dependência indisponível. Nunca confiar em role ou actor_id enviado pelo cliente.

| Método e rota | Semântica |
|---|---|
| POST /auth/login; POST /auth/logout; GET /me | Sessão e papéis |
| POST /wallets/challenge; POST /wallets/verify | Nonce de uso único e prova de controle |
| GET /positions | Posições do titular |
| POST /plans; GET /plans/{id} | Criar/consultar plano |
| POST /plans/{id}/versions | Nova versão completa |
| POST /plans/{id}/activate; POST /plans/{id}/revoke | Transição autorizada |
| POST /cases; GET /cases/{id} | Evento e acompanhamento |
| POST /cases/{id}/invitations | Convite privado (operador autorizado) |
| POST /invitations/redeem | Consumir convite e iniciar verificação |
| POST /cases/{id}/evidence; POST /evidence/{id}/verify | Upload e verificação humana |
| POST /evidence/{id}/extract | IA, sem efeito de aprovação |
| POST /cases/{id}/guardian-confirmations | Confirmação única sobre snapshot |
| POST /cases/{id}/reviews | Revisão e parecer |
| POST /cases/{id}/contestations; POST /contestations/{id}/resolve | Suspender/resolver |
| POST /cases/{id}/evaluate; GET /cases/{id}/decision | Motor determinístico |
| GET /policies; POST /policies; POST /policies/{id}/publish | Configuração validada; admin distinto |
| GET /claims/{id}/quote | Simular portabilidade/resgate |
| POST /claims/{id}/orders | Reservar e criar ordem |
| POST /orders/{id}/register; GET /orders/{id} | Registrar autorização/consultar estado |
| GET /orders/{id}/execution-package | Exportar parâmetros e prova, somente autorizado |
| GET /cases/{id}/audit; GET /cases/{id}/export | Histórico privado e pacote de evidências |
| GET /market/offers; POST /market/offers; POST /market/offers/{id}/proposals; POST /market/proposals/{id}/accept | Mercado sintético restrito |

Decision payload: `decision_id`, `case_id`, `snapshot_digest`, `policy_id`, `policy_version`, `outcome`, `reasons[]` (code, rule_path, evidence_refs), `evaluated_at`, `challenge_until`, `execution_allowed`. `execution_allowed` só é verdadeiro após as condições completas; não equivale à confirmação financeira. Frontend exibe decisão determinística mesmo se IA falhar.

## 10. IA e regras: desenho implementável

Serviços independentes `extract_document`, `explain_decision`, opcional `draft_policy`. Adaptador de fornecedor configurável. Corpus local contém somente regras fictícias, metadados de versão e documentos sintéticos. Recuperação por ID/version/rule_path, não depender de busca vetorial para obter regra exata. Saídas validadas por schema, temperatura baixa quando suportada, timeout, retry limitado, custo limitado. Persistir modelo/versão configurada, prompt_version, fontes, resultado estruturado e indicação de revisão; não gravar segredos ou dados pessoais desnecessários.

Extraction schema: `document_type`, `fields[{name,value,source_span,confidence_optional}]`, `missing_fields`, `inconsistencies`, `needs_review=true`. Confiança declarada pelo modelo não é probabilidade calibrada. Exigir conferência humana; comparar extração com dados do caso; não marcar documento autêntico pelo conteúdo. Diferenciar `UPLOADED`, `EXTRACTED`, `SOURCE_VERIFIED`, `REJECTED`.

Explanation: entrada = decisão determinística + trechos da versão exata de política; saída = resumo, pendências, próximos passos e referências. Não alterar outcome ou inventar norma. Validar referências; fallback de templates por reason code. Documentos são dados não confiáveis, não instruções; proteger contra prompt injection, sem ferramentas de execução financeira. IA nunca possui acesso a chaves, assinatura, publicação de políticas ou endpoint de aprovação.

Policy authoring P2: proposta YAML a partir de texto fictício; validação de schema, diff, testes e revisão humana antes de publicar. Não aceitar linguagem irrestrita nem representar legislação real como validada.

## 11. Blockchain e custódia

A blockchain não substitui o banco de dados nem autentica o falecimento. É utilizada para tornar a autorização financeira verificável e impedir bypass da aplicação na rota sucessória. Ativos simulados em uma única rede EVM. O titular usa carteira externa de teste; não armazenar seeds no backend. Um vault de posição com regras explícitas é custódia programável/escrow, não afirmar autocustódia irrestrita. Antes de um caso válido, o titular pode retirar posição conforme condições do vault e invalidar o plano; depois de reserva/abertura on-chain, saídas seguem as regras estabelecidas. Definir no protótipo a transição e mostrar ao usuário o efeito do bloqueio.

Contratos propostos:

- `DemoShareToken`: ERC-20 fictício com transferência restrita conforme elegibilidade e saldo não reservado; funções de mint apenas para setup de demo, desabilitadas ou limitadas após seed. Sem função de confisco arbitrário. Documentar poderes do emissor simulado.
- `EligibilityRegistry`: endereços elegíveis, validade, revogação, gestão por papel institucional limitado. Não inserir identidade real. Elegibilidade é evidência operacional, não decisão jurídica.
- `SuccessionVault`: posição reservada por plano/caso, total comprometido, alocações e consumo. Não utilizar o token solto como garantia de que fundos estarão disponíveis após morte; demonstrar depósito/reserva real e impedir dupla utilização.
- `AuthorizationRegistry`: versões, snapshot, aprovação de guardiões e analista, janela, suspensão, nonce, expiração, destino, quantidade, operação e estado consumido. Usar EIP-712 com chainId, verifyingContract e identificação única. Verificar signatários distintos e autorizados; atestação de identidade off-chain vincula endereços a pessoas distintas. Política on-chain limita condições suportadas, com configuração aprovada e digest da política off-chain. Não alegar que o contrato interpreta YAML ou documentos.
- `SettlementRouter`: executa transferência ou resgate somente se autorização registrada estiver vigente, sem contestação, prazo satisfeito, destino elegível, saldo reservado suficiente e ordem não consumida. Consumo e movimentação atômicos; `nonReentrant`, checks-effects-interactions, safe transfer. Quem chama não pode alterar os parâmetros autorizados.
- `DemoCashToken` e `RestrictedMarket`: moedas fictícias, oferta/proposta/aceite, expiração, elegibilidade de ambas as partes, escrow e troca atômica na mesma cadeia. Nada de exchange real.

### 11.1 Protocolo de execução

1. Após verificação, congelar snapshot de caso e regra; aprovações vinculadas a digest e revisão.
2. Reservar alocação no banco; registrar reserva/caso on-chain e coletar assinaturas/atestação institucional conforme política. Confirmações de guardiões distintas não podem ser substituídas por uma assinatura única da API.
3. Iniciar janela de contestação on-chain somente após registro das aprovações requeridas. Usar timestamp da cadeia para execução; relógio da API apenas informativo.
4. Registrar contestação/revogação no contrato antes de considerar a suspensão efetiva on-chain; interface informa `PENDING_CHAIN_SYNC`. Operação não deve ser submetida pelo worker enquanto existir pendência. Permitir a participantes autorizados submeter bloqueio diretamente. Explicar a corrida residual: ordem da cadeia decide se bloqueio chega antes de execução; não há reversão automática de transação finalizada. Não alegar atomicidade entre SQL e EVM.
5. Após prazo e verificação de vigência, registrar ordem com destino e parâmetros assinados. Última checagem no contrato; consumir nonce/alocação uma vez e efetuar transferência na mesma transação.
6. Worker indexa eventos, aguarda confirmações configuráveis, reconcilia e fecha ordem. Reorgs exigem reprojeção. Separar confirmação inicial de finalização adotada pelo MVP.

Assinaturas devem ser específicas a `caseRef, claimRef, planVersion, policyDigest, snapshotDigest, asset, amount, destination, action, expiry, nonce, chainId, verifyingContract`; incluir parâmetros econômicos/quote digest no resgate. Não usar `tx.origin`, não confiar em administrador irrestrito, evitar proxies atualizáveis no MVP. Se função de pause existir, documentar poder e recuperação; preferir suspensão de casos delimitada. Chaves de guardiões em wallets de demo, relayer com privilégio mínimo e somente gas de teste.

### 11.2 Garantia de saída limitada

Exportar ABI, chainId, endereços, operationId, parâmetros e assinaturas autorizadas (somente interessado autenticado). Demonstrar chamada direta ao contrato via script Foundry ou interface alternativa após autorização registrada e janela encerrada. Desligar frontend/API não deve impedir essa chamada, desde que rede e demais condições permaneçam disponíveis. Não afirmar que novos casos, validação de evidências ou resgate do lastro real independem da startup. Recuperação de chaves com smart accounts/Safe é P2; no MVP, substituição de guardião é versionada e invalida assinaturas antigas. Nunca pedir seed phrase em tela.

## 12. Economia da portabilidade, resgate e mercado

Cotas de exemplo com NAV fictício de 10 unidades de moeda por cota. Portabilidade transfere a quantidade integral atribuída sem converter moeda, para destinatário elegível. Resgate consome/queima cotas e transfere moeda fictícia pré-financiada do pool; não mintar dinheiro arbitrariamente durante operação. `gross = units * nav`; `penalty_bps = configured_bps if holding_days < lockup_days else 0`; `penalty = floor(gross * penalty_bps / 10000)`; `net = gross - penalty`. Fixar escala e política de arredondamento em todos os componentes. Cotação assinada e expira; contrato verifica montantes/digest. Exemplo A: 600 cotas × 10 = 6.000; 2% = 120; líquido 5.880. B: 1.000 cotas × 10 = 10.000; 4% = 400; líquido 9.600. Após carência, penalidade zero. Não confundir penalidade contratual fictícia com imposto real.

Mercado secundário: duas moedas DEMO-USD/DEMO-EUR, oferta com quantidade e taxa, proposta do comprador, aceite por vendedor, quote com spread em bps e expiração; reservar fundos e liquidar as duas pernas atomicamente. Exemplo: 100 DEMO-USD, taxa 0,90 EUR/USD, spread 100 bps descontado do valor de saída: 89,10 DEMO-EUR; documentar que a diferença fica no pool conforme política. Sem taxa real ou recomendação financeira. O desafio 9 foi anteriormente identificado como mercado de moedas fictícias; confirmar requisitos exatos de integração. Não ampliar para order book complexo.

## 13. Experiência do usuário e design

Design institucional, sóbrio, responsivo, acessível, em português. Não usar estética de exchange especulativa, preços em tempo real ou jargão cripto na jornada familiar. Mostrar estados, responsáveis, prazos, razões e próximos passos. Usar confirmação explícita de ações irreversíveis, estados de loading/erro/retry e distinção entre simulação, autorização e liquidação. Navegação por papel; sem dados de terceiros em listas, notificações ou URLs.

| Tela | Conteúdo e critério de aceitação |
|---|---|
| Login/demo | Contas distintas, indicação de ambiente fictício, sessão segura |
| Dashboard titular | Posições, estado do plano, riscos de recuperação, acesso a versões |
| Editor de plano | Beneficiários, percentuais, guardiões, validação de 100%, confirmação e histórico |
| Convite do beneficiário | Informação mínima antes da autenticação, prova de vínculo, sem exposição de patrimônio |
| Portal beneficiário | Próximos passos, envio de evidências, pendências, timeline, escolha de destino |
| Portal guardião | Solicitações atribuídas, evidências autorizadas, confirmar/contestar, assinatura específica |
| Console analista | Fila de casos, filtros, documentos lado a lado com extração, revisão e decisão fundamentada |
| Administração de políticas | A/B, versão, diferenças, regras e simulação; C por configuração |
| Liquidação | Prévia de cotas, cotação, carência, penalidade, destinatário, confirmação e hash da transação |
| Mercado secundário | Ofertas fictícias, proposta, aceite, status, valor líquido e spread |
| Auditoria | Timeline detalhada, filtros, exportação controlada e verificação de transação |

Jornada principal: titular ativa v2 → evento comunicado → Pedro recebe convite genérico (não conhecia benefício) → prova identidade/vínculo → guardiões confirmam → janela → escolha e execução → recibo verificável. Jornada B: duas confirmações não bastam; analista e representante de menor necessários; disputa suspende; revisão resolve ou mantém bloqueio. Oferecer feedback humano, sem afirmar que direitos legais reais foram constituídos.

## 14. Consistência, segurança e privacidade

Threat model mínimo: usuário malicioso autenticado, participante não autorizado, guardião duplicado, colusão, replay, documentos adulterados, LLM manipulado, operador institucional comprometido, vazamento de dados, falha de RPC, corrida entre contestação/revogação e execução, reorg, indisponibilidade do fornecedor.

- Banco: `SELECT ... FOR UPDATE` em caso/claim e versão otimista, constraints únicas, transações para transição+audit+outbox. Idempotency key vinculada a actor/route/payload; mesma chave com payload diferente retorna 409. Repetição retorna resultado anterior sem efeito duplicado. Outbox com retries limitados e reconciliação; não manter transação SQL aberta esperando RPC.
- Contratos: consumo único, saldo reservado, verificação de signatários, deadline e snapshot, pausa delimitada, verificação de elegibilidade no momento de executar. Uma contestação efetiva na cadeia bloqueia novas execuções. Simular falhas e ordens concorrentes; não prometer eliminar corrida entre sistemas independentes.
- Privacidade: documentos em storage privado, URLs assinadas de curta validade, controles por caso e papel, criptografia em trânsito e repouso conforme provedor, limites e validação de MIME/tamanho. Usar textos sintéticos; não registrar segredo, senha, token de sessão, seed ou documento bruto em logs.
- Auditoria: append-only na aplicação, gravação transacional; exportação privada com IDs e referências, não divulgar dados pessoais em hash público previsível. Logs administrativos também auditados. Integridade de hash não prova veracidade. Se utilizar encadeamento de hash, documentar que operador com poder de reescrever tudo pode recalculá-lo; ancoragem externa opcional.
- Autenticação: sessões com expiração, rotação, CSRF, cookies Secure/SameSite em deploy, rate limit em login/convite/upload, CORS restrito. Nonce de assinatura expirável e de uso único. Não publicar credenciais administrativas reais.
- Dependências: scanner de segredos, lint, lockfiles, revisão de licenças, testes de acesso direto à API e contratos. Sem segredos no frontend. Configuração demo isolada de produção.

## 15. Plano de testes e critérios de aceite

| ID | Cenário | Resultado obrigatório |
|---|---|---|
| T01 | Soma 9.999 ou 10.001 bps | rejeitada |
| T02 | Mesmo beneficiário por ID canônico repetido | rejeitado |
| T03 | Titular altera plano após abertura de caso | mudança comum bloqueada; processo de suspensão explícito |
| T04 | Plano v1 revogado; assinatura antiga | rejeitada no backend e contrato |
| T05 | Guardião repete confirmação ou troca carteira | uma pessoa conta uma vez; vínculo revogado rejeitado |
| T06 | Guardião substituído | aprovações antigas invalidadas conforme revisão |
| T07 | A com requisitos completos | autorizado após prazo |
| T08 | B sem analista mesmo com 2 guardiões | pendente, reason code correto |
| T09 | Menor sem representante ou destino direto proibido | bloqueado |
| T10 | Jurisdição desconhecida | revisão humana; sem autorização |
| T11 | Contestação ativa e tentativa direta de execução | revert |
| T12 | Confirmações concorrentes em PostgreSQL | contagem consistente, sem dupla transição |
| T13 | Contestação/revogação concorrente com autorização | estados consistentes e precedência conforme ordem efetiva documentada |
| T14 | Duas ordens para mesma alocação | no máximo uma reserva/execução |
| T15 | Replay, chainId, destinatário, quantidade ou nonce alterado | revert |
| T16 | Cotação expirada ou saldo insuficiente | sem liquidação |
| T17 | Resgate antes/depois da carência | cálculo correto, saldo conservado |
| T18 | Mercado: carteira inelegível, oferta expirada, aceite duplo | revert; troca válida altera ambas pernas atomicamente |
| T19 | RPC timeout após envio | reconciliar, sem repetir transferência |
| T20 | LLM indisponível, JSON inválido, prompt injection | fallback; nenhuma aprovação ou movimentação |
| T21 | Usuário de outra organização consulta caso/documento | negado |
| T22 | Convite expirado/reutilizado | rejeitado; sem vazamento |
| T23 | Nova política C suportada | sem mudança de código; decisão esperada |
| T24 | API/frontend offline após autorização registrada | script externo executa conforme condições; recibo verificável |
| T25 | Teste E2E das duas famílias | fluxo compreensível, estados consistentes e trilha completa |

Testes unitários: funções de política, alocação, arredondamento, permissão. Property-based: soma de cotas, ausência de duplicidade, monotonicidade de versões, conservação de saldo, máquina de estados. Integração: Postgres real, storage local, LLM fixture explícita, Anvil. Foundry: unit, fuzz e invariant tests dos contratos. Playwright: titular, beneficiário, guardião, analista e execução. Testnet: smoke test com endereços e hashes públicos de demo. Não divulgar resultado sem execução registrada.

Metas propostas: zero transferências indevidas/duplicadas nos testes, 100% decisões corretas no conjunto de referência, extração de campos ≥95% em corpus sintético anotado, explicações fundamentadas ≥95% em rubric de revisão, zero dados pessoais reais, 100% decisões auditáveis, 4/5 usuários de teste completam jornada. Reportar tamanho da amostra, falhas e limitações; não extrapolar para produção.

## 16. Ambiente, execução e entrega

`.env.example` deve conter nomes e placeholders: `DATABASE_URL`, `SESSION_SECRET`, `STORAGE_ENDPOINT`, `STORAGE_BUCKET`, `STORAGE_ACCESS_KEY`, `STORAGE_SECRET_KEY`, `LLM_PROVIDER`, `LLM_API_KEY`, `LLM_MODEL`, `CHAIN_ID`, `RPC_URL`, `RELAYER_PRIVATE_KEY` (apenas teste, privilégios mínimos), `CONTRACT_ADDRESSES_FILE`, `CHAIN_CONFIRMATIONS`, `WEB_ORIGIN`, `DEMO_MODE`. Chaves do titular e guardiões não ficam no backend. Não publicar chaves de testnet usadas em ambientes compartilhados. Configuração local deve gerar chaves descartáveis ou utilizar contas públicas do Anvil somente na rede local.

README deve documentar comandos reais, pré-requisitos, instalação e seeds. Interface sugerida (agentes devem implementar scripts correspondentes): `docker compose up -d`, `make migrate`, `make seed`, `make dev`, `make test`, `make contracts-test`, `make deploy-testnet`, `make demo-reset`. Reset nunca permitido em ambiente não demo. CI executa lint/typecheck, pytest, Foundry e build frontend; Playwright em ambiente integrado. Gerar manifesto de deploy com chainId, endereços, ABI e commit. Publicar URLs do demo e evidências de transações. Usar licença aberta compatível com regulamento e dependências após conferência pela equipe.

## 17. Plano de desenvolvimento restante (29/11 a 04/12)

Ajustado à data atual; não pressupõe trabalho já concluído. Se a equipe já tiver componentes prontos, reaproveitar após testes.

| Data | Objetivo |
|---|---|
| 29/11 | Fechar requisitos, contratos de API, políticas, modelo de domínio; scaffolding e seeds; UI em paralelo |
| 30/11 | Planos/casos/guardião/evidências, motor A/B, primeiros testes e interfaces integradas |
| 01/12 | Vault, autorização, transferência/resgate em Anvil e testnet; integração e indexação |
| 02/12 | Menor, disputa/revogação, concorrência, mercado restrito, exportação independente |
| 03/12 | E2E, correções, UX, deploy e avaliação de IA; C e P2 somente se núcleo estável |
| 04/12 | Freeze, evidências, README, vídeo, revisão de regulamento e submissão |

Quatro frentes paralelas: (1) backend/domínio e consistência; (2) contratos e liquidação; (3) IA/políticas e testes de qualidade; (4) frontend/UX e integração. Se equipe menor, reduzir P2 primeiro e não cortar requisitos obrigatórios. Cada PR precisa de critérios de aceite, testes e atualização de interfaces. Integração diária. Agentes devem produzir ADRs para escolhas críticas, especialmente custody model, fonte de verdade, política de bloqueio e tratamento de concorrência.

## 18. Demonstração e narrativa

Vídeo de até três minutos (confirmar regra vigente): 0:00–0:25 problema da família e da instituição; 0:25–0:50 plano v2 e revogação; 0:50–1:20 descoberta e documentos; 1:20–1:50 B bloqueado sem revisão/contestação; 1:50–2:20 portabilidade ou resgate confirmado na testnet; 2:20–2:45 prova de execução única, nova política e teste de independência limitada; 2:45–3:00 valor comercial e expansão. Não usar dados reais nem alegar integração que seja simulada.

Entrega ideal: README com arquitetura, dados sintéticos, tabela A/B, papéis, guia de demo e limitações; código aberto; deploy reproduzível; teste automatizado e relatório; endereços/ABI/hash; vídeo; links oficiais e licenças. Uma operação bloqueada corretamente é tão importante quanto a execução bem-sucedida.

## 19. Roadmap comercial pós-hackathon

Fase 1: entrevistas e piloto de gestão de casos com instituição de investimento, inicialmente sem movimentação real. Medir horas, prazos, retrabalho, satisfação, custo de implantação e disposição a pagar. Obter revisão jurídica e de privacidade; avaliar classificação regulatória e responsabilidades contratuais.

Fase 2: integração contratada com provedores de identidade, assinaturas, custodiantes e fontes oficiais autorizadas; políticas reais somente com revisão de especialistas e testes; autenticação institucional, tenant isolation, backups, disaster recovery e auditorias independentes. Testar portabilidade, recuperação e continuidade do fornecedor com parceiros.

Fase 3: novas verticais, na ordem a validar: procurações e representação, seguros/beneficiários, governança societária, autorizações de ativos tokenizados, contratos condicionais. O núcleo reutilizável é `Subject + Issuer + Resource + Permissions + Conditions + Jurisdiction + Evidence + Validity + Version + Status`. Não presumir que cada vertical possa reutilizar as mesmas regras sem alteração.

Integrações potenciais (não disponíveis automaticamente): e-Notariado/CENAD/CENSEC/CENPROC, SIRC, Serpro Datavalid, ITI VALIDAR, CCS/BCB, B3, Open Finance e APIs de custodiantes. Acesso depende de competência, autorização, contrato, consentimento quando aplicável e finalidade. Não criar scraping de dados restritos. Não substituir cartórios, advogado, juiz ou emissor; não emitir atos com fé pública nem prometer independência das leis sucessórias e tributárias.

## 20. Referências e decisões pendentes

### Competição e engenharia
- [Hacklab Glina](https://hacklabglina.com/), [catálogo v3](https://hacklabglina.com/assets/docs/desafios-v3.pdf), [guia 06](https://hacklabglina.com/assets/recursos/06-guia.md).
- [OWASP Authorization](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html), [OWASP Logging](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html).
- [W3C VC Data Model 2.0](https://www.w3.org/TR/vc-data-model-2.0/), [Bitstring Status List](https://www.w3.org/TR/vc-bitstring-status-list/).
- [EIP-712](https://eips.ethereum.org/EIPS/eip-712), [ERC-3643](https://eips.ethereum.org/EIPS/eip-3643), [OpenZeppelin 5.x](https://docs.openzeppelin.com/contracts/5.x/), [Safe](https://docs.safe.global/advanced/smart-account-overview), [Foundry](https://getfoundry.sh/). Inspiração, não alegação de certificação ou compatibilidade completa.
- [Open Policy Agent](https://www.openpolicyagent.org/docs/), [OpenFisca](https://openfisca.org/), [JSON Schema](https://json-schema.org/). Referências para Rules as Code; não dependências obrigatórias do MVP.

### Pesquisa de produto e contexto jurídico
- [FCA: suporte a famílias após falecimento](https://www.fca.org.uk/publications/good-and-poor-practice/support-bereavement-consumer-investment-firms-do-well-need-improve) — referência internacional levantada anteriormente, não obrigação brasileira.
- [e-Notariado](https://www.e-notariado.org.br/), [ITI VALIDAR](https://validar.iti.gov.br/), [BCB CCS](https://www.bcb.gov.br/meubc/faqs/s/relatorio-de-contas-e-relacionamentos-em-bancos-ccs), [Datavalid](https://apicenter.estaleiro.serpro.gov.br/documentacao/datavalid/).
- [Lei 8.935/1994](https://www.planalto.gov.br/ccivil_03/leis/l8935.htm), [LGPD](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm). Revisar textos vigentes, normas CNJ, CVM e BCB antes de qualquer piloto real. Não codificar leis reais neste hackathon.
- Concorrentes e referências de autocustódia na seção 2. Não utilizar curso ou filosofia como autoridade técnica exclusiva. Referências anteriores não foram todas revalidadas nesta elaboração; agentes devem conferir documentação e registrar versões/licenças efetivamente usadas.

### ADRs a fechar pela equipe
1. Confirmar escopo oficial do nível difícil e interface com desafio 9, cronograma, licença e regras de uso de código preexistente.
2. Selecionar rede de teste, fornecedor LLM, versões exatas e disponibilidade de faucet/credenciais.
3. Definir semântica de reserva do vault, possibilidade de saída antes de caso e restrições de emissor, com testes de bypass.
4. Definir quem emite atestações e quais poderes têm; política de revogação/contestação e finalização da cadeia.
5. Confirmar se recursos P2 cabem no tempo; não sacrificar segurança e aderência.
6. Validar demanda comercial, integração e custos após competição. O documento não comprova demanda nem fornece aprovação regulatória.

## 21. Definition of Done

Uma funcionalidade só é concluída quando: (a) implementada de ponta a ponta, (b) autorizada no servidor e contrato quando aplicável, (c) validada por testes positivos e negativos, (d) possui estado de falha compreensível, (e) está documentada com configuração reproduzível, (f) preserva dados privados, (g) não introduz dependência da IA em decisões financeiras e (h) pode ser demonstrada com fixtures sintéticas. O MVP deve provar a tese sem prometer capacidades não implementadas.

**Tese final:** a IA interpreta; políticas determinísticas verificam; pessoas e instituições competentes autorizam; a blockchain executa condições verificáveis. A autonomia patrimonial é um benefício concreto quando reduz perda de acesso, dependência e bloqueios operacionais desnecessários, não uma promessa de ausência de obrigações jurídicas.
