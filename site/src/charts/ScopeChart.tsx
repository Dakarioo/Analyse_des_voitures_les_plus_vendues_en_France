import { scaleBand, scaleLinear } from 'd3-scale'
import { signedPercent } from '../lib/format'
import { useWidth } from '../lib/hooks'
import type { MarketSeries } from '../lib/series'
import { ChartFrame } from './ChartFrame'
import { CursorArea, TooltipRows, useCursor } from './cursor'
import { ACCENT } from './palette'

const HEIGHT = 230
const STABLE = '#8fa3b8'

/** Écart annuel entre le total de l'AEE et celui du SDES. */
export function ScopeChart({ data }: { data: MarketSeries['perimetre'] }) {
  const { annees: years, ecarts_pct: gaps, ruptures: breaks } = data
  const [ref, width] = useWidth<HTMLDivElement>()
  const cursor = useCursor(years.length)
  const x = scaleBand<number>()
    .domain(years)
    .range([0, Math.max(1, width)])
    .paddingInner(0.3)
  const y = scaleLinear()
    .domain([-3, 6])
    .range([HEIGHT - 34, 20])
  const center = (i: number) => (x(years[i]!) ?? 0) + x.bandwidth() / 2
  const wide = width > 560
  const state = (year: number) => (breaks.includes(year) ? 'périmètre modifié' : 'périmètre stable')
  return (
    <ChartFrame
      title="Écart entre le total de l'AEE et celui du SDES"
      subtitle="En rouge, les années où le périmètre de l'AEE change"
      table={{
        columns: ['Année', 'Écart', "Périmètre de l'AEE"],
        rows: years.map((year, i) => [
          year,
          signedPercent(gaps[i]!),
          breaks.includes(year) ? 'modifié' : 'stable',
        ]),
      }}
    >
      <div ref={ref}>
        <CursorArea
          cursor={cursor}
          label="Écart entre AEE et SDES par année"
          width={width}
          height={HEIGHT}
          positions={center}
          locate={(px) => Math.floor(px / (x.step() || 1))}
          describe={(i) => `${years[i]} : ${signedPercent(gaps[i]!)}, ${state(years[i]!)}`}
          tooltip={(i) => (
            <TooltipRows
              title={String(years[i])}
              rows={[
                { label: 'Écart', value: signedPercent(gaps[i]!, 2) },
                { label: 'AEE', value: state(years[i]!) },
              ]}
            />
          )}
        >
          {width > 0 && (
            <svg width={width} height={HEIGHT} aria-hidden>
              <line className="zero" x1={0} x2={width} y1={y(0)} y2={y(0)} />
              {years.map((year, i) => {
                const gap = gaps[i]!
                return (
                  <g key={year}>
                    <rect
                      x={x(year)}
                      width={x.bandwidth()}
                      y={Math.min(y(0), y(gap))}
                      height={Math.abs(y(gap) - y(0))}
                      fill={breaks.includes(year) ? ACCENT : STABLE}
                    />
                    {wide && (
                      <text className="value" x={center(i)} y={gap < 0 ? y(gap) + 15 : y(gap) - 6}>
                        {signedPercent(gap)}
                      </text>
                    )}
                    {(wide || (years.length - 1 - i) % 2 === 0) && (
                      <text className="axis" x={center(i)} y={HEIGHT - 4}>
                        {wide ? year : `’${String(year).slice(2)}`}
                      </text>
                    )}
                  </g>
                )
              })}
            </svg>
          )}
        </CursorArea>
      </div>
    </ChartFrame>
  )
}
