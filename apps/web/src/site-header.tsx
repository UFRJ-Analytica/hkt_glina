'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';

const NAV_ITEMS = [
  { href: '/', label: 'Início' },
  { href: '/cofre', label: 'Cofre & Testnet' },
  { href: '/plano', label: 'Titular' },
  { href: '/analista', label: 'Institucional' },
  { href: '/guardiao', label: 'Guardião' },
  { href: '/mercado', label: 'País C & Mercado 09' },
  { href: '/operacao', label: 'Operação' },
];

export default function SiteHeader() {
  const pathname = usePathname() || '/';

  return (
    <header className="site-header">
      <div className="site-width header-shell">
        <Link className="brand" href="/" aria-label="Continuum, início">
          <span className="brand-mark" aria-hidden="true">
            <svg viewBox="0 0 32 32" width="32" height="32" fill="none">
              <defs>
                <linearGradient id="continuum-mark" x1="2" y1="2" x2="30" y2="30" gradientUnits="userSpaceOnUse">
                  <stop stopColor="#5B46F6" />
                  <stop offset="1" stopColor="#AB9FF2" />
                </linearGradient>
              </defs>
              <rect width="32" height="32" rx="10" fill="url(#continuum-mark)" />
              <path
                d="M21.5 10.5a7.5 7.5 0 1 0 0 11M21.5 14.5a3.5 3.5 0 1 0 0 3"
                stroke="#FFFFFF"
                strokeWidth="2.1"
                strokeLinecap="round"
              />
            </svg>
          </span>
          <span className="brand-name">Continuum</span>
        </Link>

        <nav className="site-nav" aria-label="Navegação principal">
          {NAV_ITEMS.map(({ href, label }) => {
            const active = href === '/' ? pathname === '/' : pathname.startsWith(href);
            return (
              <Link
                key={href}
                href={href}
                className={active ? 'nav-pill nav-pill-active' : 'nav-pill'}
                aria-current={active ? 'page' : undefined}
              >
                {label}
              </Link>
            );
          })}
        </nav>

        <span className="badge badge-demo">
          <span className="demo-dot" aria-hidden="true" />
          Demo sintética
        </span>
      </div>
    </header>
  );
}
