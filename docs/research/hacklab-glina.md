# Hacklab Glina — verificação de escopo

Consulta: 29 de novembro de 2026. Esta nota complementa, não altera, `CONTINUUM_SPEC.md`.

## Confirmado nas fontes oficiais

- [Edital nº 01/2026](https://hacklabglina.com/assets/docs/Edital_Hacklab_Glina_2026.pdf), Anexo II: desenvolvimento de 28/11/2026 às 9h até 04/12/2026 às 23h59; submissão até o mesmo horário, no fuso de Brasília.
- Edital, itens 9.2 a 9.6: a entrega inclui repositório público e declaração sobre uso de IA. Componentes de terceiros com licença permissiva devem ser declarados; componentes copyleft são vedados. Trabalho de outro concurso, programa ou relação contratual só entra na exceção descrita no item 9.6, que exige titularidade e evolução substancial declarada. A presença apenas da spec nesta pasta não prova a origem de trabalho feito em outro lugar.
- Edital, itens 13.1 e 13.1-A: para as três equipes mais bem colocadas, há cessão exclusiva dos direitos patrimoniais da solução; para não premiadas, há licença não exclusiva à Glina. O roadmap comercial da spec não pressupõe liberdade para explorar depois os mesmos ativos submetidos.
- [Catálogo v3](https://hacklabglina.com/assets/docs/desafios-v3.pdf), pp. 16–18: o Médio do Desafio 06 exige um cartório funcional com histórico, quórum de duas de três pessoas, regra automática, parecer, auditoria e testes de transições, em sistema convencional ou rede de teste. As expectativas gerais também descrevem portabilidade e resgate fictício com penalidade. O Difícil acrescenta requisitos incluindo contestação antes de executar, revogação, substituição de guardião, menor, nova jurisdição sem reprogramar, integração das saídas com o mercado do Desafio 9 e testes de bloqueio de transferências indevidas.
- Catálogo v3, pp. 25–27: o mercado do Desafio 9 é câmbio de moedas tokenizadas fictícias, com oferta, proposta, aceite e liquidação entre carteiras aprovadas. O item do Desafio 06 não especifica a interface da integração nem diz que se deve entregar o Desafio 9 inteiro.
- [Guia do Desafio 06](https://hacklabglina.com/assets/recursos/06-guia.md): material de apoio, não substitui o enunciado. No exemplo, B permanece pendente sem analista, ainda que conte com duas confirmações distintas.

- Edital, item 9.2-A: a demo deve funcionar sem instalação, cadastro, login manual ou fornecimento de dados pessoais pelo avaliador; oferecer entrada direta em um perfil fictício de demonstração. O repositório da entrega deve ficar público até a divulgação do resultado. O item 13.8 prevê que, após a cessão, a equipe premiada deverá tornar o repositório privado ou transferi-lo à Glina se for solicitada.

## Recomendação, não decisão

Primeiro fechar a jornada de ponta a ponta de um cartório funcional com A/B em sistema convencional. Mostrar as duas opções de saída com dados e cálculo sintéticos claramente rotulados, sem alegar liquidação on-chain. A extensão para o nível Difícil requer escopo explícito e uma integração demonstrável com o mercado, não apenas uma tela independente.

## Pendências antes de implementar para submissão

- Nível Médio escolhido como primeira entrega; o Difícil fica como extensão. O usuário aprovou preparar a submissão sob o item 13; o aceite individual na plataforma e o envio não foram realizados.
- Se houver material preexistente a incorporar, registrar origem e titularidade; esclarecer casos ambíguos com a organização antes de incorporar.
- Se o alvo for Difícil, confirmar a interface e a prova mínima de integração do Desafio 06 com o 9.
