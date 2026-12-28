import { type KeyboardEvent, type ReactNode, useId, useRef, useState } from 'react'

export interface Tab {
  id: string
  label: ReactNode
  content: ReactNode
}

/** Onglets accessibles : flèches, Début et Fin déplacent la sélection. */
export function Tabs({
  tabs,
  label,
  className = '',
  initial = 0,
}: {
  tabs: Tab[]
  label: string
  className?: string
  initial?: number
}) {
  const [selected, setSelected] = useState(initial)
  const buttons = useRef<(HTMLButtonElement | null)[]>([])
  const base = useId()

  const move = (event: KeyboardEvent) => {
    const last = tabs.length - 1
    const next = {
      ArrowRight: selected === last ? 0 : selected + 1,
      ArrowDown: selected === last ? 0 : selected + 1,
      ArrowLeft: selected === 0 ? last : selected - 1,
      ArrowUp: selected === 0 ? last : selected - 1,
      Home: 0,
      End: last,
    }[event.key]
    if (next === undefined) return
    event.preventDefault()
    setSelected(next)
    buttons.current[next]?.focus()
  }

  return (
    <div className={`tabs ${className}`}>
      <div role="tablist" aria-label={label} className="tabs-list">
        {tabs.map((tab, index) => (
          <button
            key={tab.id}
            ref={(element) => {
              buttons.current[index] = element
            }}
            type="button"
            role="tab"
            id={`${base}-${tab.id}`}
            aria-selected={index === selected}
            aria-controls={`${base}-panel`}
            tabIndex={index === selected ? 0 : -1}
            onClick={() => setSelected(index)}
            onKeyDown={move}
          >
            {tab.label}
          </button>
        ))}
      </div>
      <div
        role="tabpanel"
        id={`${base}-panel`}
        aria-labelledby={`${base}-${tabs[selected]!.id}`}
        className="tabs-panel"
      >
        {tabs[selected]!.content}
      </div>
    </div>
  )
}
