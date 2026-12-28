import { ChevronLeft, ChevronRight } from 'lucide-react'
import { useState } from 'react'
import { integer, ordinal, percent, signedPercent } from '../lib/format'
import { useWidth } from '../lib/hooks'
import type { ModelSeries } from '../lib/series'
import { ChartFrame } from './ChartFrame'
import { CursorArea, TooltipRows, useCursor } from './cursor'
import { ACCENT } from './palette'

const TEN = 10
const FLOOR = 21 // au-delà du vingtième rang, le point est posé sur la dernière ligne
const START = 'Dacia Sandero'

/** Dix premiers modèles d'une année, et parcours d'un modèle sur toute la période. */
export function RankingChart({ data }: { data: ModelSeries }) {
  const { annees: years, modeles: models } = data
  const last = years.length - 1
  const [year, setYear] = useState(last)
  const [followed, setFollowed] = useState(
    () => models.find((model) => model.nom === START)?.id ?? models[0]!.id,
  )
  const top = models
    .filter((model) => (model.rangs[year] ?? 99) <= TEN)
    .toSorted((a, b) => a.rangs[year]! - b.rangs[year]!)
  const longest = Math.max(...models.flatMap((model) => model.parts_pct.map((v) => v ?? 0)))
  const model = models.find((item) => item.id === followed)!
  const provisional = data.provisoires.includes(years[year]!)

  return (
    <ChartFrame
      title={`Dix premiers modèles de ${years[year]}${provisional ? ' (provisoire)' : ''}`}
      subtitle="Part des immatriculations et volume. Choisir un modèle affiche son parcours"
      table={{
        columns: ['Modèle', 'Rang', 'Part', 'Immatriculations', 'Sur un an'],
        rows: top.map((item) => [
          item.nom,
          item.rangs[year]!,
          percent(item.parts_pct[year]!, 2),
          integer(item.volumes[year]!),
          item.evolutions_pct[year] == null ? 'n. c.' : signedPercent(item.evolutions_pct[year]!),
        ]),
      }}
    >
      <div className="year-control">
        <button
          type="button"
          aria-label="Année précédente"
          disabled={year === 0}
          onClick={() => setYear(year - 1)}
        >
          <ChevronLeft aria-hidden size={20} />
        </button>
        <label>
          <span className="visually-hidden">Année du classement</span>
          <input
            type="range"
            min={0}
            max={last}
            value={year}
            aria-valuetext={String(years[year])}
            onChange={(event) => setYear(Number(event.target.value))}
          />
        </label>
        <button
          type="button"
          aria-label="Année suivante"
          disabled={year === last}
          onClick={() => setYear(year + 1)}
        >
          <ChevronRight aria-hidden size={20} />
        </button>
        <output aria-live="polite">{years[year]}</output>
      </div>

      <ol className="ranking" style={{ height: `calc(${TEN} * var(--row))` }}>
        {top.map((item) => (
          <li
            key={item.id}
            style={{ transform: `translateY(calc(${item.rangs[year]! - 1} * var(--row)))` }}
          >
            <button
              type="button"
              aria-pressed={item.id === followed}
              onClick={() => setFollowed(item.id)}
            >
              <span className="ranking-rank">{item.rangs[year]}</span>
              <span className="ranking-name">{item.nom}</span>
              <span className="ranking-track">
                <span style={{ width: `${(100 * item.parts_pct[year]!) / longest}%` }} />
              </span>
              <span className="ranking-value">
                <b>{percent(item.parts_pct[year]!)}</b> {integer(item.volumes[year]!)}
              </span>
            </button>
          </li>
        ))}
      </ol>

      <div className="follow">
        <label>
          Suivre un modèle{' '}
          <select value={followed} onChange={(event) => setFollowed(Number(event.target.value))}>
            {models
              .toSorted((a, b) => a.nom.localeCompare(b.nom, 'fr'))
              .map((item) => (
                <option key={item.id} value={item.id}>
                  {item.nom}
                </option>
              ))}
          </select>
        </label>
        <RankPath years={years} model={model} selected={year} />
      </div>
    </ChartFrame>
  )
}

function RankPath({
  years,
  model,
  selected,
}: {
  years: number[]
  model: ModelSeries['modeles'][number]
  selected: number
}) {
  const [ref, width] = useWidth<HTMLDivElement>()
  const cursor = useCursor(years.length)
  const height = 210
  const step = Math.max(1, (width - 46) / (years.length - 1))
  const x = (i: number) => 32 + i * step
  const y = (rank: number) => 24 + ((Math.min(rank, FLOOR) - 1) / (FLOOR - 1)) * (height - 62)
  const read = (i: number) =>
    model.rangs[i] == null
      ? 'pas d’immatriculation'
      : `${ordinal(model.rangs[i]!)}, ${percent(model.parts_pct[i]!, 2)} du total`
  const segments = years.slice(1).flatMap((_, i) => {
    const [from, to] = [model.rangs[i], model.rangs[i + 1]]
    return from == null || to == null ? [] : [{ i, from, to }]
  })
  return (
    <div ref={ref}>
      <CursorArea
        cursor={cursor}
        label={`Rang de la ${model.nom} par année`}
        width={width}
        height={height}
        positions={x}
        locate={(px) => Math.round((px - 32) / step)}
        describe={(i) => `${years[i]} : ${read(i)}`}
        tooltip={(i) => (
          <TooltipRows
            title={`${model.nom}, ${years[i]}`}
            rows={
              model.rangs[i] == null
                ? [{ label: 'Rang', value: 'absent' }]
                : [
                    { label: 'Rang', value: ordinal(model.rangs[i]!) },
                    { label: 'Part', value: percent(model.parts_pct[i]!, 2) },
                  ]
            }
          />
        )}
      >
        {width > 0 && (
          <svg width={width} height={height} aria-hidden>
            {[1, 10, 20].map((rank) => (
              <g key={rank} className="grid">
                <line x1={24} x2={width} y1={y(rank)} y2={y(rank)} />
                <text x={0} y={y(rank) + 4}>
                  {ordinal(rank)}
                </text>
              </g>
            ))}
            {segments.map(({ i, from, to }) => (
              <line
                key={i}
                className="line"
                stroke={ACCENT}
                x1={x(i)}
                x2={x(i + 1)}
                y1={y(from)}
                y2={y(to)}
              />
            ))}
            {years.map((year, i) => {
              const rank = model.rangs[i]
              return (
                <g key={year}>
                  {rank != null && (
                    <>
                      <circle
                        className="dot"
                        cx={x(i)}
                        cy={y(rank)}
                        r={i === selected || i === cursor.index ? 6 : 4}
                        fill={ACCENT}
                      />
                      {(width > 420 || i === selected) && (
                        <text className="value" x={x(i)} y={y(rank) - 11}>
                          {rank}
                        </text>
                      )}
                    </>
                  )}
                  {(width > 560 || (years.length - 1 - i) % 2 === 0) && (
                    <text className="axis" x={x(i)} y={height - 4}>
                      {width > 560 ? year : `’${String(year).slice(2)}`}
                    </text>
                  )}
                </g>
              )
            })}
          </svg>
        )}
      </CursorArea>
    </div>
  )
}
