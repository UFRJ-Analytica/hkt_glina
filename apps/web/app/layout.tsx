import type { Metadata } from 'next';
import type { ReactNode } from 'react';
import { JetBrains_Mono, Plus_Jakarta_Sans } from 'next/font/google';
import SiteHeader from '../src/site-header';
import './globals.css';

const plusJakartaSans = Plus_Jakarta_Sans({
  subsets: ['latin'],
  weight: ['400', '500', '600', '700', '800'],
  variable: '--font-sans',
  display: 'swap',
});

const jetBrainsMono = JetBrains_Mono({
  subsets: ['latin'],
  weight: ['400', '500', '600'],
  variable: '--font-mono',
  display: 'swap',
});

export const metadata: Metadata = {
  title: { default: 'Continuum — Planejamento sucessório', template: '%s | Continuum' },
  description: 'Demonstração de um plano sucessório para um investimento fictício no exterior.',
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="pt-BR" className={`${plusJakartaSans.variable} ${jetBrainsMono.variable}`}>
      <body>
        <a className="skip-link" href="#conteudo">Pular para o conteúdo</a>
        <SiteHeader />
        {children}
        <footer className="site-footer">
          <div className="site-width footer-content">
            <div className="footer-brand">
              <strong>Continuum</strong>
              <span className="footer-tag">Cartório Digital · MVP</span>
            </div>
            <span>Dados 100% fictícios · Sem efeitos jurídicos ou financeiros</span>
          </div>
        </footer>
      </body>
    </html>
  );
}
