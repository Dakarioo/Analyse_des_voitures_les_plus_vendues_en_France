import { scaleBand, scaleLinear } from 'd3-scale'
import { integer, signedPercent } from '../lib/format'
import { useWidth } from '../lib/hooks'
import type { MarketSeries } from '../lib/series'
import { ChartFrame } from './ChartFrame'
import { CursorArea, TooltipRows, useCursor } from './cursor'
import { ACCENT } from './palette'

const HEIGHT = 300
const BASE = HEIGHT - 28
const LEFT = 58
const PAST = '#a9b7c6'
const SHORT = 'janv. févr. mars avril mai juin juil. août sept. oct. nov. déc.'.split(' ')

/** Mois de l'année en cours face aux mêmes mois de l'année précédente. */
export function MonthlyChart({ data }: { data: MarketSeries['mensuel'] }) {
  const { mois: months, precedente: before, courante: now, annee: year } = data
  const [ref, width] = useWidth<HTMLDivElement>()
  const cursor = useCursor(months.length)
  const x = scaleBand<number>()
    .domain(months.keys())
    .range([LEFT, Math.max(LEFT + 1, width)])
    .paddingInner(0.24)
  const y = scaleLinear().domain([0, 200_000]).range([BASE, 22])
  const half = x.bandwidth() / 2
  const center = (i: number) => (x(i) ?? 0) + half
  const change = (i: number) =>
    now[i] == null
      ? 'pas encore publié'
      : signedPercent((100 * (now[i]! - before[i]!)) / before[i]!)
  const text = (i: number) => (now[i] == null ? 'non publié' : integer(now[i]!))

  return (
    <ChartFrame
      title={`Immatriculations par mois, ${year - 1} et ${year}`}
      subtitle="Données brutes, non corrigées des jours ouvrables"
      table={{
        columns: ['Mois', String(year - 1), String(year), 'Variation'],
        rows: months.map((month, i) => [month, integer(before[i]!), text(i), change(i)]),
      }}
    >
      <p className="legend">
        <span>
          <i style={{ background: PAST }} /> {year - 1}
        </span>
        <span>
          <i style={{ background: ACCENT }} /> {year}
        </span>
      </p>
      <div ref={ref}>
        <CursorArea
          cursor={cursor}
          label="Immatriculations par mois"
          width={width}
          height={HEIGHT}
          positions={center}
          locate={(px) => Math.floor((px - LEFT) / (x.step() || 1))}
          describe={(i) =>
            `${months[i]} : ${integer(before[i]!)} en ${year - 1}, ${text(i)} en ${year}, ${change(i)}`
          }
          tooltip={(i) => (
            <TooltipRows
              title={months[i]!}
              rows={[
                { label: String(year - 1), value: integer(before[i]!), color: PAST },
                { label: String(year), value: text(i), color: ACCENT },
                { label: 'Variation', value: change(i) },
              ]}
            />
          )}
        >
          {width > 0 && (
            <svg width={width} height={HEIGHT} aria-hidden>
              {[0, 100_000, 200_000].map((value) => (
                <g key={value} className="grid">
                  <line x1={LEFT} x2={width} y1={y(value)} y2={y(value)} />
                  <text x={0} y={y(value) + 4}>
                    {integer(value)}
                  </text>
                </g>
              ))}
              {months.map((month, i) => (
                <g key={month} opacity={cursor.index === null || cursor.index === i ? 1 : 0.5}>
                  <rect
                    x={x(i)}
                    width={Math.max(0, half - 1)}
                    y={y(before[i]!)}
                    height={BASE - y(before[i]!)}
                    fill={PAST}
                  />
                  {now[i] != null && (
                    <rect
                      x={center(i) + 1}
                      width={Math.max(0, half - 1)}
                      y={y(now[i]!)}
                      height={BASE - y(now[i]!)}
                      fill={ACCENT}
                    />
                  )}
                  <text className="axis" x={center(i)} y={HEIGHT - 6}>
                    {width > 480 ? SHORT[i] : month[0]!.toUpperCase()}
                  </text>
                </g>
              ))}
            </svg>
          )}
        </CursorArea>
      </div>
    </ChartFrame>
  )
}
