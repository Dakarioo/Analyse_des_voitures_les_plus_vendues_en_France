import { scaleBand } from 'd3-scale'
import { useState } from 'react'
import { integer, percent } from '../lib/format'
import { useWidth } from '../lib/hooks'
import type { EnergyKey, EnergySeries } from '../lib/series'
import { ChartFrame } from './ChartFrame'
import { CursorArea, TooltipRows, useCursor } from './cursor'
import { ENERGY } from './palette'

const HEIGHT = 420
const TOP = 8
const BASE = HEIGHT - 28

/** Composition du marché. Isoler une énergie la ramène à la base, où elle se lit seule. */
export function EnergyChart({ data }: { data: EnergySeries }) {
  const { annees: years, groupes: groups } = data
  const [isolated, setIsolated] = useState<EnergyKey | null>(null)
  const [ref, width] = useWidth<HTMLDivElement>()
  const cursor = useCursor(years.length)
  const x = scaleBand<number>()
    .domain(years)
    .range([36, Math.max(37, width)])
    .paddingInner(0.18)
  const center = (i: number) => (x(years[i]!) ?? 0) + x.bandwidth() / 2
  const y = (share: number) => BASE - (share / 100) * (BASE - TOP)
  const order = isolated
    ? [
        ...groups.filter((group) => group.cle === isolated),
        ...groups.filter((group) => group.cle !== isolated),
      ]
    : groups
  const wide = width > 560

  return (
    <ChartFrame
      title="Motorisation des voitures neuves"
      subtitle="Part de chaque énergie dans les immatriculations de l'année"
      table={{
        columns: ['Année', ...groups.map((group) => group.nom)],
        rows: years.map((year, i) => [year, ...groups.map((g) => percent(g.parts_pct[i]!))]),
      }}
    >
      <div className="chips" role="group" aria-label="Isoler une énergie">
        {groups.map((group) => (
          <button
            key={group.cle}
            type="button"
            aria-pressed={isolated === group.cle}
            onClick={() => setIsolated(isolated === group.cle ? null : group.cle)}
          >
            <i style={{ background: ENERGY[group.cle] }} />
            {group.nom}
          </button>
        ))}
        {isolated && (
          <button type="button" className="chip-reset" onClick={() => setIsolated(null)}>
            Tout afficher
          </button>
        )}
      </div>
      <div ref={ref}>
        <CursorArea
          cursor={cursor}
          label="Motorisations par année"
          width={width}
          height={HEIGHT}
          positions={center}
          locate={(px) => Math.round((px - center(0)) / (x.step() || 1))}
          describe={(i) =>
            `${years[i]} : ${groups.map((g) => `${g.nom} ${percent(g.parts_pct[i]!)}`).join(', ')}`
          }
          tooltip={(i) => (
            <TooltipRows
              title={`${years[i]} : ${integer(groups.reduce((sum, g) => sum + g.volumes[i]!, 0))} voitures`}
              rows={order.toReversed().map((group) => ({
                label: group.nom,
                value: percent(group.parts_pct[i]!),
                color: ENERGY[group.cle],
              }))}
            />
          )}
        >
          {width > 0 && (
            <svg width={width} height={HEIGHT} aria-hidden>
              {[0, 50, 100].map((share) => (
                <text key={share} className="tick" x={0} y={y(share) + (share === 100 ? 10 : 4)}>
                  {percent(share, 0)}
                </text>
              ))}
              {years.map((year, i) => {
                let below = 0
                return (
                  <g key={year}>
                    {order.map((group) => {
                      const share = group.parts_pct[i]!
                      const bottom = y(below)
                      below += share
                      const tall = bottom - y(below)
                      const faded = isolated !== null && group.cle !== isolated
                      const quiet = cursor.index !== null && cursor.index !== i
                      return (
                        <g key={group.cle}>
                          <rect
                            className="stack"
                            x={x(year)}
                            width={x.bandwidth()}
                            style={{
                              y: `${y(below)}px`,
                              height: `${Math.max(0, tall - 2)}px`,
                            }}
                            fill={ENERGY[group.cle]}
                            opacity={faded ? 0.16 : quiet ? 0.55 : 1}
                          />
                          {wide && group.cle === isolated && (
                            <text className="value" x={center(i)} y={y(below) - 6}>
                              {percent(share, x.step() > 42 ? 1 : 0)}
                            </text>
                          )}
                        </g>
                      )
                    })}
                    {(wide || (years.length - 1 - i) % 2 === 0) && (
                      <text className="axis" x={center(i)} y={HEIGHT - 6}>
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
