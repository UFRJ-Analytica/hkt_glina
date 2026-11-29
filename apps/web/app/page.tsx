import Link from 'next/link';
import DemoEntry from '../src/demo-entry';
import JourneyVisual from '../src/journey-visual';
import styles from './landing.module.css';

const perspectives = [
  { href: '/analista', label: 'Console institucional', detail: 'Confira documentos e compare as decisões dos casos A e B.' },
  { href: '/guardiao', label: 'Portal do guardião', detail: 'Confirme o evento sem acessar detalhes do patrimônio.' },
  { href: '/operacao', label: 'Operação Continuum', detail: 'Acompanhe pendências e falhas simuladas sem abrir documentos da família.' },
];

export default function Home() {
  return (
    <main className={styles.landing} id="conteudo" tabIndex={-1}>
      <section className={`site-width ${styles.hero}`} aria-labelledby="intro-title">
        <div className={styles.intro}>
          <p className="eyebrow">Planejamento sucessório internacional</p>
          <h1 id="intro-title">Um investimento no exterior. <em>Um legado para a família.</em></h1>
          <p className="lead">Pedro não sabia que era beneficiário. Acompanhe como ele recebe um convite privado, descobre a sua parte após a conferência e, se o caso for autorizado, chega a um recibo simulado.</p>
          <div className={styles.heroActions}>
            <a className={`button primary ${styles.heroAction}`} href="#roteiro">
              Acompanhar um caso <span aria-hidden="true">↓</span>
            </a>
            <a className={styles.textLink} href="#perspectivas">Explorar por perfil <span aria-hidden="true">↗</span></a>
          </div>
          <p className={`muted small ${styles.disclaimer}`}>Sem cadastro. Use apenas os dados fictícios da demo.</p>
        </div>
        <JourneyVisual />
      </section>

      <section className={`site-width ${styles.section}`} aria-labelledby="roteiro">
        <p className="eyebrow">Roteiro da demonstração</p>
        <h2 className={styles.sectionTitle} id="roteiro" tabIndex={-1}>Da divisão das cotas ao recibo</h2>
        <ol className={styles.steps}>
          <li>
            <span className={styles.stepNumber} aria-hidden="true">01</span>
            <h3>Comece pelo titular</h3>
            <p>Entre como Augusto, revise a divisão das cotas e comunique o evento para gerar o convite privado de uso único. Abra o link gerado em outra aba para acompanhar Pedro.</p>
            <DemoEntry />
          </li>
          <li>
            <span className={styles.stepNumber} aria-hidden="true">02</span>
            <h3>Confira antes de revelar</h3>
            <p>O convite não mostra valores. No console institucional, confira os documentos em português e o extrato em inglês. Só então Pedro pode ver sua própria parcela.</p>
            <Link className={styles.textLink} href="/analista">Abrir console institucional <span aria-hidden="true">↗</span></Link>
          </li>
          <li>
            <span className={styles.stepNumber} aria-hidden="true">03</span>
            <h3>Veja por que o caso avança ou para</h3>
            <p>Duas confirmações de guardiões não bastam para autorizar a operação. Compare o caso A com as pendências do B. Após a autorização, Pedro pode escolher entre portabilidade e resgate e emitir um recibo simulado.</p>
            <Link className={styles.textLink} href="/guardiao">Abrir portal do guardião <span aria-hidden="true">↗</span></Link>
          </li>
        </ol>
      </section>

      <nav className={`site-width ${styles.section}`} aria-labelledby="perspectivas">
        <p className="eyebrow">Modo livre</p>
        <h2 className={styles.sectionTitle} id="perspectivas" tabIndex={-1}>Explore por perfil</h2>
        <ul className={styles.profiles}>
          <li>
            <a href="#roteiro">
              <strong>Titular <span aria-hidden="true">↑</span></strong>
              <p>Revise o plano sucessório que dá início ao caso.</p>
            </a>
          </li>
          {perspectives.map(({ href, label, detail }) => (
            <li key={href}>
              <Link href={href}>
                <strong>{label} <span aria-hidden="true">↗</span></strong>
                <p>{detail}</p>
              </Link>
            </li>
          ))}
        </ul>
      </nav>
    </main>
  );
}
