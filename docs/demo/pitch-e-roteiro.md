# Continuum — Pitch e Roteiro de Demonstração (até 3 minutos)

Documento de apoio para apresentação e gravação do vídeo do **Desafio 06 — Cartório Digital** (Hacklab Glina 2026). Reflete exclusivamente capacidades implementadas e verificáveis nesta entrega **Nível Médio**, sem alegar integrações não construídas.

---

## Estrutura sugerida de slides (8 slides enxutos)

1. **Capa — Continuum Succession:** continuidade patrimonial auditável para investimentos internacionais, com regras explícitas e revisão humana (dados 100% sintéticos).
2. **O problema real das famílias e instituições:** beneficiários desconhecem posições no exterior; documentos chegam em idiomas diferentes; falta clareza sobre quem aprova o quê; risco de vazamento, conflito e pagamento duplicado.
3. **Nossa tese em 4 papéis:** IA apenas sugere trechos verificáveis → políticas determinísticas avaliam → pessoas distintas confirmam e revisam → livro-razão transacional executa uma única vez.
4. **Jornada da Família A (Augusto e Pedro):** plano versionado (10.000 bps) → comunicação de evento congela plano → convite privado de uso único não revela patrimônio antes da conferência.
5. **Conferência documental PT-BR/EN e fallback seguro:** original lado a lado com destaque de trecho (`source_span`), datas ambíguas não adivinhadas, segregação de funções (quem envia não aprova), fallback manual real em caso de falha e liberação exclusiva da parcela de Pedro.
6. **Guardiões 2 de 3 e comparação A vs. B:** mesma pessoa em dois dispositivos conta apenas uma vez; com os mesmos 2 guardiões, **A** abre janela de 60 s enquanto **B (Helena Duarte)** permanece pendente por revisão obrigatória de analista e proteção de menor (recebimento direto proibido); contestação e revogação suspendem execução pendente.
7. **Operação Continuum e liquidação simulada:** console interno filtra por organização e rastreia fallback real sem abrir documentos da família; após autorização da Família A, Pedro compara portabilidade (0%) vs. resgate (penalidade fictícia de 2%) e recebe recibo de **liquidação simulada** com execução única no PostgreSQL.
8. **Limitações honestas e próximos passos (Nível Difícil / pós-hackathon):** sem cartório real, sem blockchain nesta entrega (`NOT_CONFIGURED` explícito); evolução planejada para contratos EVM auditáveis, política C configurável e integração com o mercado restrito do Desafio 9.

---

## Roteiro cronometrado do vídeo (0:00 a 3:00)

| Tempo | Tela / Ação na demo | Mensagem falada (enxuta) |
|---|---|---|
| **0:00 – 0:25** | `/` (Entrada sem cadastro) | "Quando um titular com cotas no exterior falece, a família muitas vezes nem sabe que o investimento existe e a instituição enfrenta documentos em idiomas distintos, disputas e risco operacional. O Continuum organiza essa jornada em três experiências conectadas, sem cadastro manual nesta demonstração." |
| **0:25 – 0:50** | `/plano` (Augusto Almeida) | "Augusto mantém seu plano versionado somando exatamente 100% em basis points e compara versões no histórico. Ao comunicar o evento, a versão ativa fica congelada e nasce um convite privado de uso único — sem enviar mensagem e sem expor patrimônio." |
| **0:50 – 1:25** | `/convite` → `/analista` (Conferência PT-BR/EN) | "Pedro abre o convite e vê apenas *Verificação pendente*. No console institucional, Clara confere os 3 documentos sintéticos lado a lado — evento e vínculo em português e extrato do custodiante em inglês. Mostramos também o fallback manual quando a extração falha: a IA nunca aprova. Após o aceite por analista distinta, Pedro passa a ver apenas a própria parcela, sem ver Marina." |
| **1:25 – 1:55** | `/guardiao` → `/analista` (A vs. B) | "No portal de guardiões, sem acesso a valores, Beatriz (A1) confirma e uma segunda credencial da mesma pessoa é rejeitada (`409`). Com Eduardo (A2), atingimos 2 de 3 — mas quórum não é autorização. Na fila institucional, carregamos a Família B (Helena Duarte): com os mesmos 2 guardiões, A abre a janela de 60 s enquanto B continua bloqueado exigindo representante para a menor Clara e revisão final de analista. Qualquer contestação ou revogação suspende imediatamente, e toda transição vai para a auditoria privada." |
| **1:55 – 2:20** | `/operacao` (Operação Continuum) | "No console interno da Continuum, a equipe filtra por organização e acompanha o fallback técnico real que acabamos de gerar, claramente separado das pendências normais de negócio de B — sem abrir documentos da família e marcando cartório e blockchain honestamente como não configurados." |
| **2:20 – 2:45** | `/convite` (Liquidação simulada A) | "Encerrada a janela de 60 s no caso A, Pedro compara portabilidade sem penalidade e resgate simulado com penalidade fictícia de 2% antes da carência. Ao confirmar, o livro-razão em PostgreSQL registra uma única execução balanceada e emite o recibo rotulado como *Liquidação simulada* — reenvios nunca movimentam saldo duas vezes." |
| **2:45 – 3:00** | Fechamento na tela de recibo / arquitetura | "O Continuum prova que é possível unir UX humana, regras determinísticas versionadas, segregação de funções e execução única sem prometer o que ainda não foi integrado — pronto para evoluir para execução on-chain e validação jurídica pós-hackathon." |
