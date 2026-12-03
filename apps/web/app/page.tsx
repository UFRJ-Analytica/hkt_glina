import Link from 'next/link';
import styles from './landing.module.css';

export default function Home() {
  return (
    <main className={styles.landing} id="conteudo" tabIndex={-1}>
      {/* Clean 3-Visions Portal Header */}
      <section className={`site-width ${styles.portalHeader}`} aria-labelledby="intro-title">
        <span className={styles.heroPill}>
          <span className={styles.heroPillDot} aria-hidden="true" />
          Continuum Succession · Continuidade patrimonial B2B2C
        </span>
        <h1 id="intro-title">
          Um patrimônio protegido.{' '}
          <span className={styles.gradientText}>Três visões claras.</span>
        </h1>
        <p className={styles.portalLead}>
          Cada pessoa interage apenas com o que faz sentido para o seu papel — sem jargão técnico para a família e com controle total de compliance, regras e blockchain para a instituição. <strong>Escolha qual visão deseja explorar:</strong>
        </p>
      </section>

      {/* The 3 Primary Role Portals — Above the Fold */}
      <section className={`site-width ${styles.portalGrid}`} aria-label="Escolha sua visão da plataforma">
        {/* VISION 1: TITULAR */}
        <article className={`${styles.portalCard} ${styles.portalTitular}`}>
          <div className={styles.bentoTop}>
            <span className={styles.stepPill}>Visão 01 · Titular</span>
            <span className={styles.monoChip}>Pessoa física</span>
          </div>
          <h2>Quem tem o patrimônio</h2>
          <p className={styles.portalWho}>
            Para o investidor (ex.: <strong>Augusto Almeida</strong>) organizar bens no Brasil e no exterior e proteger sua família em linguagem simples.
          </p>
          <ul className={styles.portalPoints}>
            <li><strong>Mapa patrimonial completo:</strong> 7 classes de ativos (exterior, cripto, imóveis, empresa, renda fixa, VGBL e digital).</li>
            <li><strong>Proteção legal automática:</strong> calcula a Legítima de 50% (Código Civil), alerta herdeiro menor e estima ITCMD.</li>
            <li><strong>Plano versionado e revogável:</strong> histórico imutável de divisões, abertura do evento e revogação pelo próprio titular.</li>
          </ul>
          <div className={styles.portalActions}>
            <Link className="button primary" href="/cofre">
              Entrar como Titular →
            </Link>
            <Link className={styles.portalSubLink} href="/plano">
              Ir para Plano &amp; Evento ↗
            </Link>
          </div>
        </article>

        {/* VISION 2: BENEFICIÁRIO & GUARDIÃO */}
        <article className={`${styles.portalCard} ${styles.portalFamilia}`}>
          <div className={styles.bentoTop}>
            <span className={styles.stepPill}>Visão 02 · Família</span>
            <span className={styles.monoChip}>Herdeiro &amp; Guardião</span>
          </div>
          <h2>Beneficiário &amp; Guardião</h2>
          <p className={styles.portalWho}>
            Para quem recebeu uma comunicação privada de legado (<strong>Pedro</strong>) ou foi escolhido como <strong>Guardião (2/3)</strong> de confiança.
          </p>
          <ul className={styles.portalPoints}>
            <li><strong>Descoberta sem vazamento:</strong> convite de uso único não revela patrimônio nem outros herdeiros antes da conferência.</li>
            <li><strong>Jornada humana guiada:</strong> prova de identidade em 3 etapas (W3C VC), acompanhamento claro e escolha entre Portabilidade ou Resgate.</li>
            <li><strong>Guardião independente:</strong> confirma o fato sem ver valores — ou reporta divergência para suspender imediatamente.</li>
          </ul>
          <div className={styles.portalActions}>
            <Link className="button primary" href="/convite">
              Entrar como Beneficiário →
            </Link>
            <Link className={styles.portalSubLink} href="/guardiao">
              Sou Guardião (2/3) ↗
            </Link>
          </div>
        </article>

        {/* VISION 3: EMPRESA & TECNOLOGIA */}
        <article className={`${styles.portalCard} ${styles.portalEmpresa}`}>
          <div className={styles.bentoTop}>
            <span className={styles.stepPillDark}>Visão 03 · Empresa &amp; Tech</span>
            <span className={styles.monoChipDark}>B2B · Dados · Blockchain</span>
          </div>
          <h2>Instituição, Regras &amp; Blockchain</h2>
          <p className={styles.portalWho}>
            Para gestoras, corretoras, analistas de compliance e avaliação técnica da infraestrutura de dados e contratos inteligentes.
          </p>
          <ul className={styles.portalPoints}>
            <li><strong>Console institucional:</strong> revisão documental bilíngue PT-BR/EN, comparação A/B/C, menor, contestação e janela auditada.</li>
            <li><strong>País C sem código &amp; Mercado 09:</strong> políticas declarativas em runtime e câmbio tokenizado DvP com allowlist KYC e conta aberta.</li>
            <li><strong>Blockchain &amp; Provas ao vivo:</strong> Merkle Tree sem PII, contrato Solidity (<code>.sol</code>), Operação Zero-PII e 5 provas reais.</li>
          </ul>
          <div className={styles.portalActions}>
            <Link className={`button ${styles.portalBtnDark}`} href="/analista">
              Entrar na Visão Empresa →
            </Link>
            <Link className={styles.portalSubLink} href="/blockchain">
              Blockchain &amp; .sol ↗
            </Link>
            <Link className={styles.portalSubLink} href="/evidencias">
              Provas ao vivo ↗
            </Link>
          </div>
        </article>
      </section>

      {/* Trust Strip */}
      <section className="site-width" style={{ paddingBottom: '1rem' }}>
        <div className={styles.trustRow}>
          <span className={styles.trustChip}>Sem cadastro ou login manual</span>
          <span className={styles.trustChip}>Dados 100% sintéticos</span>
          <span className={styles.trustChip}>Sem efeitos jurídicos ou financeiros reais</span>
          <span className={styles.trustChip}>Troque de visão a qualquer momento no topo (⇄)</span>
        </div>
      </section>

      {/* How the 3 Visions Connect */}
      <section className={`site-width ${styles.section}`} aria-labelledby="como-conecta">
        <div className={styles.sectionHeader}>
          <p className="eyebrow">Por que existem 3 visões</p>
          <h2 className={styles.sectionTitle} id="como-conecta" tabIndex={-1}>
            Como as três visões se conectam no mesmo caso
          </h2>
          <p className={`muted ${styles.sectionLead}`}>
            O Continuum é uma infraestrutura B2B2C: instituições financeiras contratam o sistema (SaaS/API) para atender titulares e herdeiros com segurança jurídica e operacional.
          </p>
        </div>

        <div className={styles.flowStrip}>
          <article className={styles.flowCard}>
            <span className={styles.stepPill}>1. Titular planeja</span>
            <h3>Organiza patrimônio e trava a regra</h3>
            <p>
              Augusto registra ativos, valida a legítima de 50% no Código Civil e mantém seu plano versionado. Ao comunicar o evento, a versão congela e nasce um convite sigiloso.
            </p>
          </article>
          <article className={styles.flowCard}>
            <span className={styles.stepPill}>2. Família comprova e confirma</span>
            <h3>Pedro descobre em sigilo; guardiões validam</h3>
            <p>
              Pedro comprova identidade sem ver valores antecipadamente. Dois guardiões distintos confirmam o fato (sem acesso ao patrimônio) ou suspendem se houver suspeita.
            </p>
          </article>
          <article className={styles.flowCard}>
            <span className={styles.stepPill}>3. Empresa audita e liquida</span>
            <h3>Documentos PT-BR/EN, políticas A/B/C e blockchain</h3>
            <p>
              A instituição confere documentos bilíngues, aplica a regra da jurisdição, ancora hashes sem PII na Testnet e libera Portabilidade (<code>DEMO-CC</code>) ou Resgate (<code>USD-T → BRL-T</code>) no Mercado 09.
            </p>
          </article>
        </div>
      </section>

      {/* Technology vs Law — Required by D-6 p. 17 */}
      <section className={`site-width ${styles.section}`} aria-labelledby="limites-lei">
        <div className={styles.sectionHeader}>
          <p className="eyebrow">Governança responsável · Guia D-6</p>
          <h2 className={styles.sectionTitle} id="limites-lei" tabIndex={-1}>
            O que a tecnologia resolve vs. o que depende da lei
          </h2>
        </div>

        <div className={styles.limitsGrid}>
          <article className={`${styles.limitsCard} ${styles.limitsTech}`}>
            <span className={styles.stepPill}>Camada tecnológica · Continuum</span>
            <h3>O que o sistema automatiza e prova</h3>
            <ul className={styles.limitsList}>
              <li><strong>Descoberta privada:</strong> convite de uso único sem expor patrimônio antes da prova de identidade (W3C VC) e conferência documental.</li>
              <li><strong>Dossiê bilíngue auditável:</strong> extração assistida PT-BR/EN com revisão humana lado a lado e fallback manual obrigatório.</li>
              <li><strong>Travas determinísticas:</strong> quórum de guardiões por pessoa distinta, legítima 50% (CC art. 1.846), proteção de menor (CC art. 1.690) e política declarativa (País C).</li>
              <li><strong>Ancoragem sem PII &amp; liquidação DvP:</strong> Merkle Root na Testnet (zero dados pessoais on-chain) e saída integrada ao Mercado 09 com allowlist KYC.</li>
            </ul>
          </article>

          <article className={`${styles.limitsCard} ${styles.limitsLaw}`}>
            <span className={styles.stepPill}>Camada jurídica · Instituições e Lei</span>
            <h3>O que continua dependendo da lei</h3>
            <ul className={styles.limitsList}>
              <li><strong>Inventário e registros públicos:</strong> transferência de imóveis no RGI, alteração societária na Junta Comercial (CC art. 1.028) e formal de partilha.</li>
              <li><strong>Autenticidade oficial:</strong> apostilamento de Haia, tradução juramentada e verificação registral definitiva junto ao cartório de origem.</li>
              <li><strong>Proteção judicial e conflitos:</strong> atuação do Ministério Público para menores (CPC art. 610), disputas judiciais, colação e validade testamentária.</li>
              <li><strong>Tributos e regulação:</strong> lançamento oficial do ITCMD estadual (CF art. 155) e licenciamento CVM/BACEN/SEC para custódia real.</li>
            </ul>
          </article>
        </div>

        <p className={styles.limitsWarning}>
          <strong>Por que rejeitamos transferência automática por inatividade (&ldquo;dead man&apos;s switch&rdquo;):</strong>{' '}
          um titular sem acesso pode estar apenas internado ou viajando, um herdeiro pode ser menor de idade ou pode haver disputa familiar. Por isso, o Continuum exige comunicação formal, conferência humana, quórum independente e permite <strong>revogação imediata pelo próprio titular</strong>.
        </p>
      </section>
    </main>
  );
}
