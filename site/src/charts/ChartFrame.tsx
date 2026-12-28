import type { ReactNode } from 'react'
import { useNear } from '../lib/hooks'
import { type SeriesName, type SeriesOf, useSeries } from '../lib/series'

export interface Table {
  columns: string[]
  rows: (string | number)[][]
}

/** Cadre commun : titre, sous-titre, graphique et tableau des valeurs. */
export function ChartFrame({
  title,
  subtitle,
  table,
  children,
}: {
  title: string
  subtitle: string
  table?: Table | undefined
  children: ReactNode
}) {
  return (
    <figure className="frame">
      <figcaption>
        <span className="frame-title">{title}</span>
        <span className="frame-subtitle">{subtitle}</span>
      </figcaption>
      {children}
      {table && (
        <details className="frame-data">
          <summary>Voir les valeurs</summary>
          {/* oxlint-disable-next-line jsx-a11y/no-noninteractive-tabindex */}
          <div
            className="table-scroll"
            tabIndex={0}
            role="region"
            aria-label={`Valeurs : ${title}`}
          >
            <table>
              <thead>
                <tr>
                  {table.columns.map((column) => (
                    <th key={column} scope="col">
                      {column}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {table.rows.map(([first, ...cells]) => (
                  <tr key={first}>
                    <th scope="row">{first}</th>
                    {cells.map((cell, index) => (
                      <td key={table.columns[index + 1]}>{cell}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </details>
      )}
    </figure>
  )
}

/** Attend que le graphique approche de l'écran, puis que ses données soient arrivées. */
export function Deferred<const Names extends readonly SeriesName[]>({
  series,
  height,
  children,
}: {
  series: Names
  height: number
  children: (...data: SeriesOf<Names>) => ReactNode
}) {
  const [ref, near] = useNear<HTMLDivElement>()
  const result = useSeries(series, near)
  if (result.state === 'ready') return children(...result.data)
  return (
    <div ref={ref} className="frame frame-waiting" style={{ minHeight: height }}>
      <p>
        {result.state === 'failed'
          ? "Les données de ce graphique n'ont pas pu être chargées. Recharger la page peut suffire."
          : 'Chargement du graphique'}
      </p>
    </div>
  )
}
