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
          <p className="eyebrow">Roteiro da demonstração</p>
          <h2 className={styles.sectionTitle} id="roteiro" tabIndex={-1}>
            Da divisão das cotas ao recibo simulado
          </h2>
          <p className={`muted ${styles.sectionLead}`}>
            Três etapas conectadas que mostram privacidade antes da conferência, revisão assistida em dois idiomas e travas determinísticas de autorização.
          </p>
        </div>

        <ol className={styles.bentoSteps}>
          <li className={`${styles.bentoCard} ${styles.bentoDark}`}>
            <div className={styles.bentoTop}>
              <span className={styles.stepPillDark} aria-hidden="true">01 · Titular</span>
              <span className={styles.monoChipDark}>/plano</span>
            </div>
            <h3>Comece pelo titular</h3>
            <p>
              Entre como Augusto, revise a divisão versionada das cotas e comunique o evento para gerar o convite privado de uso único. Abra o link em outra aba para acompanhar Pedro.
            </p>
            <div className={styles.darkCtaWrap}>
              <DemoEntry />
            </div>
          </li>

          <li className={`${styles.bentoCard} ${styles.bentoLavender}`}>
            <div className={styles.bentoTop}>
              <span className={styles.stepPill} aria-hidden="true">02 · Conferência</span>
              <span className={styles.monoChip}>PT-BR + EN</span>
            </div>
            <h3>Confira antes de revelar</h3>
            <p>
              O convite inicial não mostra valores. No console institucional, valide a certidão em português e o extrato em inglês lado a lado. Só depois Pedro vê a própria parcela.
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
              <span className={styles.stepPill} aria-hidden="true">03 · Governança</span>
              <span className={styles.monoChip}>Caso A vs B</span>
            </div>
            <h3>Veja por que o caso avança ou para</h3>
            <p>
              Duas confirmações de guardiões não bastam sozinhas. Compare o caso A autorizado com as pendências do B. Após a liberação, Pedro escolhe portabilidade ou resgate e emite o recibo simulado.
            </p>
            <div className={styles.quorumVisual} aria-hidden="true">
              <span className={styles.quorumDotDone} />
              <span className={styles.quorumDotDone} />
              <span className={styles.quorumDotPending} />
              <small>Quórum 2 de 3 · Regra determinística</small>
            </div>
            <Link className={styles.cardLink} href="/guardiao">
              Abrir portal do guardião <span aria-hidden="true">↗</span>
            </Link>
          </li>
        </ol>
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
