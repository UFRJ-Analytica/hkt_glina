import Link from 'next/link';
import DemoEntry from '../src/demo-entry';

export default function Home() {
  return (
    <main className="site-width landing" id="conteudo" tabIndex={-1}>
      <section className="intro" aria-labelledby="intro-title">
        <p className="eyebrow">Planejamento sucessório</p>
        <h1 id="intro-title">Defina como distribuir seu investimento.</h1>
        <p className="lead">Como titular, você define a divisão das cotas fictícias no exterior; após o evento, o beneficiário recebe um convite privado e o analista confere as evidências antes de liberar a parcela.</p>
        <DemoEntry />
        <div className="secondary-entry actions">
          <Link className="button secondary" href="/analista">
            Console institucional (A/B) <span aria-hidden="true">→</span>
          </Link>
          <Link className="button secondary" href="/guardiao">
            Portal do guardião (2 de 3) <span aria-hidden="true">→</span>
          </Link>
          <Link className="button secondary" href="/operacao">
            Operação Continuum <span aria-hidden="true">→</span>
          </Link>
        </div>
        <p className="muted small">Não precisa de cadastro. Não informe dados pessoais.</p>
      </section>
      <aside className="journey" aria-labelledby="journey-title">
        <p className="eyebrow">Roteiro da demonstração</p>
        <h2 id="journey-title">Jornada ponta a ponta</h2>
        <ol>
          <li><span aria-hidden="true">01</span><div><strong>Ative o plano e comunique o evento</strong><p>Ajuste a divisão como titular, compare versões e gere o convite privado de uso único.</p></div></li>
          <li><span aria-hidden="true">02</span><div><strong>Convite privado e conferência PT-BR/EN</strong><p>Pedro abre o convite sem ver valores; o analista confere os 3 documentos ao lado do original e libera apenas a parcela de Pedro.</p></div></li>
          <li><span aria-hidden="true">03</span><div><strong>Guardiões confirmam 2 de 3</strong><p>Pessoas distintas confirmam sobre o snapshot ativo sem acesso a detalhes patrimoniais; quórum não equivale a autorização.</p></div></li>
        </ol>
      </aside>
    </main>
  );
}
