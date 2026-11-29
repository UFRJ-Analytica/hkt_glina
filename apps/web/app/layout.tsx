import type { Metadata } from 'next';
import type { ReactNode } from 'react';
import Link from 'next/link';
import './globals.css';

export const metadata: Metadata = {
  title: { default: 'Continuum — Planejamento sucessório', template: '%s | Continuum' },
  description: 'Demonstração de um plano sucessório para um investimento fictício no exterior.',
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="pt-BR">
      <body>
        <a className="skip-link" href="#conteudo">Pular para o conteúdo</a>
        <header className="site-header">
          <div className="site-width header-content">
            <Link className="brand" href="/" aria-label="Continuum, início">
              <svg viewBox="0 0 32 32" width="32" height="32" fill="none" aria-hidden="true">
                <rect width="32" height="32" rx="8" fill="currentColor" />
                <path d="M22 10a8.5 8.5 0 1 0 0 12M22 15a4 4 0 1 0 0 2" stroke="white" strokeWidth="1.6" strokeLinecap="round" />
              </svg>
              <span>Continuum</span>
            </Link>
            <span className="badge badge-demo">Ambiente de demonstração</span>
          </div>
        </header>
        {children}
        <footer className="site-footer">
          <div className="site-width footer-content"><strong>Continuum</strong><span>Dados fictícios · Sem efeitos jurídicos ou financeiros</span></div>
        </footer>
      </body>
    </html>
  );
}
