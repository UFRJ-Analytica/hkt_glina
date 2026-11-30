import Link from 'next/link';
import DemoEntry from '../src/demo-entry';
import JourneyVisual from '../src/journey-visual';
import styles from './landing.module.css';

const perspectives = [
  {
    href: '/analista',
    tag: '/analista',
    badge: 'PT-BR · EN',
    label: 'Console institucional',
    detail: 'Confira documentos lado a lado, destaque trechos extraídos e compare as decisões dos casos A e B.',
    tone: 'lavender',
  },
  {
    href: '/guardiao',
    tag: '/guardiao',
    badge: 'Quórum 2/3',
    label: 'Portal do guardião',
    detail: 'Confirme o evento sucessório por pessoas distintas sem acessar valores ou detalhes do patrimônio.',
    tone: 'white',
  },
  {
    href: '/operacao',
    tag: '/operacao',
    badge: 'Zero PII',
    label: 'Operação Continuum',
    detail: 'Monitore fila de exceções, regras A/B e fallback manual sem abrir documentos privados da família.',
    tone: 'mint',
  },
] as const;

export default function Home() {
  return (
    <main className={styles.landing} id="conteudo" tabIndex={-1}>
      <section className={`site-width ${styles.hero}`} aria-labelledby="intro-title">
        <div className={styles.intro}>
          <span className={styles.heroPill}>
            <span className={styles.heroPillDot} aria-hidden="true" />
            Planejamento sucessório internacional
          </span>
          <h1 id="intro-title">
            Um investimento no exterior.{' '}
            <span className={styles.gradientText}>Um legado para a família.</span>
          </h1>
          <p className="lead">
            Pedro não sabia que era beneficiário. Acompanhe como ele recebe um convite privado de uso único, descobre apenas a sua parcela após a conferência documental e chega a um recibo simulado.
          </p>
          <div className={styles.heroActions}>
            <Link className={`button primary ${styles.heroPrimary}`} href="/cofre">
              Abrir Cofre Multi-Ativo &amp; Testnet <span aria-hidden="true">→</span>
            </Link>
            <a className={`button secondary ${styles.heroSecondary}`} href="#roteiro">
              Roteiro guiado <span aria-hidden="true">↓</span>
            </a>
          </div>
          <div className={styles.trustRow}>
            <span className={styles.trustChip}>Sem cadastro</span>
            <span className={styles.trustChip}>Dados 100% fictícios</span>
            <span className={styles.trustChip}>Sem efeitos jurídicos ou financeiros</span>
          </div>
        </div>
        <JourneyVisual />
      </section>

      <section className={`site-width ${styles.section}`} aria-labelledby="roteiro">
        <div className={styles.sectionHeader}>
          <p className="eyebrow">Roteiro guiado · 4 etapas conectadas</p>
          <h2 className={styles.sectionTitle} id="roteiro" tabIndex={-1}>
            Do cofre multi-ativo ao recibo no Mercado 09
          </h2>
          <p className={`muted ${styles.sectionLead}`}>
            Siga o fluxo completo sem login: valide a legítima no cofre, envie o convite privado com prova de identidade, teste A/B/C com guardiões e liquide no Mercado 09.
          </p>
        </div>

        <ol className={styles.bentoSteps}>
          <li className={`${styles.bentoCard} ${styles.bentoDark}`}>
            <div className={styles.bentoTop}>
              <span className={styles.stepPillDark} aria-hidden="true">01 · Titular &amp; Cofre</span>
              <span className={styles.monoChipDark}>/cofre · /plano</span>
            </div>
            <h3>Organize ativos e abra o evento</h3>
            <p>
              Cadastre 7 classes de ativos e herdeiros (inclusive menor de idade) com trava da legítima 50% e estimativa ITCMD. Depois, em Augusto, gere o convite privado de uso único para Pedro.
            </p>
            <div className={styles.darkCtaWrap}>
              <DemoEntry />
            </div>
          </li>

          <li className={`${styles.bentoCard} ${styles.bentoLavender}`}>
            <div className={styles.bentoTop}>
              <span className={styles.stepPill} aria-hidden="true">02 · Identidade &amp; Conferência</span>
              <span className={styles.monoChip}>W3C VC · PT-BR + EN</span>
            </div>
            <h3>Confira antes de revelar</h3>
            <p>
              Pedro passa pela prova de identidade simulada (liveness sem câmera + W3C VC v2) sem ver valores. No console institucional, valide documentos PT-BR e EN lado a lado antes de liberar a parcela.
            </p>
            <div className={styles.miniPreviewPills} aria-hidden="true">
              <span>certidao_obito_pt_br.txt</span>
              <span>custodian_statement_en.txt</span>
            </div>
            <Link className={styles.cardLink} href="/analista">
              Abrir console institucional <span aria-hidden="true">↗</span>
            </Link>
          </li>

          <li className={`${styles.bentoCard} ${styles.bentoLight}`}>
            <div className={styles.bentoTop}>
              <span className={styles.stepPill} aria-hidden="true">03 · Governança &amp; Saída 09</span>
              <span className={styles.monoChip}>A vs B vs C · DvP</span>
            </div>
            <h3>Prove travas, País C e Mercado 09</h3>
            <p>
              Confirme 2/3 guardiões distintos, teste bloqueio de menor, revogação pelo titular e a nova Jurisdição C sem código. Na liquidação, escolha portabilidade (<code>DEMO-CC</code>) ou resgate (<code>USD-T → BRL-T</code>) com regra econômica aberta.
            </p>
            <div className={styles.quorumVisual} aria-hidden="true">
              <span className={styles.quorumDotDone} />
              <span className={styles.quorumDotDone} />
              <span className={styles.quorumDotPending} />
              <small>Quórum 2/3 · País C · Mercado 09</small>
            </div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem' }}>
              <Link className={styles.cardLink} href="/guardiao">
                Guardião <span aria-hidden="true">↗</span>
              </Link>
              <Link className={styles.cardLink} href="/mercado">
                País C &amp; Mercado 09 <span aria-hidden="true">↗</span>
              </Link>
            </div>
          </li>
        </ol>
      </section>

      <section className={`site-width ${styles.section}`} aria-labelledby="limites-lei">
        <div className={styles.sectionHeader}>
          <p className="eyebrow">Governança responsável · Guia D-6</p>
          <h2 className={styles.sectionTitle} id="limites-lei" tabIndex={-1}>
            O que a tecnologia resolve vs. o que depende da lei
          </h2>
          <p className={`muted ${styles.sectionLead}`}>
            Transparência jurídica e operacional: o software elimina o caos documental e preserva privacidade, mas nunca atropela cartório, juiz ou a vontade do titular.
          </p>
        </div>

        <div className={styles.limitsGrid}>
          <article className={`${styles.limitsCard} ${styles.limitsTech}`}>
            <span className={styles.stepPill}>Camada tecnológica · Continuum</span>
            <h3>O que o sistema automatiza e prova</h3>
            <ul className={styles.limitsList}>
              <li><strong>Descoberta privada:</strong> convite de uso único sem expor patrimônio antes da prova de identidade (W3C VC) e conferência documental.</li>
              <li><strong>Dossiê bilíngue auditável:</strong> extração assistida PT-BR/EN com revisão humana lado a lado e fallback manual obrigatório.</li>
              <li><strong>Travas determinísticas:</strong> quórum de guardiões por pessoa distinta, cálculo da legítima 50% (CC art. 1.846), proteção de menor (CC art. 1.690) e política declarativa (País C).</li>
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
              <li><strong>Tributos e regulação:</strong> lançamento oficial e recolhimento do ITCMD estadual (CF art. 155) e licenciamento CVM/BACEN/SEC para custódia real.</li>
            </ul>
          </article>
        </div>

        <p className={styles.limitsWarning}>
          <strong>Por que rejeitamos transferência automática por inatividade (&ldquo;dead man&apos;s switch&rdquo;):</strong>{' '}
          um titular sem acesso pode estar apenas internado ou viajando, um herdeiro pode ser menor de idade ou pode haver disputa familiar. Por isso, o Continuum exige comunicação formal, conferência humana, quórum independente e permite <strong>revogação imediata pelo próprio titular</strong>.
        </p>
      </section>

      <nav className={`site-width ${styles.section}`} aria-labelledby="perspectivas">
        <div className={styles.sectionHeader}>
          <p className="eyebrow">Modo livre · Perfis e consoles</p>
          <h2 className={styles.sectionTitle} id="perspectivas" tabIndex={-1}>
            Explore cada perspectiva do ecossistema
          </h2>
        </div>

        <ul className={styles.profiles}>
          <li>
            <a className={`${styles.profileCard} ${styles.profileToneViolet}`} href="#roteiro">
              <div className={styles.profileTop}>
                <span className={styles.profileBadge}>Versões · Convite</span>
                <span className={styles.profileRoute}>/plano</span>
              </div>
              <strong>
                Titular <span aria-hidden="true">↑</span>
              </strong>
              <p>Revise a divisão de cotas, compare versões imutáveis e inicie a jornada do caso.</p>
            </a>
          </li>
          {perspectives.map(({ href, tag, badge, label, detail, tone }) => (
            <li key={href}>
              <Link
                className={`${styles.profileCard} ${
                  tone === 'lavender'
                    ? styles.profileToneLavender
                    : tone === 'mint'
                      ? styles.profileToneMint
                      : styles.profileToneWhite
                }`}
                href={href}
              >
                <div className={styles.profileTop}>
                  <span className={styles.profileBadge}>{badge}</span>
                  <span className={styles.profileRoute}>{tag}</span>
                </div>
                <strong>
                  {label} <span aria-hidden="true">↗</span>
                </strong>
                <p>{detail}</p>
              </Link>
            </li>
          ))}
        </ul>
      </nav>
    </main>
  );
}
