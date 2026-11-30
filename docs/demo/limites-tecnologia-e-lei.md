# O que a tecnologia resolve vs. o que continua dependendo da lei

> **Documento exigido pelo Guia do Desafio 06 (Catálogo v3, p. 17).**  
> O Continuum é uma demonstração educacional com dados 100% sintéticos. Ele organiza a camada operacional, documental, criptográfica e de regras de governança de uma sucessão patrimonial — mas **não substitui cartório, inventário, juiz, advogado, autoridade fiscal nem a lei aplicável**.

---

## 1. Por que rejeitamos automação cega por inatividade ("dead man's switch")

O próprio Guia do Desafio 06 (p. 16) alerta para a principal armadilha do tema:

> *"Uma automação irreversível, que transfere tudo ao detectar inatividade, causa mais problemas do que resolve: o titular pode estar vivo e internado, um beneficiário pode ser menor de idade, duas partes podem discordar."*

Por isso, o Continuum **não implementa gatilho automático por tempo sem login**. Nenhum ativo se move sozinho porque o titular deixou de acessar o sistema. Todo avanço exige:
1. **Comunicação explícita do evento** (com congelamento imediato de versão do plano);
2. **Conferência documental humana bilíngue** (PT-BR e EN) com trilha auditável e fallback manual;
3. **Confirmação independente de quórum de guardiões** por pessoas canônicas distintas (sem acesso a valores);
4. **Janela de contestação** com bloqueio imediato para disputas ou **revogação pelo próprio titular** caso ele esteja vivo e capaz;
5. **Trava específica para beneficiário menor de idade** (recebimento direto bloqueado; exige representante legal aprovado).

---

## 2. Fronteira explícita: Tecnologia × Lei

| Dimensão | ✅ O que a tecnologia (Continuum) resolve | ⚖️ O que continua dependendo da lei e de instituições humanas |
|---|---|---|
| **Descoberta privada do beneficiário** | Convite de uso único sem vazamento patrimonial (`IDENTITY_PENDING`), prova de identidade simulada em 3 etapas com W3C VC v2 e revelação restrita à própria parcela após conferência. | Validação civil definitiva de filiação, casamento/união estável, herdeiros supervenientes e habilitação formal em inventário. |
| **Organização documental cross-border** | Extração assistida por IA de documentos em PT-BR e EN, conferência lado a lado com destaque de trechos, fallback manual obrigatório e registro de hashes. | Apostilamento de Haia, tradução juramentada oficial, autenticidade registral junto ao cartório de origem e verificação consular quando exigidos. |
| **Regras sucessórias (Legítima, Menor e Jurisdições A/B/C)** | Cálculo determinístico da legítima de 50% (CC arts. 1.789, 1.845 e 1.846), segregação de VGBL/seguro (CC art. 794), trava de menor (CC art. 1.690) e motor declarativo versionado para novas jurisdições sem deploy. | Interpretação judicial de conflitos de leis no espaço (LINDB art. 10), anulação de testamento, colação de doações em vida, indignidade/deserdação e decisão sobre guarda/tutela de menores (CPC art. 610 + Ministério Público). |
| **Governança e prevenção a fraudes** | Quórum de guardiões por pessoa canônica distinta (`SELECT FOR UPDATE`), invalidação de confirmações antigas ao substituir guardião, segregação de funções em contestações e revogação imediata pelo titular. | Responsabilidade civil/penal dos guardiões e declarantes em caso de fraude, falsidade ideológica ou coação. |
| **Integridade criptográfica e Smart Contracts** | Ancoragem *hash-only* (LGPD by design: zero PII na cadeia), prova Merkle verificável de cada ativo e simulação auditável de travas no contrato `ContinuumSuccessionVault.sol`. | Transferência efetiva de domínio em registros públicos estatais: matrícula de imóvel no RGI, alteração de contrato social na Junta Comercial (CC art. 1.028) e ordens judiciais a custodiantes regulados. |
| **Tributação (ITCMD) e Liquidação Financeira** | Estimativa didática progressiva de ITCMD (CF art. 155 / EC 132/2023), cotação aberta de portabilidade vs. resgate com penalidade e liquidação simulada DvP integrada ao Mercado 09 (`USD-T ↔ BRL-T`). | Lançamento oficial, alíquota estadual exata, isenções locais, quitação da guia de ITCMD junto à Secretaria da Fazenda e autorização regulatória (CVM/BACEN/SEC) para custódia e câmbio reais. |

---

## 3. Posicionamento B2B2C e limites de custódia

- **"Cartório Digital" é o nome do desafio, não delegação de fé pública:** o Continuum não atua como tabelionato oficial, corretora, exchange nem custodiante regulado.
- **Primeiro comprador comercial (B2B2C):** infraestrutura SaaS/API de continuidade patrimonial para **instituições financeiras, gestoras internacionais e emissores de ativos tokenizados**, que lidam continuamente com cadastro de beneficiários e processos de espólio.
- **Transparência sobre custódia e chaves:** nesta demonstração, a liquidação roda em livro-razão simulado (PostgreSQL 16) e a ancoragem roda na Continuum Testnet *hash-only* (verificável no `/evidencias`). Não chamamos carteira gerenciada por servidor de "autocustódia real" — em produção, a custódia do lastro e a execução final permanecem sob o emissor/custodiante regulado ou carteira multi-sig autorizada sob a política vigente.

## 4. Resumo em uma frase

**A tecnologia do Continuum elimina o caos informacional, o vazamento de privacidade, a perda silenciosa de patrimônio no exterior e as falhas operacionais — enquanto preserva, reforça e entrega pronto o dossiê auditável para que cartórios, custodiantes, analistas e a Justiça exerçam o papel legal que só pertence às pessoas e à lei.**
