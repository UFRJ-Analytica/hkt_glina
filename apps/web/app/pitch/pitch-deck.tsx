'use client';

import Link from 'next/link';
import { useCallback, useEffect, useState } from 'react';
import styles from './pitch.module.css';

const SLIDES = [
  { id: 0, short: '01 Problema', label: '01 · Problema & Desafio D-6' },
  { id: 1, short: '02 Solução', label: '02 · Solução & 3 Visões' },
  { id: 2, short: '03 Arquitetura', label: '03 · Arquitetura Completa' },
  { id: 3, short: '04 Diferenciais & Demo', label: '04 · Diferenciais & Demo' },
] as const;

function Flow3VisionsSvg() {
  return (
    <svg
      className={styles.svgDiagram}
      viewBox="0 0 1120 260"
      role="img"
      aria-label="Fluxo B2B2C entre as 3 visões do Continuum Succession"
    >
      <defs>
        <marker id="arrow-v" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#9b8bff" />
        </marker>
        <marker id="arrow-m" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#34d399" />
        </marker>
      </defs>

      {/* Visão 01: Titular */}
      <rect x="16" y="24" width="320" height="212" rx="18" fill="#171230" stroke="#7c67ff" strokeWidth="1.8" />
      <rect x="34" y="42" width="136" height="24" rx="12" fill="rgba(124,103,255,0.22)" />
      <text x="102" y="58" textAnchor="middle" fill="#c7bcff" fontSize="11" fontWeight="700" fontFamily="monospace">
        VISÃO 01 · TITULAR
      </text>
      <text x="34" y="92" fill="#ffffff" fontSize="19" fontWeight="800">
        Planeja e sela em vida
      </text>
      <text x="34" y="118" fill="#c7c0ec" fontSize="13">• Cadastra ativos, herdeiros e cotas (10.000 bps)</text>
      <text x="34" y="140" fill="#c7c0ec" fontSize="13">• Valida legítima 50%, VGBL, menor e ITCMD</text>
      <text x="34" y="162" fill="#c7c0ec" fontSize="13">• Gera revisão versionada + recibo Merkle</text>
      <rect x="34" y="186" width="284" height="32" rx="10" fill="rgba(255,255,255,0.05)" stroke="rgba(171,159,242,0.22)" />
      <text x="176" y="207" textAnchor="middle" fill="#a99cff" fontSize="12" fontWeight="700" fontFamily="monospace">
        /cofre · /plano (Cookie Titular)
      </text>

      {/* Arrow 1 -> 2 */}
      <line x1="338" y1="130" x2="394" y2="130" stroke="#9b8bff" strokeWidth="2.4" markerEnd="url(#arrow-v)" />
      <text x="366" y="114" textAnchor="middle" fill="#b7adff" fontSize="10.5" fontWeight="700" fontFamily="monospace">
        Evento +
      </text>
      <text x="366" y="150" textAnchor="middle" fill="#b7adff" fontSize="10.5" fontWeight="700" fontFamily="monospace">
        Token 1-uso
      </text>

      {/* Visão 02: Família */}
      <rect x="400" y="24" width="320" height="212" rx="18" fill="#112224" stroke="#34d399" strokeWidth="1.8" />
      <rect x="418" y="42" width="188" height="24" rx="12" fill="rgba(16,185,129,0.2)" />
      <text x="512" y="58" textAnchor="middle" fill="#6ee7b7" fontSize="11" fontWeight="700" fontFamily="monospace">
        VISÃO 02 · FAMÍLIA &amp; GUARDIÃO
      </text>
      <text x="418" y="92" fill="#ffffff" fontSize="19" fontWeight="800">
        Identidade e co-validação
      </text>
      <text x="418" y="118" fill="#c7e8dc" fontSize="13">• Convite privado com escopo mínimo</text>
      <text x="418" y="140" fill="#c7e8dc" fontSize="13">• Identidade sintética + credencial W3C VC v2</text>
      <text x="418" y="162" fill="#c7e8dc" fontSize="13">• Guardião confirma ou contesta (DISPUTED)</text>
      <rect x="418" y="186" width="284" height="32" rx="10" fill="rgba(255,255,255,0.05)" stroke="rgba(52,211,153,0.28)" />
      <text x="560" y="207" textAnchor="middle" fill="#6ee7b7" fontSize="12" fontWeight="700" fontFamily="monospace">
        /convite · /guardiao (Cookies isolados)
      </text>

      {/* Arrow 2 -> 3 */}
      <line x1="722" y1="130" x2="778" y2="130" stroke="#34d399" strokeWidth="2.4" markerEnd="url(#arrow-m)" />
      <text x="750" y="114" textAnchor="middle" fill="#6ee7b7" fontSize="10.5" fontWeight="700" fontFamily="monospace">
        Quórum
      </text>
      <text x="750" y="150" textAnchor="middle" fill="#6ee7b7" fontSize="10.5" fontWeight="700" fontFamily="monospace">
        2-de-2 + VC
      </text>

      {/* Visão 03: Empresa & Tecnologia */}
      <rect x="784" y="24" width="320" height="212" rx="18" fill="#17162b" stroke="#fbbf24" strokeWidth="1.8" />
      <rect x="802" y="42" width="188" height="24" rx="12" fill="rgba(245,158,11,0.2)" />
      <text x="896" y="58" textAnchor="middle" fill="#fcd34d" fontSize="11" fontWeight="700" fontFamily="monospace">
        VISÃO 03 · EMPRESA &amp; TECH
      </text>
      <text x="802" y="92" fill="#ffffff" fontSize="19" fontWeight="800">
        Compliance, Liquidação &amp; D-9
      </text>
      <text x="802" y="118" fill="#e5d9b8" fontSize="13">• Mesa IA (source_span) + Políticas A/B/C</text>
      <text x="802" y="140" fill="#e5d9b8" fontSize="13">• Portabilidade (DEMO-CC) ou Resgate (USD-T)</text>
      <text x="802" y="162" fill="#e5d9b8" fontSize="13">• Mercado FX DvP, Solidity e Provas ao vivo</text>
      <rect x="802" y="186" width="284" height="32" rx="10" fill="rgba(255,255,255,0.05)" stroke="rgba(251,191,36,0.3)" />
      <text x="944" y="207" textAnchor="middle" fill="#fcd34d" fontSize="11.5" fontWeight="700" fontFamily="monospace">
        /analista · /mercado · /blockchain · /evidencias
      </text>
    </svg>
  );
}

