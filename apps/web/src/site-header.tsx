'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useEffect, useRef, useState } from 'react';

type VisionKey = 'home' | 'titular' | 'familia' | 'empresa';

type NavLink = { href: string; label: string };

const VISION_CONFIG: Record<
  Exclude<VisionKey, 'home'>,
  {
    label: string;
    shortBadge: string;
    description: string;
    entryHref: string;
    pillClass: string;
    nav: NavLink[];
  }
> = {
  titular: {
    label: 'Titular (Patrimônio)',
    shortBadge: 'Visão: Titular',
    description: 'Cadastre bens, valide Legítima 50% + ITCMD e gerencie seu plano versionado.',
    entryHref: '/cofre',
    pillClass: 'vision-pill vision-pill-titular',
    nav: [
      { href: '/cofre', label: 'Meu Patrimônio' },
      { href: '/plano', label: 'Plano & Evento' },
    ],
  },
  familia: {
    label: 'Beneficiário & Guardião',
    shortBadge: 'Visão: Família',
    description: 'Descoberta privada sem vazamento, prova de identidade, recebimento e quórum 2/3.',
    entryHref: '/convite',
    pillClass: 'vision-pill vision-pill-familia',
    nav: [
      { href: '/convite', label: 'Meu Convite & Recebimento' },
      { href: '/guardiao', label: 'Portal do Guardião (2/3)' },
    ],
  },
  empresa: {
    label: 'Empresa & Tecnologia',
    shortBadge: 'Visão: Empresa & Tech',
    description: 'Análise documental PT-BR/EN, País C sem código, Mercado 09, Blockchain e Provas.',
    entryHref: '/analista',
    pillClass: 'vision-pill vision-pill-empresa',
    nav: [
      { href: '/analista', label: 'Fila de Casos' },
      { href: '/mercado', label: 'Regras & Mercado 09' },
      { href: '/blockchain', label: 'Blockchain & Contrato' },
      { href: '/operacao', label: 'Operação Zero-PII' },
      { href: '/evidencias', label: 'Provas ao Vivo' },
    ],
  },
};

function resolveVision(pathname: string): VisionKey {
  if (pathname === '/') return 'home';
  if (pathname.startsWith('/cofre') || pathname.startsWith('/plano')) return 'titular';
  if (pathname.startsWith('/convite') || pathname.startsWith('/guardiao')) return 'familia';
  return 'empresa';
}

export default function SiteHeader() {
  const pathname = usePathname() || '/';
  const vision = resolveVision(pathname);
  const [menuOpen, setMenuOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setMenuOpen(false);
  }, [pathname]);

  useEffect(() => {
    if (!menuOpen) return;
    function onDocClick(event: MouseEvent) {
      if (menuRef.current && !menuRef.current.contains(event.target as Node)) {
        setMenuOpen(false);
      }
    }
    function onKey(event: KeyboardEvent) {
      if (event.key === 'Escape') setMenuOpen(false);
    }
    document.addEventListener('mousedown', onDocClick);
    document.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('mousedown', onDocClick);
      document.removeEventListener('keydown', onKey);
    };
  }, [menuOpen]);

  const activeConfig = vision === 'home' ? null : VISION_CONFIG[vision];
  const shellClass =
    vision === 'empresa' ? 'site-width header-shell header-shell-enterprise' : 'site-width header-shell';

  return (
    <header className="site-header">
      <div className={shellClass}>
        <Link className="brand" href="/" aria-label="Continuum, escolher visão">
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

        {activeConfig ? (
          <nav className="site-nav" aria-label={`Navegação da ${activeConfig.label}`}>
            {activeConfig.nav.map(({ href, label }) => {
              const active = pathname.startsWith(href);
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
        ) : (
          <span className="muted small" style={{ fontWeight: 600 }}>
            Escolha sua visão abaixo · Dados 100% sintéticos
          </span>
        )}

        <div className="header-right" ref={menuRef}>
          {activeConfig ? (
            <>
              <span className={activeConfig.pillClass}>{activeConfig.shortBadge}</span>
              <button
                type="button"
                className="vision-switcher-btn"
                aria-expanded={menuOpen}
                aria-haspopup="menu"
                onClick={() => setMenuOpen(open => !open)}
              >
                ⇄ Trocar visão
              </button>
              {menuOpen && (
                <div className="vision-menu" role="menu" aria-label="Alternar visão da plataforma">
                  {(Object.keys(VISION_CONFIG) as Array<Exclude<VisionKey, 'home'>>).map(key => {
                    const item = VISION_CONFIG[key];
                    const isCurrent = key === vision;
                    return (
                      <Link
                        key={key}
                        href={item.entryHref}
                        role="menuitem"
                        className={isCurrent ? 'vision-menu-item vision-menu-item-active' : 'vision-menu-item'}
                        onClick={() => setMenuOpen(false)}
                      >
                        <strong>
                          {item.label} {isCurrent ? '· Atual' : '→'}
                        </strong>
                        <span>{item.description}</span>
                      </Link>
                    );
                  })}
                  <Link
                    href="/"
                    role="menuitem"
                    className="vision-menu-home"
                    onClick={() => setMenuOpen(false)}
                  >
                    ← Voltar à tela inicial de seleção
                  </Link>
                </div>
              )}
            </>
          ) : (
            <span className="badge badge-demo">
              <span className="demo-dot" aria-hidden="true" />
              Demo sintética
            </span>
          )}
        </div>
      </div>
    </header>
  );
}
