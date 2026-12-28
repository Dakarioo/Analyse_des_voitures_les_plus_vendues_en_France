import type { ReactNode } from 'react'

/** Un constat : titre, chiffre, interprétation, puis période, source et réserve. */
export function Finding({
  id,
  title,
  rubric,
  figure,
  label,
  period,
  source,
  caution,
  children,
  chart,
  wide = false,
  level: Heading = 'h3',
}: {
  id: string
  title: string
  rubric?: string
  figure: string
  label: string
  period: string
  source: string
  caution: ReactNode
  children: ReactNode
  chart: ReactNode
  wide?: boolean
  level?: 'h3' | 'h4'
}) {
  return (
    <article
      id={id}
      className={`finding${wide ? ' finding-wide' : ''}`}
      aria-labelledby={`${id}-t`}
    >
      <div className="finding-text">
        <div>
          {rubric && <p className="kicker">Constat {rubric}</p>}
          <Heading id={`${id}-t`}>{title}</Heading>
        </div>
        <p className="figure">
          <strong>{figure}</strong> <span>{label}</span>
        </p>
        <div className="finding-body">{children}</div>
        <dl className="finding-meta">
          <div>
            <dt>Période</dt>
            <dd>{period}</dd>
          </div>
          <div>
            <dt>Source</dt>
            <dd>{source}</dd>
          </div>
          <div>
            <dt>Réserve</dt>
            <dd>{caution}</dd>
          </div>
        </dl>
      </div>
      <div className="finding-chart">{chart}</div>
    </article>
  )
}
