import styles from '../app/landing.module.css';

export default function JourneyVisual() {
  return (
    <figure className={styles.visual} aria-labelledby="visual-title">
      <div className={styles.visualGlow} aria-hidden="true" />
      <figcaption className={styles.visualHeader}>
        <div>
          <span className={styles.visualEyebrow}>Caso A · Prévia ilustrativa</span>
          <h2 id="visual-title">Patrimônio em trânsito</h2>
        </div>
        <span className={styles.visualLiveBadge}>Convite protegido</span>
      </figcaption>

      <div className={styles.assetCard}>
        <div className={styles.assetTop}>
          <div>
            <span className={styles.assetLabel}>Custódia internacional fictícia</span>
            <strong className={styles.assetValue}>1.000 <span>cotas</span></strong>
          </div>
          <span className={styles.assetRouteTag}>BR → Exterior → Família</span>
        </div>
        <div className={styles.splitBar} aria-hidden="true">
          <span className={styles.splitPrimary} />
          <span className={styles.splitSecondary} />
        </div>
        <div className={styles.splitLegend}>
          <span><i className={styles.legendDotPrimary} aria-hidden="true" /> Pedro · 60%</span>
          <span><i className={styles.legendDotSecondary} aria-hidden="true" /> Marina · 40%</span>
        </div>
      </div>

      <div className={styles.preview}>
        <div className={styles.previewHead}>
          <p className="eyebrow">A jornada de Pedro</p>
          <span className={styles.previewStepCount}>3 etapas</span>
        </div>
        <ol className={styles.milestones}>
          <li>
            <span aria-hidden="true">01</span>
            <p>
              <strong>Convite privado de uso único</strong>
              <small>Nenhum valor ou patrimônio é revelado antes da conferência</small>
            </p>
          </li>
          <li>
            <span aria-hidden="true">02</span>
            <p>
              <strong>Evidências em português e inglês</strong>
              <small>Revisão assistida com destaque no texto original antes da liberação</small>
            </p>
          </li>
          <li>
            <span aria-hidden="true">03</span>
            <p>
              <strong>Quórum 2/3, regra A/B e recibo simulado</strong>
              <small>Portabilidade ou resgate apenas após autorização do caso</small>
            </p>
          </li>
        </ol>
      </div>

      <ul className={styles.telemetryStrip} aria-label="Controles da demonstração">
        <li>PT-BR / EN</li>
        <li>2/3 Guardiões</li>
        <li>Zero PII em Ops</li>
        <li>Recibo simulado</li>
      </ul>
    </figure>
  );
}