function FullArchitectureSvg() {
  return (
    <svg
      className={styles.svgDiagram}
      viewBox="0 0 1180 560"
      role="img"
      aria-label="Diagrama completo de arquitetura do Continuum Succession"
    >
      <defs>
        <marker id="a-violet" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#9b8bff" />
        </marker>
        <marker id="a-mint" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#34d399" />
        </marker>
        <marker id="a-amber" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#fbbf24" />
        </marker>
        <marker id="a-sky" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#38bdf8" />
        </marker>
      </defs>

      {/* Column Background Bands */}
      <rect x="14" y="14" width="246" height="532" rx="18" fill="rgba(124,103,255,0.06)" stroke="rgba(167,139,250,0.22)" strokeDasharray="4 4" />
      <text x="30" y="38" fill="#b7adff" fontSize="11.5" fontWeight="800" fontFamily="monospace">
        1. EDGE &amp; CLIENTE (3 VISÕES)
      </text>

      <rect x="284" y="14" width="286" height="532" rx="18" fill="rgba(16,185,129,0.06)" stroke="rgba(52,211,153,0.24)" strokeDasharray="4 4" />
      <text x="300" y="38" fill="#6ee7b7" fontSize="11.5" fontWeight="800" fontFamily="monospace">
        2. CORE API &amp; MOTOR DETERMINÍSTICO
      </text>

      <rect x="594" y="14" width="278" height="532" rx="18" fill="rgba(245,158,11,0.06)" stroke="rgba(251,191,36,0.24)" strokeDasharray="4 4" />
      <text x="610" y="38" fill="#fcd34d" fontSize="11.5" fontWeight="800" fontFamily="monospace">
        3. IA CONTROLADA (APOIO, NÃO DECISÃO)
      </text>

      <rect x="896" y="14" width="270" height="532" rx="18" fill="rgba(56,189,248,0.06)" stroke="rgba(56,189,248,0.26)" strokeDasharray="4 4" />
      <text x="912" y="38" fill="#7dd3fc" fontSize="11.5" fontWeight="800" fontFamily="monospace">
        4. DADOS, CRIPTOGRAFIA &amp; ON-CHAIN
      </text>

      {/* ==================== COL 1: EDGE & FRONTEND ==================== */}
      {/* AWS CloudFront + Caddy */}
      <rect x="28" y="56" width="218" height="92" rx="14" fill="#181333" stroke="#8b7aff" strokeWidth="1.5" />
      <text x="42" y="80" fill="#ffffff" fontSize="14" fontWeight="800">AWS CloudFront + Caddy</text>
      <text x="42" y="100" fill="#c7c0ec" fontSize="11.5">• HTTPS público (sem bloqueio firewall)</text>
      <text x="42" y="118" fill="#c7c0ec" fontSize="11.5">• Reverse proxy EC2 (Docker Compose)</text>
      <text x="42" y="136" fill="#a99cff" fontSize="10.5" fontFamily="monospace">d9ad1xtesengw.cloudfront.net</text>

      {/* Arrow CloudFront -> Next.js */}
      <line x1="137" y1="148" x2="137" y2="176" stroke="#9b8bff" strokeWidth="2" markerEnd="url(#a-violet)" />

      {/* Next.js 16 App */}
      <rect x="28" y="182" width="218" height="238" rx="14" fill="#181333" stroke="#8b7aff" strokeWidth="1.5" />
      <text x="42" y="206" fill="#ffffff" fontSize="14" fontWeight="800">Next.js 16 · React 19 · TS</text>
      <text x="42" y="224" fill="#a99cff" fontSize="10.5" fontFamily="monospace">Zod · Zero Sharp/LGPL</text>

      <rect x="40" y="238" width="194" height="48" rx="10" fill="rgba(124,103,255,0.16)" stroke="rgba(167,139,250,0.35)" />
      <text x="50" y="258" fill="#ffffff" fontSize="12" fontWeight="700">Visão 01 · Titular</text>
      <text x="50" y="275" fill="#d0c8ff" fontSize="10.5" fontFamily="monospace">/cofre · /plano</text>

      <rect x="40" y="296" width="194" height="48" rx="10" fill="rgba(16,185,129,0.14)" stroke="rgba(52,211,153,0.35)" />
      <text x="50" y="316" fill="#ffffff" fontSize="12" fontWeight="700">Visão 02 · Família</text>
      <text x="50" y="333" fill="#a7f3d0" fontSize="10.5" fontFamily="monospace">/convite · /guardiao</text>

      <rect x="40" y="354" width="194" height="54" rx="10" fill="rgba(245,158,11,0.14)" stroke="rgba(251,191,36,0.35)" />
      <text x="50" y="373" fill="#ffffff" fontSize="12" fontWeight="700">Visão 03 · Empresa &amp; Tech</text>
      <text x="50" y="389" fill="#fde68a" fontSize="10" fontFamily="monospace">/analista · /mercado · /blockchain</text>
      <text x="50" y="402" fill="#fde68a" fontSize="10" fontFamily="monospace">/operacao · /evidencias</text>

      {/* Isolated Session Box */}
      <rect x="28" y="438" width="218" height="92" rx="14" fill="#141129" stroke="rgba(167,139,250,0.35)" strokeWidth="1.3" />
      <text x="42" y="460" fill="#ffffff" fontSize="13" fontWeight="800">5 Cookies HttpOnly Isolados</text>
      <text x="42" y="480" fill="#c7c0ec" fontSize="11.2">• Sessões separadas por papel</text>
      <text x="42" y="498" fill="#c7c0ec" fontSize="11.2">• Reset por navegador (/demo/reset)</text>
      <text x="42" y="516" fill="#a99cff" fontSize="10.5" fontFamily="monospace">SameSite=Lax · Secure HTTPS</text>

      {/* ==================== COL 2: FASTAPI & DETERMINISTIC CORE ==================== */}
      {/* FastAPI Router */}
      <rect x="298" y="56" width="258" height="84" rx="14" fill="#102521" stroke="#34d399" strokeWidth="1.6" />
      <text x="312" y="79" fill="#ffffff" fontSize="14" fontWeight="800">FastAPI (Python 3.12)</text>
      <text x="312" y="99" fill="#b7ebd8" fontSize="11.5">• API REST tipada (Pydantic v2 + mypy)</text>
      <text x="312" y="117" fill="#b7ebd8" fontSize="11.5">• RBAC estrito + Anti-Replay / Idempotência</text>
      <text x="312" y="132" fill="#6ee7b7" fontSize="10.2" fontFamily="monospace">36 pacotes Python · 100% MIT/BSD/Apache</text>

      {/* Deterministic Legal & Policy Engine */}
      <rect x="298" y="158" width="258" height="176" rx="14" fill="#102521" stroke="#34d399" strokeWidth="1.6" />
      <text x="312" y="182" fill="#ffffff" fontSize="14" fontWeight="800">Motor Jurídico &amp; Políticas</text>
      <text x="312" y="200" fill="#6ee7b7" fontSize="10.5" fontFamily="monospace">100% determinístico · zero LLM</text>
      <text x="312" y="222" fill="#d1f4e7" fontSize="11.5">• Legítima 50% (CC arts. 1.789 / 1.845)</text>
      <text x="312" y="241" fill="#d1f4e7" fontSize="11.5">• Exclusão VGBL (CC 794) + Menor (CC 1.690)</text>
      <text x="312" y="260" fill="#d1f4e7" fontSize="11.5">• Simulador ITCMD progressivo (CF art. 155)</text>
      <text x="312" y="279" fill="#d1f4e7" fontSize="11.5">• Políticas A (Portab.) / B (Resgate) / C (Bloq.)</text>
      <text x="312" y="298" fill="#d1f4e7" fontSize="11.5">• Quórum 2-de-2 (Analista + Guardião)</text>
      <text x="312" y="317" fill="#6ee7b7" fontSize="11" fontWeight="700">• Janela de contestação + status DISPUTED</text>

      {/* Settlement + D-9 Bridge */}
      <rect x="298" y="352" width="258" height="178" rx="14" fill="#102521" stroke="#34d399" strokeWidth="1.6" />
      <text x="312" y="376" fill="#ffffff" fontSize="14" fontWeight="800">Liquidação &amp; Ponte D-9 (FX)</text>
      <text x="312" y="394" fill="#6ee7b7" fontSize="10.5" fontFamily="monospace">settlement.py · fx_market.py</text>
      <text x="312" y="416" fill="#d1f4e7" fontSize="11.5">• Portabilidade → credita cotas DEMO-CC</text>
      <text x="312" y="435" fill="#d1f4e7" fontSize="11.5">• Resgate → credita liquidez USD-T</text>
      <text x="312" y="454" fill="#d1f4e7" fontSize="11.5">• Mercado DvP com 4 travas obrigatórias:</text>
      <text x="322" y="472" fill="#a7f3d0" fontSize="10.8">1) Whitelist KYC · 2) Carência lockup</text>
      <text x="322" y="489" fill="#a7f3d0" fontSize="10.8">3) Limite concentração 40% · 4) Jurisdição</text>
      <text x="312" y="512" fill="#6ee7b7" fontSize="11" fontWeight="700">• Precificação aberta (spread 0,36% vs 4%)</text>

      {/* ==================== COL 3: CONTROLLED AI LAYER ==================== */}
      {/* Extraction Agent */}
      <rect x="608" y="56" width="250" height="196" rx="14" fill="#241c0e" stroke="#fbbf24" strokeWidth="1.6" />
      <text x="622" y="79" fill="#ffffff" fontSize="14" fontWeight="800">Agente Documental</text>
      <text x="622" y="97" fill="#fcd34d" fontSize="10.5" fontFamily="monospace">extraction.py · PT-BR &amp; EN</text>
      <text x="622" y="119" fill="#f3e5c2" fontSize="11.5">• Lê certidões PT-BR e extratos EN</text>
      <text x="622" y="138" fill="#f3e5c2" fontSize="11.5">• Gera resumo auxiliar em português</text>
      <text x="622" y="157" fill="#f3e5c2" fontSize="11.5">• Trava source_span literal + página</text>
      <text x="622" y="176" fill="#f3e5c2" fontSize="11.5">• Pydantic extra=&quot;forbid&quot; + needs_review=True</text>
      <text x="622" y="195" fill="#f3e5c2" fontSize="11.5">• Filtro anti-prompt-injection</text>
      <rect x="620" y="209" width="226" height="30" rx="8" fill="rgba(244,63,94,0.2)" stroke="rgba(251,113,133,0.45)" />
      <text x="733" y="228" textAnchor="middle" fill="#fecdd3" fontSize="10.8" fontWeight="700" fontFamily="monospace">
        Falha / Span inválido → MANUAL_FALLBACK
      </text>

      {/* Legal RAG + Policy Explainer */}
      <rect x="608" y="272" width="250" height="154" rx="14" fill="#241c0e" stroke="#fbbf24" strokeWidth="1.6" />
      <text x="622" y="295" fill="#ffffff" fontSize="14" fontWeight="800">RAG Jurídico &amp; Explicador</text>
      <text x="622" y="313" fill="#fcd34d" fontSize="10.5" fontFamily="monospace">vault.py · ai_explainer.py · llm.py</text>
      <text x="622" y="335" fill="#f3e5c2" fontSize="11.5">• Cita só artigos da base curada ctresb/leis</text>
      <text x="622" y="354" fill="#f3e5c2" fontSize="11.5">• Zero envio de PII para modelo externo</text>
      <text x="622" y="373" fill="#f3e5c2" fontSize="11.5">• Anthropic API em urllib.request (temp=0)</text>
      <text x="622" y="392" fill="#f3e5c2" fontSize="11.5">• Sem SDK externo + fallback determinístico</text>
      <text x="622" y="411" fill="#fcd34d" fontSize="10.8" fontWeight="700">• Nunca altera outcome A/B/C</text>

      {/* Hard AI Boundary Box */}
      <rect x="608" y="444" width="250" height="86" rx="14" fill="rgba(244,63,94,0.12)" stroke="#fb7185" strokeWidth="1.5" />
      <text x="622" y="467" fill="#fecdd3" fontSize="13" fontWeight="800">Limites Rígidos da IA</text>
      <text x="622" y="486" fill="#ffe4e6" fontSize="11.2">✗ Nunca aprova documento ou prova</text>
      <text x="622" y="503" fill="#ffe4e6" fontSize="11.2">✗ Nunca vota como guardião/analista</text>
      <text x="622" y="520" fill="#ffe4e6" fontSize="11.2">✗ Nunca executa dinheiro ou contrato</text>

      {/* ==================== COL 4: POSTGRES, MERKLE & SOLIDITY ==================== */}
      {/* Postgres 16 */}
      <rect x="910" y="56" width="242" height="148" rx="14" fill="#0e1e2e" stroke="#38bdf8" strokeWidth="1.6" />
      <text x="924" y="79" fill="#ffffff" fontSize="14" fontWeight="800">PostgreSQL 16 (pg8000)</text>
      <text x="924" y="97" fill="#7dd3fc" fontSize="10.5" fontFamily="monospace">SQLAlchemy 2 · 11 Alembic Migrations</text>
      <text x="924" y="119" fill="#cde8fa" fontSize="11.5">• SELECT FOR UPDATE (1 liquidação/caso)</text>
      <text x="924" y="138" fill="#cde8fa" fontSize="11.5">• Audit Trail encadeada (SHA-256)</text>
      <text x="924" y="157" fill="#cde8fa" fontSize="11.5">• Telemetria de IA + histórico de revisões</text>
      <text x="924" y="176" fill="#7dd3fc" fontSize="11" fontWeight="700">• 53 testes (concorrência multi-thread)</text>

      {/* Merkle & W3C VC */}
      <rect x="910" y="224" width="242" height="136" rx="14" fill="#0e1e2e" stroke="#38bdf8" strokeWidth="1.6" />
      <text x="924" y="247" fill="#ffffff" fontSize="14" fontWeight="800">Provas Merkle &amp; W3C VC</text>
      <text x="924" y="265" fill="#7dd3fc" fontSize="10.5" fontFamily="monospace">merkle.py · Zero PII on-chain</text>
      <text x="924" y="287" fill="#cde8fa" fontSize="11.5">• planRoot (versão do plano + bps)</text>
      <text x="924" y="306" fill="#cde8fa" fontSize="11.5">• legalCorpusRoot (base jurídica selada)</text>
      <text x="924" y="325" fill="#cde8fa" fontSize="11.5">• evidenceRoot + recibo verificável</text>
      <text x="924" y="344" fill="#7dd3fc" fontSize="11" fontWeight="700">• Credencial W3C VC v2 por beneficiário</text>

      {/* Solidity Smart Contract */}
      <rect x="910" y="380" width="242" height="150" rx="14" fill="#0e1e2e" stroke="#38bdf8" strokeWidth="1.6" />
      <text x="924" y="403" fill="#ffffff" fontSize="14" fontWeight="800">Smart Contract Solidity</text>
      <text x="924" y="421" fill="#7dd3fc" fontSize="10.2" fontFamily="monospace">ContinuumSuccessionVault.sol (MIT)</text>
      <text x="924" y="443" fill="#cde8fa" fontSize="11.5">• Ancora roots + quórum 2-de-2 on-chain</text>
      <text x="924" y="462" fill="#cde8fa" fontSize="11.5">• Janela de contestação auditável</text>
      <text x="924" y="481" fill="#cde8fa" fontSize="11.5">• Trava de menor com revert explícito:</text>
      <text x="924" y="500" fill="#fde68a" fontSize="9.8" fontFamily="monospace">MINOR_REPRESENTATIVE_REQUIRED</text>
      <text x="924" y="519" fill="#7dd3fc" fontSize="10.8" fontWeight="700">• Verificável ao vivo em /blockchain</text>

      {/* ==================== ARROWS BETWEEN COLUMNS ==================== */}
      {/* Next.js -> FastAPI */}
      <path d="M 246 250 L 270 250 L 270 98 L 296 98" fill="none" stroke="#9b8bff" strokeWidth="2.2" markerEnd="url(#a-violet)" />
      {/* FastAPI -> Motor */}
      <line x1="427" y1="140" x2="427" y2="156" stroke="#34d399" strokeWidth="2" markerEnd="url(#a-mint)" />
      {/* Motor -> Settlement */}
      <line x1="427" y1="334" x2="427" y2="350" stroke="#34d399" strokeWidth="2" markerEnd="url(#a-mint)" />

      {/* Motor <-> AI Extraction */}
      <path d="M 556 196 L 606 146" fill="none" stroke="#fbbf24" strokeWidth="2" markerEnd="url(#a-amber)" />
      <path d="M 608 182 L 558 224" fill="none" stroke="#fbbf24" strokeWidth="1.7" strokeDasharray="4 3" markerEnd="url(#a-amber)" />

      {/* Motor <-> AI RAG */}
      <path d="M 556 276 L 606 322" fill="none" stroke="#fbbf24" strokeWidth="2" markerEnd="url(#a-amber)" />

      {/* FastAPI -> Postgres (top route above AI) */}
      <path d="M 556 80 L 580 80 L 580 46 L 882 46 L 882 110 L 908 110" fill="none" stroke="#38bdf8" strokeWidth="2" markerEnd="url(#a-sky)" />

      {/* Settlement -> Postgres & Merkle & Solidity (bottom/side routing) */}
      <path d="M 556 420 L 582 420 L 582 540 L 884 540 L 884 292 L 908 292" fill="none" stroke="#38bdf8" strokeWidth="2" markerEnd="url(#a-sky)" />
      <path d="M 884 452 L 908 452" fill="none" stroke="#38bdf8" strokeWidth="2" markerEnd="url(#a-sky)" />

      {/* Postgres -> Merkle -> Solidity internal chain */}
      <line x1="1031" y1="204" x2="1031" y2="222" stroke="#38bdf8" strokeWidth="1.8" markerEnd="url(#a-sky)" />
      <line x1="1031" y1="360" x2="1031" y2="378" stroke="#38bdf8" strokeWidth="1.8" markerEnd="url(#a-sky)" />
    </svg>
  );
}

