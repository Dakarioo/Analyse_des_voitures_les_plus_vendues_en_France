import type { ReactNode } from 'react'

/** Le bandeau latéral date la mesure. L’année complète reste dans le libellé. */
export function Plate({ children, year }: { children: string; year: number }) {
  return (
    <span className="plate">
      <span className="plate-country" aria-hidden>
        <svg viewBox="0 0 20 20" width="18" height="18">
          {Array.from({ length: 12 }, (_, i) => (
            <circle
              key={i}
              cx="10"
              cy="2"
              r="1.15"
              fill="#ffdd62"
              transform={`rotate(${i * 30} 10 10)`}
            />
          ))}
        </svg>
        F
      </span>
      <span className="plate-text">{children}</span>
      <span className="plate-year" aria-hidden>
        {String(year).slice(-2)}
      </span>
    </span>
  )
}

export function Wordmark() {
  return (
    <span className="wordmark">
      <span aria-hidden>F</span> AUTO-DATA <i aria-hidden />
    </span>
  )
}

export function Chapter({ number, children }: { number: string; children: ReactNode }) {
  return (
    <div className="chapter">
      <span>{number}</span>
      {children}
    </div>
  )
}
