# Continuum — mapa de UX e operação

Status: proposta para discussão. Não altera prioridades ou requisitos de `CONTINUUM_SPEC.md`. Referências internas: §§ 2, 6–8, 10–11, 13–15, 18–19.

## Três experiências, um mesmo caso

| Público | Pergunta principal | Navegação mínima | Dados que sustentam a tela |
|---|---|---|---|
| Participante (titular, beneficiário/representante, guardião) | O que preciso fazer e o que acontece depois? | Início → tarefa atual → andamento | Plano, convite, atribuição, pendência, prazos e marcos filtrados por papel e objeto |
| Instituição cliente (analista/compliance) | Qual caso precisa de ação, e por quê? | Fila → caso → parecer/histórico | Evidências autorizadas, confirmações, versão da política, decisão e auditoria |
| Equipe Continuum (operação interna) | O que falhou, quem deve agir e que clientes foram afetados? | Operação → evento correlacionado; organizações como filtro, não módulo de CRM | Eventos técnicos sanitizados, dependências, agregados por organização; sem acesso automático ao dossiê |

### Participantes

- Titular: editar alocações, ver diferença entre versões antes de ativar e confirmar efeito da revogação. Guardião: confirmar fatos atribuídos, sem receber detalhes patrimoniais desnecessários. Representante usa fluxo próprio quando aplicável, sem assumir a identidade da pessoa representada.
- Beneficiário: convite com informação mínima, verificação de identidade e vínculo, acesso só à sua parte. A tela responde o que aconteceu, o que falta, qual é o próximo passo e de quem depende. Comunicação em português claro, mobile, sem jargão cripto. Em B: “A instituição ainda precisa revisar o caso. Você não precisa enviar nada agora”, se realmente não houver ação pendente do beneficiário.
- Depois da autorização, distinguir escolha, envio e confirmação de uma operação. “Autorizado” nunca significa “valor recebido”. Hash, rede e detalhes técnicos ficam no recibo quando existir transação real de demonstração.

### Instituição cliente

- Fila por urgência acionável: minhas pendências, prazo próximo, contestação, caso aguardando terceiro. Separar “aguardando revisão” de “bloqueado por falha operacional”. Cada cartão/contador leva à lista correspondente.
- Caso: situação e próxima ação no topo; evidência lado a lado com extração não verificada; parecer com razões e versão da regra; trilha restrita. IA sugere extração e explicação, mas não aprova. Não mostrar documento ou outro beneficiário fora do escopo autorizado.

### Operação Continuum

- Fila de exceções primeiro: tipo, organização afetada, tempo em aberto, último evento, responsável e próximo passo. Ex.: revisão B pendente é trabalho da instituição; extração com timeout acionou fallback é evento de plataforma; confirmação on-chain atrasada não é liquidação nem autorização para reenviar.
- IA: etapa, versão, duração, erro, fallback e custo estimado somente se medido. Separar correções humanas de falhas do provedor; não registrar prompt ou documento bruto. “Agentes” aqui significa automação do produto, não subagentes de desenvolvimento. Nenhuma automação tem autoridade para aprovar o caso ou mover fundos.
- Blockchain, se habilitada: rede, status do indexador, transações enviadas/confirmadas/em reconciliação e referência ao explorador quando houver. Se desabilitada, mostrar “não configurada”, não um indicador verde nem transações inventadas.
- Outras dependências: convites não entregues/expirados (se o canal produzir esses eventos), storage, filas/retries, reconciliação e saúde da integração por organização. Trilha de auditoria do caso tem finalidade diferente da telemetria técnica e não é espelhada para suporte.
- Métricas iniciais: casos por etapa, pendências por motivo e tempo sem avanço por etapa; janela temporal e denominador explícitos. Métricas de cliente: organizações ativas, casos abertos e exceções por organização; nada de receita, ROI ou taxa de sucesso fabricada a partir de duas famílias fictícias.

## Recorte aprovado para a demo

A jornada das pessoas é o fio condutor; o console interno da Continuum também aparece na apresentação, como terceira experiência navegável. Na primeira versão, ele tem uma fila enxuta e o detalhe de um evento técnico correlacionado, sem CRM. Se houver integração on-chain, o detalhe mostra o que a rede realmente confirmou; sem integração, não simular uma confirmação como se fosse real.

Jornada do participante A como eixo: plano versionado → convite privado → prova de vínculo → autorizações → resultado. A fila institucional mostra B pendente mesmo com duas confirmações. O console interno mostra exceções e telemetria real, sem substituir a fila do analista.

Ponto narrativo: a mesma pendência B aparece ao beneficiário como próximo passo em linguagem simples, ao analista como ação fundamentada e à operação como pendência normal de negócio, não como falha da IA ou da rede. Uma exceção técnica real, como fallback de extração, demonstra a diferença.

O primeiro alvo é o nível Médio, com titular brasileiro e investimento fictício custodiado no exterior. A primeira demo inclui liquidação simulada fora da blockchain, com recibo e saldo fictícios separados dos estados de prévia e autorização. Blockchain, quando incluída, mantém Solidity/EVM conforme a spec.

## Critério de entrega por fatia

Cada fatia precisa ter uma entrada navegável e um percurso curto: por qual perfil entrar, o que fazer, qual mudança observar e que valor isso demonstra. A entrada de demo apresenta as jornadas que de fato funcionam; dados sintéticos e simulações aparecem rotulados. Não publicar catálogo de telas vazias nem chamar de pronto um endpoint sem percurso verificável.

Antes de priorizar uma tela, regra ou métrica, responder: quem a usa, que decisão muda, que risco evita e o que se perde se a adiarmos? Se não houver resposta concreta, cortar ou adiar. Registrar decisões de produto no projeto; levar ao usuário apenas as escolhas que mudam escopo, risco ou experiência.

Orçamento de validação aprovado: um E2E da família A, um cenário comparativo B pendente mesmo com duas confirmações e verificações focadas nas fronteiras críticas de privacidade, concorrência e bloqueio/execução única quando aplicável. Complementar com navegação manual por fatia, inclusive em tela estreita quando pertinente, sem automatizar cada tela nem repetir a suíte inteira a cada ticket.