export default function PitchDeck() {
  const [activeSlide, setActiveSlide] = useState(0);
  const [scrollMode, setScrollMode] = useState(false);

  const goPrev = useCallback(() => {
    setActiveSlide(prev => Math.max(0, prev - 1));
  }, []);

  const goNext = useCallback(() => {
    setActiveSlide(prev => Math.min(SLIDES.length - 1, prev + 1));
  }, []);

  useEffect(() => {
    if (scrollMode) return;
    function handleKey(event: KeyboardEvent) {
      if (event.key === 'ArrowRight' || event.key === 'PageDown' || event.key === ' ') {
        event.preventDefault();
        goNext();
      } else if (event.key === 'ArrowLeft' || event.key === 'PageUp') {
        event.preventDefault();
        goPrev();
      } else if (event.key === '1') {
        setActiveSlide(0);
      } else if (event.key === '2') {
        setActiveSlide(1);
      } else if (event.key === '3') {
        setActiveSlide(2);
      } else if (event.key === '4') {
        setActiveSlide(3);
      }
    }
    window.addEventListener('keydown', handleKey);
    return () => window.removeEventListener('keydown', handleKey);
  }, [scrollMode, goNext, goPrev]);

  const showSlide = (idx: number) => scrollMode || activeSlide === idx;

  return (
    <div className={styles.deckRoot}>
      <header className={styles.topBar}>
        <Link href="/" className={styles.topBrand}>
          <span>Continuum Succession</span>
          <span className={styles.topBadge}>Desafio D-6 · Hacklab Glina 2026</span>
        </Link>

        {!scrollMode && (
          <nav className={styles.navTabs} aria-label="Slides da apresentação">
            {SLIDES.map(slide => (
              <button
                key={slide.id}
                type="button"
                className={
                  activeSlide === slide.id ? `${styles.tabBtn} ${styles.tabBtnActive}` : styles.tabBtn
                }
                onClick={() => setActiveSlide(slide.id)}
              >
                {slide.short}
              </button>
            ))}
          </nav>
        )}

        <div className={styles.topActions}>
          <button
            type="button"
            className={styles.modeBtn}
            onClick={() => setScrollMode(v => !v)}
          >
            {scrollMode ? 'Modo Slides' : 'Ver tudo corrido'}
          </button>
          <Link href="/" className={styles.demoCtaSmall}>
            Ir para Demo →
          </Link>
        </div>
      </header>

      <main className={styles.stage}>
        {/* SLIDE 01: PROBLEMA */}
        {showSlide(0) && (
          <section className={styles.slideCard} aria-label="Slide 1: Problema">
            <div className={styles.slideHeader}>
              <div>
                <div className={styles.kicker}>01 · O Problema e Por que Importa (Desafio D-6)</div>
                <h1 className={styles.slideTitle}>
                  Sucessão de ativos globais trava em papel, cartório e silêncio.
                </h1>
                <p className={styles.slideLead}>
                  Quem investe em cotas internacionais hoje deixa um problema jurídico e operacional para a família —
                  e o mercado ainda oscila entre burocracia analógica e atalhos ilegais.
                </p>
              </div>
              <span className={styles.slideCounter}>Slide 1 / 4</span>
            </div>

            <div className={styles.grid3}>
              <article className={`${styles.box} ${styles.boxRose}`}>
                <span className={`${styles.boxTag} ${styles.boxTagRose}`}>Dor 01 · Atrito Internacional</span>
                <h2 className={styles.boxTitle}>Inventário lento e bilíngue</h2>
                <p className={styles.boxText}>
                  Provar quem é herdeiro e cruzar certidões brasileiras com extratos de custodiantes no exterior leva
                  meses ou anos, com revisão manual sujeita a erro e custo alto.
                </p>
              </article>

              <article className={`${styles.box} ${styles.boxAmber}`}>
                <span className={`${styles.boxTag} ${styles.boxTagAmber}`}>Dor 02 · Silêncio e Atalhos Ilegais</span>
                <h2 className={styles.boxTitle}>Herdeiro no escuro e risco de Dead Man&apos;s Switch</h2>
                <p className={styles.boxText}>
                  Muitas vezes o beneficiário nem sabe que a cota existe. Por outro lado, transferir ativos por
                  inatividade (&quot;dead man&apos;s switch&quot;) viola o Direito sucessório e abre brecha para fraude.
                </p>
              </article>

              <article className={`${styles.box} ${styles.boxViolet}`}>
                <span className={styles.boxTag}>Dor 03 · Regras Fora do Ativo</span>
                <h2 className={styles.boxTitle}>Compliance e legítima desconectados</h2>
                <p className={styles.boxText}>
                  Legítima de 50% (Código Civil), isenção de VGBL, proteção de herdeiro menor (CC art. 1.690) e travas
                  de transferência no mercado secundário (D-9) ficam fora do sistema.
                </p>
              </article>
            </div>

            <div className={styles.highlightBanner}>
              <div>
                <strong>O que construímos no Continuum Succession:</strong>
                <span>
                  {' '}
                  um cartório digital B2B2C embutido na custódia de cotas tokenizadas, com verificação humana, regras
                  determinísticas, IA auditável e liquidação conectada ao mercado secundário (D-9).
                </span>
              </div>
            </div>
          </section>
        )}

        {/* SLIDE 02: SOLUÇÃO & 3 VISÕES */}
        {showSlide(1) && (
          <section className={styles.slideCard} aria-label="Slide 2: Solução">
            <div className={styles.slideHeader}>
              <div>
                <div className={styles.kicker}>02 · A Solução (Modelo B2B2C em 3 Visões)</div>
                <h1 className={styles.slideTitle}>
                  Cada papel vê exatamente o que precisa — sem misturar interface nem permissão.
                </h1>
                <p className={styles.slideLead}>
                  Separamos o produto em três jornadas isoladas por cookies HttpOnly, conectadas por provas
                  criptográficas e quórum humano 2-de-2.
                </p>
              </div>
              <span className={styles.slideCounter}>Slide 2 / 4</span>
            </div>

            <div className={styles.svgWrap}>
              <Flow3VisionsSvg />
            </div>

            <div className={styles.grid3}>
              <div className={styles.box}>
                <span className={styles.boxTag}>Por que separar?</span>
                <p className={styles.boxText}>
                  O titular precisa de clareza patrimonial e jurídica, não de hash Solidity. O beneficiário precisa de
                  acolhimento e privacidade. A empresa precisa de compliance, risco e auditoria.
                </p>
              </div>
              <div className={`${styles.box} ${styles.boxMint}`}>
                <span className={`${styles.boxTag} ${styles.boxTagMint}`}>Duas saídas reais</span>
                <p className={styles.boxText}>
                  <strong>Política A (Portabilidade):</strong> transfere cotas <span className="mono">DEMO-CC</span> ao
                  herdeiro. <strong>Política B (Resgate):</strong> liquida em <span className="mono">USD-T</span> com
                  ponte direta para o Mercado D-9.
                </p>
              </div>
              <div className={`${styles.box} ${styles.boxAmber}`}>
                <span className={`${styles.boxTag} ${styles.boxTagAmber}`}>Proteção contra fraude</span>
                <p className={styles.boxText}>
                  Nenhuma liberação ocorre sozinha: exige evento registrado, identidade verificada (W3C VC), aprovação
                  independente (Analista + Guardião) e janela de contestação sem bloqueio.
                </p>
              </div>
            </div>
          </section>
        )}

        {/* SLIDE 03: ARQUITETURA COMPLETA */}
        {showSlide(2) && (
          <section className={styles.slideCard} aria-label="Slide 3: Arquitetura Completa">
            <div className={styles.slideHeader}>
              <div>
                <div className={styles.kicker}>03 · Arquitetura Completa End-to-End</div>
                <h1 className={styles.slideTitle}>
                  Engenharia orientada a invariantes: banco transacional, IA com travas e prova verificável.
                </h1>
                <p className={styles.slideLead}>
                  Cada camada resolve um problema específico: PostgreSQL garante atomicidade, Python determinístico
                  decide regras legais, IA acelera leitura sem poder de aprovação, e Merkle + Solidity selam a auditoria.
                </p>
              </div>
              <span className={styles.slideCounter}>Slide 3 / 4</span>
            </div>

            <div className={styles.svgWrap}>
              <FullArchitectureSvg />
            </div>

            <div className={styles.legendRow}>
              <span className={styles.legendItem}>
                <span className={styles.legendDot} style={{ background: '#9b8bff' }} />
                HTTPS Edge + 3 Visões isoladas (Next.js 16)
              </span>
              <span className={styles.legendItem}>
                <span className={styles.legendDot} style={{ background: '#34d399' }} />
                Motor determinístico + Ponte D-9 (FastAPI)
              </span>
              <span className={styles.legendItem}>
                <span className={styles.legendDot} style={{ background: '#fbbf24' }} />
                IA controlada (source_span + fallback manual)
              </span>
              <span className={styles.legendItem}>
                <span className={styles.legendDot} style={{ background: '#38bdf8' }} />
                Postgres 16 + Merkle SHA-256 + Solidity (sem PII on-chain)
              </span>
            </div>
          </section>
        )}

        {/* SLIDE 04: DIFERENCIAIS & DEMO */}
        {showSlide(3) && (
          <section className={styles.slideCard} aria-label="Slide 4: Diferenciais e Demo">
            <div className={styles.slideHeader}>
              <div>
                <div className={styles.kicker}>04 · Diferenciais Técnicos &amp; Demonstração ao Vivo</div>
                <h1 className={styles.slideTitle}>
                  Tudo que está nos diagramas está rodando agora em HTTPS, sem login.
                </h1>
                <p className={styles.slideLead}>
                  Nível Médio + Nível Difícil completos, ponte real para o Desafio 09 e provas executáveis ao vivo no
                  navegador.
                </p>
              </div>
              <span className={styles.slideCounter}>Slide 4 / 4</span>
            </div>

            <div className={styles.metricsStrip}>
              <div className={styles.metricPill}>
                <strong>53 + 29</strong>
                <span>Testes automatizados (Backend Postgres 16 + Frontend)</span>
              </div>
              <div className={styles.metricPill}>
                <strong>0 Copyleft</strong>
                <span>36 pacotes Python + Next.js auditados (MIT/BSD/Apache)</span>
              </div>
              <div className={styles.metricPill}>
                <strong>D-6 + D-9</strong>
                <span>Sucessão integrada ao mercado secundário FX DvP</span>
              </div>
              <div className={styles.metricPill}>
                <strong>AWS HTTPS</strong>
                <span>CloudFront + EC2 + Caddy · zero instalação ou cadastro</span>
              </div>
            </div>

            <div className={styles.diffLayout}>
              <div className={styles.diffGrid}>
                <div className={styles.diffItem}>
                  <strong>1. Zero Dead Man&apos;s Switch</strong>
                  <p>
                    Respeita a lei: exige evento sucessório, identidade W3C VC, quórum 2-de-2 (Analista + Guardião) e
                    janela de contestação auditável.
                  </p>
                </div>
                <div className={styles.diffItem}>
                  <strong>2. IA com trava real de engenharia</strong>
                  <p>
                    source_span literal obrigatório, filtro anti-prompt-injection e simulação de falhas caindo para
                    MANUAL_FALLBACK em tempo real.
                  </p>
                </div>
                <div className={styles.diffItem}>
                  <strong>3. Motor Jurídico Brasileiro completo</strong>
                  <p>
                    Legítima 50% (CC), exclusão VGBL (art. 794), bloqueio de menor (CC 1.690 + revert Solidity) e
                    estimativa progressiva de ITCMD.
                  </p>
                </div>
                <div className={styles.diffItem}>
                  <strong>4. Ponte real para o Mercado D-9</strong>
                  <p>
                    Portabilidade (DEMO-CC) e Resgate (USD-T) creditam a carteira DvP com 4 regras de transferência e
                    tabela aberta de custos (0,36% vs 4%).
                  </p>
                </div>
                <div className={styles.diffItem}>
                  <strong>5. Blockchain sem teatro nem PII</strong>
                  <p>
                    Árvore de Merkle verificável + ContinuumSuccessionVault.sol com invariantes on-chain e dados
                    pessoais fora da cadeia (LGPD).
                  </p>
                </div>
                <div className={styles.diffItem}>
                  <strong>6. Concorrência provada em banco</strong>
                  <p>
                    SELECT FOR UPDATE impede liquidação dupla sob disparo paralelo + Audit Trail encadeada com SHA-256
                    verificável em /evidencias.
                  </p>
                </div>
              </div>

              <aside className={styles.demoPanel}>
                <div>
                  <div className={`${styles.boxTag} ${styles.boxTagMint}`}>Roteiro da Demo ao Vivo</div>
                  <h2 className={styles.boxTitle} style={{ marginTop: '0.25rem' }}>
                    Saltar direto para o sistema
                  </h2>
                </div>

                <ul className={styles.demoSteps}>
                  <li>
                    <Link href="/cofre" className={styles.demoStepLink}>
                      <span>1. Visão Titular · Cofre, Herdeiros e Legítima</span>
                      <span className={styles.demoStepPath}>/cofre</span>
                    </Link>
                  </li>
                  <li>
                    <Link href="/convite" className={styles.demoStepLink}>
                      <span>2. Visão Família · Convite 1-clique + W3C VC</span>
                      <span className={styles.demoStepPath}>/convite</span>
                    </Link>
                  </li>
                  <li>
                    <Link href="/analista" className={styles.demoStepLink}>
                      <span>3. Visão Empresa · IA, Políticas A/B/C e Liquidação</span>
                      <span className={styles.demoStepPath}>/analista</span>
                    </Link>
                  </li>
                  <li>
                    <Link href="/mercado" className={styles.demoStepLink}>
                      <span>4. Mercado D-9 · Carteira FX DvP e Preços</span>
                      <span className={styles.demoStepPath}>/mercado</span>
                    </Link>
                  </li>
                  <li>
                    <Link href="/blockchain" className={styles.demoStepLink}>
                      <span>5. Blockchain · Merkle + Solidity + Provas</span>
                      <span className={styles.demoStepPath}>/blockchain</span>
                    </Link>
                  </li>
                  <li>
                    <Link href="/evidencias" className={styles.demoStepLink}>
                      <span>6. Laboratório de Evidências (Probes ao vivo)</span>
                      <span className={styles.demoStepPath}>/evidencias</span>
                    </Link>
                  </li>
                </ul>

                <Link href="/" className={styles.demoBigBtn}>
                  ▶ Começar Demo pela Home (3 Visões) →
                </Link>
              </aside>
            </div>
          </section>
        )}
      </main>

      {!scrollMode && (
        <footer className={styles.bottomBar}>
          <span className={styles.hintText}>
            Atalhos: ← / → ou Espaço para avançar · Teclas 1–4 para pular slide
          </span>
          <div className={styles.pagerBtns}>
            <button
              type="button"
              className={styles.pagerBtn}
              onClick={goPrev}
              disabled={activeSlide === 0}
            >
              ← Anterior
            </button>
            {activeSlide < SLIDES.length - 1 ? (
              <button
                type="button"
                className={`${styles.pagerBtn} ${styles.pagerBtnPrimary}`}
                onClick={goNext}
              >
                Próximo slide →
              </button>
            ) : (
              <Link href="/" className={styles.demoCtaSmall}>
                Iniciar Demo →
              </Link>
            )}
          </div>
        </footer>
      )}
    </div>
  );
}
