import { scaleLinear, scalePoint } from 'd3-scale'
import { line } from 'd3-shape'
import type { ReactNode } from 'react'
import { useWidth } from '../lib/hooks'
import { CursorArea, TooltipRows, useCursor } from './cursor'

export interface Line {
  name: string
  values: (number | null)[]
  color: string
  dashed?: boolean
}

interface Plot {
  x: (year: number) => number
  y: (value: number) => number
  left: number
  right: number
}

const TOP = 14
const BOTTOM = 28

/** Écarte les étiquettes de fin de courbe qui se chevaucheraient. */
function spread(labels: { name: string; y: number; color: string }[], gap: number) {
  const sorted = labels.toSorted((a, b) => a.y - b.y)
  for (let i = 1; i < sorted.length; i++)
    sorted[i]!.y = Math.max(sorted[i]!.y, sorted[i - 1]!.y + gap)
  return sorted
}

export function LineChart({
  years,
  lines,
  height,
  label,
  format,
  tick = format,
  endLabels = 0,
  backdrop,
  overlay,
}: {
  years: number[]
  lines: Line[]
  height: number
  label: string
  format: (value: number) => string
  tick?: (value: number) => string
  /** Largeur réservée aux noms en fin de courbe ; 0 pour ne pas les écrire. */
  endLabels?: number
  backdrop?: (plot: Plot) => ReactNode
  overlay?: (plot: Plot) => ReactNode
}) {
  const [ref, width] = useWidth<HTMLDivElement>()
  const cursor = useCursor(years.length)
  const margin = width > 520 ? endLabels : 0
  const left = 8
  const right = Math.max(left + 1, width - margin - 14)
  const highest = Math.max(...lines.flatMap((item) => item.values.map((v) => v ?? 0)))
  const x = scalePoint<number>()
    .domain(years)
    .range([left + 34, right])
  const y = scaleLinear()
    .domain([0, highest])
    .nice(4)
    .range([height - BOTTOM, TOP])
  const at = (year: number) => x(year) ?? 0
  const plot = { x: at, y, left, right }
  const path = line<number | null>()
    .defined((value) => value !== null)
    .x((_, i) => at(years[i]!))
    .y((value) => y(value ?? 0))
  const every = width > 520 ? 1 : width > 330 ? 2 : 4
  const read = (i: number) =>
    lines
      .filter((item) => item.values[i] != null)
      .map((item) => ({ label: item.name, value: format(item.values[i]!), color: item.color }))

  return (
    <div ref={ref}>
      <CursorArea
        cursor={cursor}
        label={label}
        width={width}
        height={height}
        positions={(i) => at(years[i]!)}
        locate={(px) => Math.round((px - left - 34) / (x.step() || 1))}
        describe={(i) =>
          `${years[i]} : ${read(i)
            .map((row) => `${row.label} ${row.value}`)
            .join(', ')}`
        }
        tooltip={(i) => (
          <TooltipRows
            title={String(years[i])}
            rows={read(i).toSorted(
              (a, b) =>
                (lines.find((l) => l.name === b.label)?.values[i] ?? 0) -
                (lines.find((l) => l.name === a.label)?.values[i] ?? 0),
            )}
          />
        )}
      >
        {width > 0 && (
          <svg width={width} height={height} aria-hidden>
            {y.ticks(4).map((value) => (
              <g key={value} className="grid">
                <line x1={left} x2={right} y1={y(value)} y2={y(value)} />
                <text x={left} y={y(value) - 5}>
                  {tick(value)}
                </text>
              </g>
            ))}
            {years.map(
              (year, i) =>
                (years.length - 1 - i) % every === 0 && (
                  <text key={year} className="axis" x={at(year)} y={height - 6}>
                    {year}
                  </text>
                ),
            )}
            {backdrop?.(plot)}
            {cursor.index !== null && (
              <line
                className="cursor"
                x1={at(years[cursor.index]!)}
                x2={at(years[cursor.index]!)}
                y1={TOP}
                y2={height - BOTTOM}
              />
            )}
            {lines.map((item) => (
              <path
                key={item.name}
                className="line"
                d={path(item.values) ?? ''}
                stroke={item.color}
                strokeDasharray={item.dashed ? '6 5' : undefined}
              />
            ))}
            {cursor.index !== null &&
              lines.map((item) => {
                const value = item.values[cursor.index!]
                return value == null ? null : (
                  <circle
                    key={item.name}
                    className="dot"
                    cx={at(years[cursor.index!]!)}
                    cy={y(value)}
                    r={5}
                    fill={item.color}
                  />
                )
              })}
            {overlay?.(plot)}
            {margin > 0 &&
              spread(
                lines
                  .filter((item) => item.values.at(-1) != null)
                  .map((item) => ({
                    name: item.name,
                    y: y(item.values.at(-1)!),
                    color: item.color,
                  })),
                19,
              ).map((item) => (
                <g key={item.name} className="end-label">
                  <circle cx={right + 14} cy={item.y} r={4} fill={item.color} />
                  <text x={right + 24} y={item.y + 5}>
                    {item.name}
                  </text>
                </g>
              ))}
          </svg>
        )}
      </CursorArea>
    </div>
  )
}
