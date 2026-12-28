import { scaleBand, scaleLinear } from 'd3-scale'
import { area, line } from 'd3-shape'
import { summary } from '../lib/content'
import { integer, millions, signedPercent } from '../lib/format'
import { useWidth } from '../lib/hooks'
import type { MarketSeries } from '../lib/series'
import { ChartFrame } from './ChartFrame'
import { CursorArea, TooltipRows, useCursor } from './cursor'
import { ACCENT, DOWN, UP } from './palette'

const TOP = 26
const LEVEL = 250 // bas de la courbe
const BARS = 316 // axe des variations
const HEIGHT = 392
const BREAK = 10 // sur petit écran, seules les variations d'au moins 10 % sont écrites

/** Volume annuel, moyennes avant et depuis 2020, et variation d'une année à l'autre. */
export function MarketChart({ data }: { data: MarketSeries }) {
  const { annees: years, volumes, variations_pct: changes } = data
  const [ref, width] = useWidth<HTMLDivElement>()
  const cursor = useCursor(years.length)
  const x = scaleBand<number>()
    .domain(years)
    .range([34, Math.max(35, width)])
    .paddingInner(0.3)
  const y = scaleLinear().domain([0, 2_500_000]).range([LEVEL, TOP])
  const bar = scaleLinear()
    .domain([-26, 26])
    .range([BARS + 34, BARS - 34])
  const center = (i: number) => (x(years[i]!) ?? 0) + x.bandwidth() / 2
  const path = line<number>()
    .x((_, i) => center(i))
    .y((value) => y(value))(volumes)
  const fill = area<number>()
    .x((_, i) => center(i))
    .y0(LEVEL)
    .y1((value) => y(value))(volumes)
  const wide = width > 640
  const split = years.indexOf(2020)
  const marked = [split - 1, years.length - 1] // les deux années comparées dans le texte
  const averages = [
    { from: 0, to: split - 1, value: summary.marche.moyenne_avant },
    { from: split, to: years.length - 1, value: summary.marche.moyenne_apres },
  ]
  const change = (i: number) => (changes[i] == null ? 'sans objet' : signedPercent(changes[i]!))

  return (
    <ChartFrame
      title="Voitures neuves immatriculées par an"
      subtitle="Traits gris : moyennes 2011-2019 et 2020-2025. En bas : variation sur un an"
      table={{
        columns: ['Année', 'Immatriculations', 'Variation sur un an'],
        rows: years.map((year, i) => [year, integer(volumes[i]!), change(i)]),
      }}
    >
      <div ref={ref}>
        <CursorArea
          cursor={cursor}
          label="Immatriculations par année"
          width={width}
          height={HEIGHT}
          positions={center}
          locate={(px) => Math.round((px - center(0)) / (x.step() || 1))}
          describe={(i) =>
            `${years[i]} : ${integer(volumes[i]!)} voitures, variation sur un an : ${change(i)}`
          }
          tooltip={(i) => (
            <TooltipRows
              title={String(years[i])}
              rows={[
                { label: 'Immatriculations', value: integer(volumes[i]!) },
                { label: 'Sur un an', value: change(i) },
              ]}
            />
          )}
        >
          {width > 0 && (
            <svg width={width} height={HEIGHT} aria-hidden>
              {[0, 1_000_000, 2_000_000].map((value) => (
                <g key={value} className="grid">
                  <line x1={0} x2={width} y1={y(value)} y2={y(value)} />
                  <text x={0} y={y(value) - 5}>
                    {millions(value)}
                  </text>
                </g>
              ))}
              <path d={fill ?? ''} fill="var(--plate-blue)" opacity={0.06} />
              {averages.map(({ from, to, value }) => (
                <g key={from} className="average">
                  <line
                    x1={center(from) - x.bandwidth() / 2}
                    x2={center(to) + x.bandwidth() / 2}
                    y1={y(value)}
                    y2={y(value)}
                  />
                  <text
                    x={from ? center(from) - x.bandwidth() / 2 : center(to) + x.bandwidth() / 2}
                    y={y(value) + (from ? 44 : 20)}
                    textAnchor={from ? 'start' : 'end'}
                  >
                    {wide ? `Moyenne ${integer(value)}` : `Moy. ${millions(value)}`}
                  </text>
                </g>
              ))}
              {cursor.index !== null && (
                <line
                  className="cursor"
                  x1={center(cursor.index)}
                  x2={center(cursor.index)}
                  y1={TOP}
                  y2={BARS + 34}
                />
              )}
              <path className="line" d={path ?? ''} stroke="var(--plate-blue)" />
              {volumes.map((value, i) => (
                <circle
                  key={years[i]}
                  className="dot"
                  cx={center(i)}
                  cy={y(value)}
                  r={marked.includes(i) || cursor.index === i ? 6 : 3.5}
                  fill={marked.includes(i) ? ACCENT : 'var(--plate-blue)'}
                />
              ))}
              {marked.map((i) => (
                <text
                  key={i}
                  className="mark"
                  x={i === split - 1 ? center(i) : width}
                  y={y(volumes[i]!) + (i === split - 1 ? -13 : 25)}
                  style={{ textAnchor: i === split - 1 ? 'middle' : 'end' }}
                >
                  {integer(volumes[i]!)}
                </text>
              ))}
              <line className="zero" x1={0} x2={width} y1={BARS} y2={BARS} />
              {changes.map((value, i) =>
                value === null ? null : (
                  <g
                    key={years[i]}
                    opacity={cursor.index === null || cursor.index === i ? 1 : 0.45}
                  >
                    <rect
                      x={x(years[i]!)}
                      width={x.bandwidth()}
                      y={Math.min(BARS, bar(value))}
                      height={Math.max(1, Math.abs(bar(value) - BARS))}
                      fill={value < 0 ? DOWN : UP}
                    />
                    {(wide || Math.abs(value) >= BREAK) && (
                      <text
                        className="value"
                        x={center(i)}
                        y={value < 0 ? bar(value) + 15 : bar(value) - 6}
                      >
                        {signedPercent(value, wide ? 1 : 0)}
                      </text>
                    )}
                  </g>
                ),
              )}
              {years.map(
                (year, i) =>
                  (wide || (years.length - 1 - i) % 2 === 0) && (
                    <text key={year} className="axis" x={center(i)} y={HEIGHT - 4}>
                      {wide ? year : `’${String(year).slice(2)}`}
                    </text>
                  ),
              )}
            </svg>
          )}
        </CursorArea>
      </div>
    </ChartFrame>
  )
}
