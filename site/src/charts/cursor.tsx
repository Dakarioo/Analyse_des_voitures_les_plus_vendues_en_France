import { type KeyboardEvent, type PointerEvent, type ReactNode, useState } from 'react'

/**
 * Curseur commun aux graphiques : la souris, le doigt ou les flèches choisissent une position,
 * et une infobulle en donne les valeurs. Pour un lecteur d'écran, c'est un curseur de réglage
 * dont le texte est la valeur lue.
 */
export function useCursor(count: number) {
  const [index, setIndex] = useState<number | null>(null)
  return { index, setIndex, count }
}

/** L'infobulle se place à côté du trait lu ; sur un écran étroit, elle le suit sans déborder. */
function beside(x: number, width: number) {
  if (width < 520) return `translateX(${width ? (-100 * x) / width : 0}%)`
  return x < width / 2 ? 'translateX(16px)' : 'translateX(calc(-100% - 16px))'
}

export function CursorArea({
  cursor,
  label,
  describe,
  locate,
  positions,
  width,
  height,
  tooltip,
  children,
}: {
  cursor: ReturnType<typeof useCursor>
  label: string
  describe: (index: number) => string
  /** Position la plus proche d'une abscisse en pixels. */
  locate: (x: number) => number
  positions: (index: number) => number
  width: number
  height: number
  tooltip: (index: number) => ReactNode
  children: ReactNode
}) {
  const { index, setIndex, count } = cursor
  const last = count - 1

  const point = (event: PointerEvent<HTMLDivElement>) => {
    const box = event.currentTarget.getBoundingClientRect()
    setIndex(Math.max(0, Math.min(last, locate(event.clientX - box.left))))
  }
  const press = (event: KeyboardEvent) => {
    const from = index ?? last
    const next = {
      ArrowRight: Math.min(last, from + 1),
      ArrowUp: Math.min(last, from + 1),
      ArrowLeft: Math.max(0, index === null ? last : from - 1),
      ArrowDown: Math.max(0, index === null ? last : from - 1),
      Home: 0,
      End: last,
    }[event.key]
    if (event.key === 'Escape') setIndex(null)
    if (next === undefined) return
    event.preventDefault()
    setIndex(next)
  }

  const x = index === null ? 0 : positions(index)
  return (
    <div
      className="plot"
      style={{ height }}
      role="slider"
      tabIndex={0}
      aria-label={label}
      aria-valuemin={0}
      aria-valuemax={last}
      aria-valuenow={index ?? last}
      aria-valuetext={describe(index ?? last)}
      onPointerMove={point}
      onPointerDown={point}
      onPointerLeave={(event) => event.pointerType === 'mouse' && setIndex(null)}
      onBlur={() => setIndex(null)}
      onKeyDown={press}
    >
      {children}
      {index !== null && (
        <div className="tooltip" style={{ left: x, transform: beside(x, width) }}>
          {tooltip(index)}
        </div>
      )}
    </div>
  )
}

export function TooltipRows({
  title,
  rows,
}: {
  title: string
  rows: { label: string; value: string; color?: string }[]
}) {
  return (
    <>
      <strong>{title}</strong>
      <dl>
        {rows.map(({ label, value, color }) => (
          <div key={label}>
            <dt>
              {color && <i style={{ background: color }} />}
              {label}
            </dt>
            <dd>{value}</dd>
          </div>
        ))}
      </dl>
    </>
  )
}
