# Continuum — proposta de fatias do nível Médio

Recorte Médio aprovado com um titular brasileiro com investimento no exterior e liquidação simulada na primeira demo. Complementa `CONTINUUM_SPEC.md`, `06-guia.md` e `docs/ux/experience-map.md`. Não há tickets publicados nem aceite de submissão presumido.

| Fatia | Bloqueada por | Roteiro navegável e valor |
|---|---|---|
| 01 — Titular ativa um plano versionado | — | Abrir a demo como titular da família A, ajustar a divisão, ativar e comparar versões. Começa com comportamento persistido, não com um shell vazio. |
| 02 — Beneficiário descobre e acompanha o caso | 01 | Comunicar o evento e abrir o convite de Pedro, que não conhecia a indicação. Antes da verificação, a página não revela posição ou alocação. |
| 03 — Conferência habilita acesso à própria alocação | 02 | Conferir evidências sintéticas brasileiras e um extrato fictício de custódia estrangeira em inglês. O analista corrige extrações com o original ao lado; falha cai para revisão manual. Como Pedro, ver apenas a própria alocação após conferência. |
| 04 — Guardiões confirmam como pessoas distintas | 02 | Entrar como guardiões atribuídos, confirmar e ver 2 de 3. A mesma pessoa não aumenta o quórum, inclusive sob concorrência. A UI deixa claro que quórum não é autorização. |
| 05 — Instituição entende e trata decisões A/B | 03, 04 | Na fila institucional, comparar A com requisitos atendidos e B pendente com duas confirmações; revisar B com conta atribuída. Mostrar versão da regra, razões, próximos passos e trilha do caso. Usar cenários sintéticos de menor e conflito conforme brief, sem prometer execução do Difícil. |
| 06 — Operação rastreia uma exceção | 03 | Abrir fila interna, filtrar por organização e seguir um evento real produzido pelo fluxo, como fallback de extração ou indisponibilidade de evidência. Mostrar último estado e próxima ação, sem acessar documento. Um alerta de mentira não prova observabilidade. |
| 07 — Beneficiário compara saídas e liquida uma vez na simulação | 05 | Após autorização, comparar portabilidade e resgate com cotas, penalidade e líquido fictícios. Confirmar uma opção, atualizar o saldo no livro-razão de demo e mostrar recibo rotulado “Liquidação simulada”. Reenvio não movimenta saldo novamente; caso pendente, contestado ou suspenso não liquida. |

Após 02 há duas fatias paralelizáveis (03 e 04); após 03, 06 pode avançar sem esperar o parecer A/B. Congelar contratos de API, eventos e permissões antes de delegar. O orquestrador mantém a entrada da demo e a integração; agentes editam arquivos distintos.

## Validação

A entrada da demo indica o perfil e oferece caminhos realmente funcionais, sem cadastro manual. Cada fatia tem um roteiro curto para inspecionar estado anterior, ação e efeito, sem trocar livremente de papel em uma sessão real. Fazer walkthrough visual a cada fatia, e automatizar somente as fronteiras acordadas: um E2E da jornada A, um cenário B com quórum sem revisão, testes focados de transição, acesso e concorrência; execução única apenas para movimentação implementada. Não exigir suíte completa por ticket.

## Decisões em aberto

- Primeira entrega em PostgreSQL com liquidação simulada persistida, sem blockchain. Distinguir prévia, autorização e recibo simulado. Solidity/EVM continua sendo a arquitetura da extensão.
- O cenário e a revisão de documentos internacionais seguem `docs/architecture/document-workflow.md`. A integração notarial real não é pré-requisito da demo.
- Decisão de produto: preparar esta solução para submissão sob os termos do item 13. Isso não substitui o aceite individual na plataforma nem autoriza submeter automaticamente. Implementação nova; não incorporar materiais preexistentes sem verificar sua origem e permissão.
