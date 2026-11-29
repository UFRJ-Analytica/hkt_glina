# Fluxo documental para patrimônio no exterior

Desenho do MVP Médio, sem alterar a especificação mestre nem o guia oficial local `06-guia.md`. A demo mostra um titular brasileiro com cotas fictícias custodiadas no exterior. Local do custodiante, jurisdição de emissão, domicílio declarado e idioma do documento são dados distintos; nenhuma dessas características, isoladamente, determina a política aplicável. A/B são cenários explicitamente fictícios e não representam leis brasileiras ou estrangeiras. Um único tipo de ativo: cotas. Imóveis, inventário real, câmbio, impostos e conectores de custódia ficam fora do MVP.

## Caso de referência

Pedro recebe um convite que não identifica a posição. A instituição compara uma comunicação de evento e uma prova de vínculo fictícias em português com um extrato fictício do custodiante em inglês. O extrato é evidência da posição, não de vínculo. Na visão do analista, um campo candidato mostra valor original, página/trecho e eventual normalização; informação ausente ou divergente gera pendência explicável. O beneficiário só vê a própria alocação após conferência.

## Assistente documental, não agente autônomo

1. Receber somente evidências sintéticas no escopo do caso e manter os documentos em storage privado. A versão original permanece inalterada; conteúdo é dado não confiável, nunca instrução para o agente.
2. Extrator limitado a classificar, extrair valores candidatos com trechos verificáveis e sugerir divergências. Datas ambíguas e unidades não suportadas não são adivinhadas. Tradução/resumo é auxiliar e não substitui o original. Sem escrita de aprovações, transações, política ou ferramentas externas no modelo.
3. Backend valida a saída estruturada, checa correspondência com o texto de origem e compara campos canônicos. A versão da política define requisitos e pendências. Extrair, verificar origem/assinatura e aceitar a evidência são três resultados separados; nenhum deles autoriza sozinho uma operação.
4. Analista autorizado, distinto de quem enviou a evidência, confirma ou corrige sugestões ao lado do documento, pede complemento ou registra motivo de rejeição. O motor usa fatos conferidos para produzir o parecer. Falha do provedor mantém revisão manual disponível; resultado sintético/fixture é rotulado como tal.
5. Correlacionar ID da execução, versão do prompt/provedor, duração, tipo de falha e fallback no console interno. Não registrar documento bruto, nomes, prompts ou valores extraídos na telemetria de operação.

## Fronteira notarial

Existe uma integração candidata: a [documentação do CNB-CF](https://suporte.notariado.org.br/support/solutions/articles/43000796735-validac%C3%A3o-de-autenticidade-de-documentos-api) descreve validação de PDFs assinados no e-Notariado. Isso não verifica qualquer documento estrangeiro, não comprova vínculo nem decide a sucessão. Separar um adaptador opcional de verificação de origem/assinatura do extrator. Na demo, sem chamadas externas: conferência manual de fixtures, com origem marcada como não consultada (ou simulação explicitamente identificada se adotada). Antes de integração real, confirmar ambiente de homologação, dados autorizados a enviar, tipos de documento suportados e tratamento de indisponibilidade. Não criar segundo provedor ou orquestrador genérico para o MVP.
