import styles from '../app/landing.module.css';

export default function JourneyVisual() {
  return (
    <figure className={styles.visual} aria-labelledby="visual-title">
      <figcaption>
        <span className={styles.visualEyebrow}>Caso A · Prévia ilustrativa</span>
        <h2 id="visual-title">Patrimônio em trânsito</h2>
      </figcaption>
      <svg className={styles.art} viewBox="0 0 520 440" preserveAspectRatio="xMidYMid slice" fill="none" aria-hidden="true" focusable="false">
        <g stroke="currentColor">
          <path d="M-70 161C124 161 135 69 290 69S429 208 603 208" />
          <path d="M-70 174C127 174 143 81 290 81S433 221 603 221" />
          <path d="M-70 187C130 187 151 93 290 93S437 234 603 234" />
          <path d="M-70 200C133 200 159 105 290 105S441 247 603 247" />
          <path d="M-70 213C136 213 167 117 290 117S445 260 603 260" />
          <path d="M-70 226C139 226 175 129 290 129S449 273 603 273" />
          <path d="M-70 239C142 239 183 141 290 141S453 286 603 286" />
          <path d="M-70 252C145 252 191 153 290 153S457 299 603 299" />
        </g>
      </svg>
      <ol className={styles.route} aria-label="Trajeto do investimento">
        <li>Plano no Brasil</li>
        <li>Custódia no exterior</li>
        <li>Família</li>
      </ol>
      <div className={styles.preview}>
        <p className="eyebrow">A jornada de Pedro</p>
        <ol className={styles.milestones}>
          <li><span aria-hidden="true">01</span><p><strong>Convite privado</strong><small>Sem valores antes da conferência</small></p></li>
          <li><span aria-hidden="true">02</span><p><strong>Evidências em português e inglês</strong><small>Conferência antes de mostrar só a parcela de Pedro</small></p></li>
          <li><span aria-hidden="true">03</span><p><strong>Decisão e recibo simulado</strong><small>Recibo somente após autorização e liquidação simulada</small></p></li>
        </ol>
      </div>
    </figure>
  );
}
