# Continuum Web — plano sucessório

Primeira fatia: titular fictício → posição no exterior → edição da divisão → revisão → ativação → comparação com o histórico. A interface não coleta dados pessoais nem movimenta cotas.

```bash
# Execute em apps/web (Node.js 22.18+)
npm ci
npm run dev -- --hostname 127.0.0.1
```

Abra `http://127.0.0.1:3000` e entre como titular. A entrada cria uma sessão fictícia quando não há uma sessão ativa; se já existir, retoma seu plano. Execute a API da demonstração separadamente (veja `../api/README.md`). O Next encaminha `/api/v1/*` para `http://127.0.0.1:8000` por padrão. Para outro endereço, defina `CONTINUUM_API_URL` com a origem da API em `.env.local` antes de iniciar o servidor ou fazer o build. O frontend não carrega dados de exemplo quando a API falha. O cookie, as versões e o histórico são administrados pela API.

O projeto não usa o otimizador de imagens do Next. O `.npmrc` exclui dependências opcionais da instalação (incluindo Sharp/libvips); na primeira compilação, o Next baixa o compilador SWC correspondente à plataforma caso ele não esteja em cache.

Para verificar, altere a divisão de modo que a soma seja 100%, revise e confirme. A versão anterior deve aparecer como substituída no seletor do histórico. Atualize a página para conferir o plano persistido. Uma soma como 99,99% deve impedir o avanço para revisão.

Para verificar o convite, em uma sessão nova da demo acesse **Meu plano → Comunicar evento**, revise e confirme. A tela registra a versão do plano vinculada ao caso, bloqueia a edição e apresenta o link uma única vez, sem enviar mensagem. Copie o link e abra em outro perfil de navegador para simular o beneficiário. Clique em **Abrir meu convite**: a tela deve ficar em **Verificação pendente**, sem nomes, posição ou alocação. Recarregar a rota sem o código deve retomar a sessão do beneficiário. Abrir novamente o link original em um perfil sem sessão deve exibir **Convite indisponível**. Para conferir **Convite utilizado** na área do titular, recarregue o plano depois do teste.

Para verificar a conferência documental (ticket #3), abra `/analista` (ou clique em **Abrir console do analista** após comunicar o evento), entre como **Clara Mendes (Analista documental)** e selecione o caso na fila. Em cada uma das 3 evidências (`pt-BR` e extrato em `en`), teste **Executar extração assistida** e **Simular falha (fallback manual)** — a falha registra telemetria sanitizada e mantém a conferência manual disponível. Destaque os trechos no original ao lado, confirme/corrija datas ambíguas (`03/04/2026` e `11/10/2026`) e clique em **Confirmar e aceitar evidência** nas 3 evidências obrigatórias. Para testar segregação de funções, troque para **Bruno Ferreira (Triagem)** e tente revisar os documentos enviados por ele (bloqueio `403`). Após o aceite das 3 evidências por uma analista distinta, volte à aba do beneficiário (`/convite`) e clique em **Atualizar situação**: Pedro passa a ver **apenas a própria alocação** na versão congelada do plano, sem exibir Marina.

Para verificar os guardiões (ticket #4), abra `/guardiao`, entre como **Beatriz Nogueira · Guardiã A1** e confirme o evento no snapshot ativo (`1 / 3`). Troque para **Beatriz Nogueira · 2ª credencial (mesma pessoa A1)** e tente confirmar novamente: a API bloqueia com `409` e o quórum permanece em `1 / 3`. Teste também **Testar snapshot obsoleto** (`409`) e **Marcos Silva · Não atribuído** (`403`). Em seguida entre como **Eduardo Ramos · Guardião A2** e confirme: o quórum chega a **2 de 3** sem exibir cotas ou alocações e deixando explícito que **quórum não equivale a autorização**.

Para verificar decisões A/B, menor, contestação e auditoria (ticket #5), no console institucional (`/analista`) clique em **Carregar cenário comparativo Família B (Helena Duarte)**. Compare na fila: o caso A avança para janela de 60 s assim que evidências e 2 guardiões estão prontos, enquanto o caso B (já com evidências e 2 guardiões) permanece bloqueado/pendente por `ANALYST_APPROVAL_MISSING` e `MINOR_REPRESENTATIVE_MISSING`. Em B, teste **Testar recebimento direto (bloqueio)** (`422`), aprove o representante do menor e registre a revisão final do analista para iniciar a janela de 120 s. Abra uma contestação como Clara (`DISPUTED`), tente resolver como Clara (bloqueio `403`), troque para Helena Prado para resolver e confira toda a trilha privada de auditoria (ator, papel, ação, transição, política e instante UTC).

Para verificar a **Operação Continuum (ticket #6)**, abra `/operacao`, entre como **Renata Lima**, filtre por `org_continuum_br` e inspecione um evento real de fallback gerado em `/analista` separado das pendências de negócio (sem documentos ou dados pessoais) e com dependências reais (`Não configurada` para notarial/blockchain).

Para verificar a **liquidação simulada (ticket #7)**, após concluir evidências, 2 de 3 guardiões e o prazo da janela de 60 s na Família A (reavaliando em `/analista`), volte à aba de Pedro (`/convite`): compare **Portabilidade** e **Resgate simulado** (bruto, penalidade fictícia de 2% antes da carência de 90 dias e líquido em `DEMO-USD`), confirme uma opção e confira o recibo rotulado **Liquidação simulada** com os lançamentos balanceados no livro-razão de demo.

```bash
npm test
npm run typecheck
npm run build
```
